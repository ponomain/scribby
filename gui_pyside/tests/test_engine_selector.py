# coding: utf-8
"""Settings -> Recognition: Whisper, GigaAM or Parakeet."""
import pytest

import glossaries
import params
import store
import task_tab
from gui_test_helpers import FakeTranscribeWorker, audio


def _pick(st, engine):
    st.engine_seg.setCurrent(engine, emit=True)


def _pick_language(st, code):
    st.lang_combo.setCurrentIndex(st.lang_combo.findData(code))


@pytest.fixture
def busy_whisper_settings(main_window, monkeypatch):
    """Every Whisper-only option in use."""
    monkeypatch.setattr(glossaries, "get_glossary_text", lambda key: "Kubernetes")
    st = main_window.settings_tab
    _pick_language(st, "de")
    st.translate_switch.setChecked(True, emit=True)
    st.vad_switch.setChecked(False, emit=True)
    return main_window


def test_engine_disables_and_restores(busy_whisper_settings, no_live_workers):
    st = busy_whisper_settings.settings_tab
    controls = [st.model_combo, st.beam_slider.slider,
                st.second_lang_switch, st.translate_switch, st.preset_combo, st.vad_switch]
    used_by_live = [st.compute_combo, st.lang_combo]
    before = st.collect()

    _pick(st, "parakeet-v3")
    assert all(c.isEnabled() and "With Parakeet" in c.toolTip() for c in used_by_live)
    assert "With Parakeet" in st.engine_row._sub_label.text()
    assert [c.isEnabled() for c in controls] == [False] * len(controls)
    assert all("Parakeet" in c.toolTip() for c in controls)
    assert st.device_seg.isEnabled()
    during = st.collect()
    assert (during["engine"], during["translate"], during["vad"]) == ("parakeet-v3", False, True)
    saved = no_live_workers
    assert (saved["engine"], saved["translate"], saved["vad"], saved["language"]) == ("parakeet-v3", True, False, "de")

    _pick(st, "whisper")
    assert st.collect() == before
    assert all(c.isEnabled() for c in controls)
    assert not any(c.toolTip() for c in used_by_live)


def test_reset_to_recommended_returns_to_whisper(busy_whisper_settings, no_live_workers):
    st = busy_whisper_settings.settings_tab
    st.system = {"cuda_available": True, "vram_gb": 12.0}
    _pick(st, "gigaam-v4")
    st.reset_link.click()
    # The controls GigaAM had turned off are back with the user's values.
    now = st.collect()
    assert (now["engine"], now["model"], now["translate"], now["vad"]) == ("whisper", "large-v3", True, False)
    assert st.model_combo.isEnabled() and st.vad_switch.isEnabled()
    assert no_live_workers["engine"] == "whisper"


@pytest.mark.parametrize("engine, vram, warned", [
    ("gigaam-v4", 4.0, False), ("parakeet-v3", 4.0, False), ("parakeet-v3", 3.5, True)])
def test_small_graphics_card_is_warned_about(main_window, engine, vram, warned):
    st, task = main_window.settings_tab, main_window.task_tab
    st.system = {"cuda_available": True, "vram_gb": vram}
    st._set_device("cuda")
    _pick(st, engine)
    task._revalidate()
    assert any("VRAM limit" in w for w in task.hw_warnings) is warned


@pytest.mark.parametrize("model, vram, speakers, expected, absent", [
    ("large-v3", 4.0, 2, ["lighter model", "Exact", "~2.9 GB"], ["CPU"]),
    ("large-v3", 4.0, 1, [], ["GB of video memory", "VRAM"]),
    # int8_float16 can't be picked here, so the advice is about int8.
    ("large-v3", 2.6, 2, ["lighter model", "Exact", "~2.5 GB"], ["~2.9 GB"]),
    ("tiny", 2.0, 2, ["Whisper needs", "Device to CPU", "Exact"], ["lighter model"]),
])
def test_whisper_memory_warning_gives_advice_that_helps(main_window, model, vram, speakers, expected, absent):
    st, task = main_window.settings_tab, main_window.task_tab
    st.system = {"cuda_available": True, "vram_gb": vram}
    st._set_device("cuda")
    st.model_combo.setCurrentIndex(params.MODELS.index(model))
    st.compute_combo.setCurrentIndex(params.COMPUTE_TYPES.index("int8_float16"))
    task.speakers_control.set_state("exact", speakers)
    task._revalidate()
    text = " ".join(w for w in task.hw_warnings if "VRAM" in w or "video memory" in w)
    assert all(part in text for part in expected) and not any(part in text for part in absent)


def test_build_args_for_onnx_engine(busy_whisper_settings):
    task = busy_whisper_settings.task_tab
    task.audio_path = r"C:\a.wav"
    _pick(busy_whisper_settings.settings_tab, "parakeet-v3")
    args = task._build_args()
    options = {a.split("=")[0] for a in args if a.startswith("--") and a != "--"}
    assert args[args.index("--model") + 1] == "parakeet-v3"
    assert options <= {"--model", "--device", "--output-dir", "--speakers", "--min-speakers", "--max-speakers"}


def _recognition(args):
    return args[args.index("--model"):]


@pytest.mark.parametrize("start", ["file", "queue", "live"])
def test_language_the_engine_does_not_know_runs_whisper(busy_whisper_settings, monkeypatch, tmp_path, start):
    monkeypatch.setattr(FakeTranscribeWorker, "instances", [])
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)
    st, task = busy_whisper_settings.settings_tab, busy_whisper_settings.task_tab
    task.speakers_control.set_state("exact", 1)  # needs no token
    clip = task.audio_path = audio(tmp_path)
    as_whisper = _recognition(task._build_args())
    _pick(st, "gigaam-v4")

    if start == "file":
        task._on_run_clicked()
    elif start == "live":
        task._on_live_session_finished(clip)
    else:
        task._batch_queue = [task_tab.QueuedFile(clip, dict(st.collect()))]
        _pick_language(st, "ru")
        task._maybe_advance_queue()

    assert "translate" in as_whisper and "de" in as_whisper
    assert [_recognition(worker.args) for worker in FakeTranscribeWorker.instances] == [as_whisper]


@pytest.mark.parametrize("engine, language, second, unknown", [
    ("gigaam-v4", "de", "", "German"),
    ("gigaam-v4", "ru", "de", "German"),
    ("gigaam-v4", "ru", "en", None),
    ("gigaam-v4", "auto", "", None),
    ("parakeet-v3", "de", "", None),
    ("parakeet-v3", "hi", "", "Hindi"),
])
def test_main_screen_says_when_whisper_replaces_the_engine(
        main_window, no_live_workers, engine, language, second, unknown):
    st, task = main_window.settings_tab, main_window.task_tab
    _pick_language(st, language)
    if second:
        st.second_lang_switch.setChecked(True, emit=True)
        st.second_lang_combo.setCurrentIndex(st.second_lang_combo.findData(second))
    _pick(st, engine)
    name = params.ENGINE_NAMES[engine]
    notes = [w for w in task.hw_warnings if "this run uses Whisper" in w]
    assert notes == ([f"ℹ {name} doesn't recognize {unknown}, so this run uses Whisper."] if unknown else [])
    assert st.model_combo.isEnabled() is bool(unknown)
    assert no_live_workers["engine"] == engine
    _pick_language(st, "en")
    st.second_lang_switch.setChecked(False, emit=True)
    assert not any("this run uses Whisper" in w for w in task.hw_warnings)


def test_whisper_fallback_keeps_to_the_memory_limits(main_window):
    st = main_window.settings_tab
    st.system = {"cuda_available": True, "vram_gb": 4.0}
    st._set_device("cuda")
    st.model_combo.setCurrentIndex(params.MODELS.index("large-v3"))
    _pick(st, "gigaam-v4")
    st.compute_combo.setCurrentIndex(params.COMPUTE_TYPES.index("float16"))  # fits Live's small model
    st.compute_combo.activated.emit(st.compute_combo.currentIndex())
    _pick_language(st, "de")
    now = st.collect()
    assert (params.effective_model(now), now["compute_type"]) == ("large-v3", "int8_float16")


def test_unknown_engine_falls_back_to_whisper(qapp, no_live_workers, monkeypatch):
    from conftest import make_fake_settings
    from settings_tab import SettingsTab

    monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(engine="canary", model="small"))
    st = SettingsTab(lambda: "")
    try:
        assert st.engine_seg.currentKey() == "whisper" and st.lang_combo.isEnabled()
        assert params.effective_model({"engine": "canary", "model": "small"}) == "small"
    finally:
        st.deleteLater()


def test_download_note_counts_the_files_of_the_chosen_device(main_window, tmp_path, monkeypatch):
    import huggingface_hub.constants as constants

    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(tmp_path))
    spec = params.ONNX_MODELS["gigaam-v4"]
    snapshot = tmp_path / "models--istupakov--gigaam-v4-onnx" / "snapshots" / spec.revision
    snapshot.mkdir(parents=True)
    for name in spec.files_cpu:
        (snapshot / name).write_bytes(b"x")
    st, task = main_window.settings_tab, main_window.task_tab
    _pick(st, "gigaam-v4")
    for device, noted in (("cpu", False), ("cuda", True)):
        st._set_device(device)
        task._revalidate()
        assert any("GigaAM" in w and "950 MB" in w for w in task.hw_warnings) is noted


@pytest.mark.parametrize("engine, advice", [("whisper", "smaller Model"), ("gigaam-v4", "Device to CPU")])
def test_out_of_memory_advice_fits_the_engine(main_window, engine, advice):
    task = main_window.task_tab
    _pick(main_window.settings_tab, engine)
    task._run_snapshot = task._current_inputs_snapshot()
    assert advice in task._gpu_failure_text("oom")
