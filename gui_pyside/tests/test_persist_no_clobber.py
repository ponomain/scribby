# coding: utf-8
"""Regression test for a real settings.json race: TaskTab, SettingsTab and
SecurityTab each persist independently and are expected to only ever *set*
the keys they own (see TaskTab._persist()'s comment, and SettingsTab's/
SecurityTab's own copies of it). Before this fix, SettingsTab._persist()
wrote back `self.settings` -- a dict cached once in __init__ and only ever
updated in memory -- instead of reading the file fresh first. So if TaskTab
wrote a change (e.g. output_dir) and then SettingsTab persisted anything
afterwards (e.g. toggling VAD), SettingsTab's write would silently clobber
TaskTab's change with the stale value it had cached at construction time.
SecurityTab was split out of SettingsTab later (see security_tab.py's own
docstring) as a third independent owner of exactly two keys
(security_last_check/security_result) and is exposed to the exact same
class of race, covered below alongside the original TaskTab/SettingsTab
pair.

Unlike test_store.py (which isolates store.py in total ignorance of the
GUI) and conftest's `no_live_workers`/`main_window` fixtures (which stub
store.load_settings/save_settings to fixed, non-persisting fakes -- so they
can't reproduce a real read-modify-write race), this file uses the *real*
store.load_settings()/save_settings() pointed at a tmp_path settings.json,
so an actual clobber shows up as a real round-trip failure.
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
    """Same technique as test_store.py's fixture of the same name --
    real store.load_settings()/save_settings(), just pointed at a tmp_path
    file instead of the real %APPDATA%/Scribby/settings.json."""
    settings_dir = tmp_path / "Scribby"
    settings_path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_path))
    return settings_path


@pytest.fixture
def seeded_settings(isolated_settings_path):
    """Seeds a settings.json that looks "fresh" to SettingsTab.__init__ (a
    system scan already ran, security was checked recently) so constructing
    SettingsTab in this test doesn't kick off a real subprocess-backed
    QThread -- same reasoning as conftest.make_fake_settings(), just written
    through the real store so load_settings()/save_settings() round-trip for
    real."""
    settings = dict(store.DEFAULT_SETTINGS)
    settings.update({
        "first_run_done": True,
        "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                    "cpu": "Fake CPU (test double)", "gpu": None},
        "security_last_check": time.time(),
        "security_result": {"findings": [], "outdated_count": 0},
    })
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump(settings, f)
    return settings


def test_settings_tab_persist_does_not_clobber_task_tab_write(qapp, seeded_settings):
    settings_tab = SettingsTab(lambda: "", dark=True)
    security_tab = SecurityTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, security_tab, lambda: None, lambda: None, dark=True)

    # TaskTab writes a field it owns (output_dir) to the real file.
    task_tab.output_dir_edit.setText(r"C:\race\output")
    assert store.load_settings()["output_dir"] == r"C:\race\output"

    # SettingsTab now persists a change to a field *it* owns (VAD). Before
    # the fix this write went out as `self.settings` -- captured at
    # construction time, before TaskTab's output_dir change existed -- and
    # silently reset output_dir back to "" on disk.
    settings_tab.vad_switch.setChecked(not settings_tab.vad_switch.isChecked(), emit=True)

    on_disk = store.load_settings()
    assert on_disk["output_dir"] == r"C:\race\output", (
        "SettingsTab._persist() clobbered TaskTab's output_dir with a stale "
        "in-memory copy"
    )
    assert on_disk["vad"] == settings_tab.vad_switch.isChecked()

    task_tab.deleteLater()
    security_tab.deleteLater()
    settings_tab.deleteLater()


def test_task_tab_persist_does_not_clobber_settings_tab_write(qapp, seeded_settings):
    settings_tab = SettingsTab(lambda: "", dark=True)
    security_tab = SecurityTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, security_tab, lambda: None, lambda: None, dark=True)

    # SettingsTab writes a field it owns (model) to the real file.
    settings_tab.model_slider.set_by_value("large-v3")
    settings_tab._on_param_change()
    assert store.load_settings()["model"] == "large-v3"

    # TaskTab now persists a change to a field it owns (speaker_mode/speakers).
    task_tab.speakers_control.segment.setCurrent("exact", emit=True)

    on_disk = store.load_settings()
    assert on_disk["model"] == "large-v3", (
        "TaskTab._persist() clobbered SettingsTab's model change with a "
        "stale in-memory copy"
    )
    assert on_disk["speaker_mode"] == "exact"

    task_tab.deleteLater()
    security_tab.deleteLater()
    settings_tab.deleteLater()


def test_security_tab_persist_does_not_clobber_settings_tab_write(qapp, seeded_settings):
    """SecurityTab was split out of SettingsTab as a third independent owner
    of exactly two keys (security_last_check/security_result, see
    security_tab.py's _persist() docstring) -- exposed to the same class of
    read-modify-write race as the original TaskTab/SettingsTab pair."""
    settings_tab = SettingsTab(lambda: "", dark=True)
    security_tab = SecurityTab(lambda: "", dark=True)

    # SettingsTab writes a field it owns (model) to the real file.
    settings_tab.model_slider.set_by_value("large-v3")
    settings_tab._on_param_change()
    assert store.load_settings()["model"] == "large-v3"

    # SecurityTab now persists a change to a field it owns (security_result).
    # If it wrote back a stale self.settings cache instead of read-modify-
    # write, this would silently reset the model back to whatever it was at
    # SecurityTab's own construction time.
    security_tab.settings["security_result"] = {"findings": [], "outdated_count": 0}
    security_tab.settings["security_last_check"] = time.time()
    security_tab._persist()

    on_disk = store.load_settings()
    assert on_disk["model"] == "large-v3", (
        "SecurityTab._persist() clobbered SettingsTab's model change with a "
        "stale in-memory copy"
    )
    assert on_disk["security_result"] == {"findings": [], "outdated_count": 0}

    security_tab.deleteLater()
    settings_tab.deleteLater()


def test_settings_tab_persist_does_not_clobber_security_tab_write(qapp, seeded_settings):
    settings_tab = SettingsTab(lambda: "", dark=True)
    security_tab = SecurityTab(lambda: "", dark=True)

    # SecurityTab writes a field it owns (security_result) to the real file.
    security_tab.settings["security_result"] = {"findings": [{"severity": "warning", "title": "x"}]}
    security_tab.settings["security_last_check"] = time.time()
    security_tab._persist()
    assert store.load_settings()["security_result"] == {"findings": [{"severity": "warning", "title": "x"}]}

    # SettingsTab now persists a change to a field it owns (VAD).
    settings_tab.vad_switch.setChecked(not settings_tab.vad_switch.isChecked(), emit=True)

    on_disk = store.load_settings()
    assert on_disk["security_result"] == {"findings": [{"severity": "warning", "title": "x"}]}, (
        "SettingsTab._persist() clobbered SecurityTab's security_result with a "
        "stale in-memory copy"
    )
    assert on_disk["vad"] == settings_tab.vad_switch.isChecked()

    security_tab.deleteLater()
    settings_tab.deleteLater()


def test_live_consent_confirmation_does_not_clobber_other_settings_on_disk(qapp, seeded_settings, monkeypatch):
    """Regression (defect C): confirming the Live consent dialog used to
    write SettingsTab's whole cached dict back to disk -- stale since
    construction -- resetting e.g. the Security tab's Offline mode."""
    from PySide6.QtWidgets import QDialog

    import consent_dialog

    settings_tab = SettingsTab(lambda: "", dark=True)
    security_tab = SecurityTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, security_tab, lambda: None, lambda: None, dark=True)

    # Another component persists a key of its own after construction.
    s = store.load_settings()
    s["security_offline"] = True
    store.save_settings(s)

    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    assert task_tab._show_live_consent_dialog() is True

    on_disk = store.load_settings()
    assert on_disk["live_consent_acknowledged"] is True
    assert on_disk["security_offline"] is True, "consent confirmation clobbered Offline mode"
    assert task_tab._live_consent_already_acknowledged() is True

    task_tab.deleteLater()
    security_tab.deleteLater()
    settings_tab.deleteLater()
