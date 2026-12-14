# coding: utf-8
"""Priority #4 from the QA brief: TaskTab's summarization pipeline sequencing
-- summarize.py/SummarizeWorker are mocked at the task_tab.py module-level
names (`task_tab.SummarizeWorker`, `task_tab.parse_srt_transcript`), the same
granularity test_result_panel.py/test_close_confirmation.py already use for
TaskTab-level tests, rather than reaching into summarize.py's own internals
(see test_summarize_engine.py for that layer).

Every test drives TaskTab._on_finished(code) directly, the same convention
test_result_panel.py already established (see its
test_on_finished_enables_transcript_button_only_with_real_rows) -- a real
run needs a live subprocess this suite doesn't want to spin up, and
_on_finished() is the single, real code path that ever decides whether to
start summarization (see task_tab.py's own comment right above the call:
"only after the transcription subprocess has fully exited... re-reads the
setting fresh")."""
import pytest

import task_tab
from gui_test_helpers import FakeSummarizeWorker

FAKE_ROWS = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]


@pytest.fixture(autouse=True)
def fake_summarize_worker(monkeypatch):
    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    return FakeSummarizeWorker


def _set_generate_summary(tt, enabled):
    tt.settings_tab.summary_switch.setChecked(enabled)


def _prep_finished_run(tt, monkeypatch, rows=FAKE_ROWS, audio_path="C:/audio/clip.wav"):
    """Common setup for a call to _on_finished(): a real audio_path (so
    _expected_output_paths()/_expected_summary_path() resolve to real-looking
    strings) and parse_srt_transcript() mocked to hand back `rows` without
    touching the filesystem."""
    tt.audio_path = audio_path
    tt._start_time = None
    monkeypatch.setattr(task_tab, "parse_srt_transcript", lambda path: rows)


# ---------------------------------------------------------------- never starts

@pytest.mark.parametrize("summary_on,code,rows,stale_rows", [
    (False, 0, FAKE_ROWS, False),
    (True, 1, FAKE_ROWS, True),  # stale rows of an earlier run must not matter on a failure
    (True, -1, FAKE_ROWS, False),  # Stop terminated the engine
    (True, 0, None, False),  # the .srt was missing or unparsable
    (True, 0, [], False),
])
def test_summarization_not_started(main_window, monkeypatch, summary_on, code, rows, stale_rows):
    tt = main_window.task_tab
    _set_generate_summary(tt, summary_on)
    _prep_finished_run(tt, monkeypatch, rows=rows)
    if stale_rows:
        tt._transcript_rows = list(FAKE_ROWS)

    tt._on_finished(code)

    assert tt._summarize_worker is None
    assert FakeSummarizeWorker.instances == []


# ---------------------------------------------------------------- success + setting on -> starts

def test_summarization_starts_after_successful_transcription_with_rows(main_window, monkeypatch):
    tt = main_window.task_tab
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(0)

    assert tt._summarize_worker is not None
    assert isinstance(tt._summarize_worker, FakeSummarizeWorker)
    assert tt._summarize_worker.started is True
    assert tt._summarize_worker.rows == FAKE_ROWS


def test_summarization_uses_the_currently_selected_model_not_a_stale_one(main_window, monkeypatch):
    """_on_finished() re-reads settings_tab.collect() fresh rather than
    trusting whatever model was selected when the run started (see
    task_tab.py's own comment: "in case the user flipped it mid-run")."""
    tt = main_window.task_tab
    _set_generate_summary(tt, True)
    idx = tt.settings_tab.summary_model_combo.findData("vikhr1_5b")
    assert idx >= 0
    tt.settings_tab.summary_model_combo.setCurrentIndex(idx)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(0)

    assert tt._summarize_worker.model_key == "vikhr1_5b"


# ---------------------------------------------------------------- not started before transcription finishes

def test_summarization_is_never_started_by_anything_other_than_on_finished(main_window, monkeypatch):
    """Structural guard for priority #4's "does NOT start before
    transcription actually finishes": _start_summarization() is the only
    method that constructs a SummarizeWorker, and _on_finished() is the only
    caller of _start_summarization() in the whole class body -- pinned here
    via source inspection so a future change that adds a second, premature
    call site (e.g. from a progress-line handler while the transcription
    subprocess is still running) fails a test instead of shipping silently."""
    import inspect
    src = inspect.getsource(task_tab.TaskTab)
    call_sites = src.count("self._start_summarization(")
    assert call_sites == 1, (
        f"expected exactly one call site for _start_summarization (from _on_finished), "
        f"found {call_sites} -- summarization must only ever start once transcription "
        f"has fully finished"
    )


# ---------------------------------------------------------------- first-run JIT messaging

def test_status_line_warns_about_the_first_run_jit_delay(main_window, monkeypatch):
    """Was a P3 defect (fixed 2026-11-07): ~26 s on 'Loading model: 100%'
    with no explanation on a cold CUDA kernel cache (first call in a process
    JIT-compiles PTX for sm_120)."""
    monkeypatch.setattr(task_tab, "_SUMMARY_FIRST_RUN_PENDING", True)  # a fresh process
    tt = main_window.task_tab
    seen = []
    for stage, pct in (("download", 0.0), ("load", 0.0), ("load", 100.0), ("summarize", 50.0)):
        tt._on_summary_progress(stage, pct)
        seen.append(tt.status_label.text())
    assert "first" in seen[2].lower(), seen  # exactly where it used to sit silently
    assert "first" not in seen[3].lower()  # gone once generation runs

    # Once per process: the next summary's load stage has no hint.
    tt._on_summary_progress("load", 100.0)
    assert "first" not in tt.status_label.text().lower()


def test_a_live_window_summary_also_warms_up_the_process(main_window, monkeypatch):
    monkeypatch.setattr(task_tab, "_SUMMARY_FIRST_RUN_PENDING", True)
    tt = main_window.task_tab
    tt._on_live_summary_progress("summarize", 50.0)
    tt._on_summary_progress("load", 100.0)
    assert "first" not in tt.status_label.text().lower()


def test_a_failed_first_load_keeps_the_hint_for_the_next_attempt(main_window, monkeypatch):
    monkeypatch.setattr(task_tab, "_SUMMARY_FIRST_RUN_PENDING", True)
    tt = main_window.task_tab
    tt._on_summary_progress("load", 0.0)
    tt._on_summary_finished_error("load failed")  # never reached "summarize"
    tt._on_summary_progress("load", 100.0)
    assert "first" in tt.status_label.text().lower()
