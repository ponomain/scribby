# coding: utf-8
"""The spoken-language picker in SettingsTab: typed-text filtering, collect()
fallback and loading the saved language. Names and order per UI locale are in
test_language_names_i18n.py."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest


def test_lang_combo_filters_by_any_part_of_a_name_and_never_adds_typed_text(main_window):
    st = main_window.settings_tab
    c = st.lang_combo.completer()
    c.setCompletionPrefix("APANES")                     # mid-name, other case
    assert c.completionCount() == 1 and c.currentCompletion() == "Japanese"

    count = st.lang_combo.count()
    edit = st.lang_combo.lineEdit()
    edit.setText("zzz not a language")
    QTest.keyClick(edit, Qt.Key.Key_Return)
    assert st.lang_combo.count() == count
    assert st.lang_combo.findText("zzz not a language") == -1


def test_collect_falls_back_to_auto_when_combo_has_no_valid_selection(main_window):
    st = main_window.settings_tab
    st.lang_combo.setCurrentIndex(-1)
    assert st.collect()["language"] == "auto"


@pytest.mark.parametrize("saved, expected", [
    ("ru", "ru"), ("en", "en"), ("auto", "auto"),
    ("ja", "ja"),                       # not representable by the old ru/en/auto picker
    ("not-a-real-code", "auto"),        # hand-edited or no longer known: not index 0
])
def test_load_from_settings_selects_the_saved_language(qapp, no_live_workers, monkeypatch, saved, expected):
    import settings_tab
    import store

    monkeypatch.setattr(store, "load_settings", lambda: dict(store.DEFAULT_SETTINGS, language=saved))
    st = settings_tab.SettingsTab(get_output_dir=lambda: "", dark=True)
    assert st.lang_combo.currentData() == expected
    assert st.collect()["language"] == expected
