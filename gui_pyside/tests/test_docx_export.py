# coding: utf-8
"""transcript_export.export_docx(), read back with python-docx.
TaskTab wiring shared with PDF is in test_result_exports_wiring.py."""
from docx import Document
from docx.shared import RGBColor

import transcript_export

RESULTS_TWO_SPEAKERS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Hello there.", "words": []},
    {"start": 61.0, "end": 62.5, "speaker": "Speaker 2", "text": "Hi, how are you?", "words": []},
    {"start": 62.5, "end": 63.0, "speaker": "Speaker 1", "text": "Doing fine.", "words": []},
]

RESULTS_CYRILLIC = [
    {"start": 0.0, "end": 1.0, "speaker": "Спикер 1", "text": "Привет, как дела?", "words": []},
    {"start": 1.0, "end": 2.0, "speaker": "Спикер 2", "text": "Всё хорошо, спасибо!", "words": []},
]

# QA finding 2026-09-14 (bidi-override stripping) -- U+202E RIGHT-TO-LEFT
# OVERRIDE / U+202C POP DIRECTIONAL FORMATTING wrapped around ordinary text.
_RLO, _PDF_C = "‮", "‬"
RESULTS_BIDI_OVERRIDE = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": f"SSN {_RLO}123-45-6789{_PDF_C} on file", "words": []},
]

# The non-Latin-script work already verified genuine RTL script support
# elsewhere (glossaries.py); this fixture is the DOCX-export-side check that
# strip_bidi_controls() (added for Finding 9 above) never touches real
# Arabic script text.
RESULTS_ARABIC = [
    {"start": 0.0, "end": 1.0, "speaker": "متحدث 1", "text": "مصطلحات تقنية بالعربية: الذكاء الاصطناعي", "words": []},
]


# ---------------------------------------------------------------- transcript_export.export_docx


def test_export_docx_writes_a_gray_timecode_bold_speaker_and_text_run_per_entry(tmp_path):
    docx_path = tmp_path / "out.docx"
    transcript_export.export_docx(RESULTS_TWO_SPEAKERS, str(docx_path))

    paragraphs = Document(str(docx_path)).paragraphs
    assert len(paragraphs) == len(RESULTS_TWO_SPEAKERS)
    assert len(paragraphs[0].runs) == 3
    time_run, speaker_run, text_run = paragraphs[0].runs
    assert time_run.text == "[00:00:00] "
    assert time_run.font.color.rgb == RGBColor(*transcript_export.DOCX_TIMECODE_RGB)
    assert speaker_run.text == "Speaker 1: "
    assert speaker_run.bold is True
    assert text_run.text == "Hello there."
    assert not text_run.bold
    assert [r.text for r in paragraphs[1].runs] == ["[00:01:01] ", "Speaker 2: ", "Hi, how are you?"]  # 61.0s


def test_export_docx_overwrites_existing_file_silently(tmp_path):
    docx_path = tmp_path / "out.docx"
    transcript_export.export_docx(RESULTS_TWO_SPEAKERS, str(docx_path))
    transcript_export.export_docx(RESULTS_TWO_SPEAKERS[:1], str(docx_path))

    document = Document(str(docx_path))
    assert len(document.paragraphs) == 1


def test_export_docx_malformed_entry_degrades_instead_of_raising(tmp_path):
    docx_path = tmp_path / "out.docx"
    malformed = [{"text": "no speaker or start field"}]
    transcript_export.export_docx(malformed, str(docx_path))

    document = Document(str(docx_path))
    time_run, speaker_run, text_run = document.paragraphs[0].runs
    assert time_run.text == "[00:00:00] "
    assert speaker_run.text == "Unknown: "
    assert text_run.text == "no speaker or start field"


def test_export_docx_preserves_cyrillic_text_round_trip(tmp_path):
    docx_path = tmp_path / "out_ru.docx"
    transcript_export.export_docx(RESULTS_CYRILLIC, str(docx_path))

    document = Document(str(docx_path))
    assert document.paragraphs[0].runs[1].text == "Спикер 1: "
    assert document.paragraphs[0].runs[2].text == "Привет, как дела?"
    assert document.paragraphs[1].runs[1].text == "Спикер 2: "
    assert document.paragraphs[1].runs[2].text == "Всё хорошо, спасибо!"


def test_export_docx_strips_bidi_override_control_characters(tmp_path):
    """QA finding 2026-09-14 (bidi-override stripping)."""
    docx_path = tmp_path / "out_bidi.docx"
    transcript_export.export_docx(RESULTS_BIDI_OVERRIDE, str(docx_path))

    document = Document(str(docx_path))
    text_run = document.paragraphs[0].runs[2]
    assert "‮" not in text_run.text and "‬" not in text_run.text
    assert text_run.text == "SSN 123-45-6789 on file"


def test_export_docx_preserves_arabic_rtl_text_round_trip(tmp_path):
    """Critical constraint: this fix (strip_bidi_controls()) must not touch
    genuine RTL script text -- the same guarantee the non-Latin-script work
    already verified for glossaries.py, checked here for the DOCX export
    path this task modified."""
    docx_path = tmp_path / "out_ar.docx"
    transcript_export.export_docx(RESULTS_ARABIC, str(docx_path))

    document = Document(str(docx_path))
    speaker_run, text_run = document.paragraphs[0].runs[1], document.paragraphs[0].runs[2]
    assert speaker_run.text == "متحدث 1: "
    assert text_run.text == "مصطلحات تقنية بالعربية: الذكاء الاصطناعي"
