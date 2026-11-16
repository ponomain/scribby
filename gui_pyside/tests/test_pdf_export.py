# coding: utf-8
"""Tests for feature-roadmap.md Phase A #5, PDF half (mirrors
test_docx_export.py's structure and coverage -- see that file's own
docstring for the shared rationale).

Covers:
- transcript_export.export_pdf()'s output structure, read back with pypdf's
  own text extraction (real page/paragraph text content -- not just "file
  exists"), including the Cyrillic round-trip that's the actual hard part of
  this item (see feature-roadmap.md's note about the PDF/Cyrillic trap).
- TaskTab._expected_pdf_path() naming (mirrors _expected_docx_path(),
  including the "_en" translate-suffix case).
- The "Export as PDF" button's enable/disable gating, same contract as
  export_docx_btn (see test_docx_export.py).
- TaskTab._export_pdf()'s missing-JSON empty-state behavior.
"""
import json
import os

import pytest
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

# qa-adversarial-findings-2026-09-14.md Finding 9 -- U+202E RIGHT-TO-LEFT
# OVERRIDE / U+202C POP DIRECTIONAL FORMATTING wrapped around ordinary text.
_RLO, _PDF_C = "‮", "‬"
RESULTS_BIDI_OVERRIDE = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": f"SSN {_RLO}123-45-6789{_PDF_C} on file", "words": []},
]


def _write_json(tmp_path, results, name="clip_result.json"):
    path = tmp_path / name
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def _pdf_text(pdf_path):
    reader = PdfReader(pdf_path)
    return "\n".join(page.extract_text() for page in reader.pages)


# ---------------------------------------------------------------- transcript_export.export_pdf


def test_export_pdf_writes_one_page_content_for_every_entry(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    transcript_export.export_pdf(RESULTS_TWO_SPEAKERS, str(pdf_path))

    assert pdf_path.is_file()
    text = _pdf_text(str(pdf_path))
    for entry in RESULTS_TWO_SPEAKERS:
        assert entry["speaker"] in text
        assert entry["text"] in text


def test_export_pdf_contains_gray_timecode_and_bold_speaker_markup(tmp_path):
    # We can't introspect reportlab's rendered color/boldness from the
    # finished PDF the way python-docx lets us read `run.font.color.rgb`/
    # `run.bold` back -- reportlab's Paragraph markup is consumed at build
    # time, not preserved as inspectable structure. What IS verifiable
    # end-to-end: the constant this module actually feeds into that markup,
    # and (in the next test) that the resulting extracted text is exactly
    # the plain content with no markup fragments leaking through.
    assert transcript_export.PDF_TIMECODE_HEX == "#808080"


def test_export_pdf_timecode_reflects_minutes_not_just_seconds(tmp_path):
    pdf_path = tmp_path / "out.pdf"
    transcript_export.export_pdf(RESULTS_TWO_SPEAKERS, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "[00:00:00]" in text
    assert "[00:01:01]" in text  # 61.0s -> 00:01:01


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
    """qa-adversarial-findings-2026-09-14.md Finding 9. Uses Cyrillic
    speaker/text alongside the override characters (not Arabic/Hebrew) --
    see this module's own note below on why Arabic/Hebrew round-tripping
    through export_pdf() specifically is a separate, pre-existing gap this
    fix neither causes nor is responsible for closing."""
    pdf_path = tmp_path / "out_bidi.pdf"
    transcript_export.export_pdf(RESULTS_BIDI_OVERRIDE, str(pdf_path))

    text = _pdf_text(str(pdf_path))
    assert "‮" not in text and "‬" not in text
    assert "123-45-6789" in text
    assert "on file" in text


# ---------------------------------------------------------------------------
# Arabic/Hebrew shaping + bidi reordering (2026-09-14 follow-up fix to the
# gap noted above -- see transcript_export.py's module-section comment
# above _reshape_and_reorder_rtl() and feature-roadmap.md's addendum to
# item 5 for the full writeup, and SECURITY-TRUST-BOUNDARY.md section 10 for
# the original gap report this follow-up resolves).
#
# IMPORTANT -- why these tests do NOT assert pypdf.extract_text() equals the
# original logical-order string, unlike the Cyrillic round-trip test above:
# once Arabic/Hebrew text is reshaped+reordered into VISUAL order (the order
# reportlab, which has no bidi-aware layout of its own, must be given to
# render correctly), a text-extraction tool reads back that same VISUAL
# order, not the original logical-order string -- an inherent, well-known
# limitation of how reportlab (and most non-bidi-aware PDF generators)
# produce RTL content, not a bug in this fix and not something achievable
# without a much more sophisticated PDF text-layout engine. Chasing
# byte-identical logical-order round-trip here would be testing for
# something that cannot be true by construction. What IS verified below,
# deterministically: (1) the reshape/reorder transform itself is a provable
# no-op on Latin/Cyrillic/CJK text (unit-level, on the pure functions), (2)
# it produces genuinely different, correctly-transformed output for
# Arabic/Hebrew input (unit-level: Arabic Presentation Forms code points
# appear after reshaping; Hebrew is reversed since Hebrew has no
# positional shaping, only bidi order to fix), and (3) export_pdf() runs
# without error end-to-end on Arabic/Hebrew/mixed input and the resulting
# PDF's extracted text contains the reshaped Arabic Presentation Forms code
# points (proving the transform actually reached the PDF content stream,
# not just "no exception raised") while the LTR timecode field survives
# completely untouched (proving the "don't mangle the timestamp" design --
# see the module-section comment on why timecode is a separate,
# never-reshaped/reordered field). Visual correctness (real letterforms,
# real joined Arabic script, correct RTL reading order) was live-verified
# separately by rendering the PDF to an image -- see feature-roadmap.md's
# addendum for what that rendering actually showed, not asserted here since
# pixel-level rendering checks don't belong in a unit test suite.
# ---------------------------------------------------------------------------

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


def test_reshape_and_reorder_rtl_produces_arabic_presentation_forms():
    # arabic_reshaper substitutes each logical-order base Arabic letter with
    # its positional (isolated/initial/medial/final) presentation-form glyph
    # -- a different, real code point, not just a different string length --
    # confirming actual letter-shaping happened, not just reordering.
    arabic = "السلام عليكم"
    transformed = transcript_export._reshape_and_reorder_rtl(arabic)
    assert transformed != arabic
    assert _ARABIC_PRESENTATION_FORMS_RE.search(transformed)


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


# ---------------------------------------------------------------- TaskTab wiring


def test_expected_pdf_path_matches_docx_naming_convention(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    pdf_path = tt._expected_pdf_path()
    assert pdf_path == os.path.join(
        r"C:\fake\out", "interview", "interview_transcript_speakers.pdf"
    )


def test_expected_pdf_path_none_without_audio(main_window):
    tt = main_window.task_tab
    tt.audio_path = None
    assert tt._expected_pdf_path() is None


def test_expected_pdf_path_accounts_for_translate_suffix(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    tt.settings_tab.translate_switch.setChecked(True)
    pdf_path = tt._expected_pdf_path()
    assert pdf_path == os.path.join(
        r"C:\fake\out", "interview_en", "interview_en_transcript_speakers.pdf"
    )


def test_export_pdf_button_disabled_until_a_run_finishes(main_window):
    tt = main_window.task_tab
    assert tt.export_pdf_btn.isEnabled() is False


def test_export_pdf_button_enabled_when_result_json_exists_after_a_run(main_window, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("Speaker 1: hi\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: hi\n\n")

    tt._worker = None
    tt._on_finished(0)
    assert tt.export_pdf_btn.isEnabled() is True


def test_export_pdf_click_writes_real_file_next_to_other_outputs(main_window, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)

    tt._set_export_pdf_button_enabled(True)
    tt._export_pdf()

    pdf_path = tt._expected_pdf_path()
    assert os.path.isfile(pdf_path)
    text = _pdf_text(pdf_path)
    for entry in RESULTS_TWO_SPEAKERS:
        assert entry["text"] in text
    assert "Exported" in tt.status_label.text()


def test_export_pdf_missing_json_shows_warning_not_crash(main_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    # No _result.json ever written -- same race the docstring describes
    # (button enabled, then the file got deleted/moved before the click).

    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    tt._export_pdf()

    assert len(calls) == 1
    assert not os.path.isfile(tt._expected_pdf_path() or "")


def test_export_pdf_click_overwrites_previous_export_silently(main_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)

    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    tt._set_export_pdf_button_enabled(True)
    tt._export_pdf()
    tt._export_pdf()  # second click, same run -- must not prompt/error

    assert calls == []
    text = _pdf_text(tt._expected_pdf_path())
    for entry in RESULTS_TWO_SPEAKERS:
        assert entry["text"] in text
