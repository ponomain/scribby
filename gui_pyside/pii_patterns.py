# coding: utf-8
"""Storage and CRUD for user-managed custom PII redaction patterns --
one JSON file per pattern under
%APPDATA%\\Scribby\\pii_patterns\\<id>.json, shape {"label": ..., "pattern": ...}.

Modeled directly on gui_pyside/glossaries.py's shape (same directory-under-
%APPDATA%\\Scribby\\ convention, same atomic-write-via-tempfile-and-
os.replace() pattern, same list/create/update/delete surface) rather than
inventing a new storage design -- see that module's own docstring for the
rationale behind each of those choices, not repeated here.

Two differences from glossaries.py, both because the data itself is
different:
1. No default patterns are seeded here. The built-in PII detectors
   (phone/email/card/SSN/passport-shaped) are Python code in
   gui_pyside/pii_redaction.py, not user-editable/deletable JSON files --
   this module only ever holds patterns a user explicitly added ("Case
   number", "Patient ID", ...). An empty PII_PATTERNS_DIR is the normal
   starting state, not something to seed away.
2. create_pattern()/update_pattern() additionally validate that `pattern`
   compiles as a regex (`re.compile()`) before writing anything to disk --
   glossaries.py's `text` field is free-form prose with no such structural
   constraint, but a custom PII pattern that doesn't compile would silently
   never match anything (or crash the redaction pass, see
   pii_redaction.py's own tolerance for that) if it were allowed to save.
   They also reject a pattern that _looks_like_catastrophic_backtracking()
   (see that function's own docstring) as a defense-in-depth courtesy --
   NOT the primary ReDoS fix, which is gui_pyside/workers.py's RedactionWorker
   running redaction
   in a subprocess with a hard timeout. This save-time check is a narrow,
   bypassable heuristic on top of that, not a replacement for it.

PII_PATTERNS_DIR is a module-level global, read at call time (not captured
in a default argument) -- same testability reasoning as
gui_pyside/store.py's SETTINGS_DIR and glossaries.py's GLOSSARIES_DIR, so
tests can point it at a tmp_path via
monkeypatch.setattr(pii_patterns, "PII_PATTERNS_DIR", ...) without touching
the real user profile.
"""
import json
import os
import re
import tempfile
from dataclasses import dataclass
from typing import List

from PySide6.QtCore import QCoreApplication

PII_PATTERNS_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Scribby", "pii_patterns")

# ReDoS guard (QA, 2026-09-14), defense-in-depth layer
# (NOT the primary fix -- that's RedactionWorker's subprocess timeout, see
# gui_pyside/workers.py). General ReDoS detection is famously unsolved (it's
# equivalent to reasoning about arbitrary regex-engine backtracking
# behavior); this is a narrow, easily-bypassed heuristic that only catches
# the single most common shape a user is likely to paste in by accident or
# copy from an untrusted example: a quantified group ((...)+ or (...)*)
# whose own inner content is itself quantified, e.g. `(a+)+`, `(\d*)*`,
# `(\w+)+$` -- the textbook catastrophic-backtracking pattern. It does NOT
# catch alternation-based blowups (e.g. `(a|a)+`), cross-group blowups, or
# anything hidden behind a character class/lookaround. Rejecting a pattern
# here is a courtesy that catches an honest mistake early at save time; it
# is not a security boundary on its own -- the timeout in RedactionWorker is
# what actually bounds the worst case regardless of what slips past this.
_NESTED_QUANTIFIER_GROUP_RE = re.compile(r"\(([^()]*)\)\s*[+*]")
_INNER_QUANTIFIER_RE = re.compile(r"[+*]|\{\s*\d*\s*,")


def _looks_like_catastrophic_backtracking(pattern: str) -> bool:
    """True if `pattern` contains a parenthesized group that is itself
    repeated (`(...)+` / `(...)*`) and whose own inner content contains
    another quantifier (`+`, `*`, or an open-ended `{n,}` repeat) -- the
    shape behind classic examples like `(a+)+` and `(\\d*)*`. See this
    module's block comment above for what this heuristic does and does not
    catch."""
    for match in _NESTED_QUANTIFIER_GROUP_RE.finditer(pattern):
        if _INNER_QUANTIFIER_RE.search(match.group(1)):
            return True
    return False


class PIIPatternError(Exception):
    """Validation, regex-compile, or name-collision error raised by
    create_pattern()/update_pattern() -- callers (PIIPatternEditDialog)
    catch this and show str(e) directly to the user. The message is already
    in the UI language (QCoreApplication.translate, context "PIIPatterns"),
    English source."""


@dataclass(frozen=True)
class PIIPatternInfo:
    id: str
    label: str
    pattern: str


def _path(pattern_id: str) -> str:
    return os.path.join(PII_PATTERNS_DIR, f"{pattern_id}.json")


def _write(pattern_id: str, label: str, pattern: str) -> None:
    # Same atomic-write contract as glossaries.py's _write() / store.py's
    # save_settings(): write to a sibling temp file, os.replace() over the
    # real path, so a reader (list_patterns() called from a second copy of
    # this GUI, or this GUI's own next call) never observes a
    # truncated/unparseable file mid-write.
    os.makedirs(PII_PATTERNS_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        dir=PII_PATTERNS_DIR, prefix=f".{pattern_id}-", suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"label": label, "pattern": pattern}, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, _path(pattern_id))
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise


def _slugify(label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", label.strip().lower()).strip("-")
    return slug or "pattern"


def _unique_id(base_id: str) -> str:
    candidate = base_id
    n = 2
    while os.path.exists(_path(candidate)):
        candidate = f"{base_id}-{n}"
        n += 1
    return candidate


def list_patterns() -> List[PIIPatternInfo]:
    """Scans PII_PATTERNS_DIR, sorted by label (case-insensitive). A file
    that fails to parse as the expected {"label", "pattern"} JSON shape, or
    whose "pattern" no longer compiles as a regex (hand-edited on disk
    between saves), is skipped rather than raising -- same tolerance
    glossaries.list_glossaries() applies, so one corrupted/broken pattern
    can't make every other pattern (or the Settings screen itself) blow up.
    Does NOT seed anything -- an empty/missing directory just returns []."""
    if not os.path.isdir(PII_PATTERNS_DIR):
        return []
    result = []
    for fname in os.listdir(PII_PATTERNS_DIR):
        if not fname.endswith(".json"):
            continue
        pattern_id = fname[:-len(".json")]
        try:
            with open(os.path.join(PII_PATTERNS_DIR, fname), "r", encoding="utf-8") as f:
                data = json.load(f)
            label = data["label"]
            pattern = data["pattern"]
            if not isinstance(label, str) or not isinstance(pattern, str):
                raise TypeError(f"{fname!r} has a non-string label/pattern")
            re.compile(pattern)
        except (OSError, ValueError, KeyError, TypeError, re.error):
            continue
        result.append(PIIPatternInfo(id=pattern_id, label=label, pattern=pattern))
    result.sort(key=lambda info: info.label.lower())
    return result


def create_pattern(label: str, pattern: str) -> PIIPatternInfo:
    label = label.strip()
    pattern = pattern.strip()
    if not label or not pattern:
        #: Shown in the custom PII pattern edit dialog when Save is pressed with
        #: an empty label or an empty pattern.
        raise PIIPatternError(QCoreApplication.translate("PIIPatterns", "Label and pattern can't be empty."))
    try:
        re.compile(pattern)
    except re.error as e:
        #: Custom PII pattern edit dialog. {error} is Python's own (English) regex
        #: error, e.g. "missing ), unterminated subpattern at position 3".
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns", "Not a valid regular expression: {error}").format(error=e)) from e
    if _looks_like_catastrophic_backtracking(pattern):
        #: Custom PII pattern edit dialog. "(x+)+" is regex syntax: keep it as is.
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns",
            "This pattern contains a repeated group that is itself repeated "
            "internally (e.g. \"(x+)+\"), a shape known to cause catastrophic "
            "slowdown on certain input. Rewrite it without nesting a "
            "quantifier inside a repeated group."
        ))
    existing_labels = {info.label.lower() for info in list_patterns()}
    if label.lower() in existing_labels:
        #: Custom PII pattern edit dialog. {label} is the label the user typed.
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns", 'A pattern labeled "{label}" already exists.').format(label=label))
    pattern_id = _unique_id(_slugify(label))
    _write(pattern_id, label, pattern)
    return PIIPatternInfo(id=pattern_id, label=label, pattern=pattern)


def update_pattern(pattern_id: str, label: str, pattern: str) -> PIIPatternInfo:
    label = label.strip()
    pattern = pattern.strip()
    if not label or not pattern:
        #: Shown in the custom PII pattern edit dialog when Save is pressed with
        #: an empty label or an empty pattern.
        raise PIIPatternError(QCoreApplication.translate("PIIPatterns", "Label and pattern can't be empty."))
    try:
        re.compile(pattern)
    except re.error as e:
        #: Custom PII pattern edit dialog. {error} is Python's own (English) regex
        #: error, e.g. "missing ), unterminated subpattern at position 3".
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns", "Not a valid regular expression: {error}").format(error=e)) from e
    if _looks_like_catastrophic_backtracking(pattern):
        #: Custom PII pattern edit dialog. "(x+)+" is regex syntax: keep it as is.
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns",
            "This pattern contains a repeated group that is itself repeated "
            "internally (e.g. \"(x+)+\"), a shape known to cause catastrophic "
            "slowdown on certain input. Rewrite it without nesting a "
            "quantifier inside a repeated group."
        ))
    if not os.path.isfile(_path(pattern_id)):
        #: Custom PII pattern edit dialog: the pattern was deleted (e.g. in another
        #: Scribby window) while it was being edited. {pattern_id} is its file id.
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns", 'Pattern "{pattern_id}" no longer exists.').format(pattern_id=pattern_id))
    existing_labels = {info.label.lower() for info in list_patterns() if info.id != pattern_id}
    if label.lower() in existing_labels:
        #: Custom PII pattern edit dialog. {label} is the label the user typed.
        raise PIIPatternError(QCoreApplication.translate(
            "PIIPatterns", 'A pattern labeled "{label}" already exists.').format(label=label))
    _write(pattern_id, label, pattern)
    return PIIPatternInfo(id=pattern_id, label=label, pattern=pattern)


def delete_pattern(pattern_id: str) -> None:
    try:
        os.remove(_path(pattern_id))
    except FileNotFoundError:
        pass
