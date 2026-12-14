# coding: utf-8
"""New in the Transcript/Log-toggle removal (2026-09-01): the searchable,
speaker-filterable TranscriptWindow that replaces the old rendered
transcript page inside the Result card's toggle. Covers TaskTab's
open-button gating/wiring (`_open_transcript_window`,
`_set_transcript_button_enabled`) and TranscriptWindow's own search/speaker
filtering directly.

Every TranscriptWindow constructed here is `.show()`-ed *before* any
`isVisible()` assertion on its children -- Qt only reports a child widget as
visible if its whole ancestor chain (including the top-level itself) has
actually been shown at least once; a never-shown top-level makes every
child's `isVisible()` report False regardless of its own `setVisible()`
state, which would make visibility assertions here meaningless without it."""

import json
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

import task_tab
import theme as th
from task_tab import TranscriptWindow

ROWS_TWO_SPEAKERS = [
    {"time": "00:00:01", "speaker_idx": 0, "text": "Hello there, how are you?"},
    {"time": "00:00:04", "speaker_idx": 1, "text": "I am doing fine, thanks."},
    {"time": "00:00:08", "speaker_idx": 0, "text": "Great to hear that."},
]

ROWS_WITH_UNKNOWN = [
    {"time": "00:00:01", "speaker_idx": 0, "text": "Known speaker line."},
    {"time": "00:00:05", "speaker_idx": None, "text": "Unattributed line."},
]

ROWS_ONE_SPEAKER = [
    {"time": "00:00:01", "speaker_idx": 0, "text": "Only one speaker here."},
]


def _make_window(tt, rows=None, dark=True):
    win = TranscriptWindow(tt._mono_font, dark=dark)
    win.show()
    if rows is not None:
        win.load_rows(rows)
    return win


# ---------------------------------------------------------------- TaskTab wiring

def test_open_transcript_window_is_created_lazily(main_window):
    tt = main_window.task_tab
    assert tt._transcript_window is None
    tt._transcript_rows = list(ROWS_TWO_SPEAKERS)
    tt._open_transcript_window()
    assert tt._transcript_window is not None
    assert isinstance(tt._transcript_window, TranscriptWindow)
    assert tt._transcript_window.isVisible()


def test_reopening_reuses_the_same_window_instance(main_window):
    tt = main_window.task_tab
    tt._transcript_rows = list(ROWS_TWO_SPEAKERS)
    tt._open_transcript_window()
    first = tt._transcript_window
    tt._open_transcript_window()
    assert tt._transcript_window is first


def test_transcript_button_disabled_until_a_run_produces_real_rows(main_window):
    tt = main_window.task_tab
    assert tt.open_transcript_btn.isEnabled() is False
    tt._set_transcript_button_enabled(True)
    assert tt.open_transcript_btn.isEnabled() is True


class _IdleSignal:
    def connect(self, _slot):
        pass


class _NotStartedWorker:
    """Stands in for TranscribeWorker so no engine process is launched."""

    def __init__(self, args, parent=None, offline=False):
        self.line_received = self.finished_with_code = self.finished = _IdleSignal()

    def start(self):
        pass


def test_starting_a_new_run_hides_the_transcript_window_and_disables_its_button(main_window, monkeypatch,
                                                                                 tmp_path):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "TranscribeWorker", _NotStartedWorker)
    monkeypatch.setattr(tt, "_build_args", lambda: ["engine"])
    audio = tmp_path / "next.wav"
    audio.write_bytes(b"")
    tt.audio_path = str(audio)
    tt._transcript_rows = list(ROWS_TWO_SPEAKERS)
    tt._set_transcript_button_enabled(True)
    tt._open_transcript_window()
    assert tt._transcript_window.isVisible()

    try:
        tt._start_transcription_worker()
        assert not tt._transcript_window.isVisible()
        assert tt.open_transcript_btn.isEnabled() is False
    finally:
        tt._worker = None  # MainWindow.closeEvent would query the fake


# ---------------------------------------------------------------- TranscriptWindow: rendering

def test_load_rows_builds_one_row_widget_per_row(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)
    assert len(win._row_entries) == len(ROWS_TWO_SPEAKERS)
    win.deleteLater()


def test_window_title_includes_the_output_filename_hint(main_window):
    tt = main_window.task_tab
    win = TranscriptWindow(tt._mono_font, dark=True)
    win.load_rows(ROWS_TWO_SPEAKERS, title_hint="myaudio_transcript_speakers.txt")
    assert "myaudio_transcript_speakers.txt" in win.windowTitle()
    win.deleteLater()


def test_empty_rows_shows_empty_message_not_a_blank_scroll_area(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, None)
    assert win.empty_msg.isVisible()
    assert not win.scroll.isVisible()
    win.deleteLater()


# ---------------------------------------------------------------- TranscriptWindow: search filter

def test_search_narrows_visible_rows_by_substring(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)

    win.search_edit.setText("fine")
    visible = [w.isVisible() for w, _k, _t in win._row_entries]
    assert visible == [False, True, False]
    assert win.count_label.text() == "Showing 1 of 3 lines"
    win.deleteLater()


def test_search_is_case_insensitive(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)

    win.search_edit.setText("GREAT")
    visible = [w.isVisible() for w, _k, _t in win._row_entries]
    assert visible == [False, False, True]
    win.deleteLater()


def test_search_with_no_matches_shows_no_match_message(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)

    win.search_edit.setText("nothing matches this")
    assert win.no_match_msg.isVisible()
    assert win.count_label.text() == "Showing 0 of 3 lines"
    win.deleteLater()


def test_loading_new_rows_clears_previous_search_text(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)
    win.search_edit.setText("fine")
    assert win.search_edit.text() == "fine"

    win.load_rows(ROWS_ONE_SPEAKER)
    assert win.search_edit.text() == ""
    win.deleteLater()


# ---------------------------------------------------------------- TranscriptWindow: speaker filter

def test_speaker_chips_cover_all_distinct_speakers_plus_all(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)
    assert set(win._speaker_buttons.keys()) == {"all", "0", "1"}
    win.deleteLater()


def test_speaker_chips_include_unknown_bucket_when_present(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_WITH_UNKNOWN)
    assert set(win._speaker_buttons.keys()) == {"all", "0", "none"}
    win.deleteLater()


def test_speaker_filter_narrows_to_one_speaker(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)

    win._on_speaker_clicked("1")
    visible = [w.isVisible() for w, _k, _t in win._row_entries]
    assert visible == [False, True, False]
    win.deleteLater()


def test_speaker_filter_and_search_combine(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)

    win._on_speaker_clicked("0")
    win.search_edit.setText("great")
    visible = [w.isVisible() for w, _k, _t in win._row_entries]
    assert visible == [False, False, True]
    win.deleteLater()


def test_single_speaker_transcript_hides_the_filter_row(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_ONE_SPEAKER)
    assert not win.speaker_wrap.isVisible()
    win.deleteLater()


def test_two_speaker_transcript_shows_the_filter_row(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)
    assert win.speaker_wrap.isVisible()
    win.deleteLater()


# ---------------------------------------------------------------- JSON-primary rename fix
# (speaker-rename follow-up) -- end-to-end through the real
# TaskTab._on_finished() -> _open_transcript_window() path against a real
# `_result.json` on disk, not just TranscriptWindow.load_rows() called
# directly with hand-built row dicts like the tests above. This is what
# actually proves load_transcript_rows() is wired in correctly, not just
# that transcript_rows_from_json() is correct in isolation (see
# test_transcript_rows.py for that unit-level coverage).

RESULTS_TWO_SPEAKERS_JSON = [
    {"start": 1.0, "end": 3.0, "speaker": "Speaker 1", "text": "Hello there, how are you?", "words": []},
    {"start": 4.0, "end": 6.0, "speaker": "Speaker 2", "text": "I am doing fine, thanks.", "words": []},
    {"start": 8.0, "end": 9.0, "speaker": "Speaker 1", "text": "Great to hear that.", "words": []},
]

# Same speakers/text/order as above, but "Speaker 1" has already been
# through a rename to a custom name -- exactly the shape RenameSpeakersDialog
# produces in _result.json (see transcript_export.apply_speaker_renames).
RESULTS_RENAMED_JSON = [
    {"start": 1.0, "end": 3.0, "speaker": "Nikolai", "text": "Hello there, how are you?", "words": []},
    {"start": 4.0, "end": 6.0, "speaker": "Speaker 2", "text": "I am doing fine, thanks.", "words": []},
    {"start": 8.0, "end": 9.0, "speaker": "Nikolai", "text": "Great to hear that.", "words": []},
]


def _badge_label(row_widget):
    """The middle QLabel in a transcript row's [time, badge, text] layout
    -- see TranscriptWindow._rebuild_rows's rl.addWidget() call order."""
    return row_widget.layout().itemAt(1).widget()


def _write_fake_run_output(tt, tmp_path, results, name="clip"):
    """Writes a real `_result.json` (+placeholder .txt/.srt, only needed so
    _on_finished()'s own path-existence checks don't gate on a missing file)
    for a fake completed run -- same tmp_path pattern
    test_rename_speakers.py's test_rename_button_enabled_when_result_json_exists_after_a_run
    already uses."""
    tt.audio_path = str(tmp_path / f"{name}.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(results, f)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("placeholder\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:01,000\nplaceholder\n\n")


def test_default_speaker_labels_render_identically_via_the_real_on_finished_path(main_window, tmp_path):
    """Regression guard for the common (never-renamed) case: switching
    _on_finished() to JSON-primary must not change a single visible detail
    for a run that was never renamed -- same S1/S2 badge text, same colors,
    same ordinals as parsing the .srt would have given."""
    tt = main_window.task_tab
    _write_fake_run_output(tt, tmp_path, RESULTS_TWO_SPEAKERS_JSON)
    tt._worker = None
    tt._on_finished(0)
    tt._open_transcript_window()
    win = tt._transcript_window

    assert set(win._speaker_buttons.keys()) == {"all", "0", "1"}
    badges = [_badge_label(r) for r, _k, _t in win._row_entries]
    assert [b.text() for b in badges] == ["S1", "S2", "S1"]
    fg0, bg0 = th.speaker_badge_colors(0, win.dark)
    fg1, bg1 = th.speaker_badge_colors(1, win.dark)
    assert bg0 in badges[0].styleSheet()
    assert bg1 in badges[1].styleSheet()
    assert bg0 in badges[2].styleSheet()


def test_renamed_speaker_gets_a_colored_badge_and_filter_chip_not_a_mystery_row(main_window, tmp_path):
    """The actual bug this session's fix targets: after a rename, the
    renamed speaker's rows must keep the same badge/filter-chip treatment
    they had before the rename, not fall into the neutral "?" bucket."""
    tt = main_window.task_tab
    _write_fake_run_output(tt, tmp_path, RESULTS_RENAMED_JSON)
    tt._worker = None
    tt._on_finished(0)
    tt._open_transcript_window()
    win = tt._transcript_window

    # Same chip set as the unrenamed case -- "0"/"1", NOT "0"/"none".
    assert set(win._speaker_buttons.keys()) == {"all", "0", "1"}
    badges = [_badge_label(r) for r, _k, _t in win._row_entries]
    assert [b.text() for b in badges] == ["S1", "S2", "S1"]
    fg0, bg0 = th.speaker_badge_colors(0, win.dark)
    assert bg0 in badges[0].styleSheet()
    assert bg0 in badges[2].styleSheet()

    # The filter chip for the renamed speaker actually narrows to just their
    # rows -- proves it's wired into the real filter bucket, not orphaned.
    win._on_speaker_clicked("0")
    visible = [r.isVisible() for r, _k, _t in win._row_entries]
    assert visible == [True, False, True]


# ---------------------------------------------------------------- theme

# ---------------------------------------------------------------- HTML-injection regression (2026-09-05 security fix)
#
# security-auditor finding: summary_label/text_lbl (both QLabel) defaulted to
# Qt.AutoText, which auto-detects and renders embedded HTML/rich-text markup
# with zero sanitization. Dangerous specifically because the summarization
# prompt tells the model to preserve code identifiers like "List<String>"/
# "ViewModel<T>" verbatim -- exactly the angle-bracket shape that misfires
# Qt's HTML auto-detection -- and because Whisper-transcribed speech can
# incidentally contain the same "<...>" shape (someone talking through code
# out loud). Fixed via .setTextFormat(Qt.TextFormat.PlainText) on both
# labels (task_tab.py, both call sites carry a "2026-09-05 audit" comment).
# Pinned here so a future refactor that drops the explicit setTextFormat()
# call (e.g. reconstructing the QLabel without it) fails a test instead of
# silently reopening the hole.

HTML_LIKE_STRINGS = [
    '<a href="https://evil.example/">click here</a>',
    "<b>bold text</b>",
    "The method returns a List<String>, not a ViewModel<T>.",
]


def test_summary_label_is_forced_to_plain_text_format(main_window):
    """summary_label must never be left at QLabel's default Qt.AutoText --
    that default is what let embedded HTML render as live markup."""
    tt = main_window.task_tab
    win = TranscriptWindow(tt._mono_font, dark=True)
    assert win.summary_label.textFormat() == Qt.TextFormat.PlainText
    win.deleteLater()


def test_summary_label_renders_html_like_summary_text_literally(main_window):
    tt = main_window.task_tab
    win = TranscriptWindow(tt._mono_font, dark=True)
    for payload in HTML_LIKE_STRINGS:
        win.set_summary(True, "ready", text=payload)
        assert win.summary_label.textFormat() == Qt.TextFormat.PlainText, (
            f"textFormat changed while rendering {payload!r}"
        )
        assert win.summary_label.text() == payload, (
            "PlainText QLabel.setText() must not alter/interpret the string"
        )
    win.deleteLater()


def _find_text_label(row_widget, expected_text):
    for lbl in row_widget.findChildren(QLabel):
        if lbl.text() == expected_text:
            return lbl
    raise AssertionError(f"no QLabel with text {expected_text!r} found under {row_widget!r}")


def test_transcript_row_label_is_forced_to_plain_text_format_for_html_like_text(main_window):
    """text_lbl (the per-row transcript text QLabel) must also render
    HTML-like transcript content (e.g. a speaker reading "List<String>" out
    loud) literally rather than as auto-detected markup."""
    tt = main_window.task_tab
    win = TranscriptWindow(tt._mono_font, dark=True)
    rows = [
        {"time": "00:00:01", "speaker_idx": 0, "text": payload}
        for payload in HTML_LIKE_STRINGS
    ]
    win.load_rows(rows)

    assert len(win._row_entries) == len(rows)
    for (row_widget, _key, _lower_text), row in zip(win._row_entries, rows):
        lbl = _find_text_label(row_widget, row["text"])
        assert lbl.textFormat() == Qt.TextFormat.PlainText
        assert lbl.text() == row["text"]
    win.deleteLater()


def test_apply_theme_preserves_current_search_and_speaker_filter(main_window):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)
    win._on_speaker_clicked("0")
    win.search_edit.setText("great")

    win.apply_theme(False)

    assert win.search_edit.text() == "great"
    assert win._speaker_key == "0"
    visible = [w.isVisible() for w, _k, _t in win._row_entries]
    assert visible == [False, False, True]
    win.deleteLater()
