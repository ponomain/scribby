# coding: utf-8
"""The "Terminology presets" section of SettingsTab: the preset combo, the
New/Edit/Delete list and GlossaryEditDialog's validation. no_live_workers
points glossaries.GLOSSARIES_DIR at tmp_path."""
import pytest
from PySide6.QtWidgets import QMessageBox

import glossaries
import settings_tab
from settings_tab import GlossaryEditDialog


@pytest.fixture
def presets(no_live_workers):
    """Two user presets on disk before MainWindow is built (request it
    before main_window). No presets ship with the app."""
    glossaries.create_glossary("Backend", "Spring, Kafka.")
    glossaries.create_glossary("Frontend", "React, Vite.")


# ---------------------------------------------------------------- preset combo

def test_preset_combo_lists_user_presets_plus_none(presets, main_window):
    st = main_window.settings_tab
    labels = [st.preset_combo.itemText(i) for i in range(st.preset_combo.count())]
    assert labels == ["Backend", "Frontend", "None"]
    ids = [st.preset_combo.itemData(i) for i in range(st.preset_combo.count())]
    assert ids == ["backend", "frontend", "none"]


def test_collect_reads_prompt_preset_from_combo_current_data(presets, main_window):
    st = main_window.settings_tab
    st.preset_combo.setCurrentIndex(st.preset_combo.findData("frontend"))
    assert st.collect()["prompt_preset"] == "frontend"


def test_collect_falls_back_to_none_for_unmatched_selection(main_window):
    st = main_window.settings_tab
    st.preset_combo.setCurrentIndex(-1)
    assert st.collect()["prompt_preset"] == "none"


# ---------------------------------------------------------------- list <-> buttons gating

def test_edit_and_delete_buttons_follow_the_list_selection(presets, main_window):
    st = main_window.settings_tab
    st.glossary_list.setCurrentRow(-1)
    assert not st.edit_glossary_btn.isEnabled()
    assert not st.delete_glossary_btn.isEnabled()
    st.glossary_list.setCurrentRow(0)
    assert st.edit_glossary_btn.isEnabled()
    assert st.delete_glossary_btn.isEnabled()


# ---------------------------------------------------------------- New… / Edit… (fake dialog)

class _FakeAcceptingDialog:
    """Stands in for GlossaryEditDialog: records the constructor args it
    was called with and simulates a successful Save without opening a real
    modal event loop (a real .exec() would hang the offscreen test)."""
    last_instance = None

    def __init__(self, existing_id, existing_name, existing_text, dark, parent=None):
        self.existing_id = existing_id
        self.existing_name = existing_name
        self.existing_text = existing_text
        if existing_id:
            self.saved_info = glossaries.update_glossary(existing_id, "Renamed", existing_text)
        else:
            self.saved_info = glossaries.create_glossary("Custom preset", "Custom terms.")
        _FakeAcceptingDialog.last_instance = self

    def exec(self):
        return True


def test_new_glossary_button_adds_preset_to_list_and_combo(main_window, monkeypatch):
    st = main_window.settings_tab
    monkeypatch.setattr(settings_tab, "GlossaryEditDialog", _FakeAcceptingDialog)

    st._on_new_glossary_clicked()

    combo_names = [st.preset_combo.itemText(i) for i in range(st.preset_combo.count())]
    assert "Custom preset" in combo_names
    list_names = [st.glossary_list.item(i).text() for i in range(st.glossary_list.count())]
    assert "Custom preset" in list_names


def test_edit_glossary_button_passes_current_selection_to_dialog(presets, main_window, monkeypatch):
    st = main_window.settings_tab
    monkeypatch.setattr(settings_tab, "GlossaryEditDialog", _FakeAcceptingDialog)
    st._reload_glossary_list(select_id="backend")

    st._on_edit_glossary_clicked()

    assert _FakeAcceptingDialog.last_instance.existing_id == "backend"
    assert _FakeAcceptingDialog.last_instance.existing_name == "Backend"
    combo_names = [st.preset_combo.itemText(i) for i in range(st.preset_combo.count())]
    assert "Renamed" in combo_names


# ---------------------------------------------------------------- Delete

@pytest.mark.parametrize("answer", [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No])
def test_delete_glossary_asks_first_and_removes_it_only_on_yes(presets, main_window, monkeypatch, answer):
    st = main_window.settings_tab
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: answer)
    st._reload_glossary_list(select_id="frontend")

    st._on_delete_glossary_clicked()

    combo_ids = [st.preset_combo.itemData(i) for i in range(st.preset_combo.count())]
    if answer == QMessageBox.StandardButton.Yes:
        assert "frontend" not in combo_ids
        assert glossaries.get_glossary_text("frontend") is None
    else:
        assert glossaries.get_glossary_text("frontend") is not None


def test_delete_glossary_falls_back_combo_to_none_when_current_selection_deleted(presets, main_window, monkeypatch):
    st = main_window.settings_tab
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    st.preset_combo.setCurrentIndex(st.preset_combo.findData("backend"))
    st._reload_glossary_list(select_id="backend")

    st._on_delete_glossary_clicked()

    assert st.preset_combo.currentData() == "none"


# ---------------------------------------------------------------- GlossaryEditDialog validation

@pytest.mark.parametrize("name, text, error", [
    ("", "Some text", ""),
    ("Backend", "", ""),
    ("Backend", "Some text", "already exists"),     # "Backend" is one of the presets
], ids=["empty_name", "empty_text", "duplicate_name"])
def test_dialog_rejects_invalid_input(qapp, presets, name, text, error):
    dialog = GlossaryEditDialog(None, "", "", dark=True)
    dialog.name_edit.setText(name)
    dialog.text_edit.setPlainText(text)

    dialog._on_save()

    assert dialog.saved_info is None
    assert dialog.error_lbl.text()
    assert error in dialog.error_lbl.text()


def test_dialog_creates_preset_on_valid_input(qapp, no_live_workers):
    dialog = GlossaryEditDialog(None, "", "", dark=True)
    dialog.name_edit.setText("Backend")
    dialog.text_edit.setPlainText("Spring, Kafka.")

    dialog._on_save()

    assert dialog.saved_info is not None
    assert dialog.saved_info.name == "Backend"
    assert glossaries.get_glossary_text(dialog.saved_info.id) == "Spring, Kafka."


# ---------------------------------------------------------------- GlossaryEditDialog "Get prompt" + length hint

def test_get_prompt_copies_prompt_with_the_preset_name(qapp, no_live_workers):
    dialog = GlossaryEditDialog(None, "", "", dark=True)
    assert not dialog.prompt_btn.isEnabled()
    dialog.name_edit.setText("  Cardiology {x} ")
    assert dialog.prompt_btn.isEnabled()

    dialog.prompt_btn.click()

    copied = qapp.clipboard().text()
    assert "on this topic: Cardiology {x}. Include" in copied
    assert dialog.copied_lbl.isVisibleTo(dialog)


@pytest.mark.parametrize("text, expected", [
    ("", ""),
    (", ".join(["Kubernetes"] * 50), "Fits"),        # ~185 real tokens for 50 Latin terms
    (", ".join(["эхокардиография"] * 50), "Too long"),
])
def test_length_hint_warns_only_past_the_whisper_prompt_limit(qapp, no_live_workers, text, expected):
    dialog = GlossaryEditDialog(None, "n", "", dark=True)
    dialog.text_edit.setPlainText(text)
    hint = dialog.length_lbl.text()
    assert (expected in hint) if expected else hint == ""
