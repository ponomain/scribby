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

FAKE_ROWS = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]


class FakeSummarizeWorker:
    """Stand-in for workers.SummarizeWorker -- records construction args and
    whether start() was called, without spinning up any real thread/engine
    call. Used wherever a test only needs to prove *that* summarization was
    (or wasn't) kicked off, not exercise the worker's own signal wiring
    (see test_summarize_worker.py for that)."""

    instances = []

    def __init__(self, rows, model_key, output_path, system, parent=None, **kwargs):
        # **kwargs swallows any newer optional constructor args the real
        # workers.SummarizeWorker picks up over time (e.g. template_key/
        # prompt_preset, added by the concurrent custom-templates feature
        # work on 2026-09-05) -- this fake only needs to record enough to
        # assert *that* summarization was started with the right rows/model,
        # not every argument the real worker forwards to summarize.py.
        self.rows = rows
        self.model_key = model_key
        self.output_path = output_path
        self.system = system
        self.kwargs = kwargs
        self.started = False
        self.stopped = False
        self.progress = _NullSignal()
        self.finished_ok = _NullSignal()
        self.finished_error = _NullSignal()
        self.cancelled = _NullSignal()
        self.finished = _NullSignal()  # QThread.finished
        FakeSummarizeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started

    def stop(self):
        # Mirrors the real workers.SummarizeWorker.stop() surface -- needed
        # because MainWindow.closeEvent() (main.py) calls
        # summarize_worker.stop() on this fake whenever a test leaves
        # `started == True` at teardown time (the `main_window` fixture's
        # own `win.close()` dispatches a real closeEvent() using whatever
        # object is still sitting in `tt._summarize_worker`). Without this,
        # every gating test that legitimately leaves the fake "running" at
        # test end would fail in fixture teardown with an AttributeError,
        # not in the test body itself.
        self.stopped = True


class _NullSignal:
    """A connect() that does nothing -- FakeSummarizeWorker's signals are
    never actually emitted in these gating tests, only wired up the same way
    _start_summarization() wires the real ones."""

    def connect(self, _slot):
        pass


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


# ---------------------------------------------------------------- setting off -> never starts

def test_summarization_not_started_when_setting_is_off(main_window, monkeypatch):
    tt = main_window.task_tab
    _set_generate_summary(tt, False)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(0)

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


# ---------------------------------------------------------------- failure/cancellation -> never starts

def test_summarization_does_not_start_after_failed_transcription(main_window, monkeypatch):
    tt = main_window.task_tab
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch)
    # Simulate a bug/regression scenario where stale rows from a previous
    # successful run are still sitting around when this run fails -- must
    # not matter, since a non-zero code skips the whole success branch.
    tt._transcript_rows = list(FAKE_ROWS)

    tt._on_finished(1)

    assert tt._summarize_worker is None
    assert FakeSummarizeWorker.instances == []


def test_summarization_does_not_start_when_terminated_worker_reports_nonzero(main_window, monkeypatch):
    """A Stop click terminates TranscribeWorker -> non-zero exit code (see
    test_transcribe_worker_hang.py) -> same _on_finished(nonzero) path as any
    other failure -- summarization must not be triggered for a cancelled
    transcription run either."""
    tt = main_window.task_tab
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(-1)

    assert tt._summarize_worker is None


# ---------------------------------------------------------------- success but nothing to summarize -> never starts

def test_summarization_does_not_start_when_no_rows_were_parsed(main_window, monkeypatch):
    """code == 0 but the .srt couldn't be found/parsed (empty/missing
    output) -- summarization must not start against nothing."""
    tt = main_window.task_tab
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch, rows=None)

    tt._on_finished(0)

    assert tt._summarize_worker is None
    assert FakeSummarizeWorker.instances == []


def test_summarization_does_not_start_when_parsed_rows_are_an_empty_list(main_window, monkeypatch):
    tt = main_window.task_tab
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch, rows=[])

    tt._on_finished(0)

    assert tt._summarize_worker is None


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


def test_generate_summary_toggled_on_after_run_started_still_takes_effect(main_window, monkeypatch):
    """The setting is read fresh in _on_finished(), not captured at run
    start -- flipping it on mid-run (after Start was clicked, before the job
    finishes) must still trigger summarization once the job completes."""
    tt = main_window.task_tab
    _set_generate_summary(tt, False)  # off when the (simulated) run "started"
    _prep_finished_run(tt, monkeypatch)
    _set_generate_summary(tt, True)  # user flips it on before the run finishes

    tt._on_finished(0)

    assert tt._summarize_worker is not None
    assert tt._summarize_worker.started is True
