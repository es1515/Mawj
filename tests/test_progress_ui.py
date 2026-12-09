"""GUI tests for the unified progress screen and background task runner."""

import time

import pytest
from PyQt6.QtTest import QTest

from mawj.core.tasks import ProgressInfo, StageInfo, TaskCancelled
from mawj.gui.progress_dialog import TaskProgressDialog, run_with_progress
from mawj.utils.formatting import estimate_eta, format_bytes, format_duration


def test_formatting_helpers():
    assert format_bytes(512) == "512 B"
    assert format_bytes(1536) == "1.5 KB"
    assert format_bytes(145_217_532) == "138.5 MB"
    assert format_duration(75) == "1:15" and format_duration(3725) == "1:02:05"
    assert format_duration(None) == "--:--"
    assert estimate_eta(0.5, 10.0) == pytest.approx(10.0)
    assert estimate_eta(0.0, 10.0) is None


def test_dialog_shows_stage_percent_and_details(qapp):
    dlg = TaskProgressDialog("Downloading", lang="en")
    dlg.set_stage(StageInfo("stage_download_model", 1, 3, {"model": "small"}))
    assert dlg.lbl_stage.text() == "Downloading AI model (small)"
    assert dlg.lbl_step.text() == "Step 1 of 3"

    dlg.set_progress(ProgressInfo(0.0, 0, 100 * 1024 * 1024, "bytes"))
    QTest.qWait(120)
    dlg.set_progress(ProgressInfo(0.25, 25 * 1024 * 1024, 100 * 1024 * 1024, "bytes"))
    assert dlg.lbl_percent.text() == "25%"
    assert dlg.bar.value() == 250
    assert "25.0 MB / 100.0 MB" in dlg.lbl_detail.text()
    assert "/s" in dlg.lbl_detail.text()

    dlg.set_progress(ProgressInfo(None))
    assert dlg.bar.maximum() == 0 and dlg.lbl_percent.text() == "…"
    dlg.finish()


def test_dialog_arabic_rtl_and_frames(qapp):
    dlg = TaskProgressDialog("تصدير", lang="ar")
    dlg.set_stage(StageInfo("stage_render_frames", 2, 3, {}))
    assert dlg.lbl_stage.text() == "رسم الإطارات"
    assert dlg.lbl_step.text() == "الخطوة 2 من 3"
    dlg.set_progress(ProgressInfo(0.5, 60, 120, "frames"))
    assert "60 / 120" in dlg.lbl_detail.text()
    dlg.finish()


def test_escape_requests_cancel_instead_of_closing(qapp):
    dlg = TaskProgressDialog("Work", lang="en")
    fired = []
    dlg.cancelRequested.connect(lambda: fired.append(True))
    dlg.reject()
    assert fired == [True]
    assert not dlg.btn_cancel.isEnabled()
    dlg.finish()


def _wait_for(predicate, timeout=10.0):
    end = time.monotonic() + timeout
    while not predicate() and time.monotonic() < end:
        QTest.qWait(20)
    return predicate()


def test_runner_success_delivers_result_and_progress(qapp):
    result, seen = [], []

    def task(rep):
        rep.stage("stage_transcribe", 1, 1)
        for i in range(5):
            rep.progress((i + 1) / 5, i + 1, 5, "seconds")
            time.sleep(0.02)
        return "done"

    dlg, worker = run_with_progress(None, "T", task, on_success=result.append, show_delay_ms=0)
    worker.progressChanged.connect(seen.append)
    assert _wait_for(lambda: result == ["done"])
    assert dlg.stage is not None and dlg.stage.key == "stage_transcribe"


def test_runner_failure_and_cancel(qapp):
    errors, cancelled = [], []

    def failing(_rep):
        raise RuntimeError("boom")

    run_with_progress(None, "T", failing, on_error=errors.append, show_delay_ms=0)
    assert _wait_for(lambda: errors == ["boom"])

    def long_task(rep):
        rep.stage("stage_render_frames", 1, 1)
        while True:
            rep.check_cancelled()
            time.sleep(0.01)

    dlg, worker = run_with_progress(None, "T", long_task, on_cancel=lambda: cancelled.append(1), show_delay_ms=0)
    QTest.qWait(100)
    dlg.btn_cancel.click()
    assert _wait_for(lambda: cancelled == [1])
    assert worker.cancel_event.is_set()


def test_task_cancelled_is_not_reported_as_error(qapp):
    errors, cancelled = [], []

    def task(_rep):
        raise TaskCancelled()

    run_with_progress(None, "T", task, on_error=errors.append, on_cancel=lambda: cancelled.append(1), show_delay_ms=0)
    assert _wait_for(lambda: cancelled == [1])
    assert errors == []
