# coding: utf-8
"""huggingface_hub's optional usage telemetry is off in every process
Scribby runs, Offline mode or not.

With HF_HUB_DISABLE_TELEMETRY (and HF_HUB_OFFLINE) unset when huggingface_hub
is imported, every request header it builds runs detect_agent(), which
fetches https://huggingface.co/api/agent-harnesses (at most once per 24 h)
and adds the torch version to the user agent. Pinned here:

- every venv312 child env (engine, Live, system scan) has
  HF_HUB_DISABLE_TELEMETRY=1, with Offline mode on and off, and a value the
  user set explicitly is kept (setdefault);
- the GUI process itself: importing main.py sets the variable before
  huggingface_hub (via settings_tab -> summarize) is first imported, and
  building request headers afterwards makes no network request. Fresh
  interpreter on purpose: the library reads the variable once, at import.
"""
import os
import subprocess
import sys

import pytest

import workers

GUI_PYSIDE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ---------------------------------------------------------------- child env

@pytest.mark.parametrize("offline", [False, True])
def test_child_env_always_disables_hf_telemetry(monkeypatch, offline):
    monkeypatch.delenv("HF_HUB_DISABLE_TELEMETRY", raising=False)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    env = workers.venv312_child_env(unbuffered=True, offline=offline)
    assert env["HF_HUB_DISABLE_TELEMETRY"] == "1"
    assert env["PYANNOTE_METRICS_ENABLED"] == "0"


@pytest.mark.parametrize("offline", [False, True])
def test_child_env_keeps_a_users_explicit_value(monkeypatch, offline):
    monkeypatch.setenv("HF_HUB_DISABLE_TELEMETRY", "0")
    assert workers.venv312_child_env(offline=offline)["HF_HUB_DISABLE_TELEMETRY"] == "0"


def test_child_env_never_changes_this_process_env(monkeypatch):
    monkeypatch.delenv("HF_HUB_DISABLE_TELEMETRY", raising=False)
    workers.venv312_child_env()
    assert "HF_HUB_DISABLE_TELEMETRY" not in os.environ


class _SpawnRefused(Exception):
    pass


@pytest.fixture
def captured_env(monkeypatch):
    monkeypatch.delenv("HF_HUB_DISABLE_TELEMETRY", raising=False)
    captured = {}

    def fake_spawn(args, **kwargs):
        captured.update(kwargs["env"])
        raise _SpawnRefused("no real subprocess in tests")

    monkeypatch.setattr(workers.subprocess, "Popen", fake_spawn)
    monkeypatch.setattr(workers.subprocess, "run", fake_spawn)
    return captured


def test_transcribe_worker_spawn_env_disables_hf_telemetry(qapp, captured_env):
    workers.TranscribeWorker(["engine"]).run()
    assert captured_env["HF_HUB_DISABLE_TELEMETRY"] == "1"


def test_live_transcribe_worker_spawn_env_disables_hf_telemetry(qapp, captured_env):
    workers.LiveTranscribeWorker(["engine"]).run()
    assert captured_env["HF_HUB_DISABLE_TELEMETRY"] == "1"


def test_json_script_spawn_env_disables_hf_telemetry(captured_env):
    result = workers._run_json_script(["system_scan"], timeout=1)
    assert "error" in result
    assert captured_env["HF_HUB_DISABLE_TELEMETRY"] == "1"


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
