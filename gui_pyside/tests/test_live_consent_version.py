# coding: utf-8
"""The Live consent wording is versioned (task_tab.LIVE_CONSENT_VERSION,
persisted as settings.json "live_consent_version"): a user who acknowledged
an older wording sees the dialog again, once. That only works if the version
is bumped whenever the English text changes -- this test makes forgetting it
a red build.

How it works: the English SOURCE strings of the consent dialog (every literal
self.tr("...") in TaskTab._live_consent_title()/_live_consent_text(), read
from task_tab.py with ast, i.e. exactly what lupdate extracts) are hashed and
compared with the hash pinned for the current version below.
"""
import ast
import hashlib
import os

import task_tab

TASK_TAB_PY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "task_tab.py")
CONSENT_METHODS = ("_live_consent_title", "_live_consent_text")

# version -> sha256 of the consent source strings. Add a line, never edit one.
PINNED_CONSENT_HASHES = {
    2: "b9c154af88e8db46424b9a7a29ab669dcfabebac4b7470e52e468b41f2223c09",  # 2026-11-07 rewrite
    3: "52fed82448c6c8b74041f257ab49461faa5137d7c49e376b2f02b42024978eea",  # 2026-11-22: security check removed
    4: "d8ebd5723b4329bc0f7c8cdb3e1e6cdea04563b3d4dfabd9061c1753be8547f5",  # 2026-12-13: update check named
}


def consent_source_strings():
    tree = ast.parse(open(TASK_TAB_PY, encoding="utf-8").read())
    (cls,) = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "TaskTab"]
    strings = []
    for method in (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in CONSENT_METHODS):
        for node in ast.walk(method):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "tr"
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                strings.append(node.args[0].value)
    return strings


def consent_hash():
    return hashlib.sha256("\x00".join(consent_source_strings()).encode("utf-8")).hexdigest()


def test_the_consent_strings_are_found():
    strings = consent_source_strings()
    assert len(strings) == 4  # title + three body paragraphs
    assert all(s.strip() for s in strings)


def test_changing_the_consent_text_requires_a_new_version():
    version = task_tab.LIVE_CONSENT_VERSION
    actual = consent_hash()
    pinned = PINNED_CONSENT_HASHES.get(version)
    assert pinned == actual, (
        "The Live consent text (TaskTab._live_consent_title()/_live_consent_text()) does not "
        f"match the wording pinned for LIVE_CONSENT_VERSION = {version}.\n"
        "If you changed the English consent text on purpose:\n"
        f"  1. bump LIVE_CONSENT_VERSION in task_tab.py to {max(PINNED_CONSENT_HASHES) + 1} -- users who "
        "acknowledged the old wording then see the new one once;\n"
        f"  2. add  {max(PINNED_CONSENT_HASHES) + 1}: \"{actual}\",  to PINNED_CONSENT_HASHES in this file "
        "(never edit an existing line);\n"
        "  3. re-translate the changed messages in all 8 non-en catalogs (draft legal wording).\n"
        "If you did NOT mean to change it, undo the edit to those tr() strings.")


def test_network_promise_names_every_host_the_app_contacts():
    # The consent text promises where Scribby goes online; update_check.py
    # (api.github.com) made the huggingface.co-only promise false.
    text = " ".join(consent_source_strings())
    assert "huggingface.co" in text
    assert "api.github.com" in text


def test_versions_only_ever_go_up():
    assert task_tab.LIVE_CONSENT_VERSION == max(PINNED_CONSENT_HASHES)
    assert len(set(PINNED_CONSENT_HASHES.values())) == len(PINNED_CONSENT_HASHES)
