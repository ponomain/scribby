# coding: utf-8
"""Pure-Python tests for gui_pyside/pii_patterns.py -- no Qt involved.
pii_patterns.PII_PATTERNS_DIR is a module global read at call time (not
captured in a default argument), exactly like gui_pyside/glossaries.py's
GLOSSARIES_DIR -- every test here monkeypatches it to a tmp_path location
so nothing ever touches the real %APPDATA%/Scribby/pii_patterns/.
"""
import json
import os

import pytest

import pii_patterns


@pytest.fixture(autouse=True)
def isolated_pii_patterns_dir(tmp_path, monkeypatch):
    path = tmp_path / "pii_patterns"
    monkeypatch.setattr(pii_patterns, "PII_PATTERNS_DIR", str(path))
    return path


# ---------------------------------------------------------------- list_patterns (no seeding)

def test_list_patterns_returns_empty_list_when_directory_does_not_exist(isolated_pii_patterns_dir):
    assert not os.path.isdir(isolated_pii_patterns_dir)
    assert pii_patterns.list_patterns() == []


def test_list_patterns_is_sorted_by_label_case_insensitively(isolated_pii_patterns_dir):
    pii_patterns.create_pattern("case number", r"CASE-\d+")
    pii_patterns.create_pattern("Patient ID", r"PT-\d{6}")

    result = pii_patterns.list_patterns()

    assert [info.label for info in result] == ["case number", "Patient ID"]


def test_list_patterns_skips_a_corrupt_json_file_without_raising(isolated_pii_patterns_dir):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    os.makedirs(isolated_pii_patterns_dir, exist_ok=True)
    (isolated_pii_patterns_dir / "broken.json").write_text("{not valid json", encoding="utf-8")

    result = pii_patterns.list_patterns()

    assert [info.label for info in result] == ["Case number"]


def test_list_patterns_skips_a_json_file_missing_expected_keys(isolated_pii_patterns_dir):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    (isolated_pii_patterns_dir / "malformed.json").write_text(
        json.dumps({"unexpected": "shape"}), encoding="utf-8")

    result = pii_patterns.list_patterns()

    assert [info.label for info in result] == ["Case number"]


def test_list_patterns_skips_a_file_with_non_string_label_without_raising(isolated_pii_patterns_dir):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    os.makedirs(isolated_pii_patterns_dir, exist_ok=True)
    (isolated_pii_patterns_dir / "bad-label.json").write_text(
        json.dumps({"label": 42, "pattern": r"\d+"}), encoding="utf-8")

    result = pii_patterns.list_patterns()  # must not raise

    assert [info.label for info in result] == ["Case number"]


def test_list_patterns_skips_a_file_whose_pattern_no_longer_compiles(isolated_pii_patterns_dir):
    # A pattern hand-edited on disk into something broken between save and
    # a later export/list call -- pii_patterns.py's own save-time
    # validation (create_pattern/update_pattern) can't protect against
    # that, so list_patterns() itself must tolerate it.
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    os.makedirs(isolated_pii_patterns_dir, exist_ok=True)
    (isolated_pii_patterns_dir / "bad-regex.json").write_text(
        json.dumps({"label": "Broken", "pattern": "(unclosed"}), encoding="utf-8")

    result = pii_patterns.list_patterns()  # must not raise

    assert [info.label for info in result] == ["Case number"]


# ---------------------------------------------------------------- create_pattern

def test_create_pattern_writes_file_and_returns_info(isolated_pii_patterns_dir):
    info = pii_patterns.create_pattern("Case number", r"CASE-\d+")

    assert info.label == "Case number"
    assert info.pattern == r"CASE-\d+"
    assert [p.id for p in pii_patterns.list_patterns()] == [info.id]


def test_create_pattern_rejects_empty_label(isolated_pii_patterns_dir):
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.create_pattern("   ", r"\d+")


def test_create_pattern_rejects_empty_pattern(isolated_pii_patterns_dir):
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.create_pattern("Case number", "   ")


def test_create_pattern_rejects_pattern_that_does_not_compile(isolated_pii_patterns_dir):
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.create_pattern("Broken", "(unclosed")
    assert pii_patterns.list_patterns() == []


def test_create_pattern_rejects_duplicate_label_case_insensitively(isolated_pii_patterns_dir):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")

    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.create_pattern("case number", r"OTHER-\d+")


def test_create_pattern_slugifies_label_into_id(isolated_pii_patterns_dir):
    info = pii_patterns.create_pattern("Case Number!", r"CASE-\d+")
    assert info.id == "case-number"


def test_create_pattern_disambiguates_id_when_labels_differ_but_slug_collides(isolated_pii_patterns_dir):
    first = pii_patterns.create_pattern("Case!", r"A-\d+")
    second = pii_patterns.create_pattern("Case?", r"B-\d+")  # different label, same slug "case"

    assert first.id == "case"
    assert second.id == "case-2"


# ---------------------------------------------------------------- update_pattern

def test_update_pattern_changes_label_and_pattern_keeps_id(isolated_pii_patterns_dir):
    info = pii_patterns.create_pattern("Case number", r"CASE-\d+")

    updated = pii_patterns.update_pattern(info.id, "Case ID", r"CID-\d+")

    assert updated.id == info.id
    assert updated.label == "Case ID"
    assert updated.pattern == r"CID-\d+"


def test_update_pattern_rejects_pattern_that_does_not_compile(isolated_pii_patterns_dir):
    info = pii_patterns.create_pattern("Case number", r"CASE-\d+")
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.update_pattern(info.id, "Case number", "(unclosed")
    # Original value untouched.
    assert pii_patterns.list_patterns()[0].pattern == r"CASE-\d+"


def test_update_pattern_rejects_renaming_to_another_patterns_label(isolated_pii_patterns_dir):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    info = pii_patterns.create_pattern("Patient ID", r"PT-\d+")

    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.update_pattern(info.id, "Case number", r"PT-\d+")


def test_update_pattern_unknown_id_raises(isolated_pii_patterns_dir):
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.update_pattern("does-not-exist", "Label", r"\d+")


# ---------------------------------------------------------------- delete_pattern

def test_delete_pattern_removes_file(isolated_pii_patterns_dir):
    info = pii_patterns.create_pattern("Case number", r"CASE-\d+")
    pii_patterns.delete_pattern(info.id)
    assert pii_patterns.list_patterns() == []


def test_delete_pattern_is_idempotent_for_unknown_id(isolated_pii_patterns_dir):
    pii_patterns.delete_pattern("does-not-exist")  # must not raise


# ---------------------------------------------------------------- QA 2026-09-14 finding #2: complexity screen

@pytest.mark.parametrize("pattern", [
    r"(a+)+$",       # the exact pattern from the finding's live repro
    r"(\d*)*",
    r"(\w+)+end",
    r"([a-z]+)+",    # nested char-class quantifier shape too
])
def test_create_pattern_rejects_a_nested_quantifier_shape(isolated_pii_patterns_dir, pattern):
    """Regression test for qa-adversarial-findings-2026-09-14.md finding #2's
    defense-in-depth layer (NOT the primary fix -- see
    gui_pyside/workers.py's RedactionWorker for that): a pattern shaped like
    the classic catastrophic-backtracking examples must be rejected at
    save time, before it can ever reach redact_text()."""
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.create_pattern("Evil", pattern)
    assert pii_patterns.list_patterns() == []


def test_update_pattern_rejects_a_nested_quantifier_shape(isolated_pii_patterns_dir):
    info = pii_patterns.create_pattern("Case number", r"CASE-\d+")
    with pytest.raises(pii_patterns.PIIPatternError):
        pii_patterns.update_pattern(info.id, "Case number", r"(a+)+$")
    # Original value untouched.
    assert pii_patterns.list_patterns()[0].pattern == r"CASE-\d+"


@pytest.mark.parametrize("pattern", [
    r"CASE-\d+",
    r"PT-\d{6}",
    r"[A-Z]{2}\d{4,10}",     # a quantified char class with no nested group -- must NOT be flagged
    r"(CASE|PATIENT)-\d+",   # alternation inside a group, but the group itself isn't quantified
])
def test_create_pattern_accepts_ordinary_patterns_the_heuristic_must_not_flag(
    isolated_pii_patterns_dir, pattern,
):
    """Guards the heuristic's own false-positive rate on shapes this
    project's own built-in/example custom patterns already use -- a
    defense-in-depth check that rejects legitimate everyday patterns would
    just be a different kind of bug."""
    info = pii_patterns.create_pattern("Some label", pattern)
    assert info.pattern == pattern
