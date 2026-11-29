# coding: utf-8
"""Regression test for a gap store.py's own unit tests (test_store.py) can't
see: a settings.json with the *right keys* but the *wrong JSON type* for one
of them didn't crash store.load_settings() itself (its bare except only
guards total corruption), but the value passed straight through unchanged
and could crash the first consumer that assumed the schema's type --
e.g. SettingsTab.__init__ -> _render_system() (system), which calls
`.get(...)` assuming dict-or-None.

This uses the *real* store.load_settings()/save_settings() (see
test_persist_no_clobber.py for why: the no_live_workers/main_window
fixtures stub store entirely and so can't exercise a real bad file), seeded
with a settings.json that is well-formed enough to skip the live
system-scan QThread (system already known) but carries wrong-typed fields
-- exactly the shape a hand-edited or partially-corrupted file could have.

The files also carry the keys of the removed security check
("security_last_check"/"security_result"/"security_offline", in
deliberately broken shapes): a settings.json from an older Scribby must
still load, and those keys are simply ignored.
"""
import json
import os

import pytest

import store
from settings_tab import SettingsTab
from task_tab import TaskTab


@pytest.fixture
def isolated_settings_path(tmp_path, monkeypatch):
    settings_dir = tmp_path / "Scribby"
    settings_path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_path))
    # TaskTab/SettingsTab construction also seeds the preset glossaries (and
    # reads voice profiles / PII patterns): keep those in tmp_path too, as
    # no_live_workers does -- this test once seeded android.json/java.json
    # into the app-data glossaries folder (QA, 2026-11-29).
    import glossaries
    import pii_patterns
    import speaker_profiles

    monkeypatch.setattr(glossaries, "GLOSSARIES_DIR", str(tmp_path / "glossaries"))
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(tmp_path / "speaker_profiles"))
    monkeypatch.setattr(pii_patterns, "PII_PATTERNS_DIR", str(tmp_path / "pii_patterns"))
    return settings_path


def test_settings_and_task_tab_survive_wrong_typed_fields(qapp, isolated_settings_path):
    """Several wrong-typed fields owned by SettingsTab/TaskTab in the same
    hand-edited file (the original QA crash was a list-typed
    `security_result`, a key of the since-removed security check -- kept in
    the file as legacy junk). Constructs both tabs, mirroring MainWindow's
    real startup order, so a regression in either would show up here."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": "yesterday",   # legacy key, ignored
            "security_result": [1, 2, 3],         # legacy key, ignored
            "vad": "false",                       # wrong type: should be bool
            "output_dir": 123,                    # wrong type: should be str
            "beam_size": "eight",                 # wrong type: should be int
        }, f)

    settings_tab = SettingsTab(lambda: "", dark=True)  # must not raise
    task_tab = TaskTab(settings_tab, lambda: None, dark=True)  # must not raise

    # The wrong-typed values must have been coerced back to sane defaults,
    # not silently propagated with the wrong type/meaning.
    assert "security_result" not in settings_tab.settings
    assert "security_last_check" not in settings_tab.settings
    assert settings_tab.vad_switch.isChecked() is True  # default, not bool("false")==True by luck either
    assert task_tab.output_dir_edit.text() == ""
    assert settings_tab.beam_slider.display_values[settings_tab.beam_slider.index()] == 5

    task_tab.deleteLater()
    settings_tab.deleteLater()


def test_main_window_survives_malformed_settings_json(qapp, isolated_settings_path, monkeypatch):
    """Same scenario through the real startup path, MainWindow() itself,
    which is what actually runs when main.py's main() is invoked."""
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump({
            "first_run_done": True,
            "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                       "cpu": "Fake CPU (test double)", "gpu": None},
            "security_last_check": None,              # legacy key, ignored
            "security_result": "totally-corrupted",   # legacy key, ignored
            "security_offline": "yes",                # legacy key, ignored
            "theme": 42,  # wrong type: should be a string ("dark"/"light")
        }, f)

    from main import MainWindow
    win = MainWindow()  # must not raise
    assert not any(k.startswith("security_") for k in win.settings_tab.settings)
    assert win.dark is True  # theme 42 coerced back to the "dark" default
    win.close()
    win.deleteLater()
