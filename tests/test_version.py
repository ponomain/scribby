"""The version number has one source, scribby_version.py, and the engine CLI
reads it (`--version`). The GUI half (main window title) is pinned in
gui_pyside/tests/test_version_title.py.
"""
import os
import re
import subprocess
import sys

import scribby_version

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(PROJECT_ROOT, "transcribe_with_speakers.py")
CHANGELOG = os.path.join(PROJECT_ROOT, "CHANGELOG.md")

# Modules the bare `--version` path must not import.
HEAVY_MODULES = ("torch", "faster_whisper", "pyannote", "huggingface_hub", "ctranslate2")


def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", scribby_version.__version__)


def test_version_matches_newest_changelog_entry():
    """A bump must change CHANGELOG.md in the same commit: the newest
    `## [x.y.z]` heading (Keep a Changelog; `[Unreleased]` without a number
    is skipped) is the current version."""
    with open(CHANGELOG, encoding="utf-8") as f:
        headings = re.findall(r"^## \[(\d+\.\d+\.\d+)\]", f.read(), flags=re.MULTILINE)
    assert headings, "CHANGELOG.md has no versioned '## [x.y.z]' heading"
    assert headings[0] == scribby_version.__version__


def test_bare_version_flag_prints_and_skips_heavy_imports():
    """`transcribe_with_speakers.py --version` answers before torch/
    faster-whisper/pyannote are imported. Run as __main__ in a child process
    and list which heavy modules ended up in sys.modules."""
    probe = (
        "import runpy, sys\n"
        f"sys.argv = [{ENGINE!r}, '--version']\n"
        "try:\n"
        f"    runpy.run_path({ENGINE!r}, run_name='__main__')\n"
        "except SystemExit as e:\n"
        "    code = e.code\n"
        "else:\n"
        "    code = 'no exit'\n"
        f"heavy = sorted(m for m in sys.modules if m.split('.')[0] in {HEAVY_MODULES!r})\n"
        "print('EXIT', code)\n"
        "print('HEAVY', heavy)\n"
    )
    out = subprocess.run(
        [sys.executable, "-c", probe], cwd=PROJECT_ROOT,
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    assert out.stderr == ""
    lines = out.stdout.splitlines()
    assert lines[0] == scribby_version.version_text()
    assert "EXIT 0" in lines
    assert "HEAVY []" in lines
