# coding: utf-8
"""Summary-model catalog and default selection.

2026-11-07 release decisions:
- qwen3b (Qwen2.5-3B-Instruct, Qwen Research License -- research/evaluation
  use only) is removed from the catalog.
- The default is chosen by VRAM: qwen7b (best quality) when it fits per
  summarize.fits_in_vram_gb, else vikhr1_5b. summarize.DEFAULT_MODEL_KEY is
  the safe fallback (unknown VRAM / too small / unresolvable key).
- Settings: "summary_model" == "" means automatic (follows the
  recommendation, re-evaluated after every system scan); a catalog key is
  the user's explicit pick and is kept. qwen3b/unknown/missing -> automatic.
"""
import math
import re

import pytest

import store
import summarize


QWEN7B_VRAM = summarize.MODEL_CATALOG["qwen7b"].approx_vram_gb
# fits_in_vram_gb: approx_vram_gb <= vram * 0.85
QWEN7B_THRESHOLD = QWEN7B_VRAM / 0.85


def test_qwen3b_is_no_longer_in_the_catalog():
    assert "qwen3b" not in summarize.MODEL_CATALOG
    assert set(summarize.MODEL_CATALOG) == {"qwen7b", "vikhr1_5b"}


def test_fallback_and_preferred_keys_are_in_the_catalog():
    assert summarize.DEFAULT_MODEL_KEY == "vikhr1_5b"
    assert summarize.PREFERRED_MODEL_KEY == "qwen7b"
    assert summarize.DEFAULT_MODEL_KEY in summarize.MODEL_CATALOG
    assert summarize.PREFERRED_MODEL_KEY in summarize.MODEL_CATALOG
    # The fallback must be the lighter one, or "fallback" means nothing.
    fallback = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    preferred = summarize.MODEL_CATALOG[summarize.PREFERRED_MODEL_KEY]
    assert fallback.approx_vram_gb < preferred.approx_vram_gb
    assert fallback.approx_download_gb < preferred.approx_download_gb


def test_store_default_means_automatic_not_a_fixed_model():
    # "" = nothing picked = follow summarize.recommended_model_key().
    assert store.DEFAULT_SETTINGS["summary_model"] == ""
    assert "" not in summarize.MODEL_CATALOG


def test_every_remaining_model_is_pinned_to_a_full_commit_sha():
    for spec in summarize.MODEL_CATALOG.values():
        assert re.fullmatch(r"[0-9a-f]{40}", spec.revision), spec.key


def test_retired_key_is_known_and_not_in_the_catalog():
    assert "qwen3b" in summarize.RETIRED_MODEL_KEYS
    assert not set(summarize.RETIRED_MODEL_KEYS) & set(summarize.MODEL_CATALOG)


@pytest.mark.parametrize("key,expected", [
    ("qwen7b", "qwen7b"),
    ("vikhr1_5b", "vikhr1_5b"),
    ("qwen3b", "vikhr1_5b"),
    ("no-such-model", "vikhr1_5b"),
    ("", "vikhr1_5b"),
    (None, "vikhr1_5b"),
])
def test_resolve_model_key(key, expected):
    assert summarize.resolve_model_key(key) == expected


def test_summarize_transcript_still_rejects_an_unknown_key(tmp_path):
    with pytest.raises(summarize.SummarizationError, match="qwen3b"):
        summarize.summarize_transcript(
            [{"time": "00:00:01", "speaker_idx": 0, "text": "hi"}], "qwen3b", tmp_path / "out.txt")


def test_vikhr_tooltip_carries_the_honest_accuracy_note():
    tip = summarize.MODEL_CATALOG["vikhr1_5b"].tooltip.lower()
    assert "less accurate" in tip
    assert "wrong person" in tip
    assert "check the summary" in tip


# ---------------------------------------------------------------- recommended_model_key

@pytest.mark.parametrize("vram,expected", [
    (4, "vikhr1_5b"),
    (6, "vikhr1_5b"),
    (6.5, "vikhr1_5b"),        # == approx_vram_gb, but not with the 15 % margin
    (7.6, "vikhr1_5b"),
    (8, "qwen7b"),
    (8.0, "qwen7b"),
    (11.9, "qwen7b"),          # this RTX 5070 Ti Laptop as system_scan reports it
    (12, "qwen7b"),
    (24, "qwen7b"),
])
def test_recommended_model_key_by_vram(vram, expected):
    assert summarize.recommended_model_key(vram) == expected


def test_recommended_threshold_is_exactly_the_fit_check():
    just_below = math.nextafter(QWEN7B_THRESHOLD, 0) - 1e-9
    assert summarize.recommended_model_key(just_below) == "vikhr1_5b"
    assert summarize.recommended_model_key(QWEN7B_THRESHOLD + 1e-9) == "qwen7b"
    spec = summarize.MODEL_CATALOG["qwen7b"]
    for v in (4, 6, 6.5, 7.6, 7.7, 8, 12):
        assert (summarize.recommended_model_key(v) == "qwen7b") == summarize.fits_in_vram_gb(spec, v)


@pytest.mark.parametrize("vram", [
    None, 0, 0.0, -1, -12.0, float("nan"), float("inf"), float("-inf"),
    True, False, "12", "", [12], {"vram_gb": 12}, b"12",
])
def test_unknown_or_hostile_vram_means_the_small_model(vram):
    # Unlike fits_in_vram_gb(None) (fail-open: "try anyway"), an unknown GPU
    # must never be the reason for a 4.7 GB download.
    assert summarize.recommended_model_key(vram) == summarize.DEFAULT_MODEL_KEY


def test_recommendation_does_no_io(monkeypatch):
    import huggingface_hub

    def boom(*a, **k):
        raise AssertionError("recommended_model_key must be pure")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", boom)
    monkeypatch.setattr(huggingface_hub, "try_to_load_from_cache", boom)
    monkeypatch.setattr(huggingface_hub, "scan_cache_dir", boom)
    for v in (None, 4, 12):
        summarize.recommended_model_key(v)


# ---------------------------------------------------------------- is_model_cached

def test_is_model_cached_needs_every_part_at_the_pinned_revision(monkeypatch, tmp_path):
    spec = summarize.MODEL_CATALOG["qwen7b"]
    present = tmp_path / "part1.gguf"
    present.write_bytes(b"x")
    seen = []

    def fake(repo_id, filename, revision=None, **_):
        seen.append((repo_id, filename, revision))
        return str(present) if filename == spec.filenames[0] else None

    monkeypatch.setattr(summarize.huggingface_hub, "try_to_load_from_cache", fake)
    assert summarize.is_model_cached(spec) is False  # second part missing
    assert all(rev == spec.revision for _, _, rev in seen)

    monkeypatch.setattr(summarize.huggingface_hub, "try_to_load_from_cache",
                        lambda *a, **k: str(present))
    assert summarize.is_model_cached(spec) is True


@pytest.mark.parametrize("result", [None, object(), "Z:/definitely/not/here.gguf"])
def test_is_model_cached_is_false_for_any_non_file_answer(monkeypatch, result):
    monkeypatch.setattr(summarize.huggingface_hub, "try_to_load_from_cache", lambda *a, **k: result)
    assert summarize.is_model_cached(summarize.MODEL_CATALOG["vikhr1_5b"]) is False


def test_is_model_cached_swallows_cache_errors(monkeypatch):
    def broken(*a, **k):
        raise OSError("cache dir unreadable")

    monkeypatch.setattr(summarize.huggingface_hub, "try_to_load_from_cache", broken)
    assert summarize.is_model_cached(summarize.MODEL_CATALOG["vikhr1_5b"]) is False


# ---------------------------------------------------------------- GUI: auto vs explicit

def _system(vram):
    from conftest import FAKE_SYSTEM

    system = dict(FAKE_SYSTEM)
    system.update({"vram_gb": vram, "cuda_available": vram is not None})
    return system


def _main_window_with(monkeypatch, **saved):
    from conftest import make_fake_settings
    from main import MainWindow

    persisted = {}
    monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(**saved))
    monkeypatch.setattr(store, "save_settings", lambda s: persisted.update(s))
    return MainWindow(), persisted


@pytest.fixture
def window_factory(qapp, no_live_workers, monkeypatch):
    # Banner notes about a pending download depend on the real HF cache;
    # pin it to "cached" here (the download note has its own tests below).
    monkeypatch.setattr(summarize, "is_model_cached", lambda spec: True)
    windows = []

    def make(**saved):
        win, persisted = _main_window_with(monkeypatch, **saved)
        windows.append(win)
        return win, persisted

    yield make
    for win in windows:
        win.close()
        win.deleteLater()


def _migration_notes(win):
    return [w for w in win.task_tab.hw_warnings if "Qwen2.5-3B-Instruct" in w]


def _download_notes(win):
    return [w for w in win.task_tab.hw_warnings if "GB" in w and "Summary model" in w]


@pytest.mark.parametrize("vram,expected", [
    (None, "vikhr1_5b"), (0, "vikhr1_5b"), (4, "vikhr1_5b"), (6, "vikhr1_5b"),
    (8, "qwen7b"), (12, "qwen7b"),
])
def test_fresh_install_follows_the_vram_recommendation(window_factory, vram, expected):
    win, persisted = window_factory(system=_system(vram))
    st = win.settings_tab
    assert st.summary_model_is_auto()
    assert st.summary_model_combo.currentData() == expected
    assert st.collect()["summary_model"] == expected
    assert persisted.get("summary_model", "") == ""  # nothing written as an explicit pick


def test_saved_qwen3b_becomes_automatic_and_is_written_back_as_auto(window_factory):
    win, persisted = window_factory(summary_model="qwen3b", generate_summary=True, system=_system(12))
    st = win.settings_tab
    assert st.summary_model_is_auto()
    assert st.summary_model_combo.currentData() == "qwen7b"
    assert st.collect()["summary_model"] == "qwen7b"
    # Written back at load, so the next start no longer sees qwen3b.
    assert persisted.get("summary_model") == ""


def test_saved_qwen3b_note_names_the_model_actually_switched_to(window_factory):
    for vram, key in ((12, "qwen7b"), (4, "vikhr1_5b"), (None, "vikhr1_5b")):
        win, _ = window_factory(summary_model="qwen3b", generate_summary=True, system=_system(vram))
        notes = _migration_notes(win)
        assert len(notes) == 1, vram
        assert notes[0].startswith("ℹ")
        assert summarize.MODEL_CATALOG[key].label in notes[0]
        assert not any(w.startswith("⛔") for w in notes)


def test_saved_qwen3b_with_summaries_off_migrates_silently(window_factory):
    # Every settings.json saved before this release names qwen3b (it was the
    # default), including for users who never generate summaries.
    win, persisted = window_factory(summary_model="qwen3b", generate_summary=False)
    assert win.settings_tab.collect()["summary_model"] == "vikhr1_5b"
    assert persisted.get("summary_model") == ""
    assert _migration_notes(win) == []


def test_note_appears_if_summaries_are_turned_on_later_in_the_session(window_factory):
    win, _ = window_factory(summary_model="qwen3b", generate_summary=False)
    win.settings_tab.summary_switch.setChecked(True)
    win.task_tab._revalidate()
    assert len(_migration_notes(win)) == 1


def test_note_disappears_once_the_user_picks_a_model(window_factory):
    win, persisted = window_factory(summary_model="qwen3b", generate_summary=True)
    st = win.settings_tab
    st.summary_model_combo.setCurrentIndex(st.summary_model_combo.findData("qwen7b"))
    win.task_tab._revalidate()
    assert _migration_notes(win) == []
    assert st.collect()["summary_model"] == "qwen7b"
    assert not st.summary_model_is_auto()
    assert persisted.get("summary_model") == "qwen7b"


def test_unknown_saved_key_is_automatic_not_first_item(window_factory):
    win, persisted = window_factory(summary_model="bogus-model", generate_summary=True, system=_system(4))
    st = win.settings_tab
    assert st.summary_model_is_auto()
    assert st.collect()["summary_model"] == "vikhr1_5b"  # recommendation, not combo item 0 (qwen7b)
    assert persisted.get("summary_model") == ""
    assert _migration_notes(win) == []


@pytest.mark.parametrize("saved", ["qwen7b", "vikhr1_5b"])
@pytest.mark.parametrize("vram", [None, 4, 12])
def test_valid_saved_key_is_an_explicit_choice_kept_on_any_gpu(window_factory, saved, vram):
    win, persisted = window_factory(summary_model=saved, generate_summary=True, system=_system(vram))
    st = win.settings_tab
    assert not st.summary_model_is_auto()
    assert st.collect()["summary_model"] == saved
    assert _migration_notes(win) == []
    assert persisted.get("summary_model", saved) == saved


def test_picking_the_already_shown_recommended_model_makes_it_explicit(window_factory):
    win, persisted = window_factory(system=_system(12))
    st = win.settings_tab
    assert st.summary_model_is_auto()
    st.summary_model_combo.activated.emit(st.summary_model_combo.currentIndex())  # user re-picks qwen7b
    assert not st.summary_model_is_auto()
    assert persisted.get("summary_model") == "qwen7b"


def test_rescan_with_a_different_gpu_moves_an_automatic_choice(window_factory):
    win, persisted = window_factory(system=_system(4))
    st = win.settings_tab
    assert st.collect()["summary_model"] == "vikhr1_5b"
    st._on_scan_done(_system(12), False, None)  # e.g. after a GPU upgrade
    assert st.summary_model_is_auto()
    assert st.collect()["summary_model"] == "qwen7b"
    assert persisted.get("summary_model") == ""
    st._on_scan_done(_system(None), False, None)  # GPU gone / no CUDA
    assert st.collect()["summary_model"] == "vikhr1_5b"
    assert st.summary_model_is_auto()


def test_rescan_never_moves_an_explicit_choice(window_factory):
    win, persisted = window_factory(summary_model="vikhr1_5b", system=_system(4))
    st = win.settings_tab
    st._on_scan_done(_system(12), False, None)
    assert not st.summary_model_is_auto()
    assert st.collect()["summary_model"] == "vikhr1_5b"
    assert persisted.get("summary_model") == "vikhr1_5b"


def test_hint_says_automatic_or_names_the_recommendation(window_factory):
    win, _ = window_factory(system=_system(12))
    st = win.settings_tab
    hint = st.summary_model_row._sub_label
    assert "automatically" in hint.text()
    st.summary_model_combo.setCurrentIndex(st.summary_model_combo.findData("vikhr1_5b"))
    assert summarize.MODEL_CATALOG["qwen7b"].label in hint.text()
    assert "Recommended" in hint.text()


# ---------------------------------------------------------------- pending-download note

def test_download_note_names_size_when_the_effective_model_is_not_cached(window_factory, monkeypatch):
    monkeypatch.setattr(summarize, "is_model_cached", lambda spec: spec.key != "qwen7b")
    win, _ = window_factory(summary_model="qwen3b", generate_summary=True, system=_system(12))
    (note,) = _download_notes(win)
    assert note.startswith("ℹ")
    assert summarize.MODEL_CATALOG["qwen7b"].label in note
    assert "4.7 GB" in note
    # Still one migration note too -- the two say different things.
    assert len(_migration_notes(win)) == 1


def test_no_download_note_when_cached_or_summaries_off(window_factory, monkeypatch):
    win, _ = window_factory(generate_summary=True, system=_system(12))
    assert _download_notes(win) == []  # fixture: everything cached
    monkeypatch.setattr(summarize, "is_model_cached", lambda spec: False)
    win2, _ = window_factory(generate_summary=False, system=_system(12))
    assert _download_notes(win2) == []
    win2.settings_tab.summary_switch.setChecked(True)
    win2.task_tab._revalidate()
    assert len(_download_notes(win2)) == 1


def test_download_status_line_carries_the_size(window_factory):
    win, _ = window_factory(generate_summary=True, system=_system(12))
    tt = win.task_tab
    tt._summary_download_gb = summarize.MODEL_CATALOG["qwen7b"].approx_download_gb
    tt._on_summary_progress("download", 0.0)
    assert "4.7 GB" in tt.status_label.text()
    tt._on_summary_progress("download", 100.0)
    assert "GB" not in tt.status_label.text()
