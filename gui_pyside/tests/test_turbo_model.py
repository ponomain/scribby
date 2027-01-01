# coding: utf-8
"""Whisper Large v3 Turbo in the GUI: no translation, the Hindi warning, its own cache folder."""
import pytest

import params
import store


def _set_model(st, model):
    st.model_combo.setCurrentIndex(st.model_combo.findData(model))


@pytest.mark.parametrize("leave", [
    lambda st: _set_model(st, "large-v3"),
    lambda st: st.apply_recommended(),
], ids=["list", "reset-to-recommended"])
def test_turbo_blocks_translation_and_gives_the_choice_back(main_window, no_live_workers, leave):
    st = main_window.settings_tab
    _set_model(st, "large-v3")
    st.translate_switch.setChecked(True, emit=True)
    assert st.collect()["translate"] is True

    _set_model(st, params.TURBO_MODEL)
    assert st.collect()["translate"] is False
    assert not st.translate_switch.isEnabled() and not st.translate_switch.isChecked()
    assert "large-v3-turbo" in st.translate_switch.toolTip()
    assert no_live_workers["translate"] is True, "the user's own choice stays on disk"

    leave(st)
    assert st.collect()["translate"] is True
    assert st.translate_switch.isEnabled() and st.translate_switch.toolTip() == ""


def test_saved_turbo_with_translation_on_starts_without_it(qapp, no_live_workers, monkeypatch):
    from conftest import make_fake_settings
    from settings_tab import SettingsTab

    monkeypatch.setattr(store, "load_settings",
                        lambda: make_fake_settings(model=params.TURBO_MODEL, translate=True))
    st = SettingsTab(lambda: "")
    try:
        assert st.collect()["translate"] is False and not st.translate_switch.isEnabled()
        _set_model(st, "large-v3")
        assert st.collect()["translate"] is True
    finally:
        st.deleteLater()


@pytest.mark.parametrize("model,language,second,warned", [
    ("large-v3-turbo", "hi", "", True),
    ("large-v3-turbo", "en", "hi", True),
    ("large-v3-turbo", "en", "", False),
    ("large-v3", "hi", "", False),
])
def test_hindi_warning(main_window, model, language, second, warned):
    st, tt = main_window.settings_tab, main_window.task_tab
    _set_model(st, model)
    st.lang_combo.setCurrentIndex(st.lang_combo.findData(language))
    if second:
        st.second_lang_switch.setChecked(True, emit=True)
        st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData(second))
    tt._revalidate()
    assert any("Hindi" in w for w in tt.hw_warnings) is warned


def test_turbo_counts_as_downloaded_only_from_its_own_repo(tmp_path, monkeypatch):
    import huggingface_hub.constants as constants

    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(tmp_path))
    for repo, cached in (("Systran", False), ("dropbox-dash", True)):
        snapshot = tmp_path / f"models--{repo}--faster-whisper-large-v3-turbo" / "snapshots" / "abc"
        snapshot.mkdir(parents=True)
        (snapshot / "model.bin").write_bytes(b"x")
        assert params.model_cached("large-v3-turbo") is cached
