# coding: utf-8
"""The "Voice identification" section of SettingsTab: the "Voice profiles"
list with Rename/Delete (the opt-in switch: test_settings_pii_section.py).
no_live_workers points speaker_profiles.SPEAKER_PROFILES_DIR at tmp_path."""
import pytest
from PySide6.QtWidgets import QInputDialog, QMessageBox

import speaker_profiles


# ---------------------------------------------------------------- profiles list <-> buttons gating

def test_profiles_list_reflects_storage_and_gates_the_buttons(main_window):
    st = main_window.settings_tab
    assert st.profiles_list.count() == 0
    assert not st.rename_profile_btn.isEnabled()
    assert not st.delete_profile_btn.isEnabled()

    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st._reload_profiles_list()
    assert st.profiles_list.count() == 1
    assert st.profiles_list.item(0).text().startswith("Nikolai")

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


@pytest.mark.parametrize("answer", [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No])
def test_delete_profile_asks_first_and_removes_it_only_on_yes(main_window, monkeypatch, answer):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    st = main_window.settings_tab
    st._reload_profiles_list()
    st.profiles_list.setCurrentRow(0)

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: answer)
    st._on_delete_profile_clicked()

    if answer == QMessageBox.StandardButton.Yes:
        assert speaker_profiles.list_profiles() == []
        assert st.profiles_list.count() == 0
    else:
        assert [p.name for p in speaker_profiles.list_profiles()] == ["Nikolai"]


# ---------------------------------------------------------------- honest retention text (2026-11-05)

def test_profiles_hint_does_not_promise_delete_forgets_every_copy(main_window):
    """Voiceprint-retention fix (2026-11-05): the old hint ("delete a profile at any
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
