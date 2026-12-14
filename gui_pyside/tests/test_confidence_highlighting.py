# coding: utf-8
"""Word-level ASR confidence highlighting in
TranscriptWindow. entry["words"][i]["probability"] (word timestamps) has been on
disk since 2026-09-07; this is the first thing that reads it.

Two layers, same split test_transcript_rows.py/test_transcript_window.py
already use elsewhere in this file: pure-Python logic
(_row_has_low_confidence_words / build_confidence_highlighted_html, no Qt
dependency) first, then TranscriptWindow-level rendering through real
QLabel widgets."""

import pytest
from PySide6.QtCore import Qt

import theme as th
from task_tab import (
    LOW_CONFIDENCE_THRESHOLD,
    TranscriptWindow,
    _row_has_low_confidence_words,
    build_confidence_highlighted_html,
)

TOK = th.tokens(True)


# ---------------------------------------------------------------- _row_has_low_confidence_words

def _w(probability, word=" hello"):
    return {"word": word, "probability": probability}


@pytest.mark.parametrize("words,flagged", [
    ([], False),
    (None, False),
    ([_w(0.2)], True),
    ([_w(0.95)], False),
    ([_w(LOW_CONFIDENCE_THRESHOLD)], False),  # strictly below, not "at the line"
    ([_w(LOW_CONFIDENCE_THRESHOLD - 0.001)], True),
    ([_w(0.95), _w(0.2, " world"), _w(0.9, " today")], True),  # one word flags the whole row
    # Malformed entries degrade to "not flagged" instead of raising.
    ([{"word": " hello"}], False),
    ([_w(None)], False),
    ([_w("low")], False),
])
def test_row_has_low_confidence_words(words, flagged):
    assert _row_has_low_confidence_words(words) is flagged


# ---------------------------------------------------------------- build_confidence_highlighted_html

def test_confident_words_render_with_no_span_markup_and_trimmed_row_edges():
    words = [{"word": " Hello", "probability": 0.95}, {"word": " world", "probability": 0.9}]
    assert build_confidence_highlighted_html(words, TOK) == "Hello world"


def test_low_confidence_word_is_wrapped_in_a_span_with_the_warning_background():
    words = [{"word": " hello", "probability": 0.95}, {"word": " world", "probability": 0.2}]
    result = build_confidence_highlighted_html(words, TOK)
    assert result == f'hello<span style="background-color:{TOK["warnBg"]};"> world</span>'


def test_empty_words_list_renders_an_empty_string():
    assert build_confidence_highlighted_html([], TOK) == ""


def test_html_like_word_content_is_escaped_not_interpreted():
    """The exact regression class test_transcript_row_label_is_forced_to_plain_text_format_for_html_like_text
    guards for the plain path -- this is the same guarantee for the new
    highlighted-span path: a low-confidence word is exactly the content this
    feature draws attention to, so it must never render as live markup."""
    words = [{"word": "<b>evil</b>", "probability": 0.1}]
    result = build_confidence_highlighted_html(words, TOK)
    assert "<b>evil</b>" not in result
    assert "&lt;b&gt;evil&lt;/b&gt;" in result


def test_word_missing_word_key_is_skipped_without_raising():
    words = [{"probability": 0.9}, {"word": " world", "probability": 0.9}]
    result = build_confidence_highlighted_html(words, TOK)
    assert result == "world"


def test_bidi_override_control_characters_are_stripped_from_word_tokens():
    """QA finding 2026-09-14 (bidi-override stripping): this function
    reconstructs display text from per-word tokens independently of a row's
    already-sanitized "text" field, so it needs (and has) its own
    strip_bidi_controls() call -- see task_tab.py's docstring for why."""
    words = [{"word": " ‮evil‬", "probability": 0.1}]
    result = build_confidence_highlighted_html(words, TOK)
    assert "‮" not in result and "‬" not in result
    assert "evil" in result


# ---------------------------------------------------------------- TranscriptWindow rendering

def _row_text_label(row_widget):
    """The third QLabel in a transcript row's [time, badge, text] layout --
    see TranscriptWindow._rebuild_rows()'s rl.addWidget() call order (same
    layout position test_transcript_window.py's _badge_label() relies on
    for itemAt(1))."""
    return row_widget.layout().itemAt(2).widget()


@pytest.mark.parametrize("words", [
    None,  # no "words" key: a transcript from before word timestamps
    [],
    [{"word": " all", "probability": 0.9}, {"word": " good", "probability": 0.95}],  # nothing to highlight
])
def test_row_without_a_low_confidence_word_renders_plain_text_unchanged(main_window, words):
    win = TranscriptWindow(main_window.task_tab._mono_font, dark=True)
    row = {"time": "00:00:01", "speaker_idx": 0, "text": "plain text row"}
    if words is not None:
        row["words"] = words
    win.load_rows([row])
    lbl = _row_text_label(win._row_entries[0][0])
    assert lbl.textFormat() == Qt.TextFormat.PlainText
    assert lbl.text() == "plain text row"
    win.deleteLater()


def test_mixed_rows_only_the_flagged_row_switches_format(main_window):
    win = TranscriptWindow(main_window.task_tab._mono_font, dark=True)
    rows = [
        {
            "time": "00:00:01", "speaker_idx": 0, "text": "confident row",
            "words": [{"word": " confident", "probability": 0.9}, {"word": " row", "probability": 0.9}],
        },
        {
            "time": "00:00:04", "speaker_idx": 1, "text": "uncertain row",
            "words": [{"word": " uncertain", "probability": 0.1}, {"word": " row", "probability": 0.9}],
        },
    ]
    win.load_rows(rows)
    lbl0 = _row_text_label(win._row_entries[0][0])
    lbl1 = _row_text_label(win._row_entries[1][0])
    assert lbl0.textFormat() == Qt.TextFormat.PlainText
    assert lbl1.textFormat() == Qt.TextFormat.RichText
    assert "<span" in lbl1.text()
    assert "uncertain" in lbl1.text()
    win.deleteLater()


def test_highlighted_row_html_like_word_content_still_renders_escaped(main_window):
    """End-to-end version of the pure-function escaping test above, through
    the real widget this time."""
    win = TranscriptWindow(main_window.task_tab._mono_font, dark=True)
    rows = [{
        "time": "00:00:01", "speaker_idx": 0, "text": "<b>evil</b>",
        "words": [{"word": "<b>evil</b>", "probability": 0.1}],
    }]
    win.load_rows(rows)
    lbl = _row_text_label(win._row_entries[0][0])
    assert lbl.textFormat() == Qt.TextFormat.RichText
    assert "&lt;b&gt;evil&lt;/b&gt;" in lbl.text()
    assert "<b>evil</b>" not in lbl.text()
    win.deleteLater()


def test_search_filtering_still_matches_on_the_plain_spoken_text_of_a_highlighted_row(main_window):
    """Search must keep matching against the real words, not the HTML
    markup, for a row that got switched into the RichText highlight path."""
    win = TranscriptWindow(main_window.task_tab._mono_font, dark=True)
    win.show()
    rows = [{
        "time": "00:00:01", "speaker_idx": 0, "text": "hello world",
        "words": [{"word": " hello", "probability": 0.95}, {"word": " world", "probability": 0.15}],
    }]
    win.load_rows(rows)
    win.search_edit.setText("world")
    assert win._row_entries[0][0].isVisible()
    win.deleteLater()
