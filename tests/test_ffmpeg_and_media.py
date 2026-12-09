"""Tests for the bundled FFmpeg runner, media loading progress, export progress and cancellation."""

import os
import sys
import threading

import numpy as np
import pytest
import soundfile as sf

from mawj.config import ExportSettings, SubtitleSettings, VisualizerSettings
from mawj.core.audio_processor import AudioProcessor
from mawj.core.subtitle_engine import SubtitleEngine
from mawj.core.tasks import ProgressReporter, TaskCancelled
from mawj.core.video_engine import VideoEngine
from mawj.utils import ffmpeg as ff


@pytest.fixture
def tone_wav(tmp_path):
    sr = 44100
    t = np.linspace(0, 4.0, int(sr * 4.0), endpoint=False)
    path = tmp_path / "tone ملف.wav"  # spaces + Arabic in the name on purpose
    sf.write(str(path), (0.4 * np.sin(2 * np.pi * 440 * t)).astype(np.float32), sr)
    return str(path)


def _collect():
    stages, progress = [], []
    rep = ProgressReporter(on_stage=stages.append, on_progress=progress.append, min_interval=0)
    return rep, stages, progress


def test_bundled_ffmpeg_is_found_and_runs():
    exe = ff.get_ffmpeg_exe()
    assert os.path.isfile(exe)
    assert "ffmpeg version" in ff.ffmpeg_version()
    if sys.platform == "win32":
        assert ff.popen_kwargs()["creationflags"] & 0x08000000  # CREATE_NO_WINDOW


def test_run_ffmpeg_reports_progress(tone_wav, tmp_path):
    rep, _stages, progress = _collect()
    out = tmp_path / "out.m4a"
    ff.run_ffmpeg(["-i", tone_wav, "-c:a", "aac", str(out)], reporter=rep, duration=4.0)
    assert out.exists() and out.stat().st_size > 0
    fracs = [p.fraction for p in progress if p.fraction is not None]
    assert fracs and fracs[-1] == 1.0
    assert progress[-1].unit == "seconds"


def test_run_ffmpeg_error_includes_reason(tmp_path):
    with pytest.raises(ff.FFmpegError) as err:
        ff.run_ffmpeg(["-i", str(tmp_path / "missing.wav"), str(tmp_path / "x.wav")])
    assert "missing.wav" in str(err.value) or "No such file" in str(err.value)


def test_run_ffmpeg_can_be_cancelled(tmp_path):
    cancel = threading.Event()
    rep = ProgressReporter(on_progress=lambda info: cancel.set() if (info.done or 0) > 1 else None,
                           cancel_event=cancel, min_interval=0)
    with pytest.raises(TaskCancelled):
        ff.run_ffmpeg(["-re", "-f", "lavfi", "-i", "sine=frequency=300:duration=60",
                       "-f", "null", "-"], reporter=rep, duration=60)


def test_load_audio_reports_stages(tone_wav):
    rep, stages, _ = _collect()
    proc = AudioProcessor()
    assert proc.load_file(tone_wav, reporter=rep)
    assert [s.key for s in stages] == ["stage_analyze_audio"]
    assert abs(proc.duration - 4.0) < 0.05


def test_load_compressed_audio_decodes_with_progress(tone_wav, tmp_path):
    m4a = tmp_path / "song.m4a"
    ff.run_ffmpeg(["-i", tone_wav, "-c:a", "aac", str(m4a)])
    rep, stages, progress = _collect()
    proc = AudioProcessor()
    proc.load_file(str(m4a), reporter=rep)
    assert [s.key for s in stages] == ["stage_decode_audio", "stage_analyze_audio"]
    assert stages[0].count == 2
    assert any(p.unit == "seconds" for p in progress)
    assert abs(proc.duration - 4.0) < 0.2


def test_load_rejects_missing_file():
    with pytest.raises(FileNotFoundError):
        AudioProcessor().load_file("C:/definitely/not/here.wav")


def test_export_reports_all_stages(qapp, tone_wav, tmp_path):
    proc = AudioProcessor()
    proc.load_file(tone_wav)
    rep, stages, progress = _collect()
    out = tmp_path / "video out.mp4"
    ok = VideoEngine().render_video(proc, VisualizerSettings(), SubtitleSettings(), SubtitleEngine(),
                                    ExportSettings(width=320, height=180, fps=30), str(out), reporter=rep)
    assert ok and out.stat().st_size > 0
    assert [s.key for s in stages] == ["stage_analyze_spectrum", "stage_render_frames", "stage_finalize"]
    frames = [p for p in progress if p.unit == "frames"]
    assert frames[-1].done == frames[-1].total == 120


def test_export_cancel_removes_partial_file(qapp, tone_wav, tmp_path):
    proc = AudioProcessor()
    proc.load_file(tone_wav)
    cancel = threading.Event()

    def on_progress(info):
        if info.unit == "frames" and info.done and info.done > 10:
            cancel.set()

    rep = ProgressReporter(on_progress=on_progress, cancel_event=cancel, min_interval=0)
    out = tmp_path / "cancelled.mp4"
    with pytest.raises(TaskCancelled):
        VideoEngine().render_video(proc, VisualizerSettings(), SubtitleSettings(), None,
                                   ExportSettings(width=320, height=180, fps=30), str(out), reporter=rep)
    assert not out.exists()


def test_export_rejects_invalid_settings(qapp, tone_wav, tmp_path):
    proc = AudioProcessor()
    proc.load_file(tone_wav)
    with pytest.raises(ValueError):
        VideoEngine().render_video(proc, VisualizerSettings(), SubtitleSettings(), None,
                                   ExportSettings(width=99999, height=180, fps=30), str(tmp_path / "x.mp4"))


def test_session_temp_files_are_private_and_unique():
    from mawj.utils.paths import new_temp_path, session_temp_dir
    a, b = new_temp_path(".wav"), new_temp_path(".wav")
    assert a != b and os.path.dirname(a) == session_temp_dir()
