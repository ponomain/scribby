# coding: utf-8
"""The env of every venv312 child (engine, Live, system scan) and the GUI
process itself: telemetry off, Offline mode variables only when it is on.

huggingface_hub with HF_HUB_DISABLE_TELEMETRY unset fetches
huggingface.co/api/agent-harnesses while building request headers.
pyannote.audio's OpenTelemetry metrics are on by default; the engine turns
them off itself (tests/test_pyannote_telemetry.py) and the GUI forces
PYANNOTE_METRICS_ENABLED=0 in every child as a second layer, overriding
the user. Scribby's other variables are setdefault: a user's value wins.
"""
import os
import subprocess
import sys

import pytest

import workers

GUI_PYSIDE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIBBY_VARS = ("HF_HUB_DISABLE_TELEMETRY", "HF_HUB_DISABLE_SYMLINKS_WARNING",
                 "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")


# ---------------------------------------------------------------- child env

@pytest.mark.parametrize("offline", [False, True])
def test_child_env_sets_telemetry_and_offline_variables(monkeypatch, offline):
    for name in _SCRIBBY_VARS + ("PYANNOTE_METRICS_ENABLED",):
        monkeypatch.delenv(name, raising=False)
    env = workers.venv312_child_env(unbuffered=True, offline=offline)
    assert env["HF_HUB_DISABLE_TELEMETRY"] == "1"
    assert env["HF_HUB_DISABLE_SYMLINKS_WARNING"] == "1"
    assert env["PYANNOTE_METRICS_ENABLED"] == "0"
    assert env["PYTHONUNBUFFERED"] == "1"
    if offline:
        assert env["HF_HUB_OFFLINE"] == "1"
        assert env["TRANSFORMERS_OFFLINE"] == "1"
    else:
        assert "HF_HUB_OFFLINE" not in env and "TRANSFORMERS_OFFLINE" not in env
    assert [name for name in _SCRIBBY_VARS + ("PYANNOTE_METRICS_ENABLED",) if name in os.environ] == [], \
        "the child env must be a copy, never this process's env"


@pytest.mark.parametrize("offline", [False, True])
def test_child_env_keeps_a_users_explicit_values(monkeypatch, offline):
    """Offline off means "Scribby doesn't force it", not "Scribby removes it"."""
    monkeypatch.setenv("HF_HUB_DISABLE_TELEMETRY", "0")
    monkeypatch.setenv("HF_HUB_DISABLE_SYMLINKS_WARNING", "0")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    env = workers.venv312_child_env(offline=offline)
    assert env["HF_HUB_DISABLE_TELEMETRY"] == "0"
    assert env["HF_HUB_DISABLE_SYMLINKS_WARNING"] == "0"
    assert env["HF_HUB_OFFLINE"] == "1"


class _SpawnRefused(Exception):
    pass


@pytest.fixture
def captured_env(monkeypatch):
    for name in _SCRIBBY_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PYANNOTE_METRICS_ENABLED", "true")
    captured = {}

    def fake_spawn(args, **kwargs):
        captured.update(kwargs["env"])
        raise _SpawnRefused("no real subprocess in tests")

    monkeypatch.setattr(workers.subprocess, "Popen", fake_spawn)
    monkeypatch.setattr(workers.subprocess, "run", fake_spawn)
    return captured


def _spawn_json_script():
    assert "error" in workers._run_json_script(["system_scan"], timeout=1)


@pytest.mark.parametrize("spawn, offline", [
    (lambda: workers.TranscribeWorker(["engine"]).run(), False),     # default is online
    (lambda: workers.TranscribeWorker(["engine"], offline=False).run(), False),
    (lambda: workers.TranscribeWorker(["engine"], offline=True).run(), True),
    (lambda: workers.LiveTranscribeWorker(["engine"]).run(), False),
    (lambda: workers.LiveTranscribeWorker(["engine"], offline=False).run(), False),
    (lambda: workers.LiveTranscribeWorker(["engine"], offline=True).run(), True),
    (_spawn_json_script, False),
], ids=["transcribe_default", "transcribe_online", "transcribe_offline",
        "live_default", "live_online", "live_offline", "json_script"])
def test_every_spawn_point_passes_the_child_env(qapp, captured_env, spawn, offline):
    spawn()
    assert captured_env["HF_HUB_DISABLE_TELEMETRY"] == "1"
    assert captured_env["PYANNOTE_METRICS_ENABLED"] == "0", "the user's 'true' must be overridden"
    assert ("HF_HUB_OFFLINE" in captured_env) is offline
    assert ("TRANSFORMERS_OFFLINE" in captured_env) is offline
    if offline:
        assert captured_env["HF_HUB_OFFLINE"] == "1"
        assert captured_env["TRANSFORMERS_OFFLINE"] == "1"


# ---------------------------------------------------------------- GUI process

# Fresh interpreter: records the variable when huggingface_hub.constants is
# first imported, imports main.py, then calls build_hf_headers() with the
# harness registry's disk cache pointed at an empty temp dir and
# huggingface_hub's HTTP session (plus raw socket connects) replaced by ones
# that record and refuse every request.
_PROBE = r"""
import os, socket, sys, tempfile
sys.path.insert(0, {gui_dir!r})
seen = []
class Spy:
    def find_spec(self, name, path=None, target=None):
        if name == "huggingface_hub.constants" and not seen:
            seen.append(os.environ.get("HF_HUB_DISABLE_TELEMETRY"))
        return None
sys.meta_path.insert(0, Spy())
import main
first_import_was_main = "huggingface_hub" in sys.modules
import huggingface_hub
from huggingface_hub import constants
from huggingface_hub.utils import _detect_agent, _http
requested = []
class RefusingSession:
    def get(self, url, *args, **kwargs):
        requested.append(url)
        raise RuntimeError("network refused by test: " + url)
    request = head = post = get
_http.get_session = lambda *a, **k: RefusingSession()
def refuse_connect(*args, **kwargs):
    requested.append("socket:%r" % (args[1:2],))
    raise OSError("network refused by test")
socket.socket.connect = refuse_connect
socket.create_connection = refuse_connect
constants.AGENT_HARNESSES_PATH = os.path.join(tempfile.mkdtemp(), "agent_harnesses.json")
_detect_agent._registry = None
huggingface_hub.utils.build_hf_headers()
print("RESULT", first_import_was_main, seen[:1], constants.HF_HUB_DISABLE_TELEMETRY, len(requested))
"""


def _run_probe(**env_overrides):
    env = dict(os.environ)
    for name in ("HF_HUB_DISABLE_TELEMETRY", "DISABLE_TELEMETRY",
                 "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        env.pop(name, None)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env.update(env_overrides)
    proc = subprocess.run(
        [sys.executable, "-c", _PROBE.format(gui_dir=GUI_PYSIDE_DIR)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=300,
    )
    result_lines = [line for line in proc.stdout.splitlines() if line.startswith("RESULT")]
    assert result_lines, proc.stdout + proc.stderr
    return result_lines[-1]


def test_gui_process_disables_hf_telemetry_before_huggingface_hub_import():
    """Online mode: main.py's import chain is what first imports
    huggingface_hub, the variable is already "1" at that moment, and building
    request headers then makes no network request at all."""
    assert _run_probe() == "RESULT True ['1'] True 0"


def test_gui_process_keeps_a_users_explicit_value():
    result = _run_probe(HF_HUB_DISABLE_TELEMETRY="0")
    assert result.startswith("RESULT True ['0'] False "), result
