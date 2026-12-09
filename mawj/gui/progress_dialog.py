"""
Unified progress screen for every long-running operation in Mawj (مَوْج).

Shows the current step ("Step 2 of 3"), what is happening, a live percentage,
precise details (MB downloaded / total, speed, frames rendered, media time),
elapsed time and an estimated time remaining, plus a Cancel button. Work runs
on a background QThread so the interface never freezes.
"""

import logging
import threading
import time
from collections import deque
from typing import Callable, Optional

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QProgressBar,
    QPushButton, QVBoxLayout, QWidget
)

from mawj.config import TRANSLATIONS
from mawj.core.tasks import ProgressInfo, ProgressReporter, StageInfo, TaskCancelled
from mawj.utils.formatting import (
    estimate_eta, format_bytes, format_duration, format_speed
)

log = logging.getLogger(__name__)

_DIALOG_QSS = """
QDialog#taskProgressDialog { background-color: #0D0F18; border: 1px solid #23283B; border-radius: 14px; }
QLabel#progressTitle { color: #FFFFFF; font-size: 17px; font-weight: 800; }
QLabel#progressStep { color: #94A3B8; font-size: 11px; font-weight: 600; letter-spacing: 0.5px; }
QLabel#progressStage { color: #00F2FE; font-size: 14px; font-weight: 700; }
QLabel#progressPercent { color: #FFFFFF; font-size: 30px; font-weight: 800; }
QLabel#progressDetail { color: #CBD5E1; font-size: 12px; }
QLabel#progressTime { color: #64748B; font-size: 11px; }
QProgressBar#progressBar { border: 1px solid #23283B; border-radius: 6px; background-color: #121420;
    min-height: 12px; max-height: 12px; }
QProgressBar#progressBar::chunk { border-radius: 5px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F2FE, stop:1 #9B51E0); }
"""


class TaskProgressDialog(QDialog):
    """Modal, cancellable progress screen."""

    cancelRequested = pyqtSignal()

    def __init__(self, title: str, lang: str = "en", parent: Optional[QWidget] = None, cancellable: bool = True):
        super().__init__(parent)
        self.lang = lang if lang in TRANSLATIONS else "en"
        self.t = TRANSLATIONS[self.lang]
        self._cancellable = cancellable
        self._cancelling = False
        self._allow_close = False
        self._started = time.monotonic()
        self._stage_started = self._started
        self._samples: deque = deque(maxlen=40)  # (time, done) for speed / rate
        self._last_info: Optional[ProgressInfo] = None
        self.stage: Optional[StageInfo] = None

        self.setObjectName("taskProgressDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint)
        self.setMinimumWidth(480)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.lang == "ar" else Qt.LayoutDirection.LeftToRight)
        self.setStyleSheet(_DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(8)

        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("progressTitle")
        layout.addWidget(self.lbl_title)

        self.lbl_step = QLabel("")
        self.lbl_step.setObjectName("progressStep")
        layout.addWidget(self.lbl_step)

        self.lbl_stage = QLabel(self.t["progress_working"])
        self.lbl_stage.setObjectName("progressStage")
        self.lbl_stage.setWordWrap(True)
        layout.addWidget(self.lbl_stage)

        sep = QFrame()
        sep.setFixedHeight(4)
        layout.addWidget(sep)

        row = QHBoxLayout()
        self.lbl_percent = QLabel("0%")
        self.lbl_percent.setObjectName("progressPercent")
        row.addWidget(self.lbl_percent)
        row.addStretch()
        layout.addLayout(row)

        self.bar = QProgressBar()
        self.bar.setObjectName("progressBar")
        self.bar.setRange(0, 1000)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        layout.addWidget(self.bar)

        self.lbl_detail = QLabel("")
        self.lbl_detail.setObjectName("progressDetail")
        self.lbl_detail.setWordWrap(True)
        layout.addWidget(self.lbl_detail)

        self.lbl_time = QLabel("")
        self.lbl_time.setObjectName("progressTime")
        layout.addWidget(self.lbl_time)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_cancel = QPushButton(self.t["progress_cancel"])
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setVisible(cancellable)
        self.btn_cancel.clicked.connect(self.request_cancel)
        btn_row.addWidget(self.btn_cancel)
        layout.addSpacing(6)
        layout.addLayout(btn_row)

        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._refresh_time)
        self._timer.start()
        self._refresh_time()

    # ----------------------------------------------------------------- updates
    def set_stage(self, stage: StageInfo):
        self.stage = stage
        self._stage_started = time.monotonic()
        self._samples.clear()
        self._last_info = None
        text = self.t.get(stage.key, stage.key)
        try:
            text = text.format(**stage.params)
        except (KeyError, IndexError):
            pass
        self.lbl_stage.setText(text)
        self.lbl_step.setText(
            self.t["progress_step"].format(index=stage.index, count=stage.count) if stage.count > 1 else ""
        )
        self.lbl_detail.setText("")
        self.set_progress(ProgressInfo(0.0))

    def set_progress(self, info: ProgressInfo):
        self._last_info = info
        now = time.monotonic()
        if info.fraction is None:
            if self.bar.maximum() != 0:
                self.bar.setRange(0, 0)  # Pulsing "busy" bar
            self.lbl_percent.setText("…")
        else:
            if self.bar.maximum() == 0:
                self.bar.setRange(0, 1000)
            self.bar.setValue(int(round(info.fraction * 1000)))
            self.lbl_percent.setText(f"{info.fraction * 100:.0f}%")
        if info.done is not None:
            self._samples.append((now, float(info.done)))
        self.lbl_detail.setText(self._detail_text(info))
        self._refresh_time()

    def _rate(self) -> Optional[float]:
        """Units per second over the last few seconds."""
        if len(self._samples) < 2:
            return None
        t_now, d_now = self._samples[-1]
        for t_old, d_old in self._samples:
            if t_now - t_old <= 4.0:
                break
        if t_now - t_old <= 0.05:
            return None
        return max(0.0, (d_now - d_old) / (t_now - t_old))

    def _detail_text(self, info: ProgressInfo) -> str:
        rate = self._rate()
        if info.unit == "bytes" and info.done is not None:
            total = format_bytes(info.total) if info.total else "?"
            return f"{format_bytes(info.done)} / {total}  •  {format_speed(rate)}"
        if info.unit == "frames" and info.done is not None and info.total:
            fps = f"{rate:.0f}" if rate else "—"
            return self.t["render_frames_detail"].format(current=int(info.done), total=int(info.total), fps=fps)
        if info.unit == "seconds" and info.done is not None and info.total:
            return f"{format_duration(info.done)} / {format_duration(info.total)}"
        return ""

    def _refresh_time(self):
        elapsed = time.monotonic() - self._started
        parts = [self.t["progress_elapsed"].format(elapsed=format_duration(elapsed))]
        info = self._last_info
        if info is not None and info.fraction is not None:
            eta = estimate_eta(info.fraction, time.monotonic() - self._stage_started)
            if eta is not None:
                parts.append(self.t["progress_remaining"].format(eta=format_duration(eta)))
        self.lbl_time.setText("  •  ".join(parts))

    # ------------------------------------------------------------------ cancel
    def request_cancel(self):
        if not self._cancellable or self._cancelling:
            return
        self._cancelling = True
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setText(self.t["progress_cancelling"])
        self.cancelRequested.emit()

    def reject(self):  # Esc key / window close
        if self._allow_close:
            super().reject()
        else:
            self.request_cancel()

    def finish(self):
        self._allow_close = True
        self._timer.stop()
        self.accept()


class TaskWorker(QThread):
    """Runs fn(reporter) on a background thread and relays progress safely to the GUI."""

    stageChanged = pyqtSignal(object)
    progressChanged = pyqtSignal(object)
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, fn: Callable[[ProgressReporter], object], parent=None):
        super().__init__(parent)
        self.fn = fn
        self.cancel_event = threading.Event()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        reporter = ProgressReporter(
            on_stage=self.stageChanged.emit,
            on_progress=self.progressChanged.emit,
            cancel_event=self.cancel_event,
        )
        try:
            result = self.fn(reporter)
        except TaskCancelled:
            self.cancelled.emit()
            return
        except Exception as exc:
            if self.cancel_event.is_set():
                self.cancelled.emit()
                return
            log.exception("Background task failed")
            self.failed.emit(str(exc) or exc.__class__.__name__)
            return
        self.succeeded.emit(result)


def run_with_progress(
    parent: QWidget,
    title: str,
    fn: Callable[[ProgressReporter], object],
    lang: str = "en",
    on_success: Optional[Callable[[object], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_cancel: Optional[Callable[[], None]] = None,
    cancellable: bool = True,
    show_delay_ms: int = 200,
):
    """
    Start fn(reporter) in the background with a progress screen.
    The screen appears after `show_delay_ms` (so instant tasks don't flash)
    and closes automatically. Returns (dialog, worker).
    """
    dialog = TaskProgressDialog(title, lang=lang, parent=parent, cancellable=cancellable)
    worker = TaskWorker(fn)
    worker.stageChanged.connect(dialog.set_stage)
    worker.progressChanged.connect(dialog.set_progress)
    dialog.cancelRequested.connect(worker.cancel)

    holder = parent if parent is not None else dialog
    running = getattr(holder, "_mawj_running_tasks", None)
    if running is None:
        running = []
        setattr(holder, "_mawj_running_tasks", running)
    entry = (dialog, worker)
    running.append(entry)
    done_state = {"done": False}

    def _release():
        # Only drop references once the thread has fully stopped (never delete a running QThread)
        if entry in running:
            running.remove(entry)
        worker.deleteLater()

    worker.finished.connect(_release)

    def _cleanup():
        done_state["done"] = True
        dialog.finish()
        dialog.deleteLater()

    def _ok(result):
        _cleanup()
        if on_success:
            on_success(result)

    def _fail(msg: str):
        _cleanup()
        if on_error:
            on_error(msg)
        else:
            QMessageBox.critical(parent, title, msg)

    def _cancelled():
        _cleanup()
        if on_cancel:
            on_cancel()

    worker.succeeded.connect(_ok)
    worker.failed.connect(_fail)
    worker.cancelled.connect(_cancelled)

    def _maybe_show():
        if not done_state["done"]:
            dialog.show()

    if show_delay_ms > 0:
        QTimer.singleShot(show_delay_ms, _maybe_show)
    else:
        dialog.show()
    worker.start()
    return dialog, worker
