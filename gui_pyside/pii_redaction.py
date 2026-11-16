# coding: utf-8
"""Regex-only PII detection/redaction (feature-roadmap.md Phase C2) -- the
FIRST pass only, exactly as scoped there: a second, NER-based pass for
less-structured PII (names, addresses) is an explicitly separate, optional
future item and is NOT built here.

BUILT_IN_PATTERNS below covers phone numbers, email addresses, credit/debit
card numbers, and two narrow national-ID shapes (US SSN dash-format, RU
internal-passport series+number). Every one of these is inherently
imperfect -- see each PIIRule's own comment for its documented known
false-positive/false-negative tendencies. This module does not claim
reliable PII detection; it claims "catches the common, well-structured
shapes, on a best-effort basis" -- see feature-roadmap.md's write-up for
this item for how that was actually exercised against live output rather
than just asserted here.

User-added custom patterns (gui_pyside/pii_patterns.py, CRUD modeled on
gui_pyside/glossaries.py) are applied after the built-ins, in the order
given. This module never reads pii_patterns.py's storage directly --
callers (task_tab.py) resolve the current list of PIIPatternInfo and pass
it in, the same "resolve once, pass the resolved value through" shape
glossaries.py already established for terminology-preset text.

Nothing here mutates its input, and a custom pattern that fails to compile
(hand-edited on disk after pii_patterns.py's own save-time validation) is
skipped rather than raising -- see _compile_custom_rules()'s docstring.

qa-adversarial-findings-2026-09-14.md finding #9 (fixed 2026-09-14): Unicode
bidi-override/embedding/isolate control characters (the Trojan-Source-style
display-spoofing class) are now stripped from `text` before any pattern is
applied -- see redact_text()'s own docstring and
transcript_export.strip_bidi_controls()'s module-level comment for the
exact character set and the universal-vs-narrow scope decision.

qa-adversarial-findings-2026-09-14.md finding #2: a catastrophic-
backtracking custom pattern (e.g. `(a+)+$`) can make redact_text() hang for
minutes on even a short input, with no way to interrupt Python's C-level
`re` engine mid-match from the same process/thread once it has started. The
module-level functions above stay plain, synchronous, in-process code
(nothing here spawns a subprocess on its own) -- the bounding/timeout
happens one layer up, in the caller. `_run_as_subprocess()` at the bottom
of this file is that caller's other half: a small stdin/argv CLI contract
that gui_pyside/workers.py's RedactionWorker shells out to (as a genuine
child OS process, not just a background thread -- see that class's own
docstring for why only a real process boundary lets a timeout actually
terminate a stuck regex) so a pathological custom pattern degrades to "this
export timed out" instead of freezing the GUI thread indefinitely.
"""
import json
import re
import sys
import types
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence

from transcript_export import is_unlabelled, strip_bidi_controls


def _luhn_valid(digits: str) -> bool:
    """Standard Luhn checksum. Used only to cut down CARD_RE's false-positive
    rate (see BUILT_IN_PATTERNS' CARD rule below) -- passing Luhn is
    necessary but nowhere near sufficient to prove a number is a real,
    issued card; it only rules out digit runs that structurally can't be
    one (most non-card numbers of the same length fail it)."""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _const(label: str) -> Callable[["re.Match"], str]:
    """Wraps a fixed placeholder string as a replacement callable, used for
    every built-in rule below instead of passing the placeholder string
    straight to re.sub() as its `repl` argument -- re.sub() treats a string
    `repl` as a template where a literal backslash has special meaning
    (backreferences, `\\g<...>`); a callable's return value is always used
    verbatim. None of the fixed placeholders below contain a backslash
    today, but a custom-pattern label (see _compile_custom_rules) is
    arbitrary user text and could -- using a callable everywhere avoids the
    class of bug entirely rather than relying on "no built-in placeholder
    happens to contain a backslash" staying true."""
    return lambda _match: label


def _phone_replacement(match: "re.Match") -> str:
    digits = re.sub(r"\D", "", match.group(0))
    if 7 <= len(digits) <= 15:
        return "[PHONE]"
    return match.group(0)


def _card_replacement(match: "re.Match") -> str:
    digits = re.sub(r"\D", "", match.group(0))
    if 13 <= len(digits) <= 19 and _luhn_valid(digits):
        return "[CARD]"
    return match.group(0)


@dataclass(frozen=True)
class PIIRule:
    name: str
    pattern: "re.Pattern"
    replacement: Callable[["re.Match"], str]


# Ordered narrow-and-specific-first, broad-and-generic-last: EMAIL first
# (unambiguous shape, and its own digits must never be reinterpreted by a
# later digit-run rule), then the two fixed-shape national-ID patterns
# (SSN/PASSPORT), then the broad CARD/PHONE digit-run patterns last. This
# ordering matters -- a 9-digit "123-45-6789" SSN-shaped run falls inside
# PHONE_RE's own 7-15-digit range too, so if PHONE ran first it would
# consume (and mislabel) every SSN-shaped number before the SSN rule ever
# got a chance to match it. CARD is tried before PHONE for the same reason,
# on the overlapping 13-15-digit range (see _card_replacement's docstring
# for how the two are disambiguated there).
BUILT_IN_PATTERNS: tuple = (
    PIIRule(
        "EMAIL",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        _const("[EMAIL]"),
    ),
    # US SSN dash format only (NNN-NN-NNNN). Known FP: any other value
    # formatted identically (some invoice/case/reference numbering schemes
    # use this exact 3-2-4 dash shape) reads as an SSN to this pattern --
    # there is no way to tell them apart from shape alone. Known FN: SSNs
    # written without dashes, or non-US national IDs in a different shape,
    # are not matched -- add an org/country-specific custom pattern
    # (pii_patterns.py) for anything this doesn't cover.
    PIIRule(
        "SSN",
        re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)"),
        _const("[SSN]"),
    ),
    # RU internal-passport shape: 4-digit series + a single space + 6-digit
    # number (covers both "4503 123456" and a series written with its own
    # internal space, e.g. "45 03 123456", since the space before the
    # 6-digit block is what this pattern actually anchors on -- the first 4
    # digits are matched as one run regardless of how they're internally
    # grouped in the source text). Known FP: any other "4 digits, space, 6
    # digits" value. Known FN: passport formats from other countries, or
    # this one written with a dash or no separator at all, are not matched.
    PIIRule(
        "PASSPORT",
        re.compile(r"(?<!\d)\d{4}\s\d{6}(?!\d)"),
        _const("[PASSPORT]"),
    ),
    # Broad "grouped digit run" shape (13-19 digits total once separators
    # are stripped), narrowed by a Luhn checksum in _card_replacement so a
    # random long number (an order/invoice id, say) isn't mislabeled CARD
    # just for being long. Known FN: a card number that fails Luhn (a typo,
    # or a deliberately-fake example number that was never meant to be
    # Luhn-valid) is left unredacted by this rule -- PHONE_RE below may
    # still catch a 13-15-digit remainder instead, just under the wrong
    # label. Known FP: rare, but any 13-19-digit run that happens to pass
    # Luhn by chance (roughly 1 in 10) reads as a card even when it isn't.
    PIIRule(
        "CARD",
        re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
        _card_replacement,
    ),
    # Broad "grouped digit run" shape again, filtered to 7-15 total digits
    # (E.164's own max phone-number length) in _phone_replacement. This is
    # the weakest built-in pattern by far. Known FP: a date
    # ("2024-01-15"), a case/order number, or any other digit sequence
    # formatted with spaces/dashes/dots and landing in the 7-15-digit range
    # is indistinguishable from a phone number to a regex with no semantic
    # context -- live-verified to actually happen, see feature-roadmap.md's
    # write-up for this item. Known FN: a number using a separator outside
    # [\s.-] (e.g. a slash), or fewer than 7 / more than 15 total digits
    # once separators are stripped, is not matched -- an unformatted,
    # unbroken run of 7-15 digits IS still matched (the {1,5}-repeated
    # group happily consumes it in one pass with no separator needed).
    PIIRule(
        "PHONE",
        re.compile(r"(?<!\w)(\+?\d{1,3}[\s.\-]?)?(\(?\d{2,4}\)?[\s.\-]?){1,5}\d{2,4}(?!\w)"),
        _phone_replacement,
    ),
)


def _compile_custom_rules(custom_patterns: Optional[Sequence]) -> List[PIIRule]:
    """Compiles each custom PIIPatternInfo (id, label, pattern) into a
    PIIRule, skipping -- never raising on -- any pattern that fails to
    compile. pii_patterns.py already validates a pattern compiles at save
    time, but a pattern file could still be hand-edited on disk into
    something broken between save and export; an export must never crash
    because of one bad saved pattern, the same tolerance
    glossaries.list_glossaries() already applies to a corrupted preset
    file. The placeholder label is the user's own label, upper-cased and
    bracketed (e.g. "Case number" -> "[CASE NUMBER]") for the same
    "informative, not generic" reason the built-in labels are per-type
    rather than one shared "[REDACTED]"."""
    rules = []
    for info in custom_patterns or []:
        try:
            compiled = re.compile(info.pattern)
        except re.error:
            continue
        label = f"[{(info.label or 'CUSTOM').strip().upper()}]"
        rules.append(PIIRule(info.label, compiled, _const(label)))
    return rules


def redact_text(text: str, custom_patterns: Optional[Sequence] = None) -> str:
    """Applies every built-in rule (BUILT_IN_PATTERNS, in order) then every
    valid custom rule (in the order given) to `text`, returning a NEW
    string -- never mutates the input. A rule whose pattern matches nothing
    is simply a no-op; nothing here raises on ordinary input, including an
    empty/None `text` (returns "" for either).

    qa-adversarial-findings-2026-09-14.md Finding 9: `text` is first run
    through transcript_export.strip_bidi_controls() (imported from this
    module's sibling, see that function's module-level comment for the
    exact character set/rationale/RTL-safety guarantee) before any PII
    pattern is applied. Stripped first, not last: a Unicode bidi-override
    control character (e.g. U+202E) wrapped around PII-shaped digits does
    NOT prevent those digits from being detected either way (neither
    BUILT_IN_PATTERNS' `\\d`/lookaround patterns nor a typical custom
    pattern treat a bidi control character as part of a digit run), so
    stripping first vs. last makes no difference to detection -- but
    stripping first means the redacted `[SSN]`-style placeholder never gets
    sandwiched between leftover override characters in the output, which is
    exactly the spoofing shape QA found."""
    if not text:
        return text or ""
    result = strip_bidi_controls(text)
    for rule in (*BUILT_IN_PATTERNS, *_compile_custom_rules(custom_patterns)):
        result = rule.pattern.sub(rule.replacement, result)
    return result


def redact_results(results, custom_patterns: Optional[Sequence] = None) -> list:
    """Returns a NEW list of entries with entry["text"] replaced by its
    redacted form -- same "copy, never mutate" contract as
    transcript_export.apply_speaker_renames(). Every other key
    (start/end/speaker/words/...) is copied through unchanged; a missing/
    falsy "text" becomes "" rather than raising, same degradation
    convention as transcript_export.export_docx()'s malformed-entry
    handling."""
    return [
        {**entry, "text": redact_text(entry.get("text") or "", custom_patterns)}
        for entry in results or []
    ]


def export_redacted_txt(results, txt_path, custom_patterns: Optional[Sequence] = None) -> None:
    """Writes a single redacted plain-text file -- same "<speaker>: <text>"
    per-line shape as transcript_export.export_txt(), the only format this
    iteration covers (feature-roadmap.md C2 scopes the redacted export to
    one plain-text file, mirroring the single-button/single-file simplicity
    of the existing "Export as DOCX"/"Export as PDF" buttons rather than
    redacting every existing format). Malformed entries degrade the same
    way export_docx() does: a missing "speaker" becomes "Unknown", a
    missing/falsy "text" becomes "". Overwrites `txt_path` unconditionally
    if it already exists -- same "repeat export just replaces the file, no
    confirmation" contract every other export in this project already
    has."""
    redacted = redact_results(results, custom_patterns)
    with open(txt_path, "w", encoding="utf-8") as txt_file:
        for entry in redacted:
            text = entry.get("text") or ""
            if is_unlabelled(entry):
                # Single-speaker transcript: no "<speaker>: " prefix, same
                # as export_txt() (transcript_export.NO_SPEAKER_LABEL).
                txt_file.write(f"{text}\n")
                continue
            speaker = entry.get("speaker") or "Unknown"
            txt_file.write(f"{speaker}: {text}\n")


def _run_as_subprocess(argv: List[str]) -> int:
    """Entry point for `python pii_redaction.py <output_txt_path>`, used only
    by gui_pyside/workers.py's RedactionWorker (see this module's docstring)
    -- not meant to be run directly by a user. Reads
    {"results": [{"speaker": ..., "text": ...}, ...], "custom_patterns":
    [{"id": ..., "label": ..., "pattern": ...}, ...]} as JSON on stdin
    (piped, never written to a temp file -- this can be a real transcript,
    so it never touches disk an extra time on its way into this process)
    and calls export_redacted_txt() with it. Returns 0 on success, 1 on any
    exception (message on stderr for the parent process's finished_error
    signal to surface), 2 on a usage error.

    Deliberately does NOT import pii_patterns.PIIPatternInfo -- this module
    already documents that it never reads pii_patterns.py's storage layer
    directly (callers resolve and pass the data in); duck-typing the two
    fields _compile_custom_rules() actually reads (.label, .pattern) via
    types.SimpleNamespace keeps that same boundary intact for the
    subprocess path instead of adding a new cross-module import."""
    if len(argv) != 1:
        print("usage: pii_redaction.py <output_txt_path> (reads JSON on stdin)", file=sys.stderr)
        return 2
    output_path = argv[0]
    try:
        payload = json.loads(sys.stdin.read())
        results = payload.get("results") or []
        custom = [
            types.SimpleNamespace(id=p.get("id"), label=p.get("label"), pattern=p.get("pattern"))
            for p in payload.get("custom_patterns") or []
        ]
        export_redacted_txt(results, output_path, custom)
    except Exception as e:  # noqa: BLE001 -- last-resort net for a subprocess entry point
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_run_as_subprocess(sys.argv[1:]))
