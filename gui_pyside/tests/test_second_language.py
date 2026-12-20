# coding: utf-8
"""Bilingual mode (a second spoken language): store default/back-compat,
the Settings switch + picker (disabled on Auto, same-as-primary -> off, VAD forced on
and restored), engine args (--second-language only when set, never with
--no-vad), the profile chip, the batch-queue snapshot, and Live staying
single-language. All offscreen, settings stubbed (no_live_workers)."""
import json

import pytest
from PySide6.QtWidgets import QLabel

import store
from task_tab import QueuedFile
from test_live_lifecycle import FakeLiveTranscribeWorker, live_tt  # noqa: F401 -- live_tt is a fixture


def _set_lang(st, code):
    st.lang_combo.setCurrentIndex(st.lang_combo.findData(code))


def _set_second(st, code):
    """What a user does: "" = switch off; a code = switch on, then pick it."""
    st.second_lang_switch.setChecked(bool(code), emit=True)
    if code:
        st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData(code))


def _chips(tt):
    return [tt.chips_flow.itemAt(i).widget().text() for i in range(tt.chips_flow.count())
            if isinstance(tt.chips_flow.itemAt(i).widget(), QLabel)]


# ---------------------------------------------------------------- store

def test_old_settings_file_without_key_loads(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"language": "ru", "vad": False}), encoding="utf-8")
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    s = store.load_settings()
    assert s["second_language"] == ""
    assert s["vad"] is False


# ---------------------------------------------------------------- settings row

def test_default_is_off_and_rows_sit_between_language_and_translate(main_window):
    st = main_window.settings_tab
    assert st.collect()["second_language"] == ""
    assert not st.second_lang_switch.isChecked() and not st.second_lang_combo.isEnabled()
    lay = st.params_card.layout()
    order = [lay.itemAt(i).widget() for i in range(lay.count())]
    i_lang = order.index(st.language_row)
    assert order.index(st.second_language_row) == i_lang + 2  # divider in between
    assert order.index(st.second_lang_picker_row) == i_lang + 3
    assert order.index(st.translate_row) == i_lang + 5


def test_second_combo_is_language_list_without_auto_or_empty_item(main_window):
    st = main_window.settings_tab
    codes = [st.second_lang_combo.itemData(i) for i in range(st.second_lang_combo.count())]
    assert "" not in codes and "auto" not in codes
    assert set(codes) == set(st.lang_combo.itemData(i) for i in range(st.lang_combo.count())) - {"auto"}
    assert st.second_lang_combo.isEditable() and st.second_lang_combo.completer() is not None


@pytest.mark.parametrize("primary, default", [("ru", "en"), ("en", "ru")])
def test_switch_on_picks_remembered_or_default_and_off_saves_empty(main_window, no_live_workers, primary, default):
    st = main_window.settings_tab
    _set_lang(st, primary)
    st.second_lang_switch.setChecked(True, emit=True)
    assert st.second_lang_combo.isEnabled()
    assert st.collect()["second_language"] == default == no_live_workers["second_language"]
    st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData("de"))
    st.second_lang_switch.setChecked(False, emit=True)
    assert st.collect()["second_language"] == "" == no_live_workers["second_language"]
    assert not st.second_lang_combo.isEnabled()
    st.second_lang_switch.setChecked(True, emit=True)
    assert st.collect()["second_language"] == "de"


@pytest.mark.parametrize("saved, on", [("", False), ("de", True), ("xx", False), ("auto", False)])
def test_saved_value_maps_to_switch_state(qapp, no_live_workers, monkeypatch, saved, on):
    from conftest import make_fake_settings
    from settings_tab import SettingsTab

    monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(language="ru", second_language=saved))
    st = SettingsTab(lambda: "")
    assert st.second_lang_switch.isChecked() is on
    assert st.collect()["second_language"] == (saved if on else "")
    assert st.second_lang_combo.currentData() == (saved if on else "en")
    st.deleteLater()


def test_second_language_is_collected_and_persisted(main_window, no_live_workers):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    assert st.collect()["second_language"] == "en"
    assert no_live_workers["second_language"] == "en"


def test_disabled_with_tooltip_on_auto_and_reenabled(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    _set_lang(st, "auto")
    for w in (st.second_lang_switch, st.second_lang_combo):
        assert not w.isEnabled()
        assert w.toolTip()
    _set_lang(st, "ru")
    assert st.second_lang_switch.isEnabled() and st.second_lang_combo.isEnabled()


def test_auto_ignores_a_chosen_second_language_but_remembers_it(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    _set_lang(st, "auto")
    assert st.collect()["second_language"] == ""
    assert st.vad_switch.isEnabled()
    _set_lang(st, "ru")
    assert st.collect()["second_language"] == "en"


def test_same_as_primary_is_treated_as_none(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "ru")
    assert st.collect()["second_language"] == ""
    assert not st.second_lang_switch.isChecked()
    assert st.vad_switch.isEnabled()


def test_changing_primary_to_equal_the_second_resets_second(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    _set_lang(st, "en")
    assert st.collect()["second_language"] == ""
    assert not st.second_lang_switch.isChecked()
    assert st.second_lang_combo.currentData() == "ru"  # the cleared pick isn't offered again


def test_vad_forced_on_and_disabled_when_bilingual_then_restored(main_window, no_live_workers):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    st.vad_switch.setChecked(False, emit=True)
    assert st.collect()["vad"] is False
    _set_second(st, "en")
    assert st.vad_switch.isChecked() and not st.vad_switch.isEnabled()
    assert st.vad_switch.toolTip()
    assert st.collect()["vad"] is True
    assert no_live_workers["vad"] is False, "persisted VAD must stay the user's own choice"
    _set_second(st, "")
    assert st.vad_switch.isEnabled() and not st.vad_switch.isChecked()
    assert st.vad_switch.toolTip() == ""
    assert st.collect()["vad"] is False


def test_vad_on_choice_also_restored(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    st.vad_switch.setChecked(True, emit=True)
    _set_second(st, "en")
    _set_second(st, "")
    assert st.vad_switch.isChecked() and st.vad_switch.isEnabled()


def test_loading_saved_bilingual_settings_restores_state(qapp, no_live_workers, monkeypatch):
    from conftest import make_fake_settings
    from settings_tab import SettingsTab

    monkeypatch.setattr(store, "load_settings",
                        lambda: make_fake_settings(language="ru", second_language="de", vad=False))
    st = SettingsTab(lambda: "")
    assert st.collect()["second_language"] == "de"
    assert st.vad_switch.isChecked() and not st.vad_switch.isEnabled()
    _set_second(st, "")
    assert not st.vad_switch.isChecked(), "the saved user choice (vad=False) comes back"
    st.deleteLater()


# ---------------------------------------------------------------- engine args

def test_build_args_omits_flag_by_default(main_window):
    assert "--second-language" not in main_window.task_tab._build_args()


def test_build_args_contains_flag_when_set(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    args = main_window.task_tab._build_args()
    i = args.index("--second-language")
    assert args[i + 1] == "en"
    assert args[args.index("--language") + 1] == "ru"


def test_build_args_never_combines_second_language_with_no_vad(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    st.vad_switch.setChecked(False, emit=True)
    _set_second(st, "en")
    args = main_window.task_tab._build_args()
    assert "--second-language" in args and "--no-vad" not in args


def test_build_args_defense_in_depth_with_a_hostile_snapshot(main_window):
    tt = main_window.task_tab
    base = main_window.settings_tab.collect()
    tt._active_run_settings = {**base, "language": "ru", "second_language": "en", "vad": False}
    args = tt._build_args()
    assert "--second-language" in args and "--no-vad" not in args
    for bad in ({"language": "auto", "second_language": "en", "vad": False},
                {"language": "ru", "second_language": "ru", "vad": False}):
        tt._active_run_settings = {**base, **bad}
        args = tt._build_args()
        assert "--second-language" not in args
        assert "--no-vad" in args  # plain single-language behaviour is unchanged


# ---------------------------------------------------------------- chip

def test_chip_shows_both_languages(main_window):
    st, tt = main_window.settings_tab, main_window.task_tab
    _set_lang(st, "ru")
    tt._update_chips()
    assert "ru" in _chips(tt) and "ru + en" not in _chips(tt)
    _set_second(st, "en")
    tt._update_chips()
    assert "ru + en" in _chips(tt) and "ru" not in _chips(tt)
    assert "VAD" in _chips(tt)


def test_chip_ignores_second_language_on_auto(main_window):
    st, tt = main_window.settings_tab, main_window.task_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    _set_lang(st, "auto")
    tt._update_chips()
    assert "auto" in _chips(tt)
    assert not any("+" in c for c in _chips(tt))


# ---------------------------------------------------------------- queue snapshot

def test_queue_snapshot_carries_second_language(main_window, tmp_path):
    st, tt = main_window.settings_tab, main_window.task_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    f = tmp_path / "a.wav"
    f.write_bytes(b"x")
    sc = st.collect()
    tt._batch_queue = [QueuedFile(str(f), dict(sc))]
    _set_second(st, "")  # flipped after queueing: the queued file must not change
    tt._active_run_settings = tt._batch_queue[0].settings
    args = tt._build_args()
    assert args[args.index("--second-language") + 1] == "en"
    assert "--no-vad" not in args


# ---------------------------------------------------------------- Live

def test_live_session_launch_never_gets_the_flag(live_tt):
    tt, _started = live_tt
    st = tt.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    tt._live_window.live_panel.start_stop_btn.click()
    assert FakeLiveTranscribeWorker.instances
    args = FakeLiveTranscribeWorker.instances[0].args
    assert "--live-session" in args and "--second-language" not in args
    assert args[args.index("--language") + 1] == "ru"


# ---------------------------------------------------------------- retranslate

def test_retranslate_reapplies_new_strings(main_window):
    st = main_window.settings_tab
    _set_lang(st, "auto")
    st.second_language_row._label.setText("zzz")
    st.second_language_row._sub_label.setText("zzz")
    st.second_lang_picker_row._label.setText("zzz")
    st.second_lang_combo.setToolTip("")
    st.retranslate_ui()
    assert st.second_language_row._label.text() == "Second language"
    assert st.second_language_row._sub_label.text() == "The recording has speech in two languages"
    assert st.second_lang_picker_row._label.text() == "Other language"
    assert "Auto-detect" in st.second_lang_combo.toolTip()
    _set_lang(st, "ru")
    _set_second(st, "en")
    st.vad_switch.setToolTip("")
    st.retranslate_ui()
    assert "second language" in st.vad_switch.toolTip()
