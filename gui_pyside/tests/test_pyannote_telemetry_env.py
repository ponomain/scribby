# coding: utf-8
"""pyannote.audio ships OpenTelemetry usage metrics that are ON by default
(pyannote/audio/telemetry/metrics.py: PYANNOTE_METRICS_ENABLED unset -> its
config.yaml's `metrics_enabled: true`) and send recording duration, speaker
count and a session id to otel.pyannote.ai. The engine forces the variable
off itself (tests/test_pyannote_telemetry.py); these tests pin the second,
defense-in-depth layer: every venv312 child process the GUI spawns gets
PYANNOTE_METRICS_ENABLED=0 in its environment, even if the user's own
environment says otherwise."""
import pytest

import workers


class _SpawnRefused(Exception):
    pass


@pytest.fixture
def captured_env(monkeypatch):
    monkeypatch.setenv("PYANNOTE_METRICS_ENABLED", "true")
    captured = {}

    def fake_spawn(args, **kwargs):
        captured.update(kwargs["env"])
        raise _SpawnRefused("no real subprocess in tests")

    monkeypatch.setattr(workers.subprocess, "Popen", fake_spawn)
    monkeypatch.setattr(workers.subprocess, "run", fake_spawn)
    return captured


def test_transcribe_worker_spawn_env_disables_pyannote_telemetry(qapp, captured_env):
    workers.TranscribeWorker(["engine"]).run()
    assert captured_env["PYANNOTE_METRICS_ENABLED"] == "0"


def test_live_transcribe_worker_spawn_env_disables_pyannote_telemetry(qapp, captured_env):
    workers.LiveTranscribeWorker(["engine"]).run()
    assert captured_env["PYANNOTE_METRICS_ENABLED"] == "0"


def test_json_script_spawn_env_disables_pyannote_telemetry(captured_env):
    result = workers._run_json_script(["security_check"], timeout=1)
    assert "error" in result
    assert captured_env["PYANNOTE_METRICS_ENABLED"] == "0"
