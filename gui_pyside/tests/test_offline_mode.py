# coding: utf-8
"""Settings -> General -> Offline mode (2026-11-22).

Pins the GUI half of the feature, with no real engine, no real model and no
network:

- the persisted `offline_mode` setting (default, type sanitising, round-trip,
  a settings.json with and without the key);
- the env every engine child gets (HF_HUB_OFFLINE=1 + TRANSFORMERS_OFFLINE=1
  only when on) and that TaskTab passes the LIVE switch state to the batch,
  Live and summary workers;
- the in-process summary path: cache only, no network call at all (a
  network function that fails the test is patched in), the verified-hash
  stamp reused, and an explicit message for a model that isn't cached;
- the Task tab: no token banner offline, offline-specific "not downloaded"
  warnings, and the "Offline" chip.
"""
import dataclasses
import hashlib
import json
import os
import socket

import pytest

import store
import summarize
import task_tab
import workers


# ---------------------------------------------------------------- store

@pytest.fixture
def settings_file(tmp_path, monkeypatch):
    settings_dir = tmp_path / "Scribby"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_dir / "settings.json"))
    return settings_dir / "settings.json"


def _write_settings(path, data):
    os.makedirs(path.parent, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_offline_mode_defaults_to_off():
    assert store.DEFAULT_SETTINGS["offline_mode"] is False


def test_settings_file_without_the_key_loads_offline_mode_off(settings_file):
    _write_settings(settings_file, {"model": "small"})
    loaded = store.load_settings()
    assert loaded["offline_mode"] is False
    assert loaded["model"] == "small"


@pytest.mark.parametrize("value", [True, False])
def test_offline_mode_round_trips(settings_file, value):
    s = store.load_settings()
    s["offline_mode"] = value
    store.save_settings(s)
    assert json.loads(settings_file.read_text(encoding="utf-8"))["offline_mode"] is value
    assert store.load_settings()["offline_mode"] is value


@pytest.mark.parametrize("bad", ["true", "1", 1, 0, None, [], {}, 1.0])
def test_malformed_offline_mode_falls_back_to_off(settings_file, bad):
    _write_settings(settings_file, {"offline_mode": bad})
    assert store.load_settings()["offline_mode"] is False


# ---------------------------------------------------------------- SettingsTab

def test_settings_switch_loads_persists_and_reports_offline_mode(main_window, no_live_workers):
    st = main_window.settings_tab
    assert st.offline_mode() is False
    assert st.collect()["offline_mode"] is False

    st.offline_switch.setChecked(True, emit=True)  # what a click does
    assert st.offline_mode() is True
    assert st.collect()["offline_mode"] is True
    assert no_live_workers["offline_mode"] is True  # persisted at once

    st.offline_switch.setChecked(False, emit=True)
    assert no_live_workers["offline_mode"] is False


def test_settings_switch_starts_on_when_saved_on(qapp, no_live_workers, monkeypatch):
    from conftest import make_fake_settings
    from settings_tab import SettingsTab

    monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(offline_mode=True))
    tab = SettingsTab(lambda: "")
    try:
        assert tab.offline_switch.isChecked() is True
        assert tab.offline_switch.parent() is tab.offline_row
        assert tab.offline_row.isAncestorOf(tab.offline_switch)
        assert tab.general_page.isAncestorOf(tab.offline_row)
    finally:
        tab.deleteLater()


# ---------------------------------------------------------------- engine child env

def test_child_env_has_no_offline_variables_when_off(monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    env = workers.venv312_child_env(unbuffered=True, offline=False)
    assert "HF_HUB_OFFLINE" not in env and "TRANSFORMERS_OFFLINE" not in env
    assert env["PYANNOTE_METRICS_ENABLED"] == "0"
    assert env["PYTHONUNBUFFERED"] == "1"


def test_child_env_sets_both_offline_variables_when_on(monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    env = workers.venv312_child_env(unbuffered=True, offline=True)
    assert env["HF_HUB_OFFLINE"] == "1"
    assert env["TRANSFORMERS_OFFLINE"] == "1"
    assert env["PYANNOTE_METRICS_ENABLED"] == "0"


def test_child_env_off_keeps_a_users_own_hf_hub_offline(monkeypatch):
    """Off means "Scribby doesn't force it", not "Scribby removes it"."""
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    assert workers.venv312_child_env(offline=False)["HF_HUB_OFFLINE"] == "1"


def test_child_env_never_changes_this_process_env(monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    workers.venv312_child_env(offline=True)
    assert "HF_HUB_OFFLINE" not in os.environ


class _SpawnRefused(Exception):
    pass


@pytest.fixture
def captured_env(monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    captured = {}

    def fake_spawn(args, **kwargs):
        captured.clear()
        captured.update(kwargs["env"])
        raise _SpawnRefused("no real subprocess in tests")

    monkeypatch.setattr(workers.subprocess, "Popen", fake_spawn)
    return captured


@pytest.mark.parametrize("worker_cls", [workers.TranscribeWorker, workers.LiveTranscribeWorker])
@pytest.mark.parametrize("offline", [False, True])
def test_engine_workers_pass_offline_env_to_the_child(qapp, captured_env, worker_cls, offline):
    worker_cls(["engine"], offline=offline).run()
    assert ("HF_HUB_OFFLINE" in captured_env) is offline
    assert ("TRANSFORMERS_OFFLINE" in captured_env) is offline
    if offline:
        assert captured_env["HF_HUB_OFFLINE"] == "1"
        assert captured_env["TRANSFORMERS_OFFLINE"] == "1"


def test_engine_workers_default_to_online(qapp, captured_env):
    workers.TranscribeWorker(["engine"]).run()
    assert "HF_HUB_OFFLINE" not in captured_env


# ---------------------------------------------------------------- TaskTab -> workers

class _Sig:
    def connect(self, _slot):
        pass


class _RecordingTranscribeWorker:
    instances = []

    def __init__(self, args, parent=None, offline=False):
        self.args = args
        self.offline = offline
        self.line_received = _Sig()
        self.finished_with_code = _Sig()
        self.finished = _Sig()
        _RecordingTranscribeWorker.instances.append(self)

    def start(self):
        pass

    def isRunning(self):
        return False


@pytest.mark.parametrize("offline", [False, True])
def test_batch_run_passes_the_live_offline_switch(main_window, monkeypatch, tmp_path, offline):
    _RecordingTranscribeWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", _RecordingTranscribeWorker)
    tt = main_window.task_tab
    audio = tmp_path / "clip.wav"
    audio.write_bytes(b"RIFF")
    tt.audio_path = str(audio)
    main_window.settings_tab.offline_switch.setChecked(offline, emit=True)

    tt._start_transcription_worker()

    (worker,) = _RecordingTranscribeWorker.instances
    assert worker.offline is offline
    tt._worker = None  # nothing real is running


def test_queued_file_uses_offline_mode_as_it_is_now_not_its_snapshot(main_window, monkeypatch, tmp_path):
    _RecordingTranscribeWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", _RecordingTranscribeWorker)
    st, tt = main_window.settings_tab, main_window.task_tab
    audio = tmp_path / "clip.wav"
    audio.write_bytes(b"RIFF")
    tt.audio_path = str(audio)
    snapshot = st.collect()          # queued while offline mode was off
    assert snapshot["offline_mode"] is False
    st.offline_switch.setChecked(True, emit=True)
    tt._active_run_settings = snapshot

    tt._start_transcription_worker()

    assert _RecordingTranscribeWorker.instances[-1].offline is True
    tt._worker = None


def test_live_session_passes_the_offline_switch(main_window, monkeypatch, tmp_path):
    from test_live_lifecycle import FakeLiveCaptureWorker

    created = []

    class RecordingLiveWorker:
        def __init__(self, args, parent=None, offline=False):
            self.offline = offline
            self.partial_result = _Sig()
            self.download_event = _Sig()
            self.finished_with_code = _Sig()
            self.finished = _Sig()
            created.append(self)

        def start(self):
            pass

        def isRunning(self):
            return False

        def stop(self):
            pass

        def wait(self, *a):
            return True

    FakeLiveCaptureWorker.instances = []
    monkeypatch.setattr(task_tab, "LiveTranscribeWorker", RecordingLiveWorker)
    monkeypatch.setattr(task_tab, "LiveCaptureWorker", FakeLiveCaptureWorker)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    tt = main_window.task_tab
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    # The live model is cached here: offline + uncached blocks the start
    # (test_live_engine_failure.py).
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: True)
    main_window.settings_tab.offline_switch.setChecked(True, emit=True)
    tt._on_open_live_window()
    tt._live_window.live_panel.start_stop_btn.click()
    try:
        assert created and created[-1].offline is True
    finally:
        for w in FakeLiveCaptureWorker.instances:
            w.running = False


def test_summary_worker_gets_the_offline_switch(main_window, monkeypatch):
    from test_summarize_pipeline_gating import FakeSummarizeWorker

    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    monkeypatch.setattr(task_tab, "parse_srt_transcript",
                        lambda path: [{"time": "00:00:01", "speaker_idx": 0, "text": "hi"}])
    tt = main_window.task_tab
    tt.audio_path = "C:/audio/clip.wav"
    tt._start_time = None
    main_window.settings_tab.summary_switch.setChecked(True)
    main_window.settings_tab.offline_switch.setChecked(True, emit=True)

    tt._on_finished(0)

    assert FakeSummarizeWorker.instances[-1].kwargs.get("offline") is True


def test_summarize_worker_forwards_offline_to_the_engine(qapp, monkeypatch):
    seen = {}

    def fake_summarize(*a, **kwargs):
        seen.update(kwargs)
        return "summary"

    monkeypatch.setattr(summarize, "summarize_transcript", fake_summarize)
    workers.SummarizeWorker([], "vikhr1_5b", "out.txt", None, offline=True).run()
    assert seen["offline"] is True
    workers.SummarizeWorker([], "vikhr1_5b", "out.txt", None).run()
    assert seen["offline"] is False


# ---------------------------------------------------------------- summarize.py offline path

@pytest.fixture
def no_network(monkeypatch):
    """Any attempt to reach the network fails the test: the socket layer,
    httpx (huggingface_hub 1.x's HTTP client) and the hub's metadata calls."""
    import httpx
    import huggingface_hub
    import huggingface_hub.file_download as file_download

    def boom(*a, **k):
        pytest.fail("offline mode made a network call")

    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(httpx.Client, "send", boom)
    monkeypatch.setattr(file_download, "get_hf_file_metadata", boom)
    monkeypatch.setattr(huggingface_hub.HfApi, "model_info", boom)


@pytest.fixture
def fake_hub_cache(tmp_path, monkeypatch):
    """A real Hugging Face cache layout under tmp_path, used by the real
    huggingface_hub lookup functions (try_to_load_from_cache,
    hf_hub_download with a commit revision)."""
    import huggingface_hub.constants as constants

    cache = tmp_path / "hub"
    cache.mkdir()
    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(cache))
    return cache


def _cached_spec(cache, *, present=True):
    """vikhr1_5b's spec with sha256s matching small fake GGUF bytes, and
    (present=True) every part written into `cache` at the pinned revision."""
    base = summarize.MODEL_CATALOG["vikhr1_5b"]
    contents = [f"fake gguf part {i}".encode() for i in range(len(base.filenames))]
    spec = dataclasses.replace(base, sha256s=tuple(hashlib.sha256(c).hexdigest() for c in contents))
    if present:
        snap = cache / ("models--" + spec.repo_id.replace("/", "--")) / "snapshots" / spec.revision
        snap.mkdir(parents=True)
        for name, data in zip(spec.filenames, contents):
            (snap / name).write_bytes(data)
    return spec


def test_offline_download_uses_the_cache_without_any_network_call(fake_hub_cache, no_network):
    spec = _cached_spec(fake_hub_cache)
    assert summarize.is_model_cached(spec) is True
    path = summarize.download_model(spec, offline=True)
    assert path.read_bytes() == b"fake gguf part 0"


def test_offline_download_never_calls_hf_hub_download(fake_hub_cache, no_network, monkeypatch):
    """hf_hub_download(local_files_only=True) still builds request headers,
    and huggingface_hub 1.30's User-Agent agent detection then fetches
    huggingface.co/api/agent-harnesses (found by the no_network guard)."""
    spec = _cached_spec(fake_hub_cache)
    monkeypatch.setattr(summarize.huggingface_hub, "hf_hub_download",
                        lambda *a, **k: pytest.fail("offline mode must not call hf_hub_download"))
    assert summarize.download_model(spec, offline=True).name == spec.filenames[0]


def test_offline_reuses_the_verified_stamp_instead_of_rehashing(fake_hub_cache, no_network, monkeypatch):
    spec = _cached_spec(fake_hub_cache)
    summarize.download_model(spec, offline=True)  # first time: hashes, stamps
    assert os.path.isfile(summarize.SUMMARY_HASH_STAMPS_PATH)
    monkeypatch.setattr(summarize, "_sha256_of_file",
                        lambda *a, **k: pytest.fail("an unchanged, stamped part was hashed again"))
    summarize.download_model(spec, offline=True)


def test_offline_still_catches_a_tampered_part(fake_hub_cache, no_network):
    spec = _cached_spec(fake_hub_cache)
    snap = fake_hub_cache / ("models--" + spec.repo_id.replace("/", "--")) / "snapshots" / spec.revision
    (snap / spec.filenames[0]).write_bytes(b"something else")
    with pytest.raises(summarize.SummarizationError, match="does not match"):
        summarize.download_model(spec, offline=True)


def test_offline_missing_model_says_so_and_names_the_model(fake_hub_cache, no_network):
    spec = _cached_spec(fake_hub_cache, present=False)
    with pytest.raises(summarize.SummarizationError) as excinfo:
        summarize.download_model(spec, offline=True)
    message = str(excinfo.value)
    assert spec.label in message
    assert "Offline mode" in message and "Settings -> General" in message
    assert "Traceback" not in message


def test_summarize_transcript_forwards_offline_to_download_model(monkeypatch, tmp_path):
    seen = {}

    def fake_download(spec, progress_callback=None, offline=False):
        seen["offline"] = offline
        raise summarize.SummarizationError("stop here")

    monkeypatch.setattr(summarize, "download_model", fake_download)
    rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]
    with pytest.raises(summarize.SummarizationError):
        summarize.summarize_transcript(rows, "vikhr1_5b", tmp_path / "s.txt", offline=True)
    assert seen["offline"] is True


# ---------------------------------------------------------------- Task tab banner / indicator

def _no_token(monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("hf_token.hf_token_available", lambda *a, **k: False)


def test_token_banner_hidden_in_offline_mode(main_window, monkeypatch):
    _no_token(monkeypatch)
    tt = main_window.task_tab
    tt.speakers_control.set_state("auto", 2)
    tt._revalidate()
    assert any("Hugging Face token" in w for w in tt.hw_warnings)

    main_window.settings_tab.offline_switch.setChecked(True, emit=True)  # revalidates via paramsChanged
    assert not any("Hugging Face token" in w for w in tt.hw_warnings)


def test_missing_whisper_model_offline_is_a_blocking_warning(main_window, monkeypatch):
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: False)
    tt = main_window.task_tab
    main_window.settings_tab.offline_switch.setChecked(True, emit=True)
    (warning,) = [w for w in tt.hw_warnings if "isn't downloaded" in w]
    assert warning.startswith("⛔")
    assert "Offline mode" in warning and "internet connection" not in warning

    main_window.settings_tab.offline_switch.setChecked(False, emit=True)
    (warning,) = [w for w in tt.hw_warnings if "isn't downloaded" in w]
    assert warning.startswith("ℹ") and "internet connection" in warning


def test_missing_summary_model_offline_warns_that_no_summary_will_be_made(main_window, monkeypatch):
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: True)
    st = main_window.settings_tab
    monkeypatch.setattr(st, "summary_model_pending_download", lambda: ("Fake model", 1.0))
    st.summary_switch.setChecked(True, emit=True)
    st.offline_switch.setChecked(True, emit=True)
    (warning,) = [w for w in main_window.task_tab.hw_warnings if "Summary model" in w]
    assert warning.startswith("⚠") and "Fake model" in warning and "Offline mode" in warning


def _chip_texts(tt):
    return [tt.chips_flow.itemAt(i).widget().text() for i in range(tt.chips_flow.count())]


def test_offline_chip_shown_only_while_offline_mode_is_on(main_window):
    tt = main_window.task_tab
    assert "Offline" not in _chip_texts(tt)
    main_window.settings_tab.offline_switch.setChecked(True, emit=True)
    assert "Offline" in _chip_texts(tt)
    main_window.settings_tab.offline_switch.setChecked(False, emit=True)
    assert "Offline" not in _chip_texts(tt)
