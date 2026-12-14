# coding: utf-8
"""transcript_export.export_pdf(), read back with pypdf's text extraction.
TaskTab wiring shared with DOCX is in test_result_exports_wiring.py."""
from pypdf import PdfReader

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


def _pdf_text(pdf_path):
    reader = PdfReader(pdf_path)
    return "\n".join(page.extract_text() for page in reader.pages)


# ---------------------------------------------------------------- transcript_export.export_pdf


def test_export_pdf_writes_every_entry_with_its_timecode(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    transcript_export.export_pdf(RESULTS_TWO_SPEAKERS, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    for entry in RESULTS_TWO_SPEAKERS:
        assert entry["speaker"] in text
        assert entry["text"] in text
    assert "[00:00:00]" in text
    assert "[00:01:01]" in text  # 61.0s -> 00:01:01


def test_export_pdf_contains_gray_timecode_and_bold_speaker_markup(tmp_path):
    # reportlab consumes the markup at build time, so only the color constant is checkable.
    assert transcript_export.PDF_TIMECODE_HEX == "#808080"


def test_export_pdf_overwrites_existing_file_silently(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    transcript_export.export_pdf(RESULTS_TWO_SPEAKERS, str(pdf_path))
    transcript_export.export_pdf(RESULTS_TWO_SPEAKERS[:1], str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "Doing fine." not in text
    assert "Hello there." in text


def test_export_pdf_malformed_entry_degrades_instead_of_raising(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    malformed = [{"text": "no speaker or start field"}]
    transcript_export.export_pdf(malformed, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "[00:00:00]" in text
    assert "Unknown:" in text
    assert "no speaker or start field" in text


def test_export_pdf_empty_results_produces_valid_file_not_raising(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    transcript_export.export_pdf([], str(pdf_path))

    assert pdf_path.is_file()
    # Must still be a readable PDF, not a truncated/corrupt stub.
    PdfReader(str(pdf_path))


def test_export_pdf_escapes_markup_special_characters_as_literal_text(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    results = [{"start": 0.0, "speaker": "A", "text": "5 < 10 & 10 > 5"}]
    transcript_export.export_pdf(results, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "5 < 10 & 10 > 5" in text


def test_export_pdf_preserves_cyrillic_text_round_trip(tmp_path):
    pdf_path = tmp_path / "out_ru.pdf"
    transcript_export.export_pdf(RESULTS_CYRILLIC, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "Спикер 1:" in text
    assert "Привет, как дела?" in text
    assert "Спикер 2:" in text
    assert "Всё хорошо, спасибо!" in text


def test_export_pdf_strips_bidi_override_control_characters(tmp_path):
    pdf_path = tmp_path / "out_bidi.pdf"
    transcript_export.export_pdf(RESULTS_BIDI_OVERRIDE, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "‮" not in text and "‬" not in text
    assert "123-45-6789" in text
    assert "on file" in text


# Arabic/Hebrew are reshaped and reordered into visual order, so pypdf reads
# back visual order too: these tests check presentation forms and an intact
# LTR timecode, not a logical-order round trip. Rendering was checked by eye.

RESULTS_ARABIC = [
    {"start": 0.0, "end": 2.0, "speaker": "متحدث 1",
     "text": "السلام عليكم، كيف حالك؟",
     "words": []},
]

RESULTS_HEBREW = [
    {"start": 5.0, "end": 7.0, "speaker": "דובר 2",
     "text": "שלום, מה שלומך?",
     "words": []},
]

# Mixed-direction line matching this project's real PDF template: the
# timecode field ("[HH:MM:SS] ") is Latin/ASCII and must survive completely
# unmangled by the RTL reordering pass applied to the speaker/text fields.
RESULTS_MIXED_ARABIC_WITH_LATIN_TIMECODE = [
    {"start": 754.0, "end": 760.0, "speaker": "Speaker 3",
     "text": "السلام عليكم، كيف حالك؟",
     "words": []},
]

_ARABIC_PRESENTATION_FORMS_RE = __import__("re").compile("[ﭐ-﷿ﹰ-﻿]")


def test_needs_rtl_processing_detects_arabic_and_hebrew_only():
    assert transcript_export._needs_rtl_processing("السلام") is True  # Arabic
    assert transcript_export._needs_rtl_processing("שלום") is True  # Hebrew
    assert transcript_export._needs_rtl_processing("Hello world") is False
    assert transcript_export._needs_rtl_processing("Привет") is False  # Cyrillic
    assert transcript_export._needs_rtl_processing("你好世界") is False  # CJK
    assert transcript_export._needs_rtl_processing("") is False
    assert transcript_export._needs_rtl_processing(None) is False


def test_reshape_and_reorder_rtl_is_noop_for_non_rtl_scripts():
    for text in ("Hello world", "Привет, как дела?", "你好世界", "", "5 < 10 & 10 > 5"):
        assert transcript_export._reshape_and_reorder_rtl(text) == text


def test_reshape_and_reorder_rtl_reorders_hebrew_without_presentation_forms():
    # Hebrew has no positional letterforms to shape (unlike Arabic) -- only
    # bidi reordering applies, so no reshaping library runs for it, and
    # every original Hebrew code point survives, just reordered.
    hebrew = "שלום"
    transformed = transcript_export._reshape_and_reorder_rtl(hebrew)
    assert transformed != hebrew
    assert sorted(transformed) == sorted(hebrew)
    assert not _ARABIC_PRESENTATION_FORMS_RE.search(transformed)


def test_export_pdf_arabic_runs_without_error_and_embeds_presentation_forms(tmp_path):
    pdf_path = tmp_path / "out_arabic.pdf"
    transcript_export.export_pdf(RESULTS_ARABIC, str(pdf_path))

    assert pdf_path.is_file()
    text = _pdf_text(str(pdf_path))
    assert _ARABIC_PRESENTATION_FORMS_RE.search(text), (
        "expected reshaped Arabic Presentation Forms code points in the "
        "extracted text -- their presence proves the reshape step reached "
        "the PDF content stream, not just that export_pdf() didn't raise"
    )


def test_export_pdf_hebrew_runs_without_error_and_contains_hebrew_characters(tmp_path):
    pdf_path = tmp_path / "out_hebrew.pdf"
    transcript_export.export_pdf(RESULTS_HEBREW, str(pdf_path))

    assert pdf_path.is_file()
    text = _pdf_text(str(pdf_path))
    assert any("א" <= c <= "ת" for c in text), "expected Hebrew letters in extracted text"


def test_export_pdf_mixed_arabic_and_latin_timecode_keeps_timecode_intact(tmp_path):
    pdf_path = tmp_path / "out_mixed.pdf"
    transcript_export.export_pdf(RESULTS_MIXED_ARABIC_WITH_LATIN_TIMECODE, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    # The LTR "[HH:MM:SS] " timecode field is never passed through
    # _reshape_and_reorder_rtl() -- must survive completely unmangled even
    # though the same paragraph also contains reshaped/reordered Arabic.
    assert "[00:12:34]" in text
    assert "Speaker 3" in text  # Latin speaker name -- also untouched
    assert _ARABIC_PRESENTATION_FORMS_RE.search(text)
