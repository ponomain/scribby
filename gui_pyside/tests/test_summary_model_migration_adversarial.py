# coding: utf-8
"""Adversarial QA of the summary-model migration (2026-11-07: qwen3b removed;
default chosen by VRAM -- "summary_model" "" = automatic, a catalog key = an
explicit pick), beyond test_summary_model_catalog.py.

Unlike that file, these tests go through the REAL store.load_settings()/
save_settings() against a settings.json in tmp_path (SETTINGS_PATH patched),
so what is probed is the whole chain a user actually has: bytes on disk ->
store._coerce -> SettingsTab._load_from_settings -> TaskTab warning banner ->
write-back. The real %APPDATA%\\Scribby\\settings.json is never touched.
"""
import json
import socket
import urllib.request

import pytest

import store
import summarize

# Captured at import, before any fixture replaces them with fakes.
_REAL_LOAD = store.load_settings
_REAL_SAVE = store.save_settings

DEFAULT = summarize.DEFAULT_MODEL_KEY  # also what automatic picks for FAKE_SYSTEM (vram_gb None)
AUTO = ""  # what "automatic" looks like on disk
_MISSING = object()


@pytest.fixture
def real_store(monkeypatch, tmp_path, no_live_workers):
    """no_live_workers' directory redirects (glossaries, profiles, patterns)
    plus the REAL store functions pointed at a settings.json under tmp_path."""
    settings_dir = tmp_path / "appdata" / "Scribby"
    settings_dir.mkdir(parents=True)
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_dir / "settings.json"))
    monkeypatch.setattr(store, "load_settings", lambda: _REAL_LOAD())
    monkeypatch.setattr(store, "save_settings", lambda s: _REAL_SAVE(s))
    return settings_dir / "settings.json"


def _write_settings(path, summary_model=_MISSING, **overrides):
    from conftest import make_fake_settings

    data = make_fake_settings(**overrides)
    if summary_model is _MISSING:
        data.pop("summary_model", None)
    else:
        data["summary_model"] = summary_model
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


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
        win.close()
        win.deleteLater()


def _notes(win):
    return [w for w in win.task_tab.hw_warnings if "Qwen2.5-3B-Instruct" in w]


def _system(vram):
    from conftest import FAKE_SYSTEM

    system = dict(FAKE_SYSTEM)
    system.update({"vram_gb": vram, "cuda_available": vram is not None})
    return system


def _on_disk(path):
    return json.loads(path.read_text(encoding="utf-8"))["summary_model"]


# ------------------------------------------------------------------ hostile saved values

HOSTILE = [
    pytest.param(_MISSING, id="key-missing"),
    pytest.param(None, id="null"),
    pytest.param("", id="empty-string"),
    pytest.param(123, id="int"),
    pytest.param(1.5, id="float"),
    pytest.param(True, id="bool"),
    pytest.param(["qwen3b"], id="list-holding-the-retired-key"),
    pytest.param({"qwen3b": 1}, id="dict"),
    pytest.param([], id="empty-list"),
    pytest.param("QWEN3B", id="upper-case-retired"),
    pytest.param(" qwen3b", id="padded-retired"),
    pytest.param("qwen3b\n", id="newline-retired"),
    pytest.param("Qwen/Qwen2.5-3B-Instruct-GGUF", id="repo-id"),
    pytest.param("../../etc/passwd", id="path-like"),
    pytest.param("x" * 100_000, id="huge-string"),
]


@pytest.mark.parametrize("saved", HOSTILE)
@pytest.mark.parametrize("summaries_on", [True, False])
def test_any_hostile_saved_value_ends_on_the_default_without_crashing_or_a_note(
        make_window, real_store, saved, summaries_on):
    _write_settings(real_store, saved, generate_summary=summaries_on)

    win = make_window()  # must not raise

    st = win.settings_tab
    assert st.summary_model_combo.currentData() == DEFAULT
    assert st.collect()["summary_model"] == DEFAULT
    # These are not the retired key: nothing was "removed from under the user".
    assert _notes(win) == []
    assert st.summary_model_migration() is None
    assert not any(w.startswith("⛔") for w in win.task_tab.hw_warnings if "summary" in w.lower())


@pytest.mark.parametrize("saved,persisted_back", [
    ("QWEN3B", AUTO), ("bogus", AUTO), ("", AUTO), ("qwen3b", AUTO),
])
def test_unknown_string_keys_are_written_back_as_automatic(make_window, real_store, saved, persisted_back):
    _write_settings(real_store, saved)
    make_window()
    assert _on_disk(real_store) == persisted_back


@pytest.mark.parametrize("saved", [None, 123, ["qwen3b"], {"a": 1}, _MISSING])
def test_non_string_saved_values_are_coerced_by_the_store_before_the_gui_sees_them(real_store, saved):
    _write_settings(real_store, saved)
    assert store.load_settings()["summary_model"] == AUTO


@pytest.mark.parametrize("raw", ["not json at all", "[]", "null", '{"summary_model": ', "﻿{}", ""])
def test_corrupt_or_non_object_settings_file_means_defaults_and_no_note(make_window, real_store, raw):
    real_store.write_text(raw, encoding="utf-8")
    win = make_window()
    assert win.settings_tab.collect()["summary_model"] == DEFAULT
    assert _notes(win) == []


# ------------------------------------------------------------------ the banner

def test_exactly_the_retired_key_with_summaries_on_shows_exactly_one_note(make_window, real_store):
    _write_settings(real_store, "qwen3b", generate_summary=True)
    win = make_window()
    assert len(_notes(win)) == 1
    for _ in range(3):
        win.task_tab._revalidate()  # repeated revalidation must not stack notes
    assert len(_notes(win)) == 1


def test_the_note_names_the_old_model_and_the_new_one_and_is_info_not_blocking(make_window, real_store):
    _write_settings(real_store, "qwen3b", generate_summary=True)
    (note,) = _notes(make_window())
    assert note.startswith("ℹ")
    assert "Qwen2.5-3B-Instruct" in note
    assert summarize.MODEL_CATALOG[DEFAULT].label in note
    assert "{old}" not in note and "{new}" not in note  # placeholders were filled


def test_note_follows_the_summary_switch_and_the_model_pick(make_window, real_store):
    _write_settings(real_store, "qwen3b", generate_summary=False)
    win = make_window()
    st, tt = win.settings_tab, win.task_tab
    assert _notes(win) == []

    st.summary_switch.setChecked(True)
    tt._revalidate()
    assert len(_notes(win)) == 1

    st.summary_switch.setChecked(False)
    tt._revalidate()
    assert _notes(win) == []

    st.summary_switch.setChecked(True)
    tt._revalidate()
    assert len(_notes(win)) == 1

    st.summary_model_combo.setCurrentIndex(st.summary_model_combo.findData("qwen7b"))
    tt._revalidate()
    assert _notes(win) == []

    # Going back to the default afterwards does not bring the note back.
    st.summary_model_combo.setCurrentIndex(st.summary_model_combo.findData(DEFAULT))
    tt._revalidate()
    assert _notes(win) == []


def test_note_is_one_session_only_across_a_real_restart(make_window, real_store):
    _write_settings(real_store, "qwen3b", generate_summary=True)
    first = make_window()
    assert len(_notes(first)) == 1
    assert _on_disk(real_store) == AUTO, "the migration must be written back at load"

    second = make_window()  # the next app start, reading what the first one wrote
    assert _notes(second) == []
    assert second.settings_tab.collect()["summary_model"] == DEFAULT


def test_migration_keeps_the_users_other_settings(make_window, real_store):
    _write_settings(real_store, "qwen3b", generate_summary=True, beam_size=1, language="en", theme="light")
    make_window()
    data = json.loads(real_store.read_text(encoding="utf-8"))
    assert data["summary_model"] == AUTO
    assert data["generate_summary"] is True
    assert data["beam_size"] == 1
    assert data["language"] == "en"
    assert data["theme"] == "light"


def test_a_valid_non_default_choice_is_untouched_and_unannounced(make_window, real_store):
    _write_settings(real_store, "qwen7b", generate_summary=True)
    win = make_window()
    assert win.settings_tab.collect()["summary_model"] == "qwen7b"
    assert _notes(win) == []
    assert _on_disk(real_store) == "qwen7b"


def test_pick_after_migration_is_what_gets_persisted_and_survives_restart(make_window, real_store):
    _write_settings(real_store, "qwen3b", generate_summary=True)
    win = make_window()
    st = win.settings_tab
    st.summary_model_combo.setCurrentIndex(st.summary_model_combo.findData("qwen7b"))
    assert _on_disk(real_store) == "qwen7b"
    again = make_window()
    assert again.settings_tab.collect()["summary_model"] == "qwen7b"
    assert _notes(again) == []


# ------------------------------------------------------------------ auto vs explicit, real file

def test_settings_file_from_before_this_release_loads_and_follows_the_gpu(make_window, real_store):
    """The exact shape an older install has on disk: no notion of "auto",
    "summary_model": "qwen3b" (the old default), a scanned 11.9 GB GPU."""
    import time

    old = {
        "model": "large-v3", "language": "ru", "compute_type": "float16", "beam_size": 5,
        "device": "cuda", "vad": True, "generate_summary": True, "summary_model": "qwen3b",
        "summary_template": "default", "first_run_done": True, "theme": "dark",
        "system": _system(11.9), "security_last_check": time.time(),
        "security_result": {"findings": [], "outdated_count": 0},
    }
    real_store.write_text(json.dumps(old), encoding="utf-8")
    win = make_window()
    st = win.settings_tab
    assert st.summary_model_is_auto()
    assert st.collect()["summary_model"] == "qwen7b"
    (note,) = _notes(win)
    assert summarize.MODEL_CATALOG["qwen7b"].label in note
    assert _on_disk(real_store) == AUTO

    again = make_window()  # next start: still automatic, no note
    assert again.settings_tab.summary_model_is_auto()
    assert again.settings_tab.collect()["summary_model"] == "qwen7b"
    assert _notes(again) == []


@pytest.mark.parametrize("saved", ["qwen7b", "vikhr1_5b"])
def test_explicit_choice_survives_restart_and_a_gpu_change(make_window, real_store, saved):
    _write_settings(real_store, saved, generate_summary=True, system=_system(4 if saved == "qwen7b" else 12))
    win = make_window()
    assert win.settings_tab.collect()["summary_model"] == saved
    win.settings_tab._on_scan_done(_system(8), False, None)
    assert win.settings_tab.collect()["summary_model"] == saved
    assert _on_disk(real_store) == saved
    assert make_window().settings_tab.collect()["summary_model"] == saved


def test_automatic_choice_is_stored_as_auto_not_as_the_model(make_window, real_store):
    _write_settings(real_store, AUTO, system=_system(12))
    win = make_window()
    win.settings_tab.summary_switch.setChecked(True)  # any unrelated persist
    assert _on_disk(real_store) == AUTO
    assert win.settings_tab.collect()["summary_model"] == "qwen7b"


@pytest.mark.parametrize("vram", ["12", [12], {"gb": 12}, True, -4, 1e309, None])
def test_hostile_vram_in_settings_means_the_small_model(make_window, real_store, vram):
    sysd = _system(None)
    sysd["vram_gb"] = vram
    _write_settings(real_store, AUTO, generate_summary=True, system=sysd)
    win = make_window()  # must not raise
    assert win.settings_tab.collect()["summary_model"] == DEFAULT


# ------------------------------------------------------------------ no network / no download

def test_migration_triggers_no_download_and_no_network(make_window, real_store, monkeypatch):
    import huggingface_hub

    calls = []

    def record(name):
        def _spy(*a, **k):
            calls.append(name)
            raise AssertionError(f"unexpected {name} during the summary-model migration")
        return _spy

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", record("hf_hub_download"))
    monkeypatch.setattr(huggingface_hub, "snapshot_download", record("snapshot_download"))
    monkeypatch.setattr(huggingface_hub, "HfApi", record("HfApi"))
    monkeypatch.setattr(summarize, "download_model", record("summarize.download_model"))
    monkeypatch.setattr(summarize, "load_model", record("summarize.load_model"))
    monkeypatch.setattr(socket.socket, "connect", record("socket.connect"))
    monkeypatch.setattr(socket, "getaddrinfo", record("socket.getaddrinfo"))
    monkeypatch.setattr(urllib.request, "urlopen", record("urllib.urlopen"))

    # A big GPU: the recommendation and the pending-download check both run.
    _write_settings(real_store, "qwen3b", generate_summary=True, system=_system(12))
    win = make_window()
    win.task_tab._revalidate()
    assert win.settings_tab.collect()["summary_model"] == "qwen7b"
    win.settings_tab._on_scan_done(_system(4), False, None)
    win.task_tab._revalidate()

    assert calls == []


def test_the_old_model_is_not_a_download_target_any_more():
    """Nothing in the engine can still fetch the retired repo."""
    repos = {spec.repo_id for spec in summarize.MODEL_CATALOG.values()}
    assert not any("3B" in r for r in repos)
    with pytest.raises(summarize.SummarizationError, match="Unknown summary model"):
        summarize.summarize_transcript([{"time": "", "speaker_idx": 0, "text": "x"}], "qwen3b", "unused.txt")


# ------------------------------------------------------------------ selector contents

def test_selector_offers_exactly_the_catalog_in_catalog_order_with_the_default_selected(make_window, real_store):
    _write_settings(real_store, DEFAULT, generate_summary=True)
    win = make_window()
    combo = win.settings_tab.summary_model_combo
    keys = [combo.itemData(i) for i in range(combo.count())]
    assert keys == list(summarize.MODEL_CATALOG)
    assert combo.currentData() == DEFAULT
    assert "qwen3b" not in keys


def test_selector_items_carry_distinct_tooltips_and_no_trace_of_the_removed_model(make_window, real_store):
    from PySide6.QtCore import Qt

    _write_settings(real_store, DEFAULT)
    combo = make_window().settings_tab.summary_model_combo
    tips = [combo.itemData(i, Qt.ItemDataRole.ToolTipRole) for i in range(combo.count())]
    assert all(tips) and len(set(tips)) == len(tips)
    everything = " ".join(
        [combo.itemText(i) for i in range(combo.count())] + tips
        + [spec.label + spec.tooltip for spec in summarize.MODEL_CATALOG.values()])
    assert "3B" not in everything and "qwen3b" not in everything.lower()


def test_every_catalog_entry_has_a_sane_download_size_and_vram_estimate():
    for spec in summarize.MODEL_CATALOG.values():
        assert 0 < spec.approx_download_gb < 10
        assert 0 < spec.approx_vram_gb < 12
        assert 0 < spec.temperature <= 1
        assert spec.filenames and all(f.endswith(".gguf") for f in spec.filenames)


# ------------------------------------------------------------------ latent engine hole

@pytest.mark.parametrize("bad", [[], ["qwen3b"], {}, None, 1, 1.5, True, b"qwen7b", ("qwen7b",)])
def test_resolve_model_key_tolerates_unhashable_input(bad):
    """Was a latent P4 defect (fixed 2026-11-07): TypeError on list/dict."""
    assert summarize.resolve_model_key(bad) == DEFAULT


# ------------------------------------------------------------------ first-run JIT messaging

def test_status_line_warns_about_the_first_run_jit_delay(main_window, monkeypatch):
    """Was a P3 defect (fixed 2026-11-07): ~26 s on 'Loading model: 100%'
    with no explanation on a cold CUDA kernel cache (first call in a process
    JIT-compiles PTX for sm_120)."""
    import task_tab

    monkeypatch.setattr(task_tab, "_SUMMARY_FIRST_RUN_PENDING", True)  # a fresh process
    tt = main_window.task_tab
    seen = []
    for stage, pct in (("download", 0.0), ("load", 0.0), ("load", 100.0), ("summarize", 50.0)):
        tt._on_summary_progress(stage, pct)
        seen.append(tt.status_label.text())
    assert "first" in seen[2].lower(), seen  # exactly where it used to sit silently
    assert "first" not in seen[3].lower()  # gone once generation runs

    # Once per process: the next summary's load stage has no hint.
    tt._on_summary_progress("load", 100.0)
    assert "first" not in tt.status_label.text().lower()


def test_a_live_window_summary_also_warms_up_the_process(main_window, monkeypatch):
    import task_tab

    monkeypatch.setattr(task_tab, "_SUMMARY_FIRST_RUN_PENDING", True)
    tt = main_window.task_tab
    tt._on_live_summary_progress("summarize", 50.0)
    tt._on_summary_progress("load", 100.0)
    assert "first" not in tt.status_label.text().lower()


def test_a_failed_first_load_keeps_the_hint_for_the_next_attempt(main_window, monkeypatch):
    import task_tab

    monkeypatch.setattr(task_tab, "_SUMMARY_FIRST_RUN_PENDING", True)
    tt = main_window.task_tab
    tt._on_summary_progress("load", 0.0)
    tt._on_summary_finished_error("load failed")  # never reached "summarize"
    tt._on_summary_progress("load", 100.0)
    assert "first" in tt.status_label.text().lower()
