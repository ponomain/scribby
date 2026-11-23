# coding: utf-8
"""The transcript window (TaskTab._transcript_window, built once and reused)
and the progress timer follow the interface language.

Two kinds of checks:
- A prefixing QTranslator ("XX <source>") proves every text goes through
  tr() and is re-rendered on a language switch, independent of what any .ts
  file contains. A variant that also picks a Russian-style plural category
  proves the line counter is a real %n message keyed on the TOTAL count.
- Real ru/ar catalogs via MainWindow._on_ui_language_changed (the path a
  Settings click takes): every text must equal what the catalog returns for
  its source, so these stay correct before and after the messages are
  translated."""
import gc
import time

import pytest
from PySide6.QtCore import QCoreApplication, Qt, QTranslator

from task_tab import TranscriptWindow

ROWS = [
    {"time": "00:00:01", "speaker_idx": 0, "text": "Hello there, how are you?"},
    {"time": "00:00:04", "speaker_idx": 1, "text": "I am doing fine, thanks."},
    {"time": "00:00:08", "speaker_idx": 0, "text": "Great to hear that."},
]

CTX = "TranscriptWindow"
TITLE = "Scribby — Transcript"
TITLE_HINT = "Scribby — Transcript — {title_hint}"
SEARCH = "Search transcript…"
EMPTY = ("Transcript not available — couldn't find or read the transcript "
         "output files (_result.json or .srt). Check the Log panel for details.")
NO_MATCH = "No lines match your search."
COUNT = "Showing {shown} of %n line(s)"
NOT_ENABLED = ("Summary wasn't enabled for this run. Turn on \"{setting}\" "
               "in Settings, then run the transcription again.")
RUNNING = ("Generating summary… {percent}%\n\nThis can take a while the first "
           "time (downloading and loading the model).")


def _ru_category(n):
    if n % 10 == 1 and n % 100 != 11:
        return "one"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "few"
    return "many"


class _PrefixingTranslator(QTranslator):
    """Every lookup comes back as "XX <source>"; numerus lookups as
    "XX[<ru category>] <source>" (Qt substitutes %n afterwards)."""

    def translate(self, context, source, disambiguation=None, n=-1):
        if n is not None and n >= 0:
            return f"XX[{_ru_category(n)}] " + source
        return "XX " + source

    def isEmpty(self):
        return False


@pytest.fixture
def switch_language(qapp):
    translator = _PrefixingTranslator()
    installed = []

    def switch(tt):
        if not installed:
            qapp.installTranslator(translator)
            installed.append(translator)
        tt.retranslate_ui()

    yield switch
    for t in installed:
        qapp.removeTranslator(t)


def _open(tt, rows=ROWS):
    tt._transcript_rows = list(rows)
    tt._open_transcript_window()
    return tt._transcript_window


def _rows(n):
    return [{"time": f"00:00:{i:02d}", "speaker_idx": i % 2, "text": f"line {i}"} for i in range(n)]


# ---------------------------------------------------------------- prefixing translator

def test_static_chrome_and_accessible_names_follow_a_language_switch(main_window, switch_language):
    tt = main_window.task_tab
    win = _open(tt)
    win.load_rows(ROWS, title_hint="meeting_transcript_speakers.txt")
    win.search_edit.setText("fine")  # state that must survive the switch

    switch_language(tt)

    assert win.windowTitle() == "XX " + TITLE_HINT.format(title_hint="meeting_transcript_speakers.txt")
    assert win.view_seg._buttons["transcript"].text() == "XX Transcript"
    assert win.view_seg._buttons["summary"].text() == "XX Summary"
    assert win.search_edit.placeholderText() == "XX " + SEARCH
    assert win.empty_msg.text() == "XX " + EMPTY
    assert win.no_match_msg.text() == "XX " + NO_MATCH
    assert win._speaker_buttons["all"].text() == "XX All"
    assert win._speaker_buttons["0"].text() == "S1"  # codes stay as they are
    assert win.search_edit.accessibleName() == "XX " + SEARCH
    assert win.scroll.accessibleName() == "XX Transcript"
    assert win.summary_scroll.accessibleName() == "XX Summary"
    # Re-rendered for the current state, not reset.
    assert win.search_edit.text() == "fine"
    assert win.count_label.text() == "XX[few] Showing 1 of 3 line(s)"
    assert len(win._row_entries) == len(ROWS)


def test_title_without_a_file_name_is_translated(main_window, switch_language):
    tt = main_window.task_tab
    win = TranscriptWindow(tt._mono_font, dark=True, parent=tt)
    tt._transcript_window = win
    win.load_rows(ROWS, title_hint=None)

    switch_language(tt)

    assert win.windowTitle() == "XX " + TITLE


@pytest.mark.parametrize("total, category", [(1, "one"), (2, "few"), (5, "many"), (21, "one")])
def test_line_counter_plural_form_follows_the_total(main_window, switch_language, total, category):
    """%n is the total line count (ru "из 1 строки / 2 строк / 5 строк /
    21 строки"); {shown} is filled in separately."""
    tt = main_window.task_tab
    win = _open(tt, _rows(total))
    switch_language(tt)
    win.show()
    win.search_edit.setText("line 0")  # matches exactly one line

    assert win.count_label.text() == f"XX[{category}] Showing 1 of {total} line(s)"


@pytest.mark.parametrize("state, kwargs, expected", [
    ("running", {}, "XX " + RUNNING.format(percent="42")),
    ("ready", {"text": ""}, "XX (empty summary)"),
    ("ready", {"text": "The model's summary."}, "The model's summary."),
    ("error", {"error": "boom"}, "XX Summary failed: boom"),
    ("cancelled", {}, "XX Summary generation was cancelled."),
    ("idle", {}, "XX The summary will be generated after transcription finishes."),
])
def test_summary_state_is_rerendered_in_the_new_language(main_window, switch_language, state, kwargs, expected):
    tt = main_window.task_tab
    win = _open(tt)
    win.set_summary(True, state, **kwargs)
    win.set_summary_progress(41.6)

    switch_language(tt)

    assert win.summary_label.text() == expected
    assert win._summary_state == state


def test_summary_not_enabled_quotes_the_translated_settings_label(main_window, switch_language):
    tt = main_window.task_tab
    win = _open(tt)
    win.set_summary(False, "idle")

    switch_language(tt)

    # The quoted name is SettingsTab's own "Generate summary" lookup.
    assert win.summary_label.text() == "XX " + NOT_ENABLED.format(setting="XX Generate summary")


def test_window_opened_after_a_switch_is_already_translated(main_window, switch_language):
    tt = main_window.task_tab
    assert tt._transcript_window is None
    switch_language(tt)  # no window yet: nothing to retranslate

    win = _open(tt)

    assert win.view_seg._buttons["transcript"].text() == "XX Transcript"
    assert win.search_edit.placeholderText() == "XX " + SEARCH
    assert win.search_edit.accessibleName() == "XX " + SEARCH
    assert win._speaker_buttons["all"].text() == "XX All"
    assert win.count_label.text() == "XX[few] Showing 3 of 3 line(s)"


def test_closed_window_is_retranslated_and_reused_not_leaked(main_window, switch_language):
    """Closing only hides the window (one instance per TaskTab, Qt-parented
    to it), so the retranslate pass must work on the hidden window and the
    reopened window must be that same instance, already in the new language."""
    tt = main_window.task_tab
    win = _open(tt)
    win.close()
    assert not win.isVisible()

    switch_language(tt)  # must not raise on the hidden window
    assert win.view_seg._buttons["summary"].text() == "XX Summary"

    reopened = _open(tt)
    assert reopened is win
    assert reopened.search_edit.placeholderText() == "XX " + SEARCH
    gc.collect()
    assert len(tt.findChildren(TranscriptWindow)) == 1


def test_timer_is_translated_on_the_first_tick(main_window, switch_language, monkeypatch):
    tt = main_window.task_tab
    switch_language(tt)
    tt._start_time = time.time() - 65.2

    monkeypatch.setattr(tt, "_estimate_remaining", lambda overall: None)
    tt._update_timing(1.0)
    assert tt.timing_label.text() == "XX Elapsed: {time}".format(time="1:05")

    monkeypatch.setattr(tt, "_estimate_remaining", lambda overall: 130.0)
    tt._update_timing(40.0)
    assert tt.timing_label.text() == (
        "XX Elapsed: {elapsed}   |   Remaining (approx.): {remaining}".format(elapsed="1:05", remaining="2:10"))


def test_timer_start_text_is_unchanged_in_english(main_window):
    assert main_window.task_tab._timing_text(0) == "Elapsed: 0:00"
    assert main_window.task_tab._timing_text(65, 3725) == "Elapsed: 1:05   |   Remaining (approx.): 1:02:05"


# ---------------------------------------------------------------- real catalogs

def _tr(src, n=-1):
    return QCoreApplication.translate(CTX, src, "", n)


@pytest.mark.parametrize("locale", ["ru", "ar"])
def test_real_catalog_switch_retranslates_the_open_window(main_window, locale):
    win = main_window
    tt = win.task_tab
    tw = _open(tt)  # no audio file selected: title without a file name
    tw.set_summary(True, "running")
    tw.set_summary_progress(42)
    try:
        win._on_ui_language_changed(locale)

        assert tw.windowTitle() == _tr(TITLE)
        tw.load_rows(ROWS, title_hint="meeting.txt")
        assert tw.windowTitle() == _tr(TITLE_HINT).format(title_hint="meeting.txt")
        assert tw.view_seg._buttons["transcript"].text() == _tr("Transcript")
        assert tw.view_seg._buttons["summary"].text() == _tr("Summary")
        assert tw.search_edit.placeholderText() == _tr(SEARCH)
        assert tw.empty_msg.text() == _tr(EMPTY)
        assert tw.no_match_msg.text() == _tr(NO_MATCH)
        assert tw._speaker_buttons["all"].text() == _tr("All")
        assert tw.count_label.text() == _tr(COUNT, 3).format(shown=3)
        assert tw.summary_label.text() == _tr(RUNNING).format(percent="42")
        assert tw.search_edit.accessibleName() == _tr(SEARCH)
        assert tw.scroll.accessibleName() == _tr("Transcript")
        assert tw.summary_scroll.accessibleName() == _tr("Summary")
        if locale == "ar":
            assert tw.layoutDirection() == Qt.LayoutDirection.RightToLeft

        tw.set_summary(False, "idle")
        setting = QCoreApplication.translate("SettingsTab", "Generate summary")
        assert setting == main_window.settings_tab.summary_row._label.text()
        assert tw.summary_label.text() == _tr(NOT_ENABLED).format(setting=setting)
    finally:
        win._on_ui_language_changed("en")


@pytest.mark.parametrize("total", [1, 2, 5, 21])
def test_real_ru_catalog_line_counter_uses_the_numerus_entry(main_window, total):
    win = main_window
    tt = win.task_tab
    tw = _open(tt, _rows(total))
    try:
        win._on_ui_language_changed("ru")
        assert tw.count_label.text() == _tr(COUNT, total).format(shown=total)
        assert "%n" not in tw.count_label.text()
    finally:
        win._on_ui_language_changed("en")


def test_english_line_counter_reads_naturally(main_window):
    tt = main_window.task_tab
    tw = _open(tt, _rows(1))
    assert tw.count_label.text() == "Showing 1 of 1 line"
    tw.load_rows(_rows(2))
    assert tw.count_label.text() == "Showing 2 of 2 lines"


def test_real_ru_timer_first_tick(main_window, monkeypatch):
    win = main_window
    tt = win.task_tab
    try:
        win._on_ui_language_changed("ru")
        tt._start_time = time.time() - 65.2
        monkeypatch.setattr(tt, "_estimate_remaining", lambda overall: None)
        tt._update_timing(1.0)
        assert tt.timing_label.text() == QCoreApplication.translate(
            "TaskTab", "Elapsed: {time}").format(time="1:05")
    finally:
        win._on_ui_language_changed("en")
