"""
Qt-independent progress reporting and cancellation for long-running work.

Engines (audio loading, AI model downloads, transcription, rendering, update
downloads) report through a ProgressReporter. The GUI turns those reports into
a live progress screen; tests and CLI tools can use the same engines with a
plain reporter or none at all.
"""

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional


class TaskCancelled(Exception):
    """Raised inside a task when the user pressed Cancel."""


@dataclass
class StageInfo:
    key: str            # translation key, e.g. "stage_download_model"
    index: int          # 1-based
    count: int
    params: dict


@dataclass
class ProgressInfo:
    fraction: Optional[float]   # 0..1, or None for "busy / unknown length"
    done: Optional[float] = None
    total: Optional[float] = None
    unit: str = ""              # "bytes", "frames", "seconds" or ""


class ProgressReporter:
    """Thread-safe progress sink with throttling and cooperative cancellation."""

    def __init__(
        self,
        on_stage: Optional[Callable[[StageInfo], None]] = None,
        on_progress: Optional[Callable[[ProgressInfo], None]] = None,
        cancel_event: Optional[threading.Event] = None,
        min_interval: float = 0.05,
    ):
        self._on_stage = on_stage
        self._on_progress = on_progress
        self.cancel_event = cancel_event or threading.Event()
        self._min_interval = min_interval
        self._last_emit = 0.0
        self._last_fraction: Optional[float] = -1.0
        self.current_stage: Optional[StageInfo] = None

    # ------------------------------------------------------------------ cancel
    @property
    def cancelled(self) -> bool:
        return self.cancel_event.is_set()

    def cancel(self):
        self.cancel_event.set()

    def check_cancelled(self):
        if self.cancel_event.is_set():
            raise TaskCancelled()

    # ------------------------------------------------------------------ report
    def stage(self, key: str, index: int = 1, count: int = 1, **params):
        self.check_cancelled()
        self.current_stage = StageInfo(key, index, count, params)
        self._last_fraction = -1.0
        self._last_emit = 0.0
        if self._on_stage:
            self._on_stage(self.current_stage)

    def progress(
        self,
        fraction: Optional[float],
        done: Optional[float] = None,
        total: Optional[float] = None,
        unit: str = "",
    ):
        if fraction is not None:
            fraction = max(0.0, min(1.0, float(fraction)))
        now = time.monotonic()
        is_edge = fraction is None or fraction >= 1.0 or self._last_fraction is None
        if not is_edge and (now - self._last_emit) < self._min_interval:
            return
        self._last_emit = now
        self._last_fraction = fraction
        if self._on_progress:
            self._on_progress(ProgressInfo(fraction, done, total, unit))

    def busy(self):
        """Switch the current stage to an indeterminate (pulsing) indicator."""
        self.progress(None)


def ensure_reporter(reporter: Optional[ProgressReporter]) -> ProgressReporter:
    return reporter if reporter is not None else ProgressReporter()
