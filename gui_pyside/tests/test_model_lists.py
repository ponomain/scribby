# coding: utf-8
"""Settings -> Recognition: the "Model" and "Precision" lists."""
import huggingface_hub.constants as constants
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent

import params
import store


def _pick(combo, value):
    combo.setCurrentIndex(combo.findData(value))


def test_items_follow_models_and_mark_downloaded(main_window, tmp_path, monkeypatch):
    combo = main_window.settings_tab.model_combo
    assert [combo.itemData(i) for i in range(combo.count())] == params.MODELS
    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(tmp_path))
    snapshot = tmp_path / "models--Systran--faster-whisper-small" / "snapshots" / "abc"
    snapshot.mkdir(parents=True)
    (snapshot / "model.bin").write_bytes(b"x")
    combo.showPopup()
    combo.hidePopup()
    assert [m for i, m in enumerate(params.MODELS) if "downloaded" in combo.itemText(i)] == ["small"]


def test_turbo_note_only_for_turbo(main_window):
    st = main_window.settings_tab
    for model in (params.TURBO_MODEL, "large-v3"):
        _pick(st.model_combo, model)
        assert ("Can't translate" in st.model_row._sub_label.text()) is (model == params.TURBO_MODEL)


def test_cpu_shows_int8_and_remembers_gpu_choice(main_window, no_live_workers):
    st = main_window.settings_tab
    st._set_device("cuda")
    _pick(st.compute_combo, "float16")

    st.device_seg.setCurrent("cpu", emit=True)
    assert not st.compute_combo.model().item(st.compute_combo.findData("float16")).isEnabled()
    assert st.collect()["compute_type"] == "int8"
    assert no_live_workers["compute_type"] == "float16"

    st.device_seg.setCurrent("cuda", emit=True)
    assert st.collect()["compute_type"] == "float16"


def test_saved_gpu_precision_survives_a_start_without_cuda(qapp, no_live_workers, monkeypatch):
    from conftest import make_fake_settings
    from settings_tab import SettingsTab

    monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(
        device="cuda", compute_type="float16", system={"cuda_available": False}))
    st = SettingsTab(lambda: "")
    try:
        assert (st.collect()["device"], st.collect()["compute_type"]) == ("cpu", "int8")
        assert no_live_workers["compute_type"] == "float16"
    finally:
        st.deleteLater()


def test_wheel_over_closed_list_keeps_value(main_window, qapp):
    combo = main_window.settings_tab.model_combo
    _pick(combo, "small")
    combo.setFocus()
    qapp.sendEvent(combo, QWheelEvent(
        QPointF(5, 5), QPointF(5, 5), QPoint(), QPoint(0, -120), Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
    assert combo.currentData() == "small"
