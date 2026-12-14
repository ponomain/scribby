# coding: utf-8
"""transcript_rows_from_json() / load_transcript_rows() -- the JSON-primary
row-building path added to fix the "renamed speaker loses its colored badge"
regression (speaker-rename follow-up; see task_tab.py's
docstrings on both functions for the full mechanism).

Pure Python, no Qt dependency (same reasoning as test_srt_parser.py's own
docstring) -- these tests exercise the row-building logic directly, without
going through TaskTab or TranscriptWindow at all. TaskTab-level wiring
(_on_finished/_open_rename_dialog actually calling load_transcript_rows())
is covered in test_rename_speakers.py and test_result_panel.py instead."""
import json

import pytest

from task_tab import load_transcript_rows, transcript_rows_from_json

RESULTS_TWO_SPEAKERS = [
    {"start": 1.0, "end": 3.0, "speaker": "Speaker 1", "text": "Hello there, how are you?", "words": []},
    {"start": 4.0, "end": 6.0, "speaker": "Speaker 2", "text": "I am doing fine, thanks.", "words": []},
    {"start": 8.0, "end": 9.0, "speaker": "Speaker 1", "text": "Great to hear that.", "words": []},
]

RESULTS_RENAMED = [
    {"start": 1.0, "end": 3.0, "speaker": "Nikolai", "text": "Hello there, how are you?", "words": []},
    {"start": 4.0, "end": 6.0, "speaker": "Speaker 2", "text": "I am doing fine, thanks.", "words": []},
    {"start": 8.0, "end": 9.0, "speaker": "Nikolai", "text": "Great to hear that.", "words": []},
]

RESULTS_WITH_UNKNOWN = [
    {"start": 1.0, "end": 2.0, "speaker": "Speaker 1", "text": "Known speaker line.", "words": []},
    {"start": 5.0, "end": 6.0, "speaker": "Unknown", "text": "Unattributed line.", "words": []},
]


# ---------------------------------------------------------------- transcript_rows_from_json

def test_default_speaker_labels_get_ordinals_by_first_appearance():
    rows = transcript_rows_from_json(RESULTS_TWO_SPEAKERS)
    assert [r["speaker_idx"] for r in rows] == [0, 1, 0]
    assert [r["text"] for r in rows] == [e["text"] for e in RESULTS_TWO_SPEAKERS]


def test_time_is_derived_from_start_seconds_as_hh_mm_ss():
    rows = transcript_rows_from_json(RESULTS_TWO_SPEAKERS)
    assert rows[0]["time"] == "00:00:01"
    assert rows[1]["time"] == "00:00:04"
    assert rows[2]["time"] == "00:00:08"


def test_renamed_speaker_keeps_the_ordinal_its_original_label_would_have_had():
    """The core regression guard: renaming "Speaker 1" -> "Nikolai" must not
    change which ordinal (and therefore which badge color/filter chip) that
    speaker's rows get -- it's still the first distinct speaker string
    encountered in the transcript, same as before the rename."""
    before = transcript_rows_from_json(RESULTS_TWO_SPEAKERS)
    after = transcript_rows_from_json(RESULTS_RENAMED)
    assert [r["speaker_idx"] for r in before] == [r["speaker_idx"] for r in after] == [0, 1, 0]
    # Only the text/label semantics differ, not the ordinal assignment.
    assert all(r["speaker_idx"] is not None for r in after)


def test_unknown_speaker_maps_to_none_not_an_ordinal():
    rows = transcript_rows_from_json(RESULTS_WITH_UNKNOWN)
    assert rows[0]["speaker_idx"] == 0
    assert rows[1]["speaker_idx"] is None


def test_unknown_appearing_first_does_not_shift_real_speakers_ordinals():
    results = [
        {"start": 0.0, "end": 1.0, "speaker": "Unknown", "text": "crosstalk", "words": []},
        {"start": 1.0, "end": 2.0, "speaker": "Speaker 1", "text": "a", "words": []},
        {"start": 2.0, "end": 3.0, "speaker": "Speaker 2", "text": "b", "words": []},
    ]
    rows = transcript_rows_from_json(results)
    assert [r["speaker_idx"] for r in rows] == [None, 0, 1]


@pytest.mark.parametrize("entries", [[], None])
def test_no_entries_give_empty_rows(entries):
    assert transcript_rows_from_json(entries) == []


def test_missing_fields_in_an_entry_degrade_safely_instead_of_raising():
    results = [{"speaker": "Speaker 1"}]  # no "start"/"text"/"words" at all
    rows = transcript_rows_from_json(results)
    assert rows == [{"time": "00:00:00", "speaker_idx": 0, "text": "", "words": [], "labelled": True,
                     "speaker_name": "Speaker 1"}]


def test_entry_with_no_speaker_key_is_treated_as_unattributed():
    results = [{"start": 0.0, "text": "no speaker key here"}]
    rows = transcript_rows_from_json(results)
    assert rows[0]["speaker_idx"] is None


# ---------------------------------------------------------------- bidi-override stripping (QA finding 2026-09-14)


def test_bidi_override_control_characters_are_stripped_from_row_text():
    """A Unicode bidi-override control character (U+202E RIGHT-TO-LEFT
    OVERRIDE / U+202C POP DIRECTIONAL FORMATTING) reaching TranscriptWindow's
    display must not survive -- see task_tab.py's transcript_rows_from_json()
    docstring for the fix."""
    results = [{"start": 0.0, "speaker": "Speaker 1", "text": "SSN ‮123-45-6789‬ on file", "words": []}]
    rows = transcript_rows_from_json(results)
    assert "‮" not in rows[0]["text"] and "‬" not in rows[0]["text"]
    assert rows[0]["text"] == "SSN 123-45-6789 on file"


# ---------------------------------------------------------------- words propagation (Phase C #1)

def test_words_are_propagated_verbatim_from_the_entry():
    entry_words = [
        {"start": 0.0, "end": 0.4, "word": " Hello", "probability": 0.95},
        {"start": 0.4, "end": 1.0, "word": " world", "probability": 0.3},
    ]
    results = [{"start": 0.0, "text": "Hello world", "speaker": "Speaker 1", "words": entry_words}]
    rows = transcript_rows_from_json(results)
    assert rows[0]["words"] == entry_words


@pytest.mark.parametrize("extra", [{}, {"words": None}])
def test_missing_or_null_words_default_to_empty_list(extra):
    results = [{"start": 0.0, "text": "no usable words", "speaker": "Speaker 1", **extra}]
    assert transcript_rows_from_json(results)[0]["words"] == []


# ---------------------------------------------------------------- load_transcript_rows

def test_load_transcript_rows_prefers_json_when_present_and_valid(tmp_path):
    json_path = tmp_path / "clip_result.json"
    json_path.write_text(json.dumps(RESULTS_RENAMED), encoding="utf-8")
    srt_path = tmp_path / "clip_transcript_speakers.srt"
    # Deliberately stale/wrong SRT content -- if this got used instead of the
    # JSON, the assertions below would fail, proving JSON really is primary.
    srt_path.write_text(
        "1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: THIS SHOULD NOT BE USED\n\n",
        encoding="utf-8",
    )
    rows = load_transcript_rows(str(json_path), str(srt_path))
    assert rows == transcript_rows_from_json(RESULTS_RENAMED)
    assert all("THIS SHOULD NOT BE USED" != r["text"] for r in rows)


@pytest.mark.parametrize("json_content", [
    None,  # no _result.json at all
    "{not valid json",
    json.dumps({"not": "the expected shape"}),  # not a list of dicts
])
def test_load_transcript_rows_falls_back_to_srt_without_a_usable_json(tmp_path, json_content):
    json_path = tmp_path / "clip_result.json"
    if json_content is not None:
        json_path.write_text(json_content, encoding="utf-8")
    srt_path = tmp_path / "clip_transcript_speakers.srt"
    srt_path.write_text("1\n00:00:04,120 --> 00:00:07,880\nSpeaker 1: fallback line.\n\n", encoding="utf-8")
    rows = load_transcript_rows(str(json_path), str(srt_path))
    assert rows == [{"time": "00:00:04", "speaker_idx": 0, "text": "fallback line.", "labelled": True}]


@pytest.mark.parametrize("paths", [("nope_result.json", "nope.srt"), (None, None)])
def test_load_transcript_rows_returns_none_when_both_json_and_srt_are_unavailable(tmp_path, paths):
    json_path, srt_path = (str(tmp_path / p) if p else p for p in paths)
    assert load_transcript_rows(json_path, srt_path) is None
