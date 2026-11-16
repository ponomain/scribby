# coding: utf-8
"""Qt tests (offscreen) for the "PII masking" section added to SettingsTab
(feature-roadmap.md C2) -- the pii_masking_enabled toggle (default off,
opt-in) and the custom-pattern New/Edit/Delete list. Uses the same
main_window/no_live_workers fixtures as test_settings_glossary_section.py --
no_live_workers isolates pii_patterns.PII_PATTERNS_DIR (see conftest.py) so
nothing here touches the real %APPDATA%/Scribby/.
"""
from PySide6.QtWidgets import QMessageBox

import pii_patterns
import settings_tab
from settings_tab import PIIPatternEditDialog


# ---------------------------------------------------------------- opt-in default

def test_pii_masking_toggle_is_off_by_default(main_window):
    st = main_window.settings_tab
    assert st.pii_masking_switch.isChecked() is False
    assert st.collect()["pii_masking_enabled"] is False


def test_pii_masking_toggle_round_trips_through_collect(main_window):
    st = main_window.settings_tab
    st.pii_masking_switch.setChecked(True)
    assert st.collect()["pii_masking_enabled"] is True


def test_pii_masking_toggle_loads_from_settings(qapp, no_live_workers):
    import store
    from main import MainWindow

    store.save_settings = lambda settings: None
    original_load = store.load_settings
    store.load_settings = lambda: {**original_load(), "pii_masking_enabled": True}
    win = MainWindow()
    try:
        assert win.settings_tab.pii_masking_switch.isChecked() is True
    finally:
        win.close()
        win.deleteLater()


# ---------------------------------------------------------------- pattern list <-> buttons gating

def test_pattern_buttons_disabled_with_no_patterns(main_window):
    st = main_window.settings_tab
    assert st.pii_patterns_list.count() == 0
    assert not st.edit_pii_pattern_btn.isEnabled()
    assert not st.delete_pii_pattern_btn.isEnabled()


def test_patterns_list_reflects_storage(main_window):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st = main_window.settings_tab

    st._reload_pii_patterns_list()

    assert st.pii_patterns_list.count() == 1
    assert st.pii_patterns_list.item(0).text() == "Case number"


def test_pattern_buttons_enabled_once_a_row_is_selected(main_window):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st = main_window.settings_tab
    st._reload_pii_patterns_list()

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

def test_delete_pii_pattern_button_removes_it_and_confirms_via_message_box(main_window, monkeypatch):
    st = main_window.settings_tab
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st._reload_pii_patterns_list(select_id=pii_patterns.list_patterns()[0].id)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)

    st._on_delete_pii_pattern_clicked()

    assert pii_patterns.list_patterns() == []
    assert st.pii_patterns_list.count() == 0


def test_delete_pii_pattern_declined_confirmation_keeps_it(main_window, monkeypatch):
    st = main_window.settings_tab
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    st._reload_pii_patterns_list(select_id=pii_patterns.list_patterns()[0].id)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)

    st._on_delete_pii_pattern_clicked()

    assert [p.label for p in pii_patterns.list_patterns()] == ["Case number"]


# ---------------------------------------------------------------- PIIPatternEditDialog validation

def test_dialog_rejects_empty_label(qapp, no_live_workers):
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText("")
    dialog.pattern_edit.setText(r"\d+")

    dialog._on_save()

    assert dialog.saved_info is None
    assert dialog.error_lbl.text()


def test_dialog_rejects_empty_pattern(qapp, no_live_workers):
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText("Case number")
    dialog.pattern_edit.setText("")

    dialog._on_save()

    assert dialog.saved_info is None
    assert dialog.error_lbl.text()


def test_dialog_rejects_pattern_that_does_not_compile(qapp, no_live_workers):
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText("Broken")
    dialog.pattern_edit.setText("(unclosed")

    dialog._on_save()

    assert dialog.saved_info is None
    assert "regular expression" in dialog.error_lbl.text()


def test_dialog_rejects_duplicate_label(qapp, no_live_workers):
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText("Case number")
    dialog.pattern_edit.setText(r"OTHER-\d+")

    dialog._on_save()

    assert dialog.saved_info is None
    assert "already exists" in dialog.error_lbl.text()


def test_dialog_creates_pattern_on_valid_input(qapp, no_live_workers):
    dialog = PIIPatternEditDialog(None, "", "", dark=True)
    dialog.label_edit.setText("Patient ID")
    dialog.pattern_edit.setText(r"PT-\d{6}")

    dialog._on_save()

    assert dialog.saved_info is not None
    assert dialog.saved_info.label == "Patient ID"
    assert [p.pattern for p in pii_patterns.list_patterns() if p.id == dialog.saved_info.id] == [r"PT-\d{6}"]
