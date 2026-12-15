# coding: utf-8
"""MainWindow.closeEvent(): the "transcription running" confirmation and
waiting for background threads. A fake worker (isRunning()/stop()) stands in
for TranscribeWorker so no subprocess is needed."""
import time

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox


class FakeWorker:
    def __init__(self, running):
        self.running = running
        self.stopped = False

    def isRunning(self):
        return self.running

    def stop(self):
        self.stopped = True


# A finished worker whose reference TaskTab hasn't cleared yet must not
# trigger the prompt either.
@pytest.mark.parametrize("attr, running, answer, accepted, asks, stops", [
    ("_worker", True, QMessageBox.StandardButton.No, False, True, False),
    ("_worker", True, QMessageBox.StandardButton.Yes, True, True, True),
    ("_worker", None, QMessageBox.StandardButton.Yes, True, False, False),
    ("_worker", False, QMessageBox.StandardButton.Yes, True, False, False),
    ("_summarize_worker", False, QMessageBox.StandardButton.Yes, True, False, False),
], ids=["running_no", "running_yes", "no_worker", "finished_worker", "finished_summarize_worker"])
def test_close_asks_only_while_a_job_runs(main_window, monkeypatch, attr, running, answer, accepted, asks, stops):
    win = main_window
    fake = None if running is None else FakeWorker(running)
    setattr(win.task_tab, attr, fake)
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: asked.append(1) or answer)

    event = QCloseEvent()
    win.closeEvent(event)

    assert event.isAccepted() is accepted
    assert bool(asked) is asks
    if fake is not None:
        assert fake.stopped is stops


def test_close_main_window_while_settings_dialog_is_modally_open(main_window):
    """Fuzz scenario from QA: an Alt+F4-equivalent close() on MainWindow
    while the modal SettingsDialog is inside its own exec() loop. Qt's modal
    dialogs and the parent window's closeEvent() are independent -- calling
    close() on the parent must not deadlock or crash the still-running
    exec() call. No worker running here, so no confirmation prompt is
    expected either."""
    win = main_window
    win.task_tab._worker = None
    result = {}

    def close_during_modal():
        try:
            win.close()
        except Exception as e:  # pragma: no cover - assertion below is the real check
            result["error"] = e
        finally:
            win.settings_dialog.accept()  # end the modal loop so the test doesn't hang

    QTimer.singleShot(50, close_during_modal)
    win._show_settings()  # blocks (exec()) until accept() above fires

    assert "error" not in result, f"win.close() raised during modal exec(): {result.get('error')}"


# ---------------------------------------------------------------- defect F: background threads at close

import threading  # noqa: E402

from PySide6.QtCore import QEventLoop, QThread  # noqa: E402


def _pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


class BlockingThread(QThread):
    """A real QThread whose run() can't be interrupted by stop() -- stands in
    for an in-flight llama.cpp call (SummarizeWorker) or a system scan
    (subprocess.run, no handle to kill)."""

    def __init__(self):
        super().__init__()
        self.release = threading.Event()
        self.stop_calls = 0

    def run(self):
        self.release.wait(30)

    def stop(self):
        self.stop_calls += 1  # best effort only, like SummarizeWorker.stop()


def _start_blocking():
    t = BlockingThread()
    t.start()
    deadline = time.time() + 5
    while not t.isRunning() and time.time() < deadline:
        time.sleep(0.01)
    return t


def test_close_during_an_uninterruptible_summary_hides_and_quits_once_it_finishes(main_window):
    """Regression (defect F): closeEvent() only asked the summary worker to
    stop and accepted the close at once -- the process then exited with the
    llama.cpp thread still running ("QThread: Destroyed while thread is
    still running", abnormal exit). Chosen strategy: hide the window
    immediately, keep the process alive until every background QThread has
    finished, then quit."""
    win = main_window
    quits = []
    win._quit_application = lambda: quits.append(1)
    worker = _start_blocking()
    win.task_tab._summarize_worker = worker
    try:
        event = QCloseEvent()
        win.closeEvent(event)

        assert worker.stop_calls == 1
        assert not event.isAccepted(), "must not exit while the summary thread still runs"
        assert win.isHidden()
        assert quits == []

        worker.release.set()
        deadline = time.time() + 10
        while not quits and time.time() < deadline:
            _pump(0.05)
        assert quits == [1], "the app must quit once the thread has finished"
        assert not worker.isRunning()
    finally:
        worker.release.set()
        worker.wait(5000)
        win.task_tab._summarize_worker = None


def test_close_during_system_scans_also_waits_for_every_one(main_window):
    win = main_window
    quits = []
    win._quit_application = lambda: quits.append(1)
    scan = _start_blocking()
    check = _start_blocking()  # a second scan thread (e.g. a Rescan still returning)
    win.settings_tab._workers.append(scan)
    win.settings_tab._workers.append(check)
    try:
        event = QCloseEvent()
        win.closeEvent(event)
        assert not event.isAccepted()

        scan.release.set()
        _pump(0.3)
        assert quits == [], "still one thread running"
        check.release.set()
        deadline = time.time() + 10
        while not quits and time.time() < deadline:
            _pump(0.05)
        assert quits == [1]
    finally:
        for t in (scan, check):
            t.release.set()
            t.wait(5000)
        win.settings_tab._workers.clear()


def test_a_thread_that_never_finishes_gets_a_bounded_exit(main_window):
    win = main_window
    forced = []
    win._quit_application = lambda: None
    win._force_exit = lambda: forced.append(1)
    win.DEFERRED_CLOSE_TIMEOUT_MS = 200
    worker = _start_blocking()
    win.task_tab._summarize_worker = worker
    try:
        win.closeEvent(QCloseEvent())
        deadline = time.time() + 5
        while not forced and time.time() < deadline:
            _pump(0.05)
        assert forced == [1]
    finally:
        worker.release.set()
        worker.wait(5000)
        win.task_tab._summarize_worker = None


def test_close_waits_for_a_stopped_transcription_thread_to_actually_exit(main_window):
    """TranscribeWorker.stop() terminates the engine, after which run()
    returns within moments -- that one is waited for (bounded), so the
    normal case still closes right away."""
    win = main_window

    class QuickToStop(BlockingThread):
        def stop(self):
            super().stop()
            self.release.set()

    worker = QuickToStop()
    worker.start()
    win.task_tab._worker = worker
    try:
        event = QCloseEvent()
        win.closeEvent(event)
        assert event.isAccepted()
        assert not worker.isRunning()
    finally:
        worker.release.set()
        worker.wait(5000)
        win.task_tab._worker = None
