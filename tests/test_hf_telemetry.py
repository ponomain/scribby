"""huggingface_hub's optional usage telemetry must be OFF in the engine.

huggingface_hub (1.30.0) builds the user agent of every request it makes
(build_hf_headers -> build_hf_user_agent) and, unless HF_HUB_DISABLE_TELEMETRY
(or HF_HUB_OFFLINE) was set when the library was IMPORTED, runs
detect_agent(), which fetches https://huggingface.co/api/agent-harnesses (at
most once per 24 h, cached on disk) and adds the torch version to the user
agent. The engine sets HF_HUB_DISABLE_TELEMETRY=1 with setdefault before it
imports huggingface_hub, so a command-line run (run_transcribe.ps1, a direct
`python transcribe_with_speakers.py`) never makes that request, Offline mode or
not; a value the user set explicitly is kept.

Subprocess-based on purpose: the variable is read once, at import time, so
only a fresh interpreter shows what the engine's import order really does.
"""
import os
import subprocess
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Runs in a fresh interpreter. Records the variable at the moment
# huggingface_hub.constants is first imported, then calls build_hf_headers()
# with the harness registry's disk cache pointed at an empty temp dir (so a
# cached copy can't hide a fetch) and huggingface_hub's HTTP session replaced
# by one that records every URL and refuses it. Socket connects are refused
# too, as a backstop. Prints one RESULT line.
_PROBE = r"""
import os, socket, sys, tempfile
sys.path.insert(0, {root!r})
seen = []
class Spy:
    def find_spec(self, name, path=None, target=None):
        if name == "huggingface_hub.constants" and not seen:
            seen.append(os.environ.get("HF_HUB_DISABLE_TELEMETRY"))
        return None
sys.meta_path.insert(0, Spy())
{import_line}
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
harness_requests = [u for u in requested if "agent-harnesses" in u]
print("RESULT", seen[:1], os.environ.get("HF_HUB_DISABLE_TELEMETRY"),
      constants.HF_HUB_DISABLE_TELEMETRY, len(harness_requests), len(requested))
"""


def _run_probe(import_line, **env_overrides):
    env = dict(os.environ)
    for name in ("HF_HUB_DISABLE_TELEMETRY", "DISABLE_TELEMETRY",
                 "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        env.pop(name, None)
    env.update(env_overrides)
    code = _PROBE.format(root=PROJECT_ROOT, import_line=import_line)
    proc = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env, timeout=300,
    )
    result_lines = [line for line in proc.stdout.splitlines() if line.startswith("RESULT")]
    assert result_lines, proc.stdout + proc.stderr
    return result_lines[-1]


def test_probe_detects_the_harness_request_without_the_engine():
    """Control: with nothing set, bare huggingface_hub DOES try the request
    -- proves the probe would catch it (and that this library version still
    behaves as the engine's comment describes)."""
    result = _run_probe("pass")
    assert result.startswith("RESULT [None] None False 1 "), result


@pytest.mark.slow
def test_engine_import_disables_hf_telemetry_and_makes_no_harness_request():
    """Online mode (no HF_HUB_OFFLINE): importing the engine sets the variable
    before huggingface_hub is imported, and building request headers then
    makes no network request at all."""
    result = _run_probe("import transcribe_with_speakers")
    assert result == "RESULT ['1'] 1 True 0 0", result


@pytest.mark.slow
def test_engine_keeps_a_users_explicit_value():
    result = _run_probe("import transcribe_with_speakers", HF_HUB_DISABLE_TELEMETRY="0")
    assert result.startswith("RESULT ['0'] 0 False "), result


def test_engine_sets_the_variable_before_importing_huggingface_hub():
    """Cheap source-order guard for the slow subprocess tests above."""
    src = open(os.path.join(PROJECT_ROOT, "transcribe_with_speakers.py"), encoding="utf-8").read()
    set_at = src.index('os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")')
    assert set_at < src.index("\nimport huggingface_hub\n")
