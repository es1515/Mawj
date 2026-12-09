"""
FFmpeg integration for Mawj (مَوْج).

* Locates a trusted FFmpeg binary: an explicit override, the copy bundled with
  the app (via imageio-ffmpeg), or finally one on PATH. End users never need
  to install FFmpeg themselves.
* Runs FFmpeg without flashing console windows on Windows.
* Streams machine-readable progress (-progress) into a ProgressReporter and
  honours cancellation by terminating the child process.
* Drains stderr on a background thread so a chatty FFmpeg can never deadlock
  the pipe, and keeps only a short tail for error messages.

All commands are built as argument lists (never through a shell), so file
names containing spaces, quotes, Arabic text or shell metacharacters are safe.
"""

import collections
import logging
import os
import shutil
import subprocess
import sys
import threading
from typing import List, Optional

from mawj.core.tasks import ProgressReporter, TaskCancelled

log = logging.getLogger(__name__)

_cached_exe: Optional[str] = None
_cache_lock = threading.Lock()


class FFmpegNotFoundError(RuntimeError):
    pass


class FFmpegError(RuntimeError):
    pass


def popen_kwargs() -> dict:
    """Extra Popen arguments that hide console windows for child processes on Windows."""
    if sys.platform == "win32":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def _candidate_paths() -> List[str]:
    candidates = []
    override = os.environ.get("MAWJ_FFMPEG")
    if override:
        candidates.append(override)
    try:
        import imageio_ffmpeg
        candidates.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception as exc:  # Not installed / binary missing
        log.debug("imageio-ffmpeg unavailable: %s", exc)
    on_path = shutil.which("ffmpeg")
    if on_path:
        candidates.append(on_path)
    return candidates


def get_ffmpeg_exe() -> str:
    """Return an absolute path to a working FFmpeg executable (cached)."""
    global _cached_exe
    with _cache_lock:
        if _cached_exe and os.path.isfile(_cached_exe):
            return _cached_exe
        for path in _candidate_paths():
            if path and os.path.isfile(path):
                _cached_exe = os.path.abspath(path)
                log.info("Using FFmpeg at %s", _cached_exe)
                return _cached_exe
    raise FFmpegNotFoundError(
        "FFmpeg was not found. Reinstall Mawj, or install the 'imageio-ffmpeg' package "
        "when running from source."
    )


def reset_ffmpeg_cache():
    global _cached_exe
    with _cache_lock:
        _cached_exe = None


def ffmpeg_version() -> str:
    proc = subprocess.run(
        [get_ffmpeg_exe(), "-hide_banner", "-version"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, **popen_kwargs()
    )
    first = proc.stdout.decode("utf-8", errors="replace").splitlines()
    return first[0] if first else ""


def probe_duration(path: str) -> Optional[float]:
    """Media duration in seconds using PyAV (no extra process), or None if unknown."""
    try:
        import av
        with av.open(path) as container:
            if container.duration:
                return float(container.duration) / float(av.time_base)
            for stream in container.streams:
                if stream.duration and stream.time_base:
                    return float(stream.duration * stream.time_base)
    except Exception as exc:
        log.debug("Duration probe failed for %s: %s", path, exc)
    return None


class _StderrDrain(threading.Thread):
    """Continuously reads a pipe so the child never blocks; keeps the last lines."""

    def __init__(self, pipe, max_lines: int = 40):
        super().__init__(daemon=True)
        self.pipe = pipe
        self.lines = collections.deque(maxlen=max_lines)

    def run(self):
        try:
            for raw in iter(self.pipe.readline, b""):
                line = raw.decode("utf-8", errors="replace").rstrip()
                if line:
                    self.lines.append(line)
        except (OSError, ValueError):
            pass

    def tail(self) -> str:
        return "\n".join(self.lines)


def _terminate(proc: subprocess.Popen):
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def run_ffmpeg(
    args: List[str],
    reporter: Optional[ProgressReporter] = None,
    duration: Optional[float] = None,
) -> None:
    """
    Run FFmpeg with the given arguments (inputs/filters/outputs, without the
    executable). Reports fractional progress when `duration` is known and
    raises TaskCancelled if the reporter is cancelled mid-way.
    """
    cmd = [get_ffmpeg_exe(), "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
           "-progress", "pipe:1", "-nostats"] + list(args)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **popen_kwargs())
    drain = _StderrDrain(proc.stderr)
    drain.start()

    total_us = duration * 1_000_000 if duration and duration > 0 else None
    try:
        for raw in iter(proc.stdout.readline, b""):
            if reporter is not None and reporter.cancelled:
                _terminate(proc)
                raise TaskCancelled()
            line = raw.decode("ascii", errors="ignore").strip()
            key, _, value = line.partition("=")
            if key in ("out_time_us", "out_time_ms") and reporter is not None:
                try:
                    done_us = max(0, int(value))
                except ValueError:
                    continue
                if total_us:
                    reporter.progress(done_us / total_us, done_us / 1e6, duration, "seconds")
                else:
                    reporter.progress(None)
            elif key == "progress" and value == "end" and reporter is not None and total_us:
                reporter.progress(1.0, duration, duration, "seconds")
        proc.wait()
    except TaskCancelled:
        raise
    except BaseException:
        _terminate(proc)
        raise
    finally:
        drain.join(timeout=2)

    if reporter is not None and reporter.cancelled:
        raise TaskCancelled()
    if proc.returncode != 0:
        raise FFmpegError(f"FFmpeg failed (exit code {proc.returncode}):\n{drain.tail()}")


class FFmpegPipe:
    """FFmpeg process that receives raw frames on stdin (used by the video renderer)."""

    def __init__(self, args: List[str]):
        cmd = [get_ffmpeg_exe(), "-hide_banner", "-y", "-loglevel", "error"] + list(args)
        self.proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **popen_kwargs()
        )
        self._drain = _StderrDrain(self.proc.stderr)
        self._drain.start()

    def write(self, data: bytes):
        try:
            self.proc.stdin.write(data)
        except (BrokenPipeError, OSError) as exc:
            self.kill()
            raise FFmpegError(f"FFmpeg stopped accepting frames: {exc}\n{self._drain.tail()}") from exc

    def finish(self) -> None:
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        self.proc.wait()
        self._drain.join(timeout=2)
        if self.proc.returncode != 0:
            raise FFmpegError(f"FFmpeg encoding failed (exit code {self.proc.returncode}):\n{self._drain.tail()}")

    def kill(self):
        try:
            if self.proc.stdin and not self.proc.stdin.closed:
                self.proc.stdin.close()
        except OSError:
            pass
        _terminate(self.proc)
