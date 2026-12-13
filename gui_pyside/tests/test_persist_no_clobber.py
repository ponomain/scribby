# coding: utf-8
"""Regression test for a real settings.json race: TaskTab and SettingsTab
each persist independently and are expected to only ever *set* the keys
they own (see TaskTab._persist()'s comment, and SettingsTab's own copy of
it). Before this fix, SettingsTab._persist()
wrote back `self.settings` -- a dict cached once in __init__ and only ever
updated in memory -- instead of reading the file fresh first. So if TaskTab
wrote a change (e.g. output_dir) and then SettingsTab persisted anything
afterwards (e.g. toggling VAD), SettingsTab's write would silently clobber
TaskTab's change with the stale value it had cached at construction time.

Unlike test_store.py (which isolates store.py in total ignorance of the
GUI) and conftest's `no_live_workers`/`main_window` fixtures (which stub
store.load_settings/save_settings to fixed, non-persisting fakes -- so they
can't reproduce a real read-modify-write race), this file uses the *real*
store.load_settings()/save_settings() pointed at a tmp_path settings.json,
so an actual clobber shows up as a real round-trip failure.
"""
import json
import os

import pytest

import store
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
    system scan already ran) so constructing
    SettingsTab in this test doesn't kick off a real subprocess-backed
    QThread -- same reasoning as conftest.make_fake_settings(), just written
    through the real store so load_settings()/save_settings() round-trip for
    real."""
    settings = dict(store.DEFAULT_SETTINGS)
    settings.update({
        "first_run_done": True,
        "system": {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0,
                    "cpu": "Fake CPU (test double)", "gpu": None},
    })
    os.makedirs(os.path.dirname(isolated_settings_path), exist_ok=True)
    with open(isolated_settings_path, "w", encoding="utf-8") as f:
        json.dump(settings, f)
    return settings


def test_settings_tab_persist_does_not_clobber_task_tab_write(qapp, seeded_settings):
    settings_tab = SettingsTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, lambda: None, dark=True)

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
    settings_tab.deleteLater()


def test_task_tab_persist_does_not_clobber_settings_tab_write(qapp, seeded_settings):
    settings_tab = SettingsTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, lambda: None, dark=True)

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
    settings_tab.deleteLater()


def test_live_consent_confirmation_does_not_clobber_other_settings_on_disk(qapp, seeded_settings, monkeypatch):
    """Regression (defect C): confirming the Live consent dialog used to
    write SettingsTab's whole cached dict back to disk -- stale since
    construction -- resetting whatever another component had saved since
    (originally the since-removed security check's Offline mode; here a
    Save-to folder written by another writer)."""
    from PySide6.QtWidgets import QDialog

    import consent_dialog

    settings_tab = SettingsTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, lambda: None, dark=True)

    # Another component persists a key of its own after construction.
    s = store.load_settings()
    s["output_dir"] = r"C:\other\writer"
    store.save_settings(s)

    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    assert task_tab._show_live_consent_dialog() is True

    on_disk = store.load_settings()
    assert on_disk["live_consent_acknowledged"] is True
    assert on_disk["output_dir"] == r"C:\other\writer", "consent confirmation clobbered another component's key"
    assert task_tab._live_consent_already_acknowledged() is True

    task_tab.deleteLater()
    settings_tab.deleteLater()


UPDATE_KEYS_ON_DISK = {
    "update_check_auto": False,
    "update_next_check": "2026-12-19T10:00:00+00:00",
    "update_latest_seen": "0.2.0",
}


def _assert_update_keys_on_disk(after):
    on_disk = store.load_settings()
    for key, value in UPDATE_KEYS_ON_DISK.items():
        assert on_disk[key] == value, f"{after} clobbered {key}"


def test_update_keys_survive_every_tab_save(qapp, seeded_settings, monkeypatch, tmp_path):
    """The update-check keys are written by the update check alone; no other
    writer of settings.json may reset them (read-modify-write everywhere)."""
    from PySide6.QtWidgets import QDialog

    import consent_dialog
    import dialog_dirs

    s = store.load_settings()
    s.update(UPDATE_KEYS_ON_DISK)
    store.save_settings(s)

    settings_tab = SettingsTab(lambda: "", dark=True)
    task_tab = TaskTab(settings_tab, lambda: None, dark=True)
    _assert_update_keys_on_disk("constructing the tabs")

    settings_tab.vad_switch.setChecked(not settings_tab.vad_switch.isChecked(), emit=True)
    settings_tab._persist()
    _assert_update_keys_on_disk("SettingsTab._persist()")

    task_tab.speakers_control.segment.setCurrent("exact", emit=True)
    task_tab._persist()
    _assert_update_keys_on_disk("TaskTab._persist()")

    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    assert task_tab._show_live_consent_dialog() is True
    _assert_update_keys_on_disk("the Live consent confirmation")

    dialog_dirs.remember(str(tmp_path))
    assert store.load_settings()["last_open_dir"] != ""
    _assert_update_keys_on_disk("dialog_dirs.remember()")

    task_tab.deleteLater()
    settings_tab.deleteLater()
