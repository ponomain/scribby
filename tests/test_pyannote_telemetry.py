"""pyannote.audio's OpenTelemetry usage metrics must be OFF in the engine.

pyannote/audio/telemetry/metrics.py reads PYANNOTE_METRICS_ENABLED (compared
case-insensitively against "true"/"1") and, when it's unset, fills it in
from its own config.yaml, whose shipped default is `metrics_enabled: true`
-- i.e. without this, every diarization run would send the recording's
duration, the speaker count and a session id to otel.pyannote.ai. Scribby is
an offline app, so the engine forces the variable to "0" unconditionally,
before pyannote is imported, overriding even an explicit "true" in the
user's environment.
"""
import os
import subprocess
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_engine_import_disables_pyannote_metrics(engine):
    from pyannote.audio.telemetry import metrics

    assert os.environ["PYANNOTE_METRICS_ENABLED"] == "0"
    assert metrics.is_metrics_enabled() is False


@pytest.mark.slow
def test_engine_overrides_an_explicit_true_before_pyannote_is_imported():
    """Fresh interpreter, user env says "true": after importing the engine
    the variable must be "0" -- and pyannote must not have been imported
    before the engine got the chance to set it (checked by a meta-path spy
    recording the value at the moment pyannote's telemetry module is
    first imported)."""
    env = dict(os.environ, PYANNOTE_METRICS_ENABLED="true")
    code = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "seen = []\n"
        "class Spy:\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name == 'pyannote.audio.telemetry.metrics':\n"
        "            seen.append(os.environ.get('PYANNOTE_METRICS_ENABLED'))\n"
        "        return None\n"
        "sys.meta_path.insert(0, Spy())\n"
        "import transcribe_with_speakers\n"
        "from pyannote.audio.telemetry import metrics\n"
        "print('RESULT', seen[:1], os.environ['PYANNOTE_METRICS_ENABLED'], metrics.is_metrics_enabled())\n"
    ) % PROJECT_ROOT
    proc = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env, timeout=180,
    )
    result_lines = [line for line in proc.stdout.splitlines() if line.startswith("RESULT")]
    assert result_lines, proc.stdout + proc.stderr
    assert result_lines[-1] == "RESULT ['0'] 0 False"
