# coding: utf-8
"""Settings -> Recognition: options that don't fit in this computer's memory."""
import pytest

import params
import store
from conftest import make_fake_settings

ONNX = ["gigaam-v4", "parakeet-v3"]


def _gpu(vram):
    return {"cuda_available": True, "vram_gb": vram, "ram_gb": 32.0}


@pytest.fixture
def open_tab(qapp, no_live_workers, monkeypatch):
    from settings_tab import SettingsTab

    monkeypatch.setattr(SettingsTab, "start_system_scan", lambda self, first_run=False: None)
    tabs = []

    def build(system, **settings):
        monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(system=system, **settings))
        tabs.append(SettingsTab(lambda: ""))
        return tabs[-1]

    yield build
    for tab in tabs:
        tab.deleteLater()


def _greyed(combo):
    return [combo.itemData(i) for i in range(combo.count()) if not combo.model().item(i).isEnabled()]


def _marked(combo):
    return [combo.itemData(i) for i in range(combo.count()) if "won't fit" in combo.itemText(i)]


def _greyed_engines(st):
    return [key for key, button in st.engine_seg._buttons.items() if not button.isEnabledTo(st.engine_seg)]


def _shown(st):
    sc = st.collect()
    return sc["engine"], sc["model"], sc["compute_type"]


@pytest.mark.parametrize("vram, models, computes, engines", [
    (2, ["large-v2", "large-v3"],
     {"medium": ["float16", "float32"], "large-v3-turbo": ["float16", "float32"]}, ONNX),
    (3, [], {"large-v3": ["float16", "float32"], "medium": ["float32"], "large-v3-turbo": ["float32"]},
     ["parakeet-v3"]),
    (4, [], {"large-v3": ["float16", "float32"], "medium": ["float32"], "large-v3-turbo": ["float32"]}, []),
    (6, [], {"large-v3": ["float32"], "medium": []}, []),
    (8, [], {"large-v3": []}, []),
])
def test_greyed_items_by_video_memory(open_tab, vram, models, computes, engines):
    st = open_tab(_gpu(vram), device="cuda")
    assert _greyed(st.model_combo) == _marked(st.model_combo) == models
    assert _greyed_engines(st) == engines
    assert all("won't fit" in st.engine_seg._buttons[key].toolTip() for key in engines)
    for model, expected in computes.items():
        st.model_combo.setCurrentIndex(params.MODELS.index(model))
        assert _greyed(st.compute_combo) == _marked(st.compute_combo) == expected


def test_onnx_engine_greys_precision_by_the_live_model(open_tab):
    st = open_tab(_gpu(4), device="cuda", model="large-v3", engine="parakeet-v3")
    assert _greyed(st.compute_combo) == []
    st.engine_seg.setCurrent("whisper", emit=True)
    assert _greyed(st.compute_combo) == ["float16", "float32"]


def test_cpu_greys_only_what_exceeds_ram(open_tab):
    st = open_tab({**_gpu(2), "ram_gb": 7.8}, device="cpu", model="large-v3")
    assert _greyed(st.model_combo) == _greyed_engines(st) == []
    assert _greyed(st.compute_combo) == ["int8_float16", "float16", "float32"]
    assert _marked(st.compute_combo) == ["float32"]


@pytest.mark.parametrize("system", [None, {"error": "x"}])
def test_unknown_memory_greys_nothing(open_tab, system):
    st = open_tab(system, device="cuda", engine="parakeet-v3", model="large-v3", compute_type="float32")
    assert _greyed(st.model_combo) == _greyed(st.compute_combo) == _greyed_engines(st) == []
    assert _shown(st) == ("parakeet-v3", "large-v3", "float32")


def test_blocked_choice_is_substituted_and_kept(open_tab, no_live_workers):
    chosen = ("parakeet-v3", "large-v3", "float16")
    st = open_tab(_gpu(2), device="cuda", engine=chosen[0], model=chosen[1], compute_type=chosen[2])
    assert _shown(st) == ("whisper", "medium", "int8_float16")
    assert st.model_combo.isEnabled()

    st.lang_combo.setCurrentIndex(st.lang_combo.findData("de"))
    saved = no_live_workers
    assert (saved["engine"], saved["model"], saved["compute_type"]) == chosen

    st._on_scan_done(_gpu(12), False, None)
    assert _shown(st) == chosen
    assert not st.model_combo.isEnabled()


def test_reset_on_a_small_card_picks_the_cpu_and_replaces_the_kept_choice(main_window, no_live_workers):
    st, task = main_window.settings_tab, main_window.task_tab
    st._on_scan_done(_gpu(12), False, None)
    st._set_device("cuda")
    st.model_combo.setCurrentIndex(params.MODELS.index("large-v3"))
    st.engine_seg.setCurrent("parakeet-v3", emit=True)
    st._on_scan_done(_gpu(2), False, None)

    st.reset_link.click()
    task._revalidate()
    saved = no_live_workers
    assert (saved["device"], saved["engine"], saved["model"], saved["compute_type"]) == (
        "cpu", "whisper", "small", "int8")
    assert not any("⛔" in w for w in task.hw_warnings)
