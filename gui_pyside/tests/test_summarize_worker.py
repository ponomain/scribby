# coding: utf-8
"""Coverage for workers.SummarizeWorker (the QThread wrapper around
summarize.summarize_transcript()) and for MainWindow.closeEvent()'s handling
of it -- priorities #1 (cancellation/interruption) and #2 (process lifecycle)
from the QA brief for this feature.

Most tests here call worker.run() directly rather than worker.start() +
pump() (contrast with test_transcribe_worker_hang.py, which needs a real
subprocess/thread interaction to prove the Qt event loop stays responsive).
run() is a plain, thread-agnostic Python method -- it calls
summarize.summarize_transcript() and translates the outcome into one of four
signals; monkeypatching that one call point and invoking run() synchronously
exercises the exact same logic a real QThread would run, without the timing
non-determinism of a background thread, for every test that isn't
specifically about threading/lifecycle. The two tests that ARE specifically
about lifecycle (real close-while-running behavior, repeated-thread resource
leak) use real .start()/.wait() instead -- called out individually below.
"""
import threading
import time

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox

import summarize
from workers import SummarizeWorker

ROWS = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def _make_worker(rows=None):
    return SummarizeWorker(rows or list(ROWS), "vikhr1_5b", "unused-output-path.txt", system=None)


# ---------------------------------------------------------------- run(): signal mapping

def test_run_emits_finished_ok_with_the_summary_text(qapp, monkeypatch):
    monkeypatch.setattr(summarize, "summarize_transcript", lambda *a, **k: "the final summary")
    worker = _make_worker()
    results = {"ok": [], "error": [], "cancelled": 0}
    worker.finished_ok.connect(lambda t: results["ok"].append(t))
    worker.finished_error.connect(lambda m: results["error"].append(m))
    worker.cancelled.connect(lambda: results.__setitem__("cancelled", results["cancelled"] + 1))

    worker.run()

    assert results["ok"] == ["the final summary"]
    assert results["error"] == []
    assert results["cancelled"] == 0


def test_run_emits_finished_error_on_summarization_error(qapp, monkeypatch):
    def raiser(*a, **k):
        raise summarize.SummarizationError("clear, user-facing message")

    monkeypatch.setattr(summarize, "summarize_transcript", raiser)
    worker = _make_worker()
    results = []
    worker.finished_error.connect(lambda m: results.append(m))

    worker.run()

    # The signal carries the exception itself (its code/params let the window
    # translate it, see summary_errors.py); its text is unchanged.
    assert [str(m) for m in results] == ["clear, user-facing message"]
    assert isinstance(results[0], summarize.SummarizationError)


def test_run_emits_cancelled_on_summarization_cancelled(qapp, monkeypatch):
    def raiser(*a, **k):
        raise summarize.SummarizationCancelled("cancelled by user")

    monkeypatch.setattr(summarize, "summarize_transcript", raiser)
    worker = _make_worker()
    fired = []
    worker.cancelled.connect(lambda: fired.append(1))
    worker.finished_error.connect(lambda m: pytest.fail(f"finished_error should not fire, got {m!r}"))
    worker.finished_ok.connect(lambda t: pytest.fail("finished_ok should not fire"))

    worker.run()

    assert fired == [1]


def test_run_last_resort_catch_all_wraps_unexpected_exceptions(qapp, monkeypatch):
    """The `except Exception as e` in SummarizeWorker.run() (see its own
    "noqa: BLE001" comment) is the GUI-facing safety net for anything
    summarize.py itself didn't anticipate and wrap as a SummarizationError --
    must still reach the UI as a readable finished_error, not crash the
    worker thread silently."""
    def raiser(*a, **k):
        raise ValueError("totally unanticipated failure")

    monkeypatch.setattr(summarize, "summarize_transcript", raiser)
    worker = _make_worker()
    results = []
    worker.finished_error.connect(lambda m: results.append(m))

    worker.run()

    assert len(results) == 1
    assert "Unexpected error" in results[0]
    assert "totally unanticipated failure" in results[0]


def test_run_passes_rows_model_key_and_output_path_through(qapp, monkeypatch):
    captured = {}

    def fake_summarize(rows, model_key, output_path, system=None, progress_callback=None, cancel_check=None, **kwargs):
        # **kwargs: tolerates newer optional args SummarizeWorker.run()
        # forwards to summarize.summarize_transcript() (e.g. template_key/
        # glossary_text) -- a signature mismatch here would otherwise raise
        # a TypeError that run()'s own `except Exception` catch-all quietly
        # turns into finished_error, masking what this test actually checks.
        captured.update(rows=rows, model_key=model_key, output_path=output_path, system=system)
        return "ok"

    monkeypatch.setattr(summarize, "summarize_transcript", fake_summarize)
    worker = SummarizeWorker(list(ROWS), "vikhr1_5b", "C:/out/summary.txt", system={"vram_gb": 8.0})
    worker.run()

    assert captured["rows"] == ROWS
    assert captured["model_key"] == "vikhr1_5b"
    assert captured["output_path"] == "C:/out/summary.txt"
    assert captured["system"] == {"vram_gb": 8.0}


def test_progress_signal_relays_stage_and_percent(qapp, monkeypatch):
    def fake_summarize(rows, model_key, output_path, system=None, progress_callback=None, cancel_check=None, **kwargs):
        # **kwargs: tolerates newer optional args SummarizeWorker.run()
        # forwards to summarize.summarize_transcript() (e.g. template_key/
        # glossary_text) -- a signature mismatch here would otherwise raise
        # a TypeError that run()'s own `except Exception` catch-all quietly
        # turns into finished_error, masking what this test actually checks.
        progress_callback("download", 0.0)
        progress_callback("load", 50.0)
        progress_callback("summarize", 100.0)
        return "ok"

    monkeypatch.setattr(summarize, "summarize_transcript", fake_summarize)
    worker = _make_worker()
    events = []
    worker.progress.connect(lambda stage, pct: events.append((stage, pct)))

    worker.run()

    assert events == [("download", 0.0), ("load", 50.0), ("summarize", 100.0)]


# ---------------------------------------------------------------- stop() / cancellation wiring

def test_stop_before_run_marks_cancel_check_true_from_the_start(qapp, monkeypatch):
    """Priority #1: pins down exactly what SummarizeWorker.stop() actually
    does -- sets a threading.Event that summarize_transcript() polls via
    cancel_check, nothing more. Calling stop() before run() even starts must
    make cancel_check() report True from the very first call the engine
    makes, matching a user clicking Stop before the background thread has
    picked up any work yet."""
    seen_cancel_check_result = []

    def fake_summarize(rows, model_key, output_path, system=None, progress_callback=None, cancel_check=None, **kwargs):
        # **kwargs: tolerates newer optional args SummarizeWorker.run()
        # forwards to summarize.summarize_transcript() (e.g. template_key/
        # glossary_text) -- a signature mismatch here would otherwise raise
        # a TypeError that run()'s own `except Exception` catch-all quietly
        # turns into finished_error, masking what this test actually checks.
        seen_cancel_check_result.append(cancel_check())
        return "ok"

    monkeypatch.setattr(summarize, "summarize_transcript", fake_summarize)
    worker = _make_worker()
    worker.stop()
    worker.run()

    assert seen_cancel_check_result == [True]


def test_double_stop_is_safe(qapp):
    worker = _make_worker()
    worker.stop()
    worker.stop()  # must not raise
    assert worker._cancel_event.is_set()


def test_stop_is_a_one_way_switch_within_one_worker_instance(qapp):
    """There is no un-cancel -- a fresh run needs a fresh SummarizeWorker
    instance (task_tab.py never reuses one), which this test documents by
    showing the event never resets on its own."""
    worker = _make_worker()
    assert not worker._cancel_event.is_set()
    worker.stop()
    assert worker._cancel_event.is_set()


# ---------------------------------------------------------------- real-thread lifecycle (priority #2)

def test_closeevent_keeps_the_process_alive_until_an_in_flight_summarization_exits(main_window, monkeypatch):
    """Was a characterization of a P3 finding (closeEvent() called
    summarize_worker.stop() -- best effort, a single in-flight llama.cpp
    call can't be interrupted -- and accepted the close at once, so the
    process could exit with the QThread still running). Fixed 2026-11-03
    (defect F): the close is deferred -- window hidden at once, the app
    quits once the thread has finished. Pinned with a REAL QThread, since
    the point is actual thread lifetime."""
    tt = main_window.task_tab

    release_worker = threading.Event()

    def slow_summarize(rows, model_key, output_path, system=None, progress_callback=None, cancel_check=None,
                       **kwargs):
        # **kwargs: SummarizeWorker.run() also passes template_key/
        # glossary_text -- without it this fake raised TypeError at once,
        # the thread ended within microseconds, and the test only passed
        # when the GIL happened not to switch during closeEvent() (flaky).
        # Deliberately ignores cancel_check, the same way a single in-flight
        # llama_cpp.create_chat_completion() call can't be interrupted in
        # reality -- stop() being called must not make this return early.
        release_worker.wait(timeout=5)
        return "summary produced after the window was already closed"

    monkeypatch.setattr(summarize, "summarize_transcript", slow_summarize)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    quits = []
    main_window._quit_application = lambda: quits.append(1)

    worker = SummarizeWorker(list(ROWS), "vikhr1_5b", "unused.txt", system=None)
    tt._summarize_worker = worker
    worker.start()

    deadline = time.time() + 5
    while not worker.isRunning() and time.time() < deadline:
        pump(0.05)
    assert worker.isRunning(), "worker never actually started"

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert not event.isAccepted(), "the process must not exit while the summary thread runs"
    assert main_window.isHidden(), "the window must still disappear right away"
    assert worker._cancel_event.is_set()
    assert quits == []

    release_worker.set()
    deadline = time.time() + 10
    while not quits and time.time() < deadline:
        pump(0.05)
    assert quits == [1], "the app must quit once the worker thread has finished"
    assert worker.wait(5000)
    tt._summarize_worker = None


def test_closeevent_with_summarize_worker_running_prompts_and_stops_on_yes(main_window, monkeypatch):
    """Mirrors test_close_confirmation.py's TranscribeWorker coverage, for
    the SummarizeWorker branch of the same closeEvent(). Uses a lightweight
    fake (isRunning/stop only) here, unlike the real-thread test above, since
    this one is only about the dialog branching, not actual thread lifetime."""
    class FakeSummarizeWorker:
        def __init__(self):
            self.stopped = False

        def isRunning(self):
            return True

        def stop(self):
            self.stopped = True

    tt = main_window.task_tab
    tt._worker = None
    fake = FakeSummarizeWorker()
    tt._summarize_worker = fake
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert event.isAccepted()
    assert fake.stopped


def test_closeevent_with_summarize_worker_running_ignores_close_on_no(main_window, monkeypatch):
    class FakeSummarizeWorker:
        def __init__(self):
            self.stopped = False

        def isRunning(self):
            return True

        def stop(self):
            self.stopped = True

    tt = main_window.task_tab
    tt._worker = None
    fake = FakeSummarizeWorker()
    tt._summarize_worker = fake
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert not event.isAccepted()
    assert not fake.stopped


def test_closeevent_with_no_summarize_worker_does_not_prompt(main_window, monkeypatch):
    tt = main_window.task_tab
    tt._worker = None
    tt._summarize_worker = None
    asked = []
    monkeypatch.setattr(
        QMessageBox, "question",
        lambda *a, **k: asked.append(1) or QMessageBox.StandardButton.Yes,
    )

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert event.isAccepted()
    assert not asked


def test_closeevent_with_finished_summarize_worker_object_still_present_does_not_prompt(main_window, monkeypatch):
    class FakeFinishedWorker:
        def isRunning(self):
            return False

        def stop(self):
            pytest.fail("stop() must not be called on a worker that already finished")

    tt = main_window.task_tab
    tt._worker = None
    tt._summarize_worker = FakeFinishedWorker()
    asked = []
    monkeypatch.setattr(
        QMessageBox, "question",
        lambda *a, **k: asked.append(1) or QMessageBox.StandardButton.Yes,
    )

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert event.isAccepted()
    assert not asked


# ---------------------------------------------------------------- resource leak (priority #7, thread-level)

def test_repeated_worker_start_wait_cycles_do_not_leak_threads(qapp, monkeypatch):
    """Item 7 at the QThread level (the engine-level model-object leak check
    lives in test_summarize_engine.py): runs 5 real SummarizeWorker
    start()/wait() cycles back to back with a fast mocked
    summarize_transcript() and checks the OS thread count returns to
    baseline after each one -- a QThread that isn't properly joined/reaped
    would show the count climbing across iterations instead of flattening."""
    monkeypatch.setattr(summarize, "summarize_transcript", lambda *a, **k: "ok")

    baseline = threading.active_count()
    for i in range(5):
        worker = SummarizeWorker(list(ROWS), "vikhr1_5b", f"out{i}.txt", system=None)
        results = []
        worker.finished_ok.connect(lambda t: results.append(t))
        worker.start()
        assert worker.wait(5000), f"iteration {i}: worker did not finish in time"
        deadline = time.time() + 2
        while not results and time.time() < deadline:
            pump(0.02)
        assert results == ["ok"], f"iteration {i}: finished_ok never delivered"
        assert threading.active_count() <= baseline + 1, (
            f"iteration {i}: thread count grew beyond a small margin "
            f"(baseline={baseline}, now={threading.active_count()})"
        )
