# coding: utf-8
"""First-run defaults (user decision 2026-11-12: "language follows the UI
language, no preset").

- A new installation has no terminology preset ("none") and its spoken
  language follows the UI language: settings.json stores "language": "" =
  automatic (like "summary_model" ""), and the Language combo shows
  params.spoken_language_for_ui_locale(ui_language). While automatic, a UI
  language switch moves it too; any pick in the Language combo makes it
  explicit for good.
- An existing settings.json keeps its saved values: "ru" stays, also across
  a UI language switch, and "android" (a built-in preset in older versions)
  stays while the user's android.json exists, else falls back to "none".

Goes through the REAL store.load_settings()/save_settings() against a
settings.json in tmp_path, never the real %APPDATA%."""
import json
from pathlib import Path

import pytest

import glossaries
import i18n
import params
import store

_REAL_LOAD = store.load_settings
_REAL_SAVE = store.save_settings


@pytest.fixture
def real_store(monkeypatch, tmp_path, no_live_workers):
    settings_dir = tmp_path / "appdata" / "Scribby"
    settings_dir.mkdir(parents=True)
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_dir / "settings.json"))
    monkeypatch.setattr(store, "load_settings", lambda: _REAL_LOAD())
    monkeypatch.setattr(store, "save_settings", lambda s: _REAL_SAVE(s))
    return settings_dir / "settings.json"


@pytest.fixture
def make_window(qapp, real_store):
    from main import MainWindow

    windows = []

    def make():
        win = MainWindow()
        windows.append(win)
        return win

    yield make
    for win in windows:
        win._on_ui_language_changed("en")  # don't leak an installed locale into later tests
        win.close()
        win.deleteLater()


def _write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _new_install(path, **extra):
    """What a brand-new settings.json holds once the first system scan has
    run: none of the recognition keys yet. (No file at
    all would start a real system-scan subprocess; the language/preset
    defaults come from DEFAULT_SETTINGS either way.)"""
    from conftest import FAKE_SYSTEM

    _write(path, {"first_run_done": True, "system": dict(FAKE_SYSTEM), **extra})


def _on_disk(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _switch_ui(win, locale):
    combo = win.settings_tab.ui_lang_combo
    combo.setCurrentIndex(combo.findData(locale))


# ---------------------------------------------------------------- defaults / mapping

SPOKEN_LANGUAGE_FOR = {
    "en": "en", "ru": "ru", "zh_CN": "zh", "hi": "hi", "es": "es",
    "fr": "fr", "ar": "ar", "pt_BR": "pt", "de": "de",
}


@pytest.mark.parametrize("locale", i18n.SUPPORTED_UI_LOCALE_CODES)
def test_every_ui_locale_maps_to_a_spoken_language(locale):
    code = SPOKEN_LANGUAGE_FOR[locale]
    assert params.spoken_language_for_ui_locale(locale) == code
    assert code in params.LANGUAGES and code != "auto"


@pytest.mark.parametrize("bad", [None, "", "xx", "zz_ZZ", 5])
def test_unknown_ui_locale_falls_back_to_english(bad):
    assert params.spoken_language_for_ui_locale(bad) == "en"


# ---------------------------------------------------------------- new installation

def test_new_install_gets_english_and_no_glossary(make_window, real_store):
    _new_install(real_store)
    win = make_window()
    sc = win.settings_tab.collect()
    assert sc["language"] == "en"
    assert sc["prompt_preset"] == "none"
    win.task_tab.audio_path = r"C:\fake\talk.wav"
    args = win.task_tab._build_args()
    assert args[args.index("--language") + 1] == "en"
    assert not any(a.startswith("--prompt") for a in args)


def test_new_install_keeps_automatic_on_disk(make_window, real_store):
    _new_install(real_store)
    win = make_window()
    win.settings_tab._persist()
    data = _on_disk(real_store)
    assert data["language"] == ""
    assert data["prompt_preset"] == "none"


def test_first_launch_closed_before_the_scan_result_never_saves_cuda(make_window, real_store, monkeypatch):
    """A CPU-only VM (2026-12-20): the window was closed (or the session
    ended) before the first system scan reported, and close's
    TaskTab._persist() wrote the defaults. The scan never finishes here."""
    import settings_tab

    monkeypatch.setattr(settings_tab.SettingsTab, "start_system_scan", lambda self, first_run=False: None)
    assert not real_store.exists()
    win = make_window()
    assert win.settings_tab.device_seg.currentKey() == "cpu"
    win.task_tab._persist()
    data = _on_disk(real_store)
    assert data["device"] == "cpu"
    assert data["compute_type"] not in ("float16", "int8_float16")
    assert data["first_run_done"] is False  # the next launch scans again


def test_automatic_language_follows_ui_language_switches(make_window, real_store):
    _new_install(real_store)
    win = make_window()
    _switch_ui(win, "de")
    assert win.settings_tab.collect()["language"] == "de"
    _switch_ui(win, "zh_CN")
    assert win.settings_tab.collect()["language"] == "zh"
    assert _on_disk(real_store)["language"] == ""
    assert _on_disk(real_store)["ui_language"] == "zh_CN"


def test_automatic_language_survives_restart_and_follows_saved_ui(make_window, real_store):
    _new_install(real_store)
    first = make_window()
    _switch_ui(first, "pt_BR")
    second = make_window()
    assert second.settings_tab.collect()["language"] == "pt"


def test_picking_a_language_makes_it_explicit(make_window, real_store):
    _new_install(real_store)
    win = make_window()
    st = win.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("fr"))
    assert _on_disk(real_store)["language"] == "fr"
    _switch_ui(win, "ru")
    assert st.collect()["language"] == "fr"
    assert _on_disk(real_store)["language"] == "fr"


def test_reselecting_the_shown_language_makes_it_explicit(make_window, real_store):
    """Choosing the item already shown (English) changes no index, but is a
    real choice: it must stop following the UI language."""
    _new_install(real_store)
    win = make_window()
    st = win.settings_tab
    st.lang_combo.activated.emit(st.lang_combo.currentIndex())
    assert _on_disk(real_store)["language"] == "en"
    _switch_ui(win, "es")
    assert st.collect()["language"] == "en"


def test_ui_switch_resets_a_second_language_equal_to_the_new_primary(make_window, real_store):
    _new_install(real_store, second_language="de")
    win = make_window()
    st = win.settings_tab
    assert st.collect()["second_language"] == "de"
    _switch_ui(win, "de")
    assert st.collect()["language"] == "de"
    assert st.collect()["second_language"] == ""


# ---------------------------------------------------------------- existing users

OLD_SETTINGS_JSON = """{
  "model": "large-v3",
  "language": "ru",
  "compute_type": "int8_float16",
  "beam_size": 5,
  "prompt_preset": "android",
  "device": "cuda",
  "vad": true,
  "speaker_mode": "auto",
  "speakers": "2",
  "output_dir": "",
  "generate_summary": false,
  "summary_model": "",
  "summary_template": "default",
  "system": {"cuda_available": false, "vram_gb": null, "ram_gb": 16.0, "cpu": "Fake CPU", "gpu": null},
  "first_run_done": true,
  "security_last_check": 9999999999,
  "security_result": {"findings": [], "outdated_count": 0},
  "theme": "dark",
  "ui_language": "en"
}"""


@pytest.mark.parametrize("preset_file_exists, expected_preset", [(True, "android"), (False, "none")])
def test_existing_settings_keep_russian_and_their_preset_if_its_file_exists(
        make_window, real_store, preset_file_exists, expected_preset):
    if preset_file_exists:
        glossaries_dir = Path(glossaries.GLOSSARIES_DIR)
        glossaries_dir.mkdir(parents=True)
        (glossaries_dir / "android.json").write_text(
            json.dumps({"name": "Android", "text": "Kotlin, Gradle."}), encoding="utf-8")
    real_store.write_text(OLD_SETTINGS_JSON, encoding="utf-8")
    win = make_window()
    sc = win.settings_tab.collect()
    assert sc["language"] == "ru"
    assert sc["prompt_preset"] == expected_preset
    win.settings_tab._persist()
    data = _on_disk(real_store)
    assert data["language"] == "ru"
    assert data["prompt_preset"] == expected_preset
    assert data["model"] == "large-v3"
    assert glossaries.get_glossary_text("android") == ("Kotlin, Gradle." if preset_file_exists else None)


def test_existing_language_does_not_follow_a_ui_switch(make_window, real_store):
    real_store.write_text(OLD_SETTINGS_JSON, encoding="utf-8")
    win = make_window()
    _switch_ui(win, "de")
    assert win.settings_tab.collect()["language"] == "ru"
    assert _on_disk(real_store)["language"] == "ru"
