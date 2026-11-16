# coding: utf-8
"""Tests for transcript_export.py's own module-level functions that aren't
already covered by test_docx_export.py/test_pdf_export.py (DOCX/PDF-specific)
or tests/test_export_parity.py (byte-parity against transcribe_with_speakers.py,
root venv312 suite).

qa-adversarial-findings-2026-09-14.md Finding 9 (bidi-override/embedding/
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

Critical constraint (see the task brief this finding was fixed under):
feature-roadmap.md Phase C4(c) already verified genuine RTL script support
(Arabic terminology glossary round-tripped through glossaries.py/the
engine's --prompt pipeline) -- this fix must not regress that. Every test
below that exercises Arabic/Hebrew content asserts the script text survives
completely unchanged; only the nine bidi-override/embedding/isolate control
code points are ever removed.
"""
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


def test_strip_bidi_controls_removes_every_one_of_the_nine_control_characters():
    for ch in ALL_BIDI_CONTROLS:
        text = f"before{ch}after"
        result = transcript_export.strip_bidi_controls(text)
        assert ch not in result, f"{ch!r} (U+{ord(ch):04X}) survived stripping"
        assert result == "beforeafter"


def test_strip_bidi_controls_removes_multiple_control_characters_in_one_string():
    text = f"a{LRO}b{RLO}c{PDF_C}d{LRI}e{RLI}f{FSI}g{PDI}h{LRE}i{RLE}j"
    result = transcript_export.strip_bidi_controls(text)
    assert result == "abcdefghij"
    for ch in ALL_BIDI_CONTROLS:
        assert ch not in result


def test_strip_bidi_controls_preserves_arabic_text_exactly():
    assert transcript_export.strip_bidi_controls(AR_TEXT) == AR_TEXT


def test_strip_bidi_controls_preserves_hebrew_text_exactly():
    assert transcript_export.strip_bidi_controls(HE_TEXT) == HE_TEXT


def test_strip_bidi_controls_preserves_directional_marks_lrm_rlm():
    """LRM/RLM (U+200E/U+200F) are deliberately excluded from the stripped
    set -- they're weak directional marks, not the Trojan-Source-class
    embedding/override/isolate controls this fix targets. See the module
    comment for why removing them would have no security benefit."""
    text = f"a{LRM}b{RLM}c"
    assert transcript_export.strip_bidi_controls(text) == text


def test_strip_bidi_controls_mixed_content_strips_only_the_override_not_the_script():
    """The adversarial shape QA actually found: a bidi-override character
    wrapping content that itself contains real RTL script text. Only the
    control characters come out; every Arabic character survives."""
    text = f"Note: {RLO}{AR_TEXT}{PDF_C} end"
    result = transcript_export.strip_bidi_controls(text)
    assert RLO not in result and PDF_C not in result
    assert AR_TEXT in result
    assert result == f"Note: {AR_TEXT} end"


def test_strip_bidi_controls_handles_none_and_empty_string():
    assert transcript_export.strip_bidi_controls(None) == ""
    assert transcript_export.strip_bidi_controls("") == ""


def test_strip_bidi_controls_ordinary_text_is_unchanged():
    assert transcript_export.strip_bidi_controls("Hello, world!") == "Hello, world!"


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


def test_export_txt_strips_bidi_controls(tmp_path):
    path = tmp_path / "out.txt"
    transcript_export.export_txt(_results_with_bidi_override(), str(path))
    raw = path.read_text(encoding="utf-8")
    assert RLO not in raw and PDF_C not in raw
    assert "123-45-6789" in raw


def test_export_srt_strips_bidi_controls(tmp_path):
    path = tmp_path / "out.srt"
    transcript_export.export_srt(_results_with_bidi_override(), str(path))
    raw = path.read_text(encoding="utf-8")
    assert RLO not in raw and PDF_C not in raw
    assert "123-45-6789" in raw


def test_export_vtt_strips_bidi_controls(tmp_path):
    path = tmp_path / "out.vtt"
    transcript_export.export_vtt(_results_with_bidi_override(), str(path))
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


def test_export_txt_srt_vtt_bidi_stripping_is_a_no_op_on_ordinary_speech_text():
    """tests/test_export_parity.py (root, venv312) asserts export_txt/srt/vtt
    stay byte-identical to transcribe_with_speakers.py's own copies for its
    RESULTS fixture -- ordinary ASCII speech text with no bidi-override
    characters. strip_bidi_controls() must be a true no-op on that shape of
    input (never alters/reorders/drops ordinary characters), which is what
    keeps this fix from breaking that byte-parity guarantee. Pinned here,
    independently of the parity test itself, so a regression in
    strip_bidi_controls() that started mutating ordinary text would be
    caught in this suite too, not only via a cross-venv byte-diff."""
    ordinary_texts = ["Hello there, how are you?", "I am doing fine, thanks."]
    for text in ordinary_texts:
        assert transcript_export.strip_bidi_controls(text) == text
