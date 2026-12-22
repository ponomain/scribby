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

import functools
import json
import os

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCharFormat
from PySide6.QtWidgets import QLabel

import task_tab
import theme as th
from gui_test_helpers import iter_blocks, rendered_summary
from task_tab import LiveTranscriptionWindow, TranscriptWindow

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

@pytest.mark.parametrize("query, visible", [
    ("fine", [False, True, False]),
    ("GREAT", [False, False, True]),     # case-insensitive
    ("nothing matches this", [False, False, False]),
], ids=["substring", "case_insensitive", "no_match"])
def test_search_narrows_visible_rows(main_window, query, visible):
    tt = main_window.task_tab
    win = _make_window(tt, ROWS_TWO_SPEAKERS)

    win.search_edit.setText(query)
    assert [w.isVisible() for w, _k, _t in win._row_entries] == visible
    assert win.count_label.text() == f"Showing {sum(visible)} of 3 lines"
    assert win.no_match_msg.isVisible() is (not any(visible))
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

@pytest.mark.parametrize("rows, chips, filter_row_shown", [
    (ROWS_TWO_SPEAKERS, {"all", "0", "1"}, True),
    (ROWS_WITH_UNKNOWN, {"all", "0", "none"}, True),     # an unknown-speaker bucket
    (ROWS_ONE_SPEAKER, None, False),
], ids=["two_speakers", "with_unknown", "one_speaker"])
def test_speaker_chips_cover_every_speaker_and_hide_for_one(main_window, rows, chips, filter_row_shown):
    tt = main_window.task_tab
    win = _make_window(tt, rows)
    if chips is not None:
        assert set(win._speaker_buttons.keys()) == chips
    assert win.speaker_wrap.isVisible() is filter_row_shown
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
# out loud). text_lbl is forced to PlainText; summary_label renders Markdown
# through task_tab._summary_html(), which must leave nothing active in it.

HTML_LIKE_STRINGS = [
    '<a href="https://evil.example/">click here</a>',
    "<b>bold text</b>",
    "The method returns a List<String>, not a ViewModel<T>.",
]


@pytest.mark.parametrize("live", [False, True])
def test_summary_markdown_is_formatted_but_inert(main_window, live):
    """Markdown shows as formatting, while HTML, images and links in the
    (untrusted) model output load nothing and are not clickable."""
    if live:
        win = LiveTranscriptionWindow(th.tokens(True), True)
        show = win.set_summary
    else:
        win = TranscriptWindow(main_window.task_tab._mono_font, dark=True)
        show = functools.partial(win.set_summary, True)

    show("ready", text="\n".join([
        "## Overview",
        "**Owner:** Alex",
        "Due &#x202E;Friday",
        "- [docs](https://evil.example/) and https://auto.example",
        "- ![logo](file://host/share/x.png)![b](//host/share/y.png)",
        "",
        *HTML_LIKE_STRINGS,
        '<img src="file://host/share/z.png">',
    ]))

    doc = rendered_summary(win.summary_label)
    assert doc.toPlainText().split("\n") == [
        "Overview",
        "Owner: Alex",
        "Due Friday",
        "• docs (https://evil.example/) and https://auto.example",
        "• logo (file://host/share/x.png)b (//host/share/y.png)",
        *HTML_LIKE_STRINGS,
        '<img src="file://host/share/z.png">',
    ]
    assert doc.begin().blockFormat().headingLevel() == 2
    # QTextCharFormat() copies: the range that owns .format is a temporary.
    formats = [QTextCharFormat(f.format) for block in iter_blocks(doc) for f in block.textFormats()]
    assert any(f.fontWeight() > QFont.Weight.Normal for f in formats)
    assert not any(f.isAnchor() or f.isImageFormat() for f in formats)

    # An error text after a formatted summary goes back to plain text.
    show("error", error=HTML_LIKE_STRINGS[0])
    assert win.summary_label.textFormat() == Qt.TextFormat.PlainText
    assert HTML_LIKE_STRINGS[0] in win.summary_label.text()
    win.deleteLater()


@pytest.mark.parametrize("markdown, shown", [
    ("[Owner]: Alex\n- [00:12:30]: intro\n\n> [Decision]:\n> https://x.example",
     "[Owner]: Alex\n• [00:12:30]: intro\n[Decision]:\nhttps://x.example"),
    ("[a]: file://host/share/x.png\n![a]", "[a]: file://host/share/x.png\n![a]"),
    ("```\n[a]: b\nC:\\dir\\\nend\n```", "[a]: b\nC:\\dir\\\nend"),
    ("3. Decision made\n   Owner: Alex\\\n   Due: Friday\n4. Next step",
     "3. Decision made\nOwner: Alex\\\nDue: Friday\n4. Next step"),
    ("- [ ] Task\n  due Friday\n- [x] Done", "☐ Task\ndue Friday\n☑ Done"),
    ("a\ufffcb **c&#xFFFC;d**", "ab cd"),
    ("$5*3*2, 2**3**4, (1+2)*3*(4+5), **a*b*c**, `2*3*4`", "$5*3*2, 2**3**4, (1+2)*3*(4+5), a*b*c, 2*3*4"),
    ("\u0430*\u0431*\u0432 \u4e2d*\u5f3a\u8c03*\u6587", "\u0430*\u0431*\u0432 \u4e2d\u5f3a\u8c03\u6587"),
    (r"**C:\_build\#1** `C:\_a` \\srv\_x snake\_case", r"C:\_build\#1 C:\_a \\srv\_x snake_case"),
    (r"C:\Users\me\__pycache__\x C:\\_a_\\b", r"C:\Users\me\__pycache__\x C:\_a_\b"),
    # The stand-ins for * and \ in the model's own text.
    ("a\ufdeeb\ufdedc\ufdefd", "abcd"),
])
def test_summary_markdown_loses_no_text_and_adds_no_markers(main_window, markdown, shown):
    win = TranscriptWindow(main_window.task_tab._mono_font, dark=True)
    win.set_summary(True, "ready", text=markdown)
    assert rendered_summary(win.summary_label).toPlainText() == shown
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
