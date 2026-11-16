# coding: utf-8
"""LiveTranscriptionWindow (product feedback 2026-09-23): live recording
moved out of an inline File/Live mode switch into its own window, opened via
a dedicated header button; Security's header button is hidden. Covers the
new header wiring, the window's lazy-construction contract (mirrors
test_transcript_window.py's TaskTab-wiring tests for TranscriptWindow),
free-text highlight search, the "Generate summary" button, and
TaskTab._on_live_summary_requested's worker wiring.

Same main_window/no_live_workers fixtures as the rest of this GUI test
package (gui_pyside/tests/conftest.py)."""
import task_tab
from task_tab import LiveTranscriptionWindow

# ---------------------------------------------------------------- header wiring

def test_security_button_is_hidden(main_window):
    # isVisibleTo(tt), not isVisible() -- see test_export_redacted.py's
    # test_export_redacted_button_hidden_by_default for why: a never-.show()-ed
    # top-level MainWindow makes every descendant's isVisible() report False
    # regardless of its own setVisible() state, which would make this
    # assertion meaningless either way.
    tt = main_window.task_tab
    assert tt.security_btn.isVisibleTo(tt) is False


def test_live_button_exists_and_is_visible(main_window):
    tt = main_window.task_tab
    assert tt.live_btn.isVisibleTo(tt) is True


# ---------------------------------------------------------------- lazy window construction

def test_open_live_window_is_created_lazily(main_window):
    tt = main_window.task_tab
    assert tt._live_window is None
    tt._on_open_live_window()
    assert tt._live_window is not None
    assert isinstance(tt._live_window, LiveTranscriptionWindow)
    assert tt._live_window.isVisible()


def test_reopening_live_window_reuses_the_same_instance(main_window):
    tt = main_window.task_tab
    tt._on_open_live_window()
    first = tt._live_window
    tt._on_open_live_window()
    assert tt._live_window is first


def test_live_button_click_opens_the_window(main_window):
    tt = main_window.task_tab
    tt.live_btn.clicked.emit()
    assert tt._live_window is not None
    assert tt._live_window.isVisible()


# ---------------------------------------------------------------- search highlighting

def _make_window(qapp, dark=True):
    win = LiveTranscriptionWindow(task_tab.th.tokens(dark), dark)
    win.show()
    return win


def test_search_highlights_every_case_insensitive_occurrence(qapp):
    win = _make_window(qapp)
    win.set_live_text("Hello world. hello again, HELLO once more.")

    win.search_edit.setText("hello")

    assert len(win.live_panel.live_text.extraSelections()) == 3
    # %n plural (resolves to "3 matches" once scribby_en.ts carries the
    # numerus entry -- English needs one too, see i18n.py).
    assert win.match_count_label.text() == win.tr("%n match(es)", "", 3)
    assert win.match_count_label.text().startswith("3 ")
    win.deleteLater()


def test_search_with_no_matches_highlights_nothing(qapp):
    win = _make_window(qapp)
    win.set_live_text("Nothing relevant here.")

    win.search_edit.setText("zzz")

    assert win.live_panel.live_text.extraSelections() == []
    assert win.match_count_label.text() == win.tr("%n match(es)", "", 0)
    assert win.match_count_label.text().startswith("0 ")
    win.deleteLater()


def test_clearing_the_search_query_clears_highlights(qapp):
    win = _make_window(qapp)
    win.set_live_text("Hello hello hello")
    win.search_edit.setText("hello")
    assert len(win.live_panel.live_text.extraSelections()) == 3

    win.search_edit.setText("")

    assert win.live_panel.live_text.extraSelections() == []
    assert win.match_count_label.text() == ""
    win.deleteLater()


def test_new_live_text_re_runs_the_active_search(qapp):
    win = _make_window(qapp)
    win.search_edit.setText("hello")
    assert win.live_panel.live_text.extraSelections() == []

    win.set_live_text("hello there")

    assert len(win.live_panel.live_text.extraSelections()) == 1
    win.deleteLater()


# ---------------------------------------------------------------- summary button

def test_summary_button_disabled_with_empty_live_text(qapp):
    win = _make_window(qapp)
    assert win.summary_btn.isEnabled() is False
    win.deleteLater()


def test_summary_button_enabled_once_live_text_is_non_blank(qapp):
    win = _make_window(qapp)
    win.set_live_text("Some transcribed words.")
    assert win.summary_btn.isEnabled() is True
    win.deleteLater()


def test_summary_button_stays_disabled_for_whitespace_only_text(qapp):
    win = _make_window(qapp)
    win.set_live_text("   \n  ")
    assert win.summary_btn.isEnabled() is False
    win.deleteLater()


def test_clicking_summary_button_emits_summary_requested(qapp):
    win = _make_window(qapp)
    win.set_live_text("Some transcribed words.")
    received = []
    win.summaryRequested.connect(lambda: received.append(1))

    win.summary_btn.click()

    assert received == [1]
    win.deleteLater()


def test_clear_resets_summary_state_and_view(qapp):
    win = _make_window(qapp)
    win.set_live_text("Some words.")
    win.set_summary("ready", text="a summary")
    assert win.view_seg.currentKey() == "summary"

    win.clear()

    assert win.view_seg.currentKey() == "live"
    assert win.view_seg._buttons["summary"].isEnabled() is False
    assert win.summary_btn.isEnabled() is False
    win.deleteLater()


def test_set_summary_ready_switches_to_summary_view(qapp):
    win = _make_window(qapp)
    win.set_summary("ready", text="Here is what was said.")
    assert win.view_seg.currentKey() == "summary"
    assert win.summary_label.text() == "Here is what was said."
    win.deleteLater()


def test_set_summary_error_shows_message_without_switching_view(qapp):
    win = _make_window(qapp)
    win.set_summary("error", error="boom")
    assert "boom" in win.summary_label.text()
    win.deleteLater()


# ---------------------------------------------------------------- TaskTab._on_live_summary_requested wiring

class FakeSummarizeWorker:
    """Same stand-in shape as test_summarize_pipeline_gating.py's
    FakeSummarizeWorker -- records construction args and lets the test fire
    signals manually, without spinning up a real thread/engine call."""

    instances = []

    def __init__(self, rows, model_key, output_path, system, parent=None, **kwargs):
        self.rows = rows
        self.model_key = model_key
        self.output_path = output_path
        self.system = system
        self.kwargs = kwargs
        self.started = False
        self._progress_slot = None
        self._finished_ok_slot = None
        self._finished_error_slot = None
        self._cancelled_slot = None
        self._thread_finished_slot = None
        self.progress = _RecordingSignal(lambda slot: setattr(self, "_progress_slot", slot))
        self.finished_ok = _RecordingSignal(lambda slot: setattr(self, "_finished_ok_slot", slot))
        self.finished_error = _RecordingSignal(lambda slot: setattr(self, "_finished_error_slot", slot))
        self.cancelled = _RecordingSignal(lambda slot: setattr(self, "_cancelled_slot", slot))
        # QThread.finished -- TaskTab only releases its reference on this one
        # (see test_live_lifecycle.py), not on the result signals above.
        self.finished = _RecordingSignal(lambda slot: setattr(self, "_thread_finished_slot", slot))
        FakeSummarizeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started

    def stop(self):
        pass

    def wait(self, *args):
        return True

    def end_thread(self):
        self.started = False
        self._thread_finished_slot()


class _RecordingSignal:
    def __init__(self, on_connect):
        self._on_connect = on_connect

    def connect(self, slot):
        self._on_connect(slot)


def _reset_fake_worker(monkeypatch):
    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    return FakeSummarizeWorker


def test_live_summary_requested_builds_a_single_row_and_starts_the_worker(main_window, monkeypatch):
    _reset_fake_worker(monkeypatch)
    tt = main_window.task_tab
    tt._on_open_live_window()
    tt._live_window.set_live_text("Speaker said something important.")

    tt._live_window.summaryRequested.emit()

    assert len(FakeSummarizeWorker.instances) == 1
    worker = FakeSummarizeWorker.instances[0]
    assert worker.started is True
    assert worker.rows == [
        {"time": "", "speaker_idx": None, "text": "Speaker said something important."}
    ]
    assert tt._live_window.view_seg._buttons["summary"].isEnabled() is True


def test_live_summary_requested_is_a_no_op_for_blank_text(main_window, monkeypatch):
    _reset_fake_worker(monkeypatch)
    tt = main_window.task_tab
    tt._on_open_live_window()
    # summary_btn would already be disabled for blank text -- this exercises
    # the guard in _on_live_summary_requested directly regardless.
    tt._on_live_summary_requested()
    assert FakeSummarizeWorker.instances == []


def test_live_summary_finished_ok_updates_the_window_through_the_signal_chain(main_window, monkeypatch):
    _reset_fake_worker(monkeypatch)
    tt = main_window.task_tab
    tt._on_open_live_window()
    tt._live_window.set_live_text("Some words.")
    tt._on_live_summary_requested()

    worker = FakeSummarizeWorker.instances[0]
    worker._finished_ok_slot("Final summary text.")
    worker.end_thread()

    assert tt._live_summarize_worker is None
    assert tt._live_window.summary_label.text() == "Final summary text."
    assert tt._live_window.view_seg.currentKey() == "summary"


def test_live_summary_finished_error_updates_the_window_through_the_signal_chain(main_window, monkeypatch):
    _reset_fake_worker(monkeypatch)
    tt = main_window.task_tab
    tt._on_open_live_window()
    tt._live_window.set_live_text("Some words.")
    tt._on_live_summary_requested()

    worker = FakeSummarizeWorker.instances[0]
    worker._finished_error_slot("model failed to load")
    worker.end_thread()

    assert tt._live_summarize_worker is None
    assert "model failed to load" in tt._live_window.summary_label.text()
