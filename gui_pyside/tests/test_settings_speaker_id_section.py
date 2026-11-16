# coding: utf-8
"""Qt tests (offscreen) for the "Voice identification" section added to
SettingsTab (feature-roadmap.md B2, speaker-identity-plan.md) -- the
speaker_id_enabled toggle (default off, opt-in) and the "Voice profiles"
list/Rename/Delete management UI. Uses the same main_window/
no_live_workers fixtures as test_settings_glossary_section.py --
no_live_workers isolates speaker_profiles.SPEAKER_PROFILES_DIR (see
conftest.py) so nothing here touches the real %APPDATA%/Scribby/.
"""
from PySide6.QtWidgets import QInputDialog, QMessageBox

import speaker_profiles


# ---------------------------------------------------------------- opt-in default

def test_speaker_id_toggle_is_off_by_default(main_window):
    st = main_window.settings_tab
    assert st.speaker_id_switch.isChecked() is False
    assert st.collect()["speaker_id_enabled"] is False


def test_speaker_id_toggle_round_trips_through_collect(main_window):
    st = main_window.settings_tab
    st.speaker_id_switch.setChecked(True)
    assert st.collect()["speaker_id_enabled"] is True


def test_speaker_id_toggle_loads_from_settings(qapp, no_live_workers):
    import store
    from main import MainWindow

    store.save_settings = lambda settings: None
    original_load = store.load_settings
    store.load_settings = lambda: {**original_load(), "speaker_id_enabled": True}
    win = MainWindow()
    try:
        assert win.settings_tab.speaker_id_switch.isChecked() is True
    finally:
        win.close()
        win.deleteLater()


# ---------------------------------------------------------------- profiles list <-> buttons gating

def test_profile_buttons_disabled_with_no_profiles(main_window):
    st = main_window.settings_tab
    assert st.profiles_list.count() == 0
    assert not st.rename_profile_btn.isEnabled()
    assert not st.delete_profile_btn.isEnabled()


def test_profiles_list_reflects_storage(main_window):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab

    st._reload_profiles_list()

    assert st.profiles_list.count() == 1
    assert st.profiles_list.item(0).text().startswith("Nikolai")


def test_profile_buttons_enabled_once_a_row_is_selected(main_window):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab
    st._reload_profiles_list()

    st.profiles_list.setCurrentRow(0)

    assert st.rename_profile_btn.isEnabled()
    assert st.delete_profile_btn.isEnabled()


# ---------------------------------------------------------------- rename / delete

def test_rename_profile_updates_storage_and_list(main_window, monkeypatch):
    info = speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab
    st._reload_profiles_list()
    st.profiles_list.setCurrentRow(0)

    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("Kolya", True)))
    st._on_rename_profile_clicked()

    names = [p.name for p in speaker_profiles.list_profiles()]
    assert names == ["Kolya"]
    assert st.profiles_list.item(0).text().startswith("Kolya")


def test_rename_profile_cancelled_dialog_is_a_no_op(main_window, monkeypatch):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab
    st._reload_profiles_list()
    st.profiles_list.setCurrentRow(0)

    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("", False)))
    st._on_rename_profile_clicked()

    assert [p.name for p in speaker_profiles.list_profiles()] == ["Nikolai"]


def test_delete_profile_removes_it_irreversibly(main_window, monkeypatch):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab
    st._reload_profiles_list()
    st.profiles_list.setCurrentRow(0)

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    st._on_delete_profile_clicked()

    assert speaker_profiles.list_profiles() == []
    assert st.profiles_list.count() == 0


def test_delete_profile_declined_confirmation_keeps_it(main_window, monkeypatch):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab
    st._reload_profiles_list()
    st.profiles_list.setCurrentRow(0)

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    st._on_delete_profile_clicked()

    assert [p.name for p in speaker_profiles.list_profiles()] == ["Nikolai"]


# ---------------------------------------------------------------- honest retention text (2026-11-05)

def test_profiles_hint_does_not_promise_delete_forgets_every_copy(main_window):
    """SECURITY-TRUST-BOUNDARY.md §5: the old hint ("delete a profile at any
    time to forget that voice") overpromised -- other recordings'
    _speakers.json files keep every speaker's voice, and turning the
    feature off deletes nothing. The hint must say so."""
    text = main_window.settings_tab.profiles_hint_lbl.text()
    assert "forget that voice" not in text
    assert "_speakers.json" in text
    assert "turning this feature off" in text


def test_delete_from_settings_strips_the_source_sidecar(main_window, monkeypatch, tmp_path):
    sidecar = tmp_path / "clip_speakers.json"
    sidecar.write_text('{"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]}', encoding="utf-8")
    speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=str(sidecar), source_speaker="Speaker 1")
    st = main_window.settings_tab
    st._reload_profiles_list()
    st.profiles_list.setCurrentRow(0)

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    st._on_delete_profile_clicked()

    import json
    assert json.loads(sidecar.read_text(encoding="utf-8")) == {"Speaker 2": [0.3, 0.4]}
    assert speaker_profiles.list_profiles() == []
