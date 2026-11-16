# coding: utf-8
"""The Live window is built once and reused (TaskTab._live_window), so a UI
language switch has to re-render it through TaskTab.retranslate_ui() --
static chrome AND the texts that depend on its current state (recording,
summary running/ready/empty/error, the search match counter), without
resetting that state.

A prefixing QTranslator (every lookup comes back as "XX <source>") stands
in for a real catalog, so these tests don't depend on what any .ts file
currently contains -- only on every visible string going through tr() and
being re-rendered on retranslate."""
import pytest
from PySide6.QtCore import QTranslator


class _PrefixingTranslator(QTranslator):
    def translate(self, context, source, disambiguation=None, n=-1):
        return "XX " + source

    def isEmpty(self):
        return False


@pytest.fixture
def switch_language(qapp):
    """Returns a callable that installs the prefixing translator and runs
    the same retranslate pass a language switch does for TaskTab."""
    translator = _PrefixingTranslator()
    installed = []

    def switch(tt):
        qapp.installTranslator(translator)
        installed.append(translator)
        tt.retranslate_ui()

    yield switch
    for t in installed:
        qapp.removeTranslator(t)


def _open_live_window(tt):
    tt._on_open_live_window()
    return tt._live_window


def test_live_window_static_chrome_follows_a_language_switch(main_window, switch_language):
    tt = main_window.task_tab
    win = _open_live_window(tt)

    switch_language(tt)

    assert win.windowTitle() == "XX Scribby — Live transcription"
    assert win.view_seg._buttons["live"].text() == "XX Live"
    assert win.view_seg._buttons["summary"].text() == "XX Summary"
    assert win.search_edit.placeholderText() == "XX Search live transcript…"
    assert win.summary_btn.text() == "XX Generate summary"
    assert win.live_panel.start_stop_btn.text() == "XX ● Start recording"
    assert win.live_panel.live_text.placeholderText() == "XX Live transcript will appear here once recording starts…"


def test_recording_state_is_rerendered_not_reset(main_window, switch_language):
    tt = main_window.task_tab
    win = _open_live_window(tt)
    win.set_recording(True)

    switch_language(tt)

    assert win.live_panel.start_stop_btn.text() == "XX ■ Stop recording"
    assert win.live_panel._recording is True


def test_stopping_state_keeps_the_button_disabled(main_window, switch_language):
    tt = main_window.task_tab
    win = _open_live_window(tt)
    win.set_recording(False)
    win.set_stopping(True)

    switch_language(tt)

    assert win.live_panel.start_stop_btn.text() == "XX ● Start recording"
    assert win.live_panel.start_stop_btn.isEnabled() is False


@pytest.mark.parametrize("state,kwargs,expected", [
    ("running", {}, "XX Generating summary…"),
    ("error", {"error": "model missing"}, "XX Summary failed: model missing"),
    ("ready", {"text": ""}, "XX (empty summary)"),
    ("ready", {"text": "The actual summary."}, "The actual summary."),
])
def test_summary_state_is_rerendered_in_the_new_language(main_window, switch_language, state, kwargs, expected):
    tt = main_window.task_tab
    win = _open_live_window(tt)
    win.set_live_text("hello world")
    win.set_summary(state, **kwargs)
    view_before = win.view_seg.currentKey()

    switch_language(tt)

    assert win.summary_label.text() == expected
    assert win._summary_state == state
    assert win.view_seg.currentKey() == view_before, "retranslate must not switch the visible page"


def test_match_counter_is_rerendered_with_the_current_count(main_window, switch_language):
    tt = main_window.task_tab
    win = _open_live_window(tt)
    win.set_live_text("alpha beta alpha gamma alpha")
    win.search_edit.setText("alpha")

    switch_language(tt)

    assert win.match_count_label.text() == "XX 3 match(es)"
    assert win.search_edit.text() == "alpha", "the user's query must survive the switch"


def test_match_counter_uses_a_numerus_tr_string(main_window):
    """%n plural, not "{n} matches".format() -- Russian needs one/few/many."""
    tt = main_window.task_tab
    win = _open_live_window(tt)
    win.set_live_text("alpha beta alpha")
    win.search_edit.setText("alpha")
    assert win.match_count_label.text() == win.tr("%n match(es)", "", 2)
    win.search_edit.setText("beta")
    assert win.match_count_label.text() == win.tr("%n match(es)", "", 1)


def test_retranslate_before_the_live_window_was_ever_opened_is_safe(main_window, switch_language):
    tt = main_window.task_tab
    assert tt._live_window is None
    switch_language(tt)
    assert tt._live_window is None
