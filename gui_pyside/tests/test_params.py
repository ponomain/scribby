# coding: utf-8
"""Pure-Python edge-case tests for gui_pyside/params.py -- no Qt involved at
all, these would pass under a plain `python -m pytest` with no QApplication.
Focused on recommend_settings()'s VRAM/RAM boundary conditions, since that's
the one piece of real branching logic in the module (the rest is table
lookups)."""
import pytest

import params


# ---------------------------------------------------------------- recommend_settings: CPU / RAM branch

CPU_LOW = {"device": "cpu", "model": "base", "compute_type": "int8", "beam_size": 1}
CPU_SMALL = {"device": "cpu", "model": "small", "compute_type": "int8", "beam_size": 3}


@pytest.mark.parametrize("system,expected", [
    (None, CPU_LOW),
    ({}, CPU_LOW),  # missing ram_gb counts as the 8 GB default
    ({"ram_gb": None}, CPU_LOW),
    ({"ram_gb": 0}, CPU_LOW),
    ({"ram_gb": False}, CPU_LOW),
    ({"ram_gb": 13.4}, CPU_LOW),
    ({"ram_gb": 13.5}, CPU_SMALL),
    ({"ram_gb": 15.9}, CPU_SMALL),
    ({"ram_gb": 128}, CPU_SMALL),  # no CPU tier above "small", whatever the RAM
    # 2.5 GB is too little for base int8 with speaker detection.
    ({"cuda_available": True, "vram_gb": 2.5, "ram_gb": 8}, CPU_LOW),
    ({"cuda_available": True, "vram_gb": 2.5, "ram_gb": 16}, CPU_SMALL),
])
def test_recommend_settings_on_cpu_by_ram(system, expected):
    assert params.recommend_settings(system) == expected


def test_recommend_settings_cuda_available_without_vram_uses_ram_path():
    """cuda_available alone isn't enough -- vram_gb must also be truthy
    (`system.get("cuda_available") and system.get("vram_gb")`), otherwise
    device stays "cpu" and the RAM branch decides model/compute/beam."""
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 0, "ram_gb": 16})
    assert rec["device"] == "cpu"
    assert rec["model"] == "small"


# ---------------------------------------------------------------- recommend_settings: CUDA / VRAM branch

@pytest.mark.parametrize("vram,model,compute_type", [
    (10, "large-v3", "float16"),
    (9.99, "large-v3", "int8_float16"),
    (7, "large-v3", "int8_float16"),
    (6.99, "medium", "int8_float16"),
    (5, "medium", "int8_float16"),
    (4.99, "small", "int8_float16"),
    (3.5, "small", "int8_float16"),
    (3.49, "base", "int8"),
    (2.6, "base", "int8"),
])
def test_recommend_settings_on_cuda_by_vram(vram, model, compute_type):
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": vram})
    assert rec == {"device": "cuda", "model": model, "compute_type": compute_type, "beam_size": 5}


# ---------------------------------------------------------------- estimate_memory_gb

def test_estimate_memory_gb_known_model_and_compute_type():
    # tiny: 0.039B params * int8 (1.0 B/param) + 2.5 GB overhead
    assert params.estimate_memory_gb("tiny", "int8") == round(0.039 * 1.0 + 2.5, 1)
    # large-v3: 1.55B params * float16 (2.0 B/param) + 2.5 GB overhead
    assert params.estimate_memory_gb("large-v3", "float16") == round(1.55 * 2.0 + 2.5, 1)


@pytest.mark.parametrize("model, compute_type, with_detection, without", [
    ("small", "int8_float16", 2.3, 0.7),
    ("large-v3", "int8_float16", 3.8, 2.4),
    ("large-v3", "float16", 5.6, 4.1),
])
def test_whisper_gpu_estimate_covers_the_measured_peak(model, compute_type, with_detection, without):
    assert with_detection <= params.estimate_memory_gb(model, compute_type) <= with_detection + 0.7
    assert without <= params.estimate_memory_gb(model, compute_type, detect_speakers=False) <= without + 0.7


def test_estimate_memory_gb_unknown_model_falls_back_to_largest():
    """Unknown model name -> MODEL_PARAMS_B.get(model, 1.55), i.e. treated
    as if it were as heavy as large-v2/large-v3 -- a deliberately
    conservative fallback rather than silently under-estimating."""
    assert params.estimate_memory_gb("not-a-real-model", "int8") == \
        params.estimate_memory_gb("large-v2", "int8")


def test_estimate_memory_gb_unknown_compute_type_falls_back_to_float16():
    assert params.estimate_memory_gb("tiny", "not-a-real-compute-type") == \
        params.estimate_memory_gb("tiny", "float16")
