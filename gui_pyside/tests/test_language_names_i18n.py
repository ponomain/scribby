# coding: utf-8
"""The spoken-language names in Settings -> Recognition -> Language / Second
language (params.LANGUAGE_NAMES, "Languages" translation context) follow the
UI language: translated names, collation-ordered per UI locale, "Auto-detect"
/ "None" first, the ISO code as userData (so saved settings never depend on
the UI language), completer over translated AND English names, and a live UI
language switch that rebuilds both combos without persisting anything or
triggering the second-language / VAD side effects.

Uses the REAL compiled catalogs (translations/*.qm) through the same
MainWindow._on_ui_language_changed() path the language picker takes."""
import os
import re
import xml.etree.ElementTree as ET

import pytest
from PySide6.QtCore import QCollator, QCoreApplication, QLocale, Qt

import i18n
import params
import store

TRANSLATIONS_DIR = i18n.TRANSLATIONS_DIR
NON_EN = [c for c in i18n.SUPPORTED_UI_LOCALE_CODES if c != "en"]


@pytest.fixture
def switch(qapp, main_window):
    """switch("ru") == the real UI-language switch of a built MainWindow;
    the English translators are restored afterwards."""
    def _switch(locale):
        main_window._on_ui_language_changed(locale)

    yield _switch
    i18n.install_locale(qapp, "en", main_window._installed_translators)
    qapp.setLayoutDirection(Qt.LeftToRight)


def _items(combo):
    return [(combo.itemData(i), combo.itemText(i)) for i in range(combo.count())]


def _collation_ok(locale, names):
    col = QCollator(QLocale(locale))
    col.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    return all(col.compare(a, b) <= 0 for a, b in zip(names, names[1:]))


# ---------------------------------------------------------------- translated names

@pytest.mark.parametrize("locale, names, second_names, first_last", [
    ("en", {"auto": "Auto-detect", "ru": "Russian", "en": "English"}, {"": "None"}, None),
    ("ru", {"auto": "Автоопределение", "ru": "Русский", "en": "Английский", "de": "Немецкий"},
     {"": "Нет", "fr": "Французский"}, ("Азербайджанский", "Японский")),
    ("zh_CN", {"ja": "日语"}, {}, None),
    ("ar", {"ru": "الروسية"}, {}, None),
])
def test_ui_locale_shows_its_language_names(main_window, switch, locale, names, second_names, first_last):
    """en is the startup state, without a switch."""
    st = main_window.settings_tab
    if locale != "en":
        switch(locale)
    items = dict(_items(st.lang_combo))
    for code, name in names.items():
        assert items[code] == name, code
    second = dict(_items(st.second_lang_combo))
    for code, name in second_names.items():
        assert second[code] == name, code
    if first_last:
        shown = [t for _, t in _items(st.lang_combo)[1:]]
        assert (shown[0], shown[-1]) == first_last
    expected = Qt.RightToLeft if locale == "ar" else Qt.LeftToRight
    assert QCoreApplication.instance().layoutDirection() == expected


@pytest.mark.parametrize("locale", NON_EN)
def test_every_locale_shows_a_non_empty_name_per_code(main_window, switch, locale):
    switch(locale)
    st = main_window.settings_tab
    assert [c for c, _ in _items(st.lang_combo)].count("auto") == 1
    assert all(text for _, text in _items(st.lang_combo))
    # Latin-script locales may legitimately keep a name equal to the English
    # one (Hindi, Khmer...); the others never do.
    if locale in ("ru", "zh_CN", "hi", "ar"):
        assert all(text != params.LANGUAGE_NAMES[code] for code, text in _items(st.lang_combo))


# ---------------------------------------------------------------- ordering

@pytest.mark.parametrize("locale", ["en", "ru", "de", "zh_CN", "hi", "ar"])
def test_items_are_ordered_by_translated_name_for_the_ui_locale(main_window, switch, locale):
    switch(locale)
    st = main_window.settings_tab
    lang = _items(st.lang_combo)
    second = _items(st.second_lang_combo)
    assert lang[0][0] == "auto"                 # Auto-detect always first
    assert second[0][0] == ""                    # None always first
    assert [c for c, _ in lang[1:]] == [c for c, _ in second[1:]]
    assert sorted(c for c, _ in lang[1:]) == sorted(c for c in params.LANGUAGES if c != "auto")
    assert len(lang) == len(params.LANGUAGE_NAMES) == 101 and params.LANGUAGES[0] == "auto"
    assert _collation_ok(locale, [t for _, t in lang[1:]])


def test_back_to_english_restores_the_english_names_and_order(main_window, switch):
    st = main_window.settings_tab
    before = _items(st.lang_combo)
    switch("ru")
    switch("en")
    assert _items(st.lang_combo) == before


# ---------------------------------------------------------------- selection / persistence

def test_selection_is_kept_by_code_across_a_switch(main_window, switch):
    st = main_window.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("fr"))
    st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData("en"))
    before = st.collect()
    assert before["language"] == "fr" and before["second_language"] == "en"

    switch("ru")
    assert st.lang_combo.currentData() == "fr" and st.lang_combo.currentText() == "Французский"
    assert st.second_lang_combo.currentData() == "en" and st.second_lang_combo.currentText() == "Английский"
    assert st.lang_combo.lineEdit().text() == "Французский"
    assert st.collect() == before                # saved codes unchanged

    switch("de")
    assert st.lang_combo.currentText() == "Französisch"
    assert st.collect() == before


def test_auto_and_none_selections_survive_a_switch(main_window, switch):
    st = main_window.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("auto"))
    switch("ru")
    assert st.lang_combo.currentData() == "auto" and st.lang_combo.currentText() == "Автоопределение"
    assert st.second_lang_combo.currentData() == "" and st.second_lang_combo.currentText() == "Нет"
    assert not st.second_lang_combo.isEnabled()       # Auto still disables the second language


def test_switch_does_not_persist_or_emit_param_changes(main_window, switch, monkeypatch):
    st = main_window.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("ru"))
    st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData("en"))
    saves, emitted = [], []
    monkeypatch.setattr(store, "save_settings", lambda s: saves.append(dict(s)))
    st.paramsChanged.connect(lambda: emitted.append(1))

    switch("ru")
    switch("ar")
    switch("en")

    assert saves == [] and emitted == []


def test_switch_keeps_bilingual_vad_state(main_window, switch):
    st = main_window.settings_tab
    st.vad_switch.setChecked(False)
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("ru"))
    st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData("en"))
    assert st._vad_forced and st.vad_switch.isChecked() and not st.vad_switch.isEnabled()
    user_vad = st._vad_user

    switch("de")

    assert st._vad_forced and st.vad_switch.isChecked() and not st.vad_switch.isEnabled()
    assert st._vad_user == user_vad
    assert st.collect()["second_language"] == "en"


def test_user_edit_after_a_switch_still_persists(main_window, switch, monkeypatch):
    st = main_window.settings_tab
    switch("ru")
    saves = []
    monkeypatch.setattr(store, "save_settings", lambda s: saves.append(dict(s)))
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("de"))
    assert saves and saves[-1]["language"] == "de"


# ---------------------------------------------------------------- completer

def test_completer_also_finds_the_english_name_and_selects_the_code(main_window, switch):
    switch("ru")
    st = main_window.settings_tab
    c = st.lang_combo.completer()
    c.setCompletionPrefix("germ")
    assert c.completionCount() == 1 and c.currentCompletion() == "German"
    c.activated[str].emit("German")
    assert st.lang_combo.currentData() == "de"
    st.second_lang_combo.completer().activated[str].emit("japanese")
    assert st.second_lang_combo.currentData() == "ja"


def test_completer_has_no_duplicate_entries_and_second_combo_has_none(main_window, switch):
    st = main_window.settings_tab
    for loc in ("en", "ru", "zh_CN"):
        switch(loc)
        for combo in (st.lang_combo, st.second_lang_combo):
            names = combo.completer().model().stringList()
            assert len(names) == len(set(names)), loc
        assert st.second_lang_combo.itemText(0) in st.second_lang_combo.completer().model().stringList()


def test_completer_follows_the_switch(main_window, switch):
    st = main_window.settings_tab
    c = st.lang_combo.completer()
    c.setCompletionPrefix("japan")
    assert c.completionCount() == 1 and c.currentCompletion() == "Japanese"
    switch("ru")
    c = st.lang_combo.completer()
    c.setCompletionPrefix("япон")
    assert c.currentCompletion() == "Японский"
    c.setCompletionPrefix("нем")
    assert c.completionCount() == 1 and c.currentCompletion() == "Немецкий"
    c.setCompletionPrefix("ПОРТУГ")                        # case-insensitive
    assert c.currentCompletion() == "Португальский"


# ---------------------------------------------------------------- helpers / catalogs

def test_display_name_helper_falls_back(qapp):
    assert params.language_display_name("not-a-code") == "not-a-code"
    assert params.language_display_name("ja") == "Japanese"      # no ja-name translator: English source


def _languages_context(locale):
    root = ET.parse(os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.ts")).getroot()
    for ctx in root.findall("context"):
        if ctx.find("name").text == "Languages":
            return {m.find("source").text: m.find("translation") for m in ctx.findall("message")}
    raise AssertionError("no Languages context")


def test_languages_context_covers_every_source_name_in_every_catalog():
    expected = set(params.LANGUAGE_NAMES.values())
    for loc in i18n.SUPPORTED_UI_LOCALE_CODES:
        assert set(_languages_context(loc)) == expected, loc


@pytest.mark.parametrize("locale", NON_EN)
def test_languages_are_finished_and_script_clean(locale):
    script = {"ru": r"[А-Яа-яЁё\- ]+", "zh_CN": r"[一-鿿]+", "hi": r"[ऀ-ॿ ]+",
              "ar": r"[؀-ۿ ]+"}.get(locale)
    for src, tr in _languages_context(locale).items():
        assert tr.get("type") != "unfinished" and tr.text, (locale, src)
        assert "%" not in tr.text
        if script:
            assert re.fullmatch(script, tr.text), (locale, src, tr.text)
