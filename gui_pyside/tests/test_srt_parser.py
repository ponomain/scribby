# coding: utf-8
"""Ported from gui_pyside/logic_check_task.py's "SRT transcript parser"
section. parse_srt_transcript() is pure string/regex logic with no Qt
dependency at all (despite living in task_tab.py alongside the Qt widgets),
so these tests don't need the qapp fixture -- importing task_tab.py only
*defines* QWidget subclasses, it doesn't instantiate any, and class
definition doesn't require a QApplication to exist.

As of the JSON-primary rename fix (feature-roadmap.md Phase A #4 follow-up),
parse_srt_transcript() is only ever used as a FALLBACK for output folders
whose `_result.json` is missing/unreadable -- the primary path is
transcript_rows_from_json()/load_transcript_rows(), covered separately in
test_transcript_rows.py. This file keeps its original SRT-only scope and
coverage unchanged: parse_srt_transcript()'s own regex behavior didn't
change, only which caller reaches it first."""
import os
import tempfile

from task_tab import parse_srt_transcript


def write_srt(tmp_path, text):
    p = tmp_path / "sample.srt"
    p.write_text(text, encoding="utf-8")
    return str(p)


SAMPLE_SRT = (
    "1\n00:00:04,120 --> 00:00:07,880\nSpeaker 1: Let's start with the release scope.\n\n"
    "2\n00:00:08,000 --> 00:00:11,340\nSpeaker 2: Diarization is done.\n\n"
    "3\n00:00:12,000 --> 00:00:13,000\nUnknown: (crosstalk)\n\n"
    "4\n00:00:14,000 --> 00:00:15,000\nSpeaker 4: fourth speaker for palette-cycling.\n\n"
)


def test_parses_all_blocks(tmp_path):
    rows = parse_srt_transcript(write_srt(tmp_path, SAMPLE_SRT))
    assert rows is not None
    assert len(rows) == 4


def test_speaker_prefix_gives_zero_based_speaker_idx(tmp_path):
    rows = parse_srt_transcript(write_srt(tmp_path, SAMPLE_SRT))
    assert rows[0] == {
        "time": "00:00:04", "speaker_idx": 0,
        "text": "Let's start with the release scope.",
        "labelled": True,  # 2026-11-05: False only when no line has a speaker prefix
    }
    assert rows[1]["speaker_idx"] == 1
    assert rows[3]["speaker_idx"] == 3  # "Speaker 4" -> idx 3


def test_unknown_speaker_gives_none_idx(tmp_path):
    rows = parse_srt_transcript(write_srt(tmp_path, SAMPLE_SRT))
    assert rows[2]["speaker_idx"] is None
    assert rows[2]["text"] == "(crosstalk)"


def test_missing_file_returns_none():
    assert parse_srt_transcript(os.path.join(tempfile.gettempdir(), "does-not-exist.srt")) is None


def test_empty_file_returns_empty_list(tmp_path):
    assert parse_srt_transcript(write_srt(tmp_path, "")) == []


def test_block_with_too_few_lines_is_skipped(tmp_path):
    """A block missing its text line (only index + timestamp) shouldn't
    produce a row or raise."""
    text = "1\n00:00:01,000 --> 00:00:02,000\n\n" "2\n00:00:03,000 --> 00:00:04,000\nSpeaker 1: only this one is valid\n\n"
    rows = parse_srt_transcript(write_srt(tmp_path, text))
    assert len(rows) == 1
    assert rows[0]["text"] == "only this one is valid"


def test_block_with_unparsable_timestamp_is_skipped(tmp_path):
    text = "1\nnot a real timestamp line\nSpeaker 1: hello\n\n"
    rows = parse_srt_transcript(write_srt(tmp_path, text))
    assert rows == []


def test_multiline_text_body_is_joined(tmp_path):
    text = "1\n00:00:01,000 --> 00:00:02,000\nSpeaker 1: first line\nsecond line\n\n"
    rows = parse_srt_transcript(write_srt(tmp_path, text))
    assert rows[0]["text"] == "first line\nsecond line"


def test_invalid_utf8_bytes_degrade_instead_of_raising(tmp_path):
    """errors="replace" on read -- a truncated multi-byte sequence at EOF
    (e.g. an interrupted write) must not raise UnicodeDecodeError."""
    p = tmp_path / "broken.srt"
    body = "1\n00:00:01,000 --> 00:00:02,000\nSpeaker 1: broken tail \xff\xfe\n\n".encode("utf-8", errors="ignore")
    # append a stray invalid continuation byte to simulate a truncated write
    p.write_bytes(body + b"\x80")
    rows = parse_srt_transcript(str(p))
    assert rows is not None  # must not raise; content details aren't the point here


# ---------------------------------------------------------------- bidi-override stripping (qa-adversarial-findings-2026-09-14.md Finding 9)


def test_bidi_override_control_characters_are_stripped_from_srt_fallback_text(tmp_path):
    """The SRT-fallback twin of test_transcript_rows.py's equivalent check --
    this path is reached for output folders whose _result.json is missing/
    unreadable, so it needs its own independent fix, not just the JSON-primary
    path's."""
    text = "1\n00:00:01,000 --> 00:00:02,000\nSpeaker 1: SSN ‮123-45-6789‬ on file\n\n"
    rows = parse_srt_transcript(write_srt(tmp_path, text))
    assert "‮" not in rows[0]["text"] and "‬" not in rows[0]["text"]
    assert rows[0]["text"] == "SSN 123-45-6789 on file"


def test_arabic_text_in_srt_fallback_is_unaffected_by_bidi_stripping(tmp_path):
    """Critical constraint: strip_bidi_controls() must never touch real RTL
    script characters, including through the SRT-fallback path."""
    ar_text = "مصطلحات تقنية بالعربية"
    text = f"1\n00:00:01,000 --> 00:00:02,000\nSpeaker 1: {ar_text}\n\n"
    rows = parse_srt_transcript(write_srt(tmp_path, text))
    assert rows[0]["text"] == ar_text
