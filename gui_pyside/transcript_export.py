# coding: utf-8
"""Pure-Python (stdlib only) TXT/SRT/VTT exporters plus the speaker-rename
operations for renaming speakers, plus DOCX and PDF exporters
(see export_docx()'s and export_pdf()'s own docstrings for why
those two functions are the only exceptions to "stdlib only": they need
`python-docx` and `reportlab` respectively, both installed in `venv_gui`
only, each imported lazily inside its own function so every other function
in this module keeps working even if either package were ever missing) --
lives in `gui_pyside` (runs in `venv_gui`) rather than being
imported from `transcribe_with_speakers.py` (runs in `venv312`), because
that module can't be imported here at all:
it does `from faster_whisper import WhisperModel`, `from pyannote.audio
import Pipeline`, `import torch` at module top level, none of which are
installed in `venv_gui` (confirmed: a bare `import transcribe_with_speakers`
from this venv is a hard ImportError, not a hypothetical). Cross-venv import
is impossible in this project, which forces the TXT/SRT/VTT exporters
below to be duplicated rather than shared.

`format_timestamp`/`format_timestamp_vtt`/`_write_txt_line`/
`_write_srt_block`/`_write_vtt_block`/`export_txt`/`export_srt`/
`export_vtt` below are therefore an intentional, line-for-line duplicate of
the same-named functions in `transcribe_with_speakers.py` (search that file
for "DUPLICATED in gui_pyside/transcript_export.py" to find the other side
of this comment). They only ever touch plain dicts/strings/`json` -- no
faster-whisper/pyannote/torch dependency at all -- which is what makes
duplicating them safe and cheap: renaming a speaker from the GUI regenerates
TXT/SRT/VTT instantly, in-process, with no subprocess round trip and no
paying the multi-second torch/faster-whisper/pyannote import cost that
`transcribe_with_speakers.py` pays just by being imported (measured
previously in this project's own test suite at multiple seconds per
session -- see tests/conftest.py's `engine` fixture comment). The
alternative (a `--regenerate-from-json` subprocess mode on
transcribe_with_speakers.py, reusing its exporters directly with zero
duplication risk) was considered and rejected for exactly that reason: it
would add subprocess + heavy-import latency to something the user does
interactively, right after every run, purely to avoid ~80 lines of
never-changes-except-the-file-format duplicated code.

If the TXT/SRT/VTT format ever changes in `transcribe_with_speakers.py`,
this file's copies must be updated to match by hand -- there is no
automated sync. tests/test_export_parity.py (root `tests/`, runs under
`venv312`) guards against silent drift by asserting byte-for-byte identical
output between the two modules' exporters for the same input.
"""
import json
import os
import re


# ---------------------------------------------------------------------------
# Bidi-override/embedding/isolate control character stripping
# (QA finding 2026-09-14 -- "Trojan Source"-style display spoofing). This is
# the single shared sanitization chokepoint: every
# function below that writes transcript text to an on-disk export (TXT/SRT/
# VTT/DOCX/PDF), plus gui_pyside/pii_redaction.py's redacted-export path and
# gui_pyside/task_tab.py's TranscriptWindow display, call strip_bidi_controls()
# on speaker/text fields before the text reaches that output surface. Put
# here (not in pii_redaction.py or task_tab.py) because this module is
# already this GUI's common export chokepoint (see the module docstring
# above) and has zero non-stdlib dependencies, so any other module in this
# project can import just this one function with no extra cost.
#
# EXACT CHARACTER SET, and why it's complete for this threat: the nine
# Unicode "explicit directional formatting characters" -- the same set
# Unicode Technical Report #9 / the original "Trojan Source" disclosure
# (CVE-2021-42574) identifies as the actual attack primitive, because these
# are the only bidi-control code points that can *reorder an arbitrary span*
# of surrounding text on display:
#   U+202A LRE (LEFT-TO-RIGHT EMBEDDING)   U+202D LRO (LEFT-TO-RIGHT OVERRIDE)
#   U+202B RLE (RIGHT-TO-LEFT EMBEDDING)   U+202E RLO (RIGHT-TO-LEFT OVERRIDE)
#   U+202C PDF (POP DIRECTIONAL FORMATTING)
#   U+2066 LRI (LEFT-TO-RIGHT ISOLATE)     U+2068 FSI (FIRST STRONG ISOLATE)
#   U+2067 RLI (RIGHT-TO-LEFT ISOLATE)     U+2069 PDI (POP DIRECTIONAL ISOLATE)
# U+202A-U+202E is one contiguous block, U+2066-U+2069 is a second one --
# the regex below is exactly those two ranges, nothing more, nothing less.
#
# Deliberately NOT included: U+200E (LEFT-TO-RIGHT MARK) / U+200F
# (RIGHT-TO-LEFT MARK). These are zero-width *marks*, not embeddings/
# overrides/isolates -- each acts like a single invisible strong-directional
# character at its own position and cannot open a scope that reorders other
# characters around it the way the nine control characters above can. They
# are not part of the Trojan-Source attack class and stripping them would
# only risk degrading genuinely mixed LTR/RTL punctuation-adjacency cases
# with no corresponding security benefit -- excluded on purpose, not an
# oversight.
#
# CRITICAL: this must never touch ordinary RTL *script* characters (Arabic,
# Hebrew, etc.) -- those characters carry their own intrinsic bidi class and
# need no explicit control character to render correctly; Qt's/the
# platform's implicit bidi algorithm handles them on its own (see
# gui_pyside/tests/test_glossaries.py's
# Arabic round-trip tests, which this function must never break). The regex
# below matches only the nine specific control code points, never any
# character in the Arabic/Hebrew Unicode blocks -- verified live, see this
# module's own test coverage in gui_pyside/tests/test_transcript_export.py
# and the mixed-content case in gui_pyside/tests/test_pii_redaction.py.
#
# SCOPE DECISION -- applied universally, not narrowed to the redacted-export
# path QA originally flagged: this app's realistic threat model (offline,
# single-user) has no live network attacker,
# but its own stated professional use case is a transcript later being
# shared/forwarded to someone else who opens it in an external viewer --
# exactly the scenario bidi-override spoofing targets. A bidi control
# character has no legitimate reason to appear in Whisper-transcribed speech
# or in a redacted/renamed transcript; there is no case where stripping one
# loses real user content, unlike (say) stripping an entire RTL script.
# Given that, narrowing the fix to only the redacted-export path would leave
# the plain TXT/SRT/VTT/DOCX/PDF exports and the GUI's own transcript display
# exposed to the identical spoofing risk for no benefit. NOT covered by this
# pass (documented, not overlooked): transcribe_with_speakers.py's own
# primary TXT/SRT/VTT write, immediately after a transcription run -- that
# code lives in a different venv/module (venv312, not gui_pyside) and is out
# of this task's explicit scope; it is a materially lower-risk moment for
# this specific attack (the text is fresh, first-generation ASR output, not
# yet round-tripped through a hand-editable JSON file), and is fully
# superseded the moment regenerate_exports() (below) rewrites those same
# TXT/SRT/VTT files after any speaker rename, which now go through this
# sanitizer. That first write is the accepted residual risk.
_BIDI_CONTROL_RE = re.compile("[‪-‮⁦-⁩]")


def strip_bidi_controls(text):
    """Removes the nine Unicode bidi-override/embedding/isolate control
    characters (see the module-level comment above) from `text`, leaving
    every other character -- including RTL script characters (Arabic,
    Hebrew, ...) and RTL marks (U+200E/U+200F) -- untouched. Never raises;
    a falsy `text` (None, "") returns "" for the same reason every other
    text-handling function in this module does."""
    if not text:
        return text or ""
    return _BIDI_CONTROL_RE.sub("", text)


_MD_FENCE_RE = re.compile(r"\s*(`{3,}|~{3,})([^`]*)$")
_MD_HEADING_RE = re.compile(r" {0,3}#{1,6}(?:\s+(.*?))?(?:\s+#+)?\s*$")
_MD_RULE_RE = re.compile(r"\s{0,3}([-*_=])(?:\s*\1){2,}\s*$")
# "+" stays: "+ 5 degrees" is a number, not a list item.
_MD_BULLET_RE = re.compile(r"(\s*)\*\s+")
# Letters and digits (character-class content) that make an adjacent * code or
# arithmetic (2**3, *args). Latin, Greek and Cyrillic only: Chinese, Japanese
# and Korean text puts emphasis inside a word.
MD_WORD_CHARS = "0-9A-Za-z\u00c0-\u052f"
# C:\dir or \\server, on through a space before a capital or "(" if a
# backslash follows within three words ("Program Files (x86)\x"); a lowercase
# word may be prose with an escape ("C:\dir snake\_case"). Works with and without re.VERBOSE.
WINDOWS_PATH_PATTERN = r"""(?<![0-9A-Za-z\\])(?:[A-Za-z]:\\|\\{2,}(?=[0-9A-Za-z?.]))(?:[^\s`|<>"]|(?<![,;.:!?])[ ](?=[A-Z\u0410-\u042f(])(?=(?:[^\s\\`|<>":*]+[ ]){0,2}[^\s\\`|<>":*]+\\))*"""
# A code span inside emphasis is matched whole, so its own * and _ close nothing.
_MD_INLINE_RE = re.compile(r"""
    (?<!`)(?P<ticks>`+)(?!`)(?P<code>.+?)(?<!`)(?P=ticks)(?!`)
  | (?P<path>WINDOWS_PATH)
  | \\(?P<escaped>[`*_\#~])
  | (?<![WORD_*])(?P<strong>\*{2,3}|~~)(?![\s*])(?P<strong_body>(?:`[^`]+`|(?!(?<=\s)(?P=strong))[^`])+?)(?<![\s\\])(?P=strong)(?![WORD_*])
  | (?<![WORD_*)\]])\*(?![\s*.])(?P<em_body>(?:`[^`]+`|[^*`]|\*\*[^*]+\*\*)+?)(?<![\s\\])\*(?![WORD_*])
  | (?<!\w)(?P<under>_{1,3})(?![\s_])(?P<under_body>(?:`[^`]+`|[^_`]|(?<!\s)_)+?)(?<![\s\\])(?P=under)(?!\w)
""".replace("WINDOWS_PATH", WINDOWS_PATH_PATTERN).replace("WORD", MD_WORD_CHARS), re.VERBOSE)


def _plain_inline(text):
    def replace(m):
        if m["code"] is not None:
            return m["code"]
        if m["path"]:
            return m["path"]
        if m["escaped"]:
            return m["escaped"]
        # __init__ is a name, not bold "init".
        if m["under"] and re.fullmatch(r"[A-Za-z0-9_]+", m["under_body"]):
            return m[0]
        return _plain_inline(m["strong_body"] or m["em_body"] or m["under_body"])
    return _MD_INLINE_RE.sub(replace, text)


def summary_plain_text(markdown):
    """The summary's Markdown as plain text for its .txt file. Lists and
    tables keep their layout; links and HTML stay literal. Not a full Markdown
    parser on purpose: one would turn __init__ into "init"."""
    lines = strip_bidi_controls(markdown).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    in_wrapper = False
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        fence = _MD_FENCE_RE.match(line)
        if fence:
            marker, language = fence[1], fence[2].strip().lower()
            if in_wrapper and not language:
                in_wrapper = False
                continue
            # Models sometimes fence the whole summary: that is not code.
            if language in ("markdown", "md") or not (language or any(out)):
                in_wrapper = True
                continue
            closing = re.compile(r"\s*%s{%d,}\s*$" % (marker[0], len(marker)))
            end = next((j for j in range(i, len(lines)) if closing.match(lines[j])), None)
            if end is not None:
                out += lines[i:end]
                i = end + 1
            continue
        heading = _MD_HEADING_RE.match(line)
        if heading:
            if out and out[-1]:
                out.append("")
            line = heading[1] or ""
        elif _MD_RULE_RE.match(line):
            line = ""
        else:
            line = _MD_BULLET_RE.sub(r"\1- ", line, count=1) if _MD_BULLET_RE.match(line) else line
        line = _plain_inline(line).rstrip()
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).rstrip()


def format_timestamp(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_timestamp_vtt(seconds):
    """Same as format_timestamp, but with the '.' millisecond separator
    WebVTT requires instead of SRT's ',' -- see
    transcribe_with_speakers.py's twin function for the full rationale."""
    return format_timestamp(seconds).replace(",", ".", 1)


# Mirrors transcribe_with_speakers.NO_SPEAKER_LABEL: an entry whose "speaker"
# is "" belongs to a transcript written without speaker labels (single
# speaker -- diarization skipped or found fewer than two speakers). Every
# renderer here drops the "<speaker>: " prefix for it. A MISSING/None
# speaker is a different thing (a malformed, hand-edited entry) and keeps
# the existing "Unknown" fallback where one applies.
NO_SPEAKER_LABEL = ""


def is_unlabelled(entry):
    """True for an entry carrying the explicit NO_SPEAKER_LABEL marker."""
    return entry.get("speaker") == NO_SPEAKER_LABEL


def _entry_text_with_speaker(entry):
    """``"<speaker>: <text>"``, or just ``<text>`` for an unlabelled entry,
    both after strip_bidi_controls(). Mirrors transcribe_with_speakers.py's
    function of the same name (plus the bidi divergence described in
    _write_txt_line()'s docstring)."""
    speaker = strip_bidi_controls(entry["speaker"])
    text = strip_bidi_controls(entry["text"])
    return f"{speaker}: {text}" if speaker else text


def _write_txt_line(txt_file, entry):
    """Writes and flushes one TXT line (``f"{speaker}: {text}"``, plain
    ``text`` for an unlabelled entry). Mirrors
    transcribe_with_speakers.py's function of the same name, with one
    deliberate divergence: speaker/text pass through strip_bidi_controls()
    first (Trojan-Source defense -- see that
    function's module-level comment for why only this side of the
    duplication carries the fix, and why that's an accepted, documented gap
    rather than an oversight). Byte-identical to the engine's own writer for
    any input that contains no bidi-override characters -- confirmed by
    tests/test_export_parity.py, whose fixtures don't include them."""
    txt_file.write(f"{_entry_text_with_speaker(entry)}\n")
    txt_file.flush()


def _write_srt_block(srt_file, index, entry):
    """Writes and flushes one SRT block (index / timecode / text). Mirrors
    transcribe_with_speakers.py's function of the same name -- see
    _write_txt_line()'s docstring for the one deliberate divergence
    (strip_bidi_controls() on speaker/text)."""
    srt_file.write(f"{index}\n")
    srt_file.write(
        f"{format_timestamp(entry['start'])} --> {format_timestamp(entry['end'])}\n"
    )
    srt_file.write(f"{_entry_text_with_speaker(entry)}\n\n")
    srt_file.flush()


def _write_vtt_block(vtt_file, index, entry):
    """Writes and flushes one WebVTT cue block. Mirrors
    transcribe_with_speakers.py's function of the same name -- see
    _write_txt_line()'s docstring for the one deliberate divergence
    (strip_bidi_controls() on speaker/text)."""
    vtt_file.write(f"{index}\n")
    vtt_file.write(
        f"{format_timestamp_vtt(entry['start'])} --> {format_timestamp_vtt(entry['end'])}\n"
    )
    vtt_file.write(f"{_entry_text_with_speaker(entry)}\n\n")
    vtt_file.flush()


def export_txt(results, txt_path):
    """Writes the plain-text transcript from a complete in-memory result
    list. Mirrors transcribe_with_speakers.py's function of the same name;
    used here to regenerate TXT after a speaker rename."""
    with open(txt_path, "w", encoding="utf-8") as txt_file:
        for entry in results:
            _write_txt_line(txt_file, entry)


def export_srt(results, srt_path):
    """Writes SRT subtitles from a complete in-memory result list. Mirrors
    transcribe_with_speakers.py's function of the same name."""
    with open(srt_path, "w", encoding="utf-8") as srt_file:
        for i, entry in enumerate(results, start=1):
            _write_srt_block(srt_file, i, entry)


def export_vtt(results, vtt_path):
    """Writes WebVTT subtitles from a complete in-memory result list.
    Mirrors transcribe_with_speakers.py's function of the same name."""
    with open(vtt_path, "w", encoding="utf-8") as vtt_file:
        vtt_file.write("WEBVTT\n\n")
        for i, entry in enumerate(results, start=1):
            _write_vtt_block(vtt_file, i, entry)


# ---------------------------------------------------------------------------
# DOCX export. UNLIKE
# export_txt/export_srt/export_vtt above, this function has NO twin in
# transcribe_with_speakers.py to stay byte-identical with -- the engine
# never generates DOCX in this design (GUI-only, on-demand via a button,
# reading an already-written `_result.json`, not an unconditional per-run
# output like TXT/SRT/VTT/JSON). A future reader should not go looking for a
# duplicated copy of this function on the venv312 side, and
# tests/test_export_parity.py deliberately does not cover it for that
# reason. The PDF exporter below (export_pdf()) follows the exact same
# design.
# ---------------------------------------------------------------------------

DOCX_TIMECODE_RGB = (0x80, 0x80, 0x80)  # standard mid-gray -- see export_docx()


def _format_timecode_hms(seconds):
    """"HH:MM:SS" (no milliseconds) -- deliberately NOT format_timestamp()
    above (that one is SRT/VTT-specific: it includes milliseconds and a
    comma/period separator convention that has no place in a prose
    paragraph). Chosen to match how the rest of this GUI already displays a
    timecode to the user in a similar "read the whole thing" context --
    task_tab.py's TranscriptWindow row time label uses `_fmt_hms()`, the
    same "HH:MM:SS, second-truncated" shape. Kept as a small independent
    copy rather than importing task_tab._fmt_hms: task_tab.py already
    imports this module (transcript_export), so importing the other
    direction would be circular."""
    seconds = int(max(0, seconds or 0))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def export_docx(results, docx_path):
    """Writes a Word (.docx) transcript from a complete in-memory result
    list -- one paragraph per entry (same "one line per segment" granularity
    as export_txt/export_srt/export_vtt above; no word-level formatting,
    that's deliberately out of scope). Each paragraph
    is three runs: "[HH:MM:SS] " in gray, "<speaker>: " in bold, then the
    plain-text body -- the agreed template ("спикер жирным, таймкод
    серым, абзац на реплику": speaker bold, timecode gray, one paragraph
    per utterance).

    `python-docx` is imported lazily, inside this function, rather than at
    module level: every other function in this file is deliberately
    stdlib-only (see the module docstring) so it stays importable/testable
    even in an environment that never installed `python-docx` -- this is
    the one function in the file that actually needs it, and only when
    called, i.e. only when the user clicks the "Export as DOCX" button.

    Malformed individual entries degrade the same way transcript_rows_from_json()
    (task_tab.py) already does for this codebase's other JSON-consuming code:
    a missing "speaker" falls back to "Unknown", a missing/falsy "text" to
    "", a missing/falsy "start" to 0 -- never raises on a hand-edited or
    partially-written JSON.

    Overwrites `docx_path` unconditionally if it already exists (same
    "repeat export just replaces the file, no confirmation" contract as
    export_txt/export_srt/export_vtt when regenerating after a rename).

    Speaker/text pass through strip_bidi_controls() before being placed in a
    run (Trojan-Source defense -- see that
    function's module-level comment)."""
    from docx import Document
    from docx.shared import RGBColor

    document = Document()
    timecode_color = RGBColor(*DOCX_TIMECODE_RGB)
    for entry in results:
        paragraph = document.add_paragraph()
        time_run = paragraph.add_run(f"[{_format_timecode_hms(entry.get('start'))}] ")
        time_run.font.color.rgb = timecode_color
        if not is_unlabelled(entry):
            speaker = strip_bidi_controls(entry.get("speaker") or "Unknown")
            speaker_run = paragraph.add_run(f"{speaker}: ")
            speaker_run.bold = True
        paragraph.add_run(strip_bidi_controls(entry.get("text") or ""))
    document.save(docx_path)


# ---------------------------------------------------------------------------
# PDF export. Same design as
# export_docx() immediately above (GUI-only, on-demand, no twin in
# transcribe_with_speakers.py, not covered by tests/test_export_parity.py)
# -- see that function's docstring for the shared rationale, not repeated
# here. The one PDF-specific problem DOCX/OOXML doesn't have: reportlab's
# built-in fonts (the 14 standard PDF fonts, and its own bundled Vera.ttf --
# Bitstream Vera Sans, which predates DejaVu's Cyrillic extension) have no
# Cyrillic glyphs at all, so a naive `canvas.drawString()`/`Paragraph()` call
# with Russian text either raises or silently renders boxes/mojibake. Solved
# below by embedding a real Cyrillic-capable TrueType font via
# `pdfmetrics.registerFont(TTFont(...))`, proven empirically (not assumed)
# -- see export_pdf()'s docstring for how that was verified.
# ---------------------------------------------------------------------------

PDF_TIMECODE_HEX = "#808080"  # same mid-gray as DOCX_TIMECODE_RGB, hex string form for reportlab's inline markup


# ---------------------------------------------------------------------------
# Arabic/Hebrew shaping + bidi reordering for export_pdf() (follow-up to
# the bidi-control stripping fix, surfaced while live-verifying that fix:
# Arabic/Hebrew text came out of the PDF as disconnected, reversed glyphs).
#
# TWO DISTINCT PROBLEMS, both real, neither solved by reportlab itself:
#   1. Arabic SHAPING -- Arabic letters take different glyph forms depending
#      on position in a word (isolated/initial/medial/final). Drawing raw
#      logical-order code points with a plain TrueType font (this module's
#      embedded arial.ttf) produces disconnected, visually wrong letterforms
#      -- not just wrong order, wrong GLYPHS.
#   2. Bidi REORDERING -- RTL text must lay out right-to-left, and mixed
#      RTL/LTR content needs the Unicode Bidirectional Algorithm applied.
#      reportlab's Paragraph/Canvas has no bidi-aware layout of its own; it
#      always draws the string it's given left-to-right, glyph by glyph.
#
# Fix: `arabic_reshaper` (shaping) + `bidi.get_display` (python-bidi,
# reordering) transform a field's text from LOGICAL order (how you'd type
# it, how Whisper/the JSON stores it) into VISUAL order (how it must be
# handed to reportlab so an LTR-only renderer draws it correctly) --
# verified versions: arabic-reshaper 3.0.1, python-bidi 0.6.11 (see
# requirements-gui.txt; both venv_gui only, lazy-imported here for
# the same reason reportlab/python-docx are).
#
# MIXED-DIRECTION LINES (RTL text + the template's own LTR "[HH:MM:SS] "
# timecode): this module already builds each Paragraph out of three
# SEPARATE runs -- timecode / speaker / text -- concatenated as markup
# strings, never one bidi-processed blob. _reshape_and_reorder_rtl() below
# is applied independently to the speaker and text fields only; the
# timecode field is never touched (it's pure ASCII digits/brackets, always
# LTR, and isn't even passed through this function) -- see export_pdf()'s
# docstring. That keeps the timecode from ever being mangled by the
# reordering pass, at the cost of a documented limitation: the paragraph's
# field ORDER stays left-to-right (timecode, then speaker, then text) even
# for fully-RTL content -- only the glyphs and reading order WITHIN the
# speaker/text fields are corrected. reportlab has no paragraph-level bidi
# direction to flip that outer field order, and implementing one is out of
# scope for this fix (a known, accepted limitation).
_HEBREW_SCRIPT_CHARS = (
    "֐-׿"  # Hebrew
    "יִ-ﭏ"  # Hebrew presentation forms
)
_ARABIC_SCRIPT_CHARS = (
    "؀-ۿ"  # Arabic
    "ݐ-ݿ"  # Arabic Supplement
    "ࢠ-ࣿ"  # Arabic Extended-A
    "ﭐ-﷿"  # Arabic Presentation Forms-A
    "ﹰ-﻿"  # Arabic Presentation Forms-B
)
_RTL_SCRIPT_RE = re.compile(f"[{_HEBREW_SCRIPT_CHARS}{_ARABIC_SCRIPT_CHARS}]")
_ARABIC_SCRIPT_RE = re.compile(f"[{_ARABIC_SCRIPT_CHARS}]")


def _needs_rtl_processing(text):
    """True if `text` contains at least one Arabic or Hebrew script
    character -- the gate that keeps this transform from ever touching
    Latin/Cyrillic/CJK text (which must reach reportlab byte-for-byte
    unchanged, per the Cyrillic round-trip guarantee this item already
    verified -- see test_export_pdf_preserves_cyrillic_text_round_trip)."""
    return bool(text) and bool(_RTL_SCRIPT_RE.search(text))


def _reshape_and_reorder_rtl(text):
    """Transforms `text` from logical order to the visual order reportlab
    needs, for Arabic/Hebrew content only -- a no-op (returns `text`
    unchanged) for any string with no RTL script character, so this is safe
    to call on every speaker/text field unconditionally.

    Arabic reshaping (`arabic_reshaper.reshape`) only runs when an Arabic
    script character is actually present -- Hebrew has no positional
    letterforms to shape, only bidi order to fix, so reshaping Hebrew-only
    text would be pointless work with no visual effect. Bidi reordering
    (`bidi.get_display`) always runs when any RTL script character is
    present, Arabic or Hebrew, since that's the general Unicode
    Bidirectional Algorithm -- it also correctly interleaves any embedded
    LTR runs (Latin words, digits) *within* the same field, unlike the
    separate-fields trick this module uses for the timecode (see the
    module-section comment above)."""
    if not _needs_rtl_processing(text):
        return text
    import arabic_reshaper
    from bidi import get_display

    if _ARABIC_SCRIPT_RE.search(text):
        text = arabic_reshaper.reshape(text)
    return get_display(text)


def _cyrillic_font_paths():
    """Paths to the regular/bold TrueType files used to embed a
    Cyrillic-capable font into the PDF. Windows ships Arial as part of the
    OS itself (not a third-party add-on -- present on every edition that has
    a GUI at all) and its glyph set covers Cyrillic in full, unlike
    reportlab's own bundled Vera.ttf (see the module-section comment above).
    Resolved from `%SystemRoot%` rather than a hardcoded `"C:\\Windows"` so a
    non-C-drive Windows install (rare but real) still resolves correctly --
    the same reasoning already applied elsewhere in this project for
    machine-specific paths (never hardcode a location that differs
    between machines when deriving it is cheap)."""
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    fonts_dir = os.path.join(system_root, "Fonts")
    return os.path.join(fonts_dir, "arial.ttf"), os.path.join(fonts_dir, "arialbd.ttf")


def export_pdf(results, pdf_path):
    """Writes a PDF transcript from a complete in-memory result list -- same
    "one paragraph per entry" granularity and same three-part template as
    export_docx() above (gray `"[HH:MM:SS] "` timecode, bold `"<speaker>: "`,
    then plain text), reusing the same `_format_timecode_hms()` helper so
    the two exports render identical timecodes for the same entry.

    `reportlab` is imported lazily, inside this function, for the same
    reason `python-docx` is imported lazily inside export_docx(): every
    other function in this file stays importable/testable without either
    non-stdlib dependency installed.

    Cyrillic handling (the actual hard part of PDF export): reportlab's built-in
    fonts have no Cyrillic glyphs, so this function embeds a real TrueType
    font (`_cyrillic_font_paths()` above) via `pdfmetrics.registerFont()`
    before building any paragraph. This was verified empirically, not
    assumed -- a real Cyrillic string through this exact function, written
    to a real PDF, read back with `pypdf`'s text extraction, and compared
    character-for-character against the input (see
    tests/test_pdf_export.py's `test_export_pdf_preserves_cyrillic_text_round_trip`).

    Speaker/text/timecode strings are escaped via `xml.sax.saxutils.escape()`
    before being embedded in reportlab's paragraph markup: unlike
    export_docx() (python-docx runs take plain strings, no markup language
    involved), reportlab's `Paragraph()` parses its input as a small XML-like
    markup language, so an untouched transcript containing a literal `<` or
    `&` -- both plausible in real speech-to-text output, e.g. a
    mistranscribed "less than" or "and" symbol, or a hand-edited JSON --
    would otherwise either break paragraph parsing or be silently
    misinterpreted as markup instead of being rendered as that literal
    character. Confirmed empirically as part of the same round-trip test
    above, not just reasoned about.

    Malformed individual entries degrade exactly like export_docx() (missing
    `"speaker"` -> "Unknown", missing/falsy `"text"` -> "", missing/falsy
    `"start"` -> 0 via the same `_format_timecode_hms()`); an empty
    `results` list produces a valid (if content-free) PDF rather than
    raising, confirmed empirically since reportlab's `SimpleDocTemplate`
    does not document this behavior either way.

    Font files missing (a non-standard Windows install without Arial, or a
    corrupt font cache) or unreadable raise `OSError` -- the same exception
    type `_export_pdf()` in task_tab.py already catches for export_docx(),
    so both export buttons share one error-handling path in the GUI rather
    than needing a PDF-specific except clause. `reportlab`'s own font-parse
    failures (`TTFError`, not an `OSError` subclass) are caught here and
    re-raised as `OSError` for that same reason.

    Overwrites `pdf_path` unconditionally if it already exists (same
    "repeat export just replaces the file, no confirmation" contract as
    export_docx() and the TXT/SRT/VTT regeneration path).

    Speaker/text pass through strip_bidi_controls() before escape() (same
    fix and same rationale as export_docx() -- Trojan-Source defense).
    Applied before escaping since the control characters aren't
    XML-markup-relevant either way; ordering doesn't affect correctness.

    Speaker/text ALSO pass through _reshape_and_reorder_rtl() (Arabic/Hebrew
    shaping + bidi reordering, see the module-section comment above this
    function's own section) between strip_bidi_controls() and escape() --
    a no-op for any field with no RTL script character, so this never
    affects Latin/Cyrillic/CJK output. The ": " speaker separator is
    appended AFTER reshaping/reordering the speaker name itself, not before
    -- keeps that punctuation's on-screen position predictable (always
    immediately after the name) rather than left to the bidi algorithm to
    place, the same "don't let reordering touch anything outside the actual
    RTL content" principle applied to the timecode field."""
    from xml.sax.saxutils import escape

    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFError, TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    regular_path, bold_path = _cyrillic_font_paths()
    if not os.path.isfile(regular_path) or not os.path.isfile(bold_path):
        raise OSError(
            f"Cyrillic-capable font not found at {regular_path!r} / {bold_path!r} "
            "-- cannot embed a Unicode font for PDF export."
        )
    try:
        pdfmetrics.registerFont(TTFont("ScribbyPDFSans", regular_path))
        pdfmetrics.registerFont(TTFont("ScribbyPDFSans-Bold", bold_path))
    except TTFError as e:
        raise OSError(f"Could not load font for PDF export: {e}") from e

    style = ParagraphStyle(
        "ScribbyTranscriptEntry", fontName="ScribbyPDFSans", fontSize=11, leading=15, spaceAfter=8,
    )

    flowables = []
    for entry in results:
        timecode = escape(f"[{_format_timecode_hms(entry.get('start'))}] ")
        text_body = _reshape_and_reorder_rtl(strip_bidi_controls(entry.get("text") or ""))
        text = escape(text_body)
        if is_unlabelled(entry):
            speaker_markup = ""
        else:
            speaker_name = _reshape_and_reorder_rtl(strip_bidi_controls(entry.get("speaker") or "Unknown"))
            speaker = escape(f"{speaker_name}: ")
            speaker_markup = f'<font name="ScribbyPDFSans-Bold">{speaker}</font>'
        markup = (
            f'<font color="{PDF_TIMECODE_HEX}">{timecode}</font>'
            f"{speaker_markup}"
            f"{text}"
        )
        flowables.append(Paragraph(markup, style))

    document = SimpleDocTemplate(pdf_path, pagesize=A4)
    document.build(flowables)


# ---------------------------------------------------------------------------
# Speaker rename support -- everything below
# this line has no equivalent in transcribe_with_speakers.py; it's specific
# to the GUI's rename-and-regenerate workflow, not duplicated from anywhere.
# ---------------------------------------------------------------------------


def load_result_json(json_path):
    """Loads a `<name>_result.json` written by transcribe_with_speakers.py
    (a plain list of `{start, end, speaker, text, words}` dicts). Returns
    `None` -- never raises -- if `json_path` is falsy, the file doesn't
    exist, or its contents aren't valid JSON/aren't readable, so callers
    (the rename dialog) can show a clear empty state instead of crashing on
    "opened the rename UI before ever running a transcription" or "the file
    was deleted/moved after the run"."""
    if not json_path or not os.path.isfile(json_path):
        return None
    try:
        with open(json_path, "r", encoding="utf-8") as json_file:
            return json.load(json_file)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def distinct_speakers(results):
    """Distinct `entry["speaker"]` values across `results`, in first-
    appearance order (not sorted alphabetically -- "Speaker 1", "Speaker 2",
    ..., "Unknown" reads more naturally in that order than a lexicographic
    one, e.g. "Speaker 10" before "Speaker 2"). Two entries sharing the same
    original speaker label collapse to a single row in the rename form, by
    design -- renaming that one row renames every entry with that label.
    The NO_SPEAKER_LABEL marker ("") is not a speaker and never listed, so
    an unlabelled transcript has no speakers to rename."""
    seen = []
    for entry in results or []:
        speaker = entry.get("speaker")
        if speaker is not None and speaker != NO_SPEAKER_LABEL and speaker not in seen:
            seen.append(speaker)
    return seen


def apply_speaker_renames(results, renames):
    """Returns a NEW list of entries with `entry["speaker"]` remapped
    through `renames` (a dict of old label -> new label); entries whose
    speaker isn't a key in `renames` are copied through unchanged. Never
    mutates `results` or its entries in place, so a caller that still holds
    a reference to the original list (e.g. for an "undo"/comparison) isn't
    surprised by it changing underneath it."""
    if not renames:
        return list(results or [])
    return [
        {**entry, "speaker": renames.get(entry["speaker"], entry["speaker"])}
        for entry in results
    ]


def save_result_json(results, json_path):
    """Writes `results` back to `json_path`, in the same format
    transcribe_with_speakers.py's main() writes it in
    (`ensure_ascii=False, indent=2`) -- so the JSON keeps being both
    human-readable and round-trippable through load_result_json() above
    after a rename, since the JSON is the single source of truth."""
    with open(json_path, "w", encoding="utf-8") as json_file:
        json.dump(results, json_file, ensure_ascii=False, indent=2)


def regenerate_exports(results, txt_path, srt_path, vtt_path):
    """Regenerates TXT/SRT/VTT from `results` -- the whole point of Step 0
    existing: a speaker rename becomes three fast, in-memory-list-to-file
    writes, never a Whisper/pyannote re-run."""
    export_txt(results, txt_path)
    export_srt(results, srt_path)
    export_vtt(results, vtt_path)
