"""Regression test for the P2 finding in SECURITY-TRUST-BOUNDARY.md section 4:
env-var disclosure via a %ENVVAR%-shaped dropped filename.

The vulnerable mechanism lives in cmd.exe's own command-line parsing during
Windows' OS-level ".bat -> cmd.exe /c ..." re-exec, not in any of this
project's Python code -- so these tests shell out to cmd.exe / powershell.exe
directly rather than going through transcribe_with_speakers.py's own argv
handling, which was never the vulnerable layer.
"""
import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="cmd.exe/.bat-specific")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE_SECRET = "SECRET_LEAKED_VALUE_12345"


def test_cmd_exe_percent_expansion_mechanism_still_exists(tmp_path):
    """Control/documentation test: confirms the underlying cmd.exe behavior
    this whole finding depends on is still present in the OS (i.e. this
    test suite isn't accidentally validating against a Windows version that
    no longer does this). If this test ever starts failing, section 4 of
    SECURITY-TRUST-BOUNDARY.md needs re-auditing, not just this test file."""
    naive_bat = tmp_path / "naive.bat"
    naive_bat.write_text("@echo off\necho ARG_RECEIVED=%~1\n")

    env = {**os.environ, "FAKE_VAR": FAKE_SECRET}
    result = subprocess.run(
        ["cmd", "/c", str(naive_bat), "file_%FAKE_VAR%_name.wav"],
        capture_output=True, text=True, env=env,
    )
    assert FAKE_SECRET in result.stdout


def test_no_bat_launcher_ships():
    """run_transcribe.bat (first retired into an inert notice, deleted
    2026-11-16) must not come back: no code inside a .bat can protect its
    %~1 from the expansion shown above. The launcher is run_transcribe.ps1."""
    assert not os.path.exists(os.path.join(PROJECT_ROOT, "run_transcribe.bat"))
    assert not [n for n in os.listdir(PROJECT_ROOT) if n.lower().endswith(".bat")]


@pytest.mark.slow
def test_run_transcribe_ps1_does_not_expand_percent_in_dropped_filename():
    """End-to-end repro of the original audit scenario, against the new
    launch mechanism: powershell.exe -File (as the "Transcribe (drag audio
    here).lnk" shortcut invokes it) must bind $AudioPath from the real argv
    array, never re-parsing %...% the way cmd.exe does. The corrupted-path
    case previously surfaced via transcribe_with_speakers.py's own
    `File not found: <path>` print, so that's what we assert on here --
    this exercises the full chain (powershell -> venv python.exe ->
    transcribe_with_speakers.py), not just the powershell layer in
    isolation."""
    ps1_path = os.path.join(PROJECT_ROOT, "run_transcribe.ps1")
    env = {**os.environ, "FAKE_VAR": FAKE_SECRET}
    poisoned_name = "file_%FAKE_VAR%_name.wav"

    result = subprocess.run(
        [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", ps1_path, poisoned_name, "1",
        ],
        capture_output=True, text=True, env=env, timeout=120,
    )

    assert FAKE_SECRET not in result.stdout
    assert FAKE_SECRET not in result.stderr
    assert f"File not found: {poisoned_name}" in result.stdout
