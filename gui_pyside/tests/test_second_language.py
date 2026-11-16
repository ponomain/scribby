# coding: utf-8
"""Bilingual mode (a second spoken language): store default/back-compat,
the Settings row (disabled on Auto, same-as-primary -> None, VAD forced on
and restored), engine args (--second-language only when set, never with
--no-vad), the profile chip, the batch-queue snapshot, and Live staying
single-language. All offscreen, settings stubbed (no_live_workers)."""
import json

import pytest
from PySide6.QtWidgets import QLabel

import store
import task_tab
from task_tab import QueuedFile
from workers import build_live_session_args


def _set_lang(st, code):
    st.lang_combo.setCurrentIndex(st.lang_combo.findData(code))


def _set_second(st, code):
    st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData(code))


def _chips(tt):
    return [tt.chips_flow.itemAt(i).widget().text() for i in range(tt.chips_flow.count())
            if isinstance(tt.chips_flow.itemAt(i).widget(), QLabel)]


# ---------------------------------------------------------------- store

def test_store_default_is_none():
    assert store.DEFAULT_SETTINGS["second_language"] == ""


def test_old_settings_file_without_key_loads(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"language": "ru", "vad": False}), encoding="utf-8")
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    s = store.load_settings()
    assert s["second_language"] == ""
    assert s["vad"] is False


def test_second_language_round_trips_through_the_file(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "SETTINGS_DIR", str(tmp_path))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(tmp_path / "settings.json"))
    s = store.load_settings()
    s["second_language"] = "en"
    store.save_settings(s)
    assert store.load_settings()["second_language"] == "en"


def test_wrong_typed_second_language_falls_back(monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"second_language": 5}), encoding="utf-8")
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    assert store.load_settings()["second_language"] == ""


# ---------------------------------------------------------------- settings row

def test_default_is_none_and_row_sits_between_language_and_translate(main_window):
    st = main_window.settings_tab
    assert st.collect()["second_language"] == ""
    assert st.second_lang_combo.currentData() == ""
    assert st.second_lang_combo.itemText(0) == "None"
    lay = st.params_card.layout()
    order = [lay.itemAt(i).widget() for i in range(lay.count())]
    i_lang = order.index(st.language_row)
    assert order.index(st.second_language_row) == i_lang + 2  # divider in between
    assert order.index(st.translate_row) == i_lang + 4


def test_second_combo_is_language_list_without_auto(main_window):
    st = main_window.settings_tab
    codes = [st.second_lang_combo.itemData(i) for i in range(st.second_lang_combo.count())]
    assert codes[0] == ""
    assert "auto" not in codes
    assert set(codes[1:]) == set(st.lang_combo.itemData(i) for i in range(st.lang_combo.count())) - {"auto"}
    assert st.second_lang_combo.isEditable() and st.second_lang_combo.completer() is not None


def test_second_language_is_collected_and_persisted(main_window, no_live_workers):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    assert st.collect()["second_language"] == "en"
    assert no_live_workers["second_language"] == "en"


def test_disabled_with_tooltip_on_auto_and_reenabled(main_window):
    st = main_window.settings_tab
    _set_lang(st, "auto")
    assert not st.second_lang_combo.isEnabled()
    assert st.second_lang_combo.toolTip()
    _set_lang(st, "ru")
    assert st.second_lang_combo.isEnabled()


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
    assert st.second_lang_combo.currentData() == ""
    assert st.vad_switch.isEnabled()


def test_changing_primary_to_equal_the_second_resets_second(main_window):
    st = main_window.settings_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    _set_lang(st, "en")
    assert st.collect()["second_language"] == ""
    assert st.second_lang_combo.currentData() == ""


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

def test_live_args_builder_has_no_second_language():
    args = build_live_session_args("ru", "cpu", "int8")
    assert "--second-language" not in args
    with pytest.raises(TypeError):
        build_live_session_args("ru", "cpu", "int8", "en")


def test_live_session_launch_never_gets_the_flag(main_window, monkeypatch, tmp_path):
    from test_live_lifecycle import FakeLiveCaptureWorker, FakeLiveTranscribeWorker

    FakeLiveTranscribeWorker.instances = []
    FakeLiveCaptureWorker.instances = []
    monkeypatch.setattr(task_tab, "LiveTranscribeWorker", FakeLiveTranscribeWorker)
    monkeypatch.setattr(task_tab, "LiveCaptureWorker", FakeLiveCaptureWorker)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    st, tt = main_window.settings_tab, main_window.task_tab
    _set_lang(st, "ru")
    _set_second(st, "en")
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: None)
    tt._on_open_live_window()
    tt._live_window.live_panel.start_stop_btn.click()
    try:
        assert FakeLiveTranscribeWorker.instances
        args = FakeLiveTranscribeWorker.instances[0].args
        assert "--live-session" in args and "--second-language" not in args
        assert args[args.index("--language") + 1] == "ru"
    finally:
        for w in FakeLiveTranscribeWorker.instances + FakeLiveCaptureWorker.instances:
            w.running = False


# ---------------------------------------------------------------- retranslate

def test_retranslate_reapplies_new_strings(main_window):
    st = main_window.settings_tab
    _set_lang(st, "auto")
    st.second_language_row._label.setText("zzz")
    st.second_lang_combo.setItemText(0, "zzz")
    st.second_lang_combo.setToolTip("")
    st.retranslate_ui()
    assert st.second_language_row._label.text() == "Second language"
    assert st.second_lang_combo.itemText(0) == "None"
    assert "Auto-detect" in st.second_lang_combo.toolTip()
    _set_lang(st, "ru")
    _set_second(st, "en")
    st.vad_switch.setToolTip("")
    st.retranslate_ui()
    assert "second language" in st.vad_switch.toolTip()
