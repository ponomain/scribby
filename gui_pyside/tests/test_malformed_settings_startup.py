# coding: utf-8
"""Regression test for a gap store.py's own unit tests (test_store.py) can't
see: a settings.json with the *right keys* but the *wrong JSON type* for one
of them didn't crash store.load_settings() itself (its bare except only
guards total corruption), but the value passed straight through unchanged
and could crash the first consumer that assumed the schema's type --
specifically SettingsTab.__init__ -> _render_system() (system) and
SecurityTab.__init__ -> _render_security() (security_result), which call
`.get(...)` assuming dict-or-None.

This uses the *real* store.load_settings()/save_settings() (see
test_persist_no_clobber.py for why: the no_live_workers/main_window
fixtures stub store entirely and so can't exercise a real bad file), seeded
with a settings.json that is well-formed enough to skip the live
system-scan/security-check QThreads (system already known, security
checked recently) but carries a wrong-typed "security_result" -- exactly
the shape a hand-edited or partially-corrupted file could have.

Note: "Security & updates" rendering (FindingCard, the crash surface for
most of these cases) lives in security_tab.py's SecurityTab now, not
settings_tab.py's SettingsTab -- see that module's own docstring. Tests
below construct whichever of SettingsTab/SecurityTab/TaskTab actually reads
the field under test.
"""
import json
import os
import time

import pytest

import store
from security_tab import SecurityTab
from settings_tab import SettingsTab
from task_tab import TaskTab


@pytest.fixture
def isolated_settings_path(tmp_path, monkeypatch):
    settings_dir = tmp_path / "Scribby"
    settings_path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_path))
    return settings_path


def test_settings_and_security_and_task_tab_survive_wrong_typed_fields(qapp, isolated_settings_path):
    """Reproduces the exact crash found in QA: `security_result` present as
    a list instead of a dict (used to raise AttributeError('list' object
    has no attribute 'get') inside the security-rendering constructor path),
    alongside several other wrong-typed fields owned by SettingsTab/TaskTab
    in the same hand-edited file. Constructs all three tabs, mirroring
    MainWindow's real startup order, so a regression in any one of them
    would show up here."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": time.time(),  # recent -> skips live check
            "security_result": [1, 2, 3],         # wrong type: should be a dict
            "vad": "false",                       # wrong type: should be bool
            "output_dir": 123,                    # wrong type: should be str
            "beam_size": "eight",                 # wrong type: should be int
        }, f)

    settings_tab = SettingsTab(lambda: "", dark=True)  # must not raise
    security_tab = SecurityTab(lambda: "", dark=True)  # must not raise
    task_tab = TaskTab(settings_tab, security_tab, lambda: None, lambda: None, dark=True)  # must not raise

    # The wrong-typed values must have been coerced back to sane defaults,
    # not silently propagated with the wrong type/meaning.
    assert security_tab.settings["security_result"] is None
    assert settings_tab.vad_switch.isChecked() is True  # default, not bool("false")==True by luck either
    assert task_tab.output_dir_edit.text() == ""
    assert settings_tab.beam_slider.display_values[settings_tab.beam_slider.index()] == 5

    task_tab.deleteLater()
    security_tab.deleteLater()
    settings_tab.deleteLater()


def test_security_tab_survives_finding_missing_severity_and_title(qapp, isolated_settings_path):
    """A well-typed `security_result` dict (passes the top-level dict check)
    whose "findings" list contains a dict missing "severity"/"title" used to
    crash the same way: FindingCard.__init__ and _render_security() both
    indexed finding["severity"]/finding["title"] directly, raising KeyError
    from inside the security-rendering constructor path. A hand-edited
    settings.json, or one written by an older/different security_check.py
    finding schema, can plausibly have this shape."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": time.time(),
            "security_result": {"findings": [{"explanation": "no severity or title here"}]},
        }, f)

    security_tab = SecurityTab(lambda: "", dark=True)  # must not raise
    assert security_tab.settings["security_result"]["findings"] == [
        {"explanation": "no severity or title here"}]
    security_tab.deleteLater()


def test_security_tab_survives_findings_wrong_type_and_mixed_entries(qapp, isolated_settings_path):
    """"findings" itself can be the wrong JSON type entirely (a string here,
    instead of a list) -- before the store.py fix, `for f in findings` would
    iterate characters and `f.get(...)` would raise AttributeError. Covered
    by a live SecurityTab (not just store.py's own unit tests) because the
    crash actually happens in security_tab.py's rendering, not in
    load_settings() itself."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": time.time(),
            "security_result": {"findings": "not-a-list-at-all"},
        }, f)

    security_tab = SecurityTab(lambda: "", dark=True)  # must not raise
    assert security_tab.settings["security_result"]["findings"] == []
    security_tab.deleteLater()


def test_security_tab_survives_venv_gui_wrong_type(qapp, isolated_settings_path):
    """security_result["venv_gui"] is expected to be a dict (see
    security_check.py's _build_outdated_section()) but store.py's coercion
    only validates the top-level security_result/findings shape -- a
    corrupted/hand-edited venv_gui of the wrong type used to crash
    _render_security() with AttributeError on `.get("outdated_count", 0)`."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": time.time(),
            "security_result": {"findings": [], "venv_gui": ["not", "a", "dict"]},
        }, f)

    security_tab = SecurityTab(lambda: "", dark=True)  # must not raise
    security_tab.deleteLater()


def test_main_window_survives_malformed_settings_json(qapp, isolated_settings_path, monkeypatch):
    """Same scenario through the real startup path, MainWindow() itself,
    which is what actually runs when main.py's main() is invoked."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": time.time(),
            "security_result": "totally-corrupted",
            "theme": 42,  # wrong type: should be a string ("dark"/"light")
        }, f)

    from main import MainWindow
    win = MainWindow()  # must not raise
    assert win.security_tab.settings["security_result"] is None
    win.close()
    win.deleteLater()
