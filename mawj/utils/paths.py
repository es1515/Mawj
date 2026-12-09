"""
Per-user application directories for Mawj (مَوْج).

Everything Mawj writes (logs, AI models, downloaded updates, temporary media)
lives under the current user's profile, never next to the executable, so the
app works the same whether it is installed per-user, in Program Files, or run
portable from a read-only location.
"""

import atexit
import os
import shutil
import sys
import tempfile
import threading
from typing import Optional

_APP_DIR_NAME = "Mawj"
_session_dir: Optional[str] = None
_session_lock = threading.Lock()


def user_data_dir() -> str:
    """Root folder for persistent per-user data (created on demand)."""
    override = os.environ.get("MAWJ_DATA_DIR")
    if override:
        base = override
    elif sys.platform == "win32":
        base = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), _APP_DIR_NAME)
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~/Library/Application Support"), _APP_DIR_NAME)
    else:
        xdg = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        base = os.path.join(xdg, _APP_DIR_NAME.lower())
    os.makedirs(base, exist_ok=True)
    return base


def _subdir(name: str) -> str:
    path = os.path.join(user_data_dir(), name)
    os.makedirs(path, exist_ok=True)
    return path


def logs_dir() -> str:
    return _subdir("logs")


def models_dir() -> str:
    return _subdir("models")


def updates_dir() -> str:
    return _subdir("updates")


def session_temp_dir() -> str:
    """
    A private temp folder for this process only (random name, owner-only on
    POSIX). It is removed automatically when the app exits, so extracted audio
    and preview frames never pile up or collide between running instances.
    """
    global _session_dir
    with _session_lock:
        if _session_dir is None or not os.path.isdir(_session_dir):
            _session_dir = tempfile.mkdtemp(prefix="mawj_")
            atexit.register(cleanup_session_temp_dir)
        return _session_dir


def new_temp_path(suffix: str, prefix: str = "tmp_") -> str:
    """Return a unique, not-yet-existing file path inside the session temp folder."""
    fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix, dir=session_temp_dir())
    os.close(fd)
    os.remove(path)
    return path


def cleanup_session_temp_dir():
    global _session_dir
    with _session_lock:
        if _session_dir and os.path.isdir(_session_dir):
            shutil.rmtree(_session_dir, ignore_errors=True)
        _session_dir = None
