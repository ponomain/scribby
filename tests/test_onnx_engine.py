# coding: utf-8
"""--model gigaam-v4 / parakeet-v3 in the engine. onnx-asr itself is faked."""
import json
import sys
import types

import pytest
from onnxruntime.capi.onnxruntime_pybind11_state import EPFail

from conftest import run_main
from fixtures.audio import write_silence_wav
from onnx_recognizer import ONNX_MODELS, Segment, Word


@pytest.fixture
def onnx_run(engine, monkeypatch, patch_engine, tmp_path):
    """run(*argv, segments=, used_device=, error=): the exit code. run.downloads
    holds the arguments of every snapshot_download call."""
    patch_engine(diarization_pairs=[(0, 3, "A"), (3, 6, "B")])
    # Read from the environment at import; the shell may have HF_HUB_OFFLINE=1.
    monkeypatch.setattr(engine.huggingface_hub.constants, "HF_HUB_OFFLINE", False)
    monkeypatch.setitem(sys.modules, "onnx_asr", types.ModuleType("onnx_asr"))
    downloads = []

    def snapshot_download(repo_id, **kwargs):
        downloads.append((repo_id, kwargs))
        return str(tmp_path)

    monkeypatch.setattr(engine.huggingface_hub, "snapshot_download", snapshot_download)

    def run(*extra, model="gigaam-v4", device="cuda", segments=(), used_device=None, error=None):
        def recognize(model, spec, waveform, *, on_progress=None):
            if error:
                raise error
            return list(segments)

        monkeypatch.setattr(engine.onnx_recognizer, "load_model", lambda *a: (None, used_device or device))
        monkeypatch.setattr(engine.onnx_recognizer, "recognize", recognize)
        wav = write_silence_wav(tmp_path / "clip.wav")
        return run_main(engine, monkeypatch, [
            "x", str(wav), "--output-dir", str(tmp_path / "out"), "--model", model, "--device", device, *extra])

    run.downloads = downloads
    return run


@pytest.mark.parametrize("model, flags, named", [
    ("gigaam-v4", ["--task", "translate"], "--task translate"),
    ("gigaam-v4", ["--prompt", "Kubernetes"], "--prompt"),
    ("gigaam-v4", ["--second-language", "en"], "--second-language"),
    ("gigaam-v4", ["--no-vad"], "--no-vad"),
    ("gigaam-v4", ["--live-session"], "--live-session"),
    ("gigaam-v4", ["--language", "de"], "en, ru"),
    ("parakeet-v3", ["--language", "zh"], "--language zh"),
])
def test_rejects_unsupported_option(onnx_run, capsys, model, flags, named):
    assert onnx_run(*flags, model=model) == 1
    assert named in capsys.readouterr().out
    assert onnx_run.downloads == []


def test_onnx_segments_reach_result(onnx_run, tmp_path):
    words = [Word(i, i + 1, text) for i, text in enumerate((" how", " are", " you", " fine", " thank", " you"))]
    segment = Segment(0, 6, " how are you fine thank you", words)

    # --beam-size is for Whisper only: its value isn't checked either.
    assert onnx_run("--language", "auto", "--beam-size", "0", segments=[segment]) is None

    results = json.loads((tmp_path / "out" / "clip" / "clip_result.json").read_text(encoding="utf-8"))
    assert [(r["speaker"], r["text"].strip()) for r in results] == [
        ("Speaker 1", "how are you"), ("Speaker 2", "fine thank you")]


def test_no_speech_is_reported_and_writes_an_empty_result(onnx_run, tmp_path, capsys):
    assert onnx_run() is None
    assert "No speech found" in capsys.readouterr().out
    assert json.loads((tmp_path / "out" / "clip" / "clip_result.json").read_text(encoding="utf-8")) == []


def test_cpu_fallback_is_reported(onnx_run, capsys):
    assert onnx_run(used_device="cpu") is None
    out = capsys.readouterr().out
    assert "runs on the CPU" in out and "device: cpu" in out


@pytest.mark.parametrize("error, explained", [
    (RuntimeError("bfc_arena.cc Failed to allocate memory for requested buffer of size 16777216"),
     "CUDA out of memory"),
    (EPFail("CUDA failure 719: unspecified launch failure"), "CUDA error: GigaAM stopped working on the GPU"),
])
def test_gpu_failure_is_explained(onnx_run, capsys, error, explained):
    assert onnx_run(error=error) == 1
    assert explained in capsys.readouterr().out


@pytest.mark.parametrize("device, files", [
    ("cuda", ONNX_MODELS["gigaam-v4"].files_gpu), ("cpu", ONNX_MODELS["gigaam-v4"].files_cpu)])
def test_missing_variant_is_downloaded_pinned_and_without_a_token(engine, monkeypatch, onnx_run, capsys,
                                                                  device, files):
    """The other variant of the same repo is in the cache and must not count."""
    monkeypatch.setattr(engine, "_file_in_cache", lambda repo_id, name, revision: name not in files)
    assert onnx_run("--speakers", "1", device=device) is None

    [(repo_id, kwargs)] = onnx_run.downloads
    spec = ONNX_MODELS["gigaam-v4"]
    assert (repo_id, kwargs["revision"], kwargs["token"]) == (spec.repo_id, spec.revision, False)
    assert kwargs["allow_patterns"] == list(files)
    assert "[DOWNLOAD]start|speech|" in capsys.readouterr().out


def test_offline_missing_model(engine, monkeypatch, onnx_run, capsys):
    monkeypatch.setattr(engine.huggingface_hub.constants, "HF_HUB_OFFLINE", True)
    # One missing file is enough.
    monkeypatch.setattr(engine, "_file_in_cache", lambda repo_id, name, revision: "joint" not in name)
    assert onnx_run() == 1
    out = capsys.readouterr().out
    assert out.count("Offline mode is on") == 1 and "istupakov/gigaam-v4-onnx" in out
    assert onnx_run.downloads == []
