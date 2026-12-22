# coding: utf-8
"""Coverage for workers.SummarizeWorker (the QThread wrapper around
summarize.summarize_transcript()) and for MainWindow.closeEvent()'s handling
of it -- priorities #1 (cancellation/interruption) and #2 (process lifecycle)
from the QA brief for this feature.

Most tests here call worker.run() directly rather than worker.start() +
pump().
run() is a plain, thread-agnostic Python method -- it calls
summarize.summarize_transcript() and translates the outcome into one of four
signals; monkeypatching that one call point and invoking run() synchronously
exercises the exact same logic a real QThread would run, without the timing
non-determinism of a background thread, for every test that isn't
specifically about threading/lifecycle. The repeated-thread resource-leak
test uses real .start()/.wait() instead.
"""
import threading
import time

import pytest
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox

import summarize
from transcript_export import summary_plain_text
from workers import SummarizeWorker
from gui_test_helpers import pump

ROWS = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]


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


def test_summary_file_is_plain_text_while_the_window_gets_markdown(qapp, monkeypatch, tmp_path):
    code = "snake_case __init__ List<String> ViewModel<T> a * b 2**3 *args, **kwargs"
    summary = (
        "```markdown\n"
        "## **Overview** ##\n"
        f"Uses {code}, `**raw**` and snake\\_case.\n"
        "\n---\n"
        "### Key topics\n"
        "* **.NET:** _an important_ *note*\u202e\n"
        "  1. __Bold text__ ***both***\n"
        "- **\u91cd\u8981**\u7684 <b>html</b>\n"
        "\n"
        "| **Name** | Type |\n"
        "|---|---|\n"
        "```python\n"
        "# comment\n"
        "x = **y**\n"
        "```\n"
        "```")

    class FakeLlama:
        close = staticmethod(lambda: None)

    monkeypatch.setattr(summarize, "ensure_llama_runtime", lambda: None)
    monkeypatch.setattr(summarize, "download_model", lambda *a, **k: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: FakeLlama())
    monkeypatch.setattr(summarize, "_map_reduce_summarize", lambda *a, **k: summary)
    path = tmp_path / "clip.summary.txt"
    worker = SummarizeWorker(list(ROWS), "vikhr1_5b", str(path), system=None)
    shown = []
    worker.finished_ok.connect(shown.append)

    worker.run()

    assert "### Key topics" in shown[0] and "**.NET:**" in shown[0]
    assert path.read_text(encoding="utf-8") == (
        "Overview\n"
        f"Uses {code}, **raw** and snake_case.\n"
        "\n"
        "Key topics\n"
        "- .NET: an important note\n"
        "  1. Bold text both\n"
        "- \u91cd\u8981\u7684 <b>html</b>\n"
        "\n"
        "| Name | Type |\n"
        "|---|---|\n"
        "# comment\n"
        "x = **y**\n")


@pytest.mark.parametrize("markdown, plain", [
    (r"**C:\_build\#1** \\srv\_x snake\_case", r"C:\_build\#1 \\srv\_x snake_case"),
    (r"C:\Users\me\__pycache__\x", r"C:\Users\me\__pycache__\x"),
    (r"C:\Program Files (x86)\_x and **bold** D:\y", r"C:\Program Files (x86)\_x and bold D:\y"),
    ("+ 5 degrees\n* item", "+ 5 degrees\n- item"),
    ("(1+2)*3*(4+5) \u0430*\u0431*\u0432", "(1+2)*3*(4+5) \u0430*\u0431*\u0432"),
])
def test_summary_plain_text_keeps_paths_signs_and_products(markdown, plain):
    assert summary_plain_text(markdown) == plain


# ---------------------------------------------------------------- stop() / cancellation wiring

@pytest.mark.parametrize("stop_calls", [0, 2])
def test_cancel_check_reports_a_stop_made_before_run(qapp, monkeypatch, stop_calls):
    """stop() only sets the event summarize_transcript() polls through
    cancel_check; a Stop before the thread picked up any work counts from the
    engine's first poll. Stopping twice is harmless."""
    seen_cancel_check_result = []

    def fake_summarize(rows, model_key, output_path, system=None, progress_callback=None, cancel_check=None, **kwargs):
        seen_cancel_check_result.append(cancel_check())
        return "ok"

    monkeypatch.setattr(summarize, "summarize_transcript", fake_summarize)
    worker = _make_worker()
    for _ in range(stop_calls):
        worker.stop()
    worker.run()

    assert seen_cancel_check_result == [stop_calls > 0]


# ---------------------------------------------------------------- real-thread lifecycle (priority #2)

@pytest.mark.parametrize("answer", [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No])
def test_closeevent_with_summarize_worker_running_asks_and_follows_the_answer(main_window, monkeypatch, answer):
    """test_close_confirmation.py covers the same dialog for TranscribeWorker."""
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
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: answer)

    event = QCloseEvent()
    main_window.closeEvent(event)

    yes = answer == QMessageBox.StandardButton.Yes
    assert event.isAccepted() is yes
    assert fake.stopped is yes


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
