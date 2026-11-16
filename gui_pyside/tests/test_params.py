# coding: utf-8
"""Pure-Python edge-case tests for gui_pyside/params.py -- no Qt involved at
all, these would pass under a plain `python -m pytest` with no QApplication.
Focused on recommend_settings()'s VRAM/RAM boundary conditions, since that's
the one piece of real branching logic in the module (the rest is table
lookups)."""
import params


# ---------------------------------------------------------------- recommend_settings: no system info

def test_recommend_settings_none_system_falls_back_to_cpu_low_ram():
    rec = params.recommend_settings(None)
    assert rec == {"device": "cpu", "model": "base", "compute_type": "int8", "beam_size": 1}


def test_recommend_settings_empty_dict_same_as_none():
    assert params.recommend_settings({}) == params.recommend_settings(None)


# ---------------------------------------------------------------- recommend_settings: CPU / RAM branch

def test_recommend_settings_ram_boundary_16gb_uses_small():
    rec = params.recommend_settings({"ram_gb": 16})
    assert rec == {"device": "cpu", "model": "small", "compute_type": "int8", "beam_size": 3}


def test_recommend_settings_ram_just_below_16gb_uses_base():
    rec = params.recommend_settings({"ram_gb": 15.9})
    assert rec == {"device": "cpu", "model": "base", "compute_type": "int8", "beam_size": 1}


def test_recommend_settings_ram_high_still_uses_small():
    """No tier above 16 GB RAM -- recommend_settings only ever recommends
    "small" on CPU, never anything heavier, regardless of how much RAM."""
    rec = params.recommend_settings({"ram_gb": 128})
    assert rec["model"] == "small"


def test_recommend_settings_missing_ram_defaults_to_8gb():
    """`(system or {}).get("ram_gb") or 8` -- an explicit falsy ram_gb (0,
    None, missing key) should behave like the 8 GB default, i.e. the low-RAM
    branch."""
    for ram in (None, 0, False):
        rec = params.recommend_settings({"ram_gb": ram})
        assert rec["model"] == "base", f"ram_gb={ram!r}"
    rec = params.recommend_settings({})
    assert rec["model"] == "base"


def test_recommend_settings_cuda_available_without_vram_uses_ram_path():
    """cuda_available alone isn't enough -- vram_gb must also be truthy
    (`system.get("cuda_available") and system.get("vram_gb")`), otherwise
    device stays "cpu" and the RAM branch decides model/compute/beam."""
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 0, "ram_gb": 16})
    assert rec["device"] == "cpu"
    assert rec["model"] == "small"


# ---------------------------------------------------------------- recommend_settings: CUDA / VRAM branch

def test_recommend_settings_vram_boundary_10gb_top_tier():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 10})
    assert rec == {"device": "cuda", "model": "large-v3", "compute_type": "float16", "beam_size": 5}


def test_recommend_settings_vram_just_below_10gb_drops_a_tier():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 9.99})
    assert rec["model"] == "large-v3"
    assert rec["compute_type"] == "int8_float16"


def test_recommend_settings_vram_boundary_7gb():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 7})
    assert rec["model"] == "large-v3"
    assert rec["compute_type"] == "int8_float16"


def test_recommend_settings_vram_just_below_7gb_drops_to_medium():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 6.99})
    assert rec["model"] == "medium"
    assert rec["compute_type"] == "int8_float16"


def test_recommend_settings_vram_boundary_5gb():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 5})
    assert rec["model"] == "medium"


def test_recommend_settings_vram_just_below_5gb_drops_to_small():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 4.99})
    assert rec["model"] == "small"
    assert rec["compute_type"] == "int8_float16"


def test_recommend_settings_vram_boundary_3_5gb():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 3.5})
    assert rec["model"] == "small"


def test_recommend_settings_vram_just_below_3_5gb_drops_to_base():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 3.49})
    assert rec == {"device": "cuda", "model": "base", "compute_type": "int8", "beam_size": 5}


def test_recommend_settings_vram_very_low():
    rec = params.recommend_settings({"cuda_available": True, "vram_gb": 0.5})
    assert rec["model"] == "base"
    assert rec["compute_type"] == "int8"


# ---------------------------------------------------------------- estimate_memory_gb

def test_estimate_memory_gb_known_model_and_compute_type():
    # tiny: 0.039B params * int8 (1.0 B/param) + 2.5 GB overhead
    assert params.estimate_memory_gb("tiny", "int8") == round(0.039 * 1.0 + 2.5, 1)
    # large-v3: 1.55B params * float16 (2.0 B/param) + 2.5 GB overhead
    assert params.estimate_memory_gb("large-v3", "float16") == round(1.55 * 2.0 + 2.5, 1)


def test_estimate_memory_gb_unknown_model_falls_back_to_largest():
    """Unknown model name -> MODEL_PARAMS_B.get(model, 1.55), i.e. treated
    as if it were as heavy as large-v2/large-v3 -- a deliberately
    conservative fallback rather than silently under-estimating."""
    assert params.estimate_memory_gb("not-a-real-model", "int8") == \
        params.estimate_memory_gb("large-v2", "int8")


def test_estimate_memory_gb_unknown_compute_type_falls_back_to_float16():
    assert params.estimate_memory_gb("tiny", "not-a-real-compute-type") == \
        params.estimate_memory_gb("tiny", "float16")
