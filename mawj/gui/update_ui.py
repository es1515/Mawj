"""
Update user interface for Mawj (مَوْج): background checks, the "update
available" prompt, and the verified download → install hand-off.
"""

import logging
import os
import sys
import time
from typing import Callable, Optional

from PyQt6.QtCore import QObject, QSettings, Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QTextBrowser, QVBoxLayout, QWidget
)

from mawj import __version__
from mawj.config import TRANSLATIONS
from mawj.gui.progress_dialog import run_with_progress
from mawj.utils.updater import (
    ReleaseInfo, UpdateCheckResult, check_for_update, cleanup_old_updates,
    download_update, launch_installer
)

log = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 24 * 60 * 60


class UpdatePreferences:
    """Persisted update preferences (per user, via QSettings)."""

    def __init__(self):
        self._s = QSettings("Mawj", "Mawj")

    @property
    def auto_check(self) -> bool:
        return str(self._s.value("updates/auto_check", "true")).lower() == "true"

    @auto_check.setter
    def auto_check(self, enabled: bool):
        self._s.setValue("updates/auto_check", "true" if enabled else "false")

    @property
    def last_check(self) -> float:
        try:
            return float(self._s.value("updates/last_check", 0.0))
        except (TypeError, ValueError):
            return 0.0

    @last_check.setter
    def last_check(self, ts: float):
        self._s.setValue("updates/last_check", float(ts))

    @property
    def skipped_version(self) -> str:
        return str(self._s.value("updates/skipped_version", "") or "")

    @skipped_version.setter
    def skipped_version(self, version: str):
        self._s.setValue("updates/skipped_version", version)


class UpdateCheckWorker(QThread):
    """Runs check_for_update() off the GUI thread."""

    resultReady = pyqtSignal(object)  # UpdateCheckResult

    def __init__(self, check_fn: Callable[[], UpdateCheckResult] = check_for_update, parent=None):
        super().__init__(parent)
        self._check_fn = check_fn

    def run(self):
        self.resultReady.emit(self._check_fn())


def auto_check_disabled_by_env() -> bool:
    return os.environ.get("MAWJ_DISABLE_UPDATE_CHECK", "").strip() not in ("", "0", "false")


class AutoUpdateChecker(QObject):
    """Checks quietly at most once a day and only speaks up when there is an update."""

    def __init__(self, parent_window: QWidget, lang_getter: Callable[[], str],
                 check_fn: Callable[[], UpdateCheckResult] = check_for_update):
        super().__init__(parent_window)
        self.window = parent_window
        self.lang_getter = lang_getter
        self.prefs = UpdatePreferences()
        self._check_fn = check_fn
        self._worker: Optional[UpdateCheckWorker] = None

    def is_due(self) -> bool:
        if auto_check_disabled_by_env() or not self.prefs.auto_check:
            return False
        return (time.time() - self.prefs.last_check) >= CHECK_INTERVAL_SECONDS

    def start_if_due(self) -> bool:
        if not self.is_due():
            return False
        self._worker = UpdateCheckWorker(self._check_fn, self)
        self._worker.resultReady.connect(self._on_result)
        self._worker.start()
        return True

    def _on_result(self, result: UpdateCheckResult):
        if result.status != "error":
            self.prefs.last_check = time.time()
        if result.has_update and result.release and result.release.version != self.prefs.skipped_version:
            dlg = UpdateAvailableDialog(result.release, self.lang_getter(), self.window)
            choice = dlg.exec()
            if choice == UpdateAvailableDialog.UPDATE_NOW:
                start_update(self.window, result.release, self.lang_getter())
            elif choice == UpdateAvailableDialog.SKIP:
                self.prefs.skipped_version = result.release.version


class UpdateAvailableDialog(QDialog):
    LATER = 0
    UPDATE_NOW = 1
    SKIP = 2

    def __init__(self, release: ReleaseInfo, lang: str = "en", parent=None):
        super().__init__(parent)
        t = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
        self.setWindowTitle(t["update_title"])
        self.setMinimumSize(520, 400)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if lang == "ar" else Qt.LayoutDirection.LeftToRight)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)

        head = QLabel(t["update_available"].format(version=release.version))
        head.setStyleSheet("font-size: 17px; font-weight: 800; color: #34D399;")
        layout.addWidget(head)

        cur = QLabel(t["current_version"].format(version=__version__))
        cur.setStyleSheet("color: #94A3B8;")
        layout.addWidget(cur)

        lbl_notes = QLabel(t["update_notes"])
        lbl_notes.setStyleSheet("font-weight: 700; color: #E2E8F0; margin-top: 6px;")
        layout.addWidget(lbl_notes)

        notes = QTextBrowser()
        notes.setOpenExternalLinks(False)
        notes.setOpenLinks(False)
        notes.setMarkdown(release.notes or "-")
        notes.setStyleSheet("background: #0F1220; border: 1px solid #1E253A; border-radius: 8px; color: #CBD5E1;")
        layout.addWidget(notes, 1)

        row = QHBoxLayout()
        btn_skip = QPushButton(t["update_skip"])
        btn_skip.clicked.connect(lambda: self.done(self.SKIP))
        btn_later = QPushButton(t["update_later"])
        btn_later.clicked.connect(lambda: self.done(self.LATER))
        btn_now = QPushButton(t["update_now"])
        btn_now.setObjectName("primaryButton")
        btn_now.setDefault(True)
        btn_now.clicked.connect(lambda: self.done(self.UPDATE_NOW))
        row.addWidget(btn_skip)
        row.addStretch()
        row.addWidget(btn_later)
        row.addWidget(btn_now)
        layout.addLayout(row)


def open_release_page(release: Optional[ReleaseInfo]):
    from mawj.config import GITHUB_REPO_URL
    url = release.html_url if release and release.html_url else f"{GITHUB_REPO_URL}/releases"
    QDesktopServices.openUrl(QUrl(url))


def start_update(parent: QWidget, release: ReleaseInfo, lang: str,
                 quit_app: Callable[[], None] = None, installer_launcher=launch_installer):
    """Download + verify the installer behind a progress screen, then hand over to it."""
    t = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    if not getattr(sys, "frozen", False):
        QMessageBox.information(parent, t["update_title"], t["update_dev_mode"])
        open_release_page(release)
        return None
    if not release.can_auto_install:
        QMessageBox.warning(parent, t["update_title"], t["update_no_checksum"])
        open_release_page(release)
        return None

    def task(reporter):
        return download_update(release, reporter)

    def done(path: str):
        cleanup_old_updates(keep=path)
        QMessageBox.information(parent, t["update_title"], t["update_ready_restart"])
        try:
            installer_launcher(path)
        except OSError as exc:
            QMessageBox.critical(parent, t["update_title"], str(exc))
            return
        (quit_app or QApplication.quit)()

    def failed(err: str):
        QMessageBox.critical(parent, t["update_title"], t["update_verify_failed"].format(error=err))

    return run_with_progress(parent, t["update_title"], task, lang=lang, on_success=done, on_error=failed)
