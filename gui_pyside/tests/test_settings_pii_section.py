# coding: utf-8
"""The "PII masking" section of SettingsTab: the custom-pattern
New/Edit/Delete list and PIIPatternEditDialog's validation, plus the opt-in
switches of PII masking and voice identification. no_live_workers points
pii_patterns.PII_PATTERNS_DIR at tmp_path."""
import pytest
from PySide6.QtWidgets import QMessageBox

import pii_patterns
import settings_tab
from settings_tab import PIIPatternEditDialog


# ---------------------------------------------------------------- opt-in default

@pytest.mark.parametrize("key, switch", [("pii_masking_enabled", "pii_masking_switch"),
                                         ("speaker_id_enabled", "speaker_id_switch")])
def test_opt_in_switch_is_off_by_default_collects_and_loads(qapp, no_live_workers, monkeypatch, key, switch):
    import store
    from conftest import make_fake_settings
    from main import MainWindow

    for saved in (None, True):
        if saved:
            monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(**{key: True}))
        win = MainWindow()
        try:
            st = win.settings_tab
            sw = getattr(st, switch)
            if saved:
                assert sw.isChecked() is True
            else:
                assert sw.isChecked() is False
                assert st.collect()[key] is False
                sw.setChecked(True)
                assert st.collect()[key] is True
        finally:
            win.close()
            win.deleteLater()


# ---------------------------------------------------------------- pattern list <-> buttons gating

def test_patterns_list_reflects_storage_and_gates_the_buttons(main_window):
    st = main_window.settings_tab
    assert st.pii_patterns_list.count() == 0
    assert not st.edit_pii_pattern_btn.isEnabled()
    assert not st.delete_pii_pattern_btn.isEnabled()

    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st._reload_pii_patterns_list()
    assert st.pii_patterns_list.count() == 1
    assert st.pii_patterns_list.item(0).text() == "Case number"

    st.pii_patterns_list.setCurrentRow(0)
    assert st.edit_pii_pattern_btn.isEnabled()
    assert st.delete_pii_pattern_btn.isEnabled()


# ---------------------------------------------------------------- New… / Edit… (fake dialog)

class _FakeAcceptingDialog:
    """Stands in for PIIPatternEditDialog -- same role as
    test_settings_glossary_section.py's _FakeAcceptingDialog, avoiding a
    real modal .exec() event loop under the offscreen platform."""
    last_instance = None

    def __init__(self, existing_id, existing_label, existing_pattern, dark, parent=None):
        self.existing_id = existing_id
        self.existing_label = existing_label
        self.existing_pattern = existing_pattern
        if existing_id:
            self.saved_info = pii_patterns.update_pattern(existing_id, "Renamed", existing_pattern)
        else:
            self.saved_info = pii_patterns.create_pattern("Custom pattern", r"CUSTOM-\d+")
        _FakeAcceptingDialog.last_instance = self

    def exec(self):
        return True


def test_new_pii_pattern_button_adds_pattern_to_list(main_window, monkeypatch):
    st = main_window.settings_tab
    monkeypatch.setattr(settings_tab, "PIIPatternEditDialog", _FakeAcceptingDialog)

    st._on_new_pii_pattern_clicked()

    list_labels = [st.pii_patterns_list.item(i).text() for i in range(st.pii_patterns_list.count())]
    assert "Custom pattern" in list_labels


def test_edit_pii_pattern_button_passes_current_selection_to_dialog(main_window, monkeypatch):
    st = main_window.settings_tab
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st._reload_pii_patterns_list(select_id=pii_patterns.list_patterns()[0].id)
    monkeypatch.setattr(settings_tab, "PIIPatternEditDialog", _FakeAcceptingDialog)

    st._on_edit_pii_pattern_clicked()

    assert _FakeAcceptingDialog.last_instance.existing_label == "Case number"
    list_labels = [st.pii_patterns_list.item(i).text() for i in range(st.pii_patterns_list.count())]
    assert "Renamed" in list_labels


# ---------------------------------------------------------------- Delete

@pytest.mark.parametrize("answer", [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No])
def test_delete_pii_pattern_asks_first_and_removes_it_only_on_yes(main_window, monkeypatch, answer):
    st = main_window.settings_tab
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st._reload_pii_patterns_list(select_id=pii_patterns.list_patterns()[0].id)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: answer)

    st._on_delete_pii_pattern_clicked()

    if answer == QMessageBox.StandardButton.Yes:
        assert pii_patterns.list_patterns() == []
        assert st.pii_patterns_list.count() == 0
    else:
        assert [p.label for p in pii_patterns.list_patterns()] == ["Case number"]


# ---------------------------------------------------------------- PIIPatternEditDialog validation

@pytest.mark.parametrize("label, pattern, error", [
    ("", r"\d+", ""),
    ("Case number", "", ""),
    ("Broken", "(unclosed", "regular expression"),
    ("Case number", r"OTHER-\d+", "already exists"),     # created below
], ids=["empty_label", "empty_pattern", "does_not_compile", "duplicate_label"])
def test_dialog_rejects_invalid_input(qapp, no_live_workers, label, pattern, error):
    if error == "already exists":
        pii_patterns.create_pattern("Case number", r"CASE-\d+")
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText(label)
    dialog.pattern_edit.setText(pattern)

    dialog._on_save()

    assert dialog.saved_info is None
    assert dialog.error_lbl.text()
    assert error in dialog.error_lbl.text()


def test_dialog_creates_pattern_on_valid_input(qapp, no_live_workers):
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText("Patient ID")
    dialog.pattern_edit.setText(r"PT-\d{6}")

    dialog._on_save()

    assert dialog.saved_info is not None
    assert dialog.saved_info.label == "Patient ID"
    assert [p.pattern for p in pii_patterns.list_patterns() if p.id == dialog.saved_info.id] == [r"PT-\d{6}"]
