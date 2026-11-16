# coding: utf-8
"""Qt tests (offscreen) for feature-roadmap.md Phase C4(b) -- the expanded
"Language" picker in SettingsTab (gui_pyside/settings_tab.py), which grew
from a hardcoded ["ru", "en", "auto"] QComboBox to the full
params.LANGUAGES set (~100 faster-whisper language codes) with a filtering
completer. Uses the same main_window/no_live_workers fixtures as the rest
of gui_pyside/tests/ (see conftest.py) -- no real settings.json is ever
touched.
"""
import params
from PySide6.QtCore import Qt


# ---------------------------------------------------------------- population

def test_lang_combo_has_one_entry_per_params_language(main_window):
    st = main_window.settings_tab
    assert st.lang_combo.count() == len(params.LANGUAGES)


def test_lang_combo_codes_match_params_languages_exactly(main_window):
    st = main_window.settings_tab
    codes = [st.lang_combo.itemData(i) for i in range(st.lang_combo.count())]
    assert set(codes) == set(params.LANGUAGES)


def test_lang_combo_auto_entry_present_with_expected_label(main_window):
    st = main_window.settings_tab
    idx = st.lang_combo.findData("auto")
    assert idx >= 0
    assert st.lang_combo.itemText(idx) == "Auto-detect"


def test_lang_combo_has_far_more_than_the_old_three_options(main_window):
    """Regression guard against the C4(b) gap itself: the old picker was
    hardcoded to exactly ["ru", "en", "auto"]."""
    st = main_window.settings_tab
    assert st.lang_combo.count() > 50


# ---------------------------------------------------------------- searchable/filterable

def test_lang_combo_is_editable_with_a_completer(main_window):
    st = main_window.settings_tab
    assert st.lang_combo.isEditable()
    completer = st.lang_combo.completer()
    assert completer is not None
    assert completer.caseSensitivity() == Qt.CaseSensitivity.CaseInsensitive
    assert completer.filterMode() == Qt.MatchFlag.MatchContains


def test_lang_combo_insert_policy_rejects_stray_typed_text(main_window):
    """NoInsert -- typing something that doesn't match any language must
    never get added to the dropdown as a bogus new item."""
    from PySide6.QtWidgets import QComboBox
    st = main_window.settings_tab
    assert st.lang_combo.insertPolicy() == QComboBox.InsertPolicy.NoInsert


def test_lang_combo_completer_finds_a_language_by_partial_name(main_window):
    st = main_window.settings_tab
    completer = st.lang_combo.completer()
    completer.setCompletionPrefix("japan")
    assert completer.completionCount() == 1
    assert completer.currentCompletion() == "Japanese"


# ---------------------------------------------------------------- collect()

def test_collect_reads_language_from_combo_current_data(main_window):
    st = main_window.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("fr"))
    assert st.collect()["language"] == "fr"


def test_collect_falls_back_to_auto_when_combo_has_no_valid_selection(main_window):
    st = main_window.settings_tab
    st.lang_combo.setCurrentIndex(-1)
    assert st.collect()["language"] == "auto"


# ---------------------------------------------------------------- backward-compat loading

def test_load_from_settings_selects_ru_from_old_settings_json(qapp, no_live_workers, monkeypatch):
    import settings_tab
    import store

    monkeypatch.setattr(store, "load_settings", lambda: dict(store.DEFAULT_SETTINGS, language="ru"))
    st = settings_tab.SettingsTab(get_output_dir=lambda: "", dark=True)
    assert st.lang_combo.currentData() == "ru"
    assert st.collect()["language"] == "ru"


def test_load_from_settings_selects_en_from_old_settings_json(qapp, no_live_workers, monkeypatch):
    import settings_tab
    import store

    monkeypatch.setattr(store, "load_settings", lambda: dict(store.DEFAULT_SETTINGS, language="en"))
    st = settings_tab.SettingsTab(get_output_dir=lambda: "", dark=True)
    assert st.lang_combo.currentData() == "en"
    assert st.collect()["language"] == "en"


def test_load_from_settings_selects_auto_from_old_settings_json(qapp, no_live_workers, monkeypatch):
    import settings_tab
    import store

    monkeypatch.setattr(store, "load_settings", lambda: dict(store.DEFAULT_SETTINGS, language="auto"))
    st = settings_tab.SettingsTab(get_output_dir=lambda: "", dark=True)
    assert st.lang_combo.currentData() == "auto"
    assert st.collect()["language"] == "auto"


def test_load_from_settings_falls_back_to_auto_for_unrecognized_saved_language(qapp, no_live_workers, monkeypatch):
    """A hand-edited or corrupted settings.json with a language value that
    isn't (or is no longer) a known code must not crash construction or
    silently land on whatever item happens to be index 0."""
    import settings_tab
    import store

    monkeypatch.setattr(store, "load_settings", lambda: dict(store.DEFAULT_SETTINGS, language="not-a-real-code"))
    st = settings_tab.SettingsTab(get_output_dir=lambda: "", dark=True)
    assert st.lang_combo.currentData() == "auto"


def test_load_from_settings_selects_a_new_non_default_language(qapp, no_live_workers, monkeypatch):
    """One of the ~97 languages the old 3-entry combo couldn't represent at
    all -- confirms the expanded list actually round-trips, not just the
    three legacy values."""
    import settings_tab
    import store

    monkeypatch.setattr(store, "load_settings", lambda: dict(store.DEFAULT_SETTINGS, language="ja"))
    st = settings_tab.SettingsTab(get_output_dir=lambda: "", dark=True)
    assert st.lang_combo.currentData() == "ja"
    assert st.collect()["language"] == "ja"
