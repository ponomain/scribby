# coding: utf-8
"""Tests for transcript_export.py's own module-level functions that aren't
already covered by test_docx_export.py/test_pdf_export.py (DOCX/PDF-specific)
or tests/test_export_parity.py (byte-parity against transcribe_with_speakers.py,
root venv312 suite).

QA finding 2026-09-14 (bidi-override/embedding/
isolate control characters surviving into exported transcript text -- a
Trojan-Source-style display-spoofing risk): strip_bidi_controls() is the
single shared sanitization function every export path in this project now
calls (see its own module-level comment in transcript_export.py for the
exact character set and the universal-vs-narrow scope decision). This file
covers strip_bidi_controls() itself plus the TXT/SRT/VTT writers it's wired
into; test_docx_export.py/test_pdf_export.py cover the DOCX/PDF halves,
test_pii_redaction.py covers the redacted-export path, and
test_transcript_rows.py/test_srt_parser.py/test_transcript_window.py cover
the GUI-display (TranscriptWindow) paths in task_tab.py.

Critical constraint: the non-Latin-script work already verified genuine
RTL script support
(Arabic terminology glossary round-tripped through glossaries.py/the
engine's --prompt pipeline) -- this fix must not regress that. Every test
below that exercises Arabic/Hebrew content asserts the script text survives
completely unchanged; only the nine bidi-override/embedding/isolate control
code points are ever removed.
"""
import pytest

import transcript_export

# The nine Unicode "explicit directional formatting characters" this fix
# targets -- see transcript_export.strip_bidi_controls()'s own module-level
# comment for the full rationale/citation.
LRE, RLE, PDF_C, LRO, RLO = "‪", "‫", "‬", "‭", "‮"
LRI, RLI, FSI, PDI = "⁦", "⁧", "⁨", "⁩"
ALL_BIDI_CONTROLS = (LRE, RLE, PDF_C, LRO, RLO, LRI, RLI, FSI, PDI)

# Explicitly NOT part of the stripped set -- weak directional marks, not
# scope-opening overrides/embeddings/isolates (see the module comment for
# why these can't reorder arbitrary spans the way the nine above can).
LRM, RLM = "‎", "‏"

AR_TEXT = "مصطلحات تقنية بالعربية: الذكاء الاصطناعي، الحوسبة السحابية"
HE_TEXT = "מונחים טכניים בעברית: בינה מלאכותית, מחשוב ענן"


# ---------------------------------------------------------------- strip_bidi_controls()


@pytest.mark.parametrize("text,expected", [
    *[pytest.param(f"before{ch}after", "beforeafter", id=f"U+{ord(ch):04X}") for ch in ALL_BIDI_CONTROLS],
    pytest.param(f"a{LRO}b{RLO}c{PDF_C}d{LRI}e{RLI}f{FSI}g{PDI}h{LRE}i{RLE}j", "abcdefghij", id="all-nine-at-once"),
    pytest.param(AR_TEXT, AR_TEXT, id="arabic-kept"),
    pytest.param(HE_TEXT, HE_TEXT, id="hebrew-kept"),
    # LRM/RLM are weak marks, not span-opening controls: deliberately kept.
    pytest.param(f"a{LRM}b{RLM}c", f"a{LRM}b{RLM}c", id="lrm-rlm-kept"),
    # The shape QA found: an override wrapping real RTL script.
    pytest.param(f"Note: {RLO}{AR_TEXT}{PDF_C} end", f"Note: {AR_TEXT} end", id="override-around-arabic"),
    pytest.param(None, "", id="none"),
    pytest.param("", "", id="empty"),
    # A no-op on ordinary text keeps the byte parity of tests/test_export_parity.py.
    pytest.param("Hello there, how are you?", "Hello there, how are you?", id="ordinary-text"),
])
def test_strip_bidi_controls(text, expected):
    assert transcript_export.strip_bidi_controls(text) == expected


# ---------------------------------------------------------------- export_txt/srt/vtt wiring


def _results_with_bidi_override():
    return [
        {
            "start": 0.0,
            "end": 1.0,
            "speaker": "Speaker 1",
            "text": f"SSN {RLO}123-45-6789{PDF_C} on file",
            "words": [],
        },
    ]


@pytest.mark.parametrize("export,name", [
    (transcript_export.export_txt, "out.txt"),
    (transcript_export.export_srt, "out.srt"),
    (transcript_export.export_vtt, "out.vtt"),
])
def test_text_exports_strip_bidi_controls(tmp_path, export, name):
    path = tmp_path / name
    export(_results_with_bidi_override(), str(path))
    raw = path.read_text(encoding="utf-8")
    assert RLO not in raw and PDF_C not in raw
    assert "123-45-6789" in raw


def test_export_txt_srt_vtt_preserve_arabic_and_hebrew_round_trip(tmp_path):
    """Critical-constraint check: the exporters this fix touches must still
    round-trip genuine RTL script text exactly, with no bidi-override
    characters involved at all."""
    results = [
        {"start": 0.0, "end": 1.0, "speaker": "Спикер 1", "text": AR_TEXT, "words": []},
        {"start": 1.0, "end": 2.0, "speaker": "Speaker 2", "text": HE_TEXT, "words": []},
    ]
    txt_path = tmp_path / "out.txt"
    srt_path = tmp_path / "out.srt"
    vtt_path = tmp_path / "out.vtt"
    transcript_export.export_txt(results, str(txt_path))
    transcript_export.export_srt(results, str(srt_path))
    transcript_export.export_vtt(results, str(vtt_path))

    for path in (txt_path, srt_path, vtt_path):
        raw = path.read_text(encoding="utf-8")
        assert AR_TEXT in raw, f"Arabic text lost in {path.name}"
        assert HE_TEXT in raw, f"Hebrew text lost in {path.name}"
