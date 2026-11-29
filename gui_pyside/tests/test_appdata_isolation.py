# coding: utf-8
"""Regression guard for conftest.py's app-data isolation (QA, 2026-11-29).

Before it, the GUI suite ran with the developer's real APPDATA: an unisolated
store.save_settings() or glossary seed wrote into the real %APPDATA%\\Scribby,
and child processes inherited the real APPDATA. These tests never touch the
real folder: the blocking check fires sys.audit() events by hand, which run
the audit hooks without doing any file I/O, so even a broken guard cannot
write anything.
"""
import os
import subprocess
import sys

import pytest


def _conftest():
    # The conftest pytest already imported (never `import conftest` again: a
    # second copy would make a second scratch folder and audit hook).
    mod = sys.modules.get("conftest")
    if mod is None or not hasattr(mod, "REAL_APPDATA"):
        pytest.fail("gui_pyside/tests/conftest.py app-data isolation block not loaded")
    return mod


def _under(path, root):
    path, root = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(root))
    return path == root or path.startswith(root + os.sep)


def test_appdata_points_at_scratch_not_real():
    c = _conftest()
    assert os.path.normcase(os.environ["APPDATA"]) == os.path.normcase(c._SCRATCH_APPDATA)
    if c.REAL_APPDATA:
        assert not _under(os.environ["APPDATA"], c.REAL_APPDATA)


def test_app_module_paths_were_computed_from_scratch():
    """Catches an import-order regression: a plugin or rootdir conftest that
    imports an app module before conftest.py redirects APPDATA."""
    import glossaries
    import pii_patterns
    import speaker_profiles
    import store
    import summarize

    c = _conftest()
    # Module defaults, not per-test monkeypatches (summarize's stamp path is
    # patched by an autouse fixture, so its original is not checked here).
    for path in (store.SETTINGS_DIR, glossaries.GLOSSARIES_DIR,
                 speaker_profiles.SPEAKER_PROFILES_DIR, pii_patterns.PII_PATTERNS_DIR,
                 str(summarize.USER_TEMPLATES_DIR)):
        assert _under(path, c._SCRATCH_APPDATA), path


def test_child_process_inherits_scratch_appdata():
    out = subprocess.run(
        [sys.executable, "-I", "-c", "import os; print(os.environ.get('APPDATA', ''))"],
        capture_output=True, text=True, timeout=60).stdout.strip()
    assert os.path.normcase(out) == os.path.normcase(_conftest()._SCRATCH_APPDATA)


@pytest.mark.parametrize("event,args", [
    ("open", ("settings.json", "w", 0)),
    ("open", ("settings.json", None, os.O_WRONLY | os.O_CREAT)),
    ("os.mkdir", ("glossaries", 0o777, -1)),
    ("os.rename", (".settings-x.tmp", "settings.json", -1, -1)),
    ("os.remove", ("settings.json", -1)),
])
def test_guard_blocks_write_events_under_real_root(event, args):
    c = _conftest()
    if not c._GUARDED_ROOTS:
        pytest.skip("no APPDATA/LOCALAPPDATA/home to guard")
    root = c._GUARDED_ROOTS[0]
    args = tuple(os.path.join(root, a) if isinstance(a, str) else a for a in args)
    try:
        with pytest.raises(c.RealAppDataWriteBlocked):
            sys.audit(event, *args)  # hooks only; no file I/O happens
        assert c._BLOCKED_WRITES, "blocked write was not recorded for the autouse fixture"
    finally:
        c._BLOCKED_WRITES.clear()  # this test's own block must not fail it


def test_guard_ignores_reads_and_other_folders(tmp_path):
    c = _conftest()
    if not c._GUARDED_ROOTS:
        pytest.skip("no APPDATA/LOCALAPPDATA/home to guard")
    sys.audit("open", os.path.join(c._GUARDED_ROOTS[0], "settings.json"), "r", 0)
    sys.audit("open", str(tmp_path / "settings.json"), "w", 0)
    sys.audit("open", os.path.join(c._SCRATCH_APPDATA, "Scribby", "settings.json"), "w", 0)
    assert c._BLOCKED_WRITES == []
