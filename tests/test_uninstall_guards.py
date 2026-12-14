"""uninstall.ps1 refuses to run anywhere it could hit the wrong folder.

Every run is a COPY of the script inside a sandbox under tmp_path (see
uninstall_harness.py); the project's own uninstall.ps1 is never executed.
Exit code 3 = refused; snapshot() proves nothing changed.
"""
import os
import subprocess
import sys

import pytest

import conftest
from uninstall_harness import (
    PROJECT_ROOT, ROOT_MARKERS, ROOT_PARAMS, SANDBOX_MARKER, Sandbox, call_ps,
    fake_install, make_sandbox, ps_quote, run_uninstall, snapshot, write_root_markers,
)

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]


@pytest.fixture
def sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    fake_install(sandbox)
    return sandbox


def _refused(result):
    return result.returncode == 3 and "Refusing to uninstall:" in result.stdout


def test_complete_sandbox_passes_the_checks(sb):
    # Control: without it every "exit 3" below could pass vacuously.
    # -DryRun: since the plan screen exists, a run without it would ask.
    before = snapshot(sb.base)
    result = run_uninstall(sb, "-DryRun")
    assert result.returncode == 0, result.stdout + result.stderr
    assert snapshot(sb.base) == before


def test_hidden_parameter_without_test_mode_is_refused(sb):
    before = snapshot(sb.base)
    result = run_uninstall(sb, test_mode=False)
    assert _refused(result), result.stdout + result.stderr
    assert snapshot(sb.base) == before


@pytest.mark.parametrize("dropped", sorted(ROOT_PARAMS))
def test_test_mode_requires_every_root(sb, dropped):
    before = snapshot(sb.base)
    result = run_uninstall(sb, overrides={dropped: None})
    assert _refused(result), result.stdout + result.stderr
    assert snapshot(sb.base) == before


@pytest.mark.parametrize("name", ["AppDataRoot", "HubCache", "ShortcutDirs", "RegistryValuesJson"])
def test_test_mode_refuses_root_outside_sandbox(sb, tmp_path, name):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    value = [sb.programs, elsewhere] if name == "ShortcutDirs" else elsewhere
    result = run_uninstall(sb, overrides={name: value}, allow_outside=[name])
    assert _refused(result), result.stdout + result.stderr


def test_test_mode_refuses_relative_root(sb):
    result = run_uninstall(sb, overrides={"AppDataRoot": "AppData"}, allow_outside=["AppDataRoot"])
    assert _refused(result), result.stdout + result.stderr


def test_test_mode_refuses_sandbox_without_marker(sb):
    (sb.base / SANDBOX_MARKER).unlink()
    result = run_uninstall(sb)
    assert _refused(result), result.stdout + result.stderr


@pytest.mark.parametrize("marker", ROOT_MARKERS)
def test_missing_root_markers_exit_3(sb, marker):
    (sb.root / marker).unlink()
    before = snapshot(sb.base)
    result = run_uninstall(sb)
    assert _refused(result), result.stdout + result.stderr
    assert snapshot(sb.base) == before


@pytest.mark.parametrize("same_as", ["userprofile", "documents", "downloads", "temp", "desktop"])
def test_forbidden_program_root_exit_3(sb, same_as):
    folder = getattr(sb, same_as)
    write_root_markers(folder)
    before = snapshot(sb.base)
    result = run_uninstall(sb, overrides={"ProgramRoot": folder})
    assert _refused(result), result.stdout + result.stderr
    assert snapshot(sb.base) == before


def test_drive_root_is_a_forbidden_program_root(sb):
    roots = ("[pscustomobject]@{Program='C:\\'; UserProfile='C:\\Users\\x'; "
             "Documents='C:\\Users\\x\\Documents'; Temp='C:\\Users\\x\\Temp'; "
             "ShortcutDirs=@('C:\\Users\\x\\Desktop')}")
    reason = call_ps(sb, f"Test-ProgramRoot ({roots})")
    assert reason and "root of a drive" in reason


def test_unknown_git_answer_exit_3(sb):
    result = run_uninstall(sb, "-GitAnswer", "maybe")
    assert _refused(result), result.stdout + result.stderr


def test_strictly_inside(sb):
    cases = [
        ("C:\\a\\b", "C:\\a", True),
        ("C:\\a", "C:\\a", False),
        ("C:\\ab", "C:\\a", False),
        ("c:\\A\\B\\", "C:\\a", True),
        ("C:\\a\\..\\b", "C:\\a", False),
        ("C:\\a\\b", "C:\\", True),
        ("D:\\a\\b", "C:\\a", False),
        ("", "C:\\a", False),
    ]
    snippet = "@(" + ", ".join(
        f"(Test-StrictlyInside {ps_quote(p)} {ps_quote(b)})" for p, b, _ in cases) + ")"
    assert call_ps(sb, snippet) == [want for _, _, want in cases]


def test_canonical_path_drops_trailing_separator_and_long_prefix(sb):
    snippet = ("@((Get-CanonicalPath 'C:\\a\\b\\'), (Get-CanonicalPath 'C:\\'), "
               "(Get-CanonicalPath '\\\\?\\C:\\a\\.\\b'), (Get-CanonicalPath '\\\\?\\UNC\\srv\\share\\x'))")
    assert call_ps(sb, snippet) == ["C:\\a\\b", "C:\\", "C:\\a\\b", "\\\\srv\\share\\x"]


def test_harness_refuses_the_real_project_script(tmp_path):
    fake = Sandbox(base=tmp_path, root=PROJECT_ROOT, appdata=tmp_path, temp=tmp_path,
                   hub=tmp_path, documents=tmp_path, userprofile=tmp_path,
                   programs=tmp_path, desktop=tmp_path, registry_json=tmp_path / "r.json")
    with pytest.raises(AssertionError):
        run_uninstall(fake)
    with pytest.raises(AssertionError):
        call_ps(fake, "1")


def test_conftest_guard_notices_a_change(tmp_path):
    # Guards the guard, on stand-in folders (the real ones are only stat-ed).
    from conftest import _uninstall_target_state

    appdata, temp, hub, desk = (tmp_path / n for n in ("appdata", "temp", "hub", "desk"))
    for folder in (appdata / "glossaries", temp / "Scribby" / "live_recordings", hub / "models--a--b", desk):
        folder.mkdir(parents=True)
    (appdata / "settings.json").write_text("{}")
    targets = {"appdata": str(appdata), "temp": str(temp), "hub": str(hub), "shortcut_dirs": [str(desk)]}
    before = _uninstall_target_state(targets)
    assert _uninstall_target_state(targets) == before
    for change in (lambda: (appdata / "settings.json").unlink(),
                   lambda: (temp / "Scribby" / "live_recordings").rmdir(),
                   lambda: (temp / "scribby_live_chunks_1").mkdir(),
                   lambda: (hub / "models--a--b").rmdir(),
                   lambda: (desk / "Scribby.lnk").write_bytes(b"x")):
        change()
        after = _uninstall_target_state(targets)
        assert after != before
        before = after


def test_harness_refuses_a_root_outside_the_sandbox(sb, tmp_path):
    with pytest.raises(AssertionError):
        run_uninstall(sb, overrides={"AppDataRoot": tmp_path / "elsewhere"})


# App-data isolation. Engine modules compute app-data paths at IMPORT time from
# APPDATA, and child processes inherit the environment, not monkeypatches, so
# conftest points APPDATA at a session scratch folder before anything is
# imported and blocks (and fails the test for) any in-process write under the
# real folder. A test that left the real hash check in place once rewrote the
# developer's real %APPDATA%\Scribby\verified_model_hashes.json.

def _under(path, root):
    path = os.path.normcase(os.path.abspath(path))
    root = os.path.normcase(os.path.abspath(root)).rstrip("\\/")
    return path == root or path.startswith(root + os.sep)


def test_appdata_env_is_not_the_real_one():
    assert conftest.REAL_APPDATA
    assert not _under(os.environ["APPDATA"], conftest.REAL_APPDATA)


def test_engine_app_data_paths_are_not_under_the_real_appdata(engine):
    import summarize

    for path in (engine.MODEL_HASH_STAMPS_PATH, summarize.SUMMARY_HASH_STAMPS_PATH,
                 str(summarize.USER_TEMPLATES_DIR)):
        assert not _under(path, conftest.REAL_APPDATA), path


def test_child_processes_inherit_the_scratch_appdata():
    out = subprocess.run(
        [sys.executable, "-I", "-c", "import os; print(os.environ.get('APPDATA', ''))"],
        capture_output=True, text=True, timeout=60, check=True,
    ).stdout.strip()
    assert out
    assert not _under(out, conftest.REAL_APPDATA)


def test_in_process_write_under_a_guarded_folder_is_blocked_and_recorded(tmp_path):
    """Proves the write guard against a stand-in folder, never the real one."""
    fake_real = tmp_path / "fake_real_appdata" / "Scribby"
    conftest._GUARDED_ROOTS.append(os.path.normcase(str(fake_real)))
    try:
        with pytest.raises(conftest.RealAppDataWriteBlocked):
            os.makedirs(fake_real, exist_ok=True)
        with pytest.raises(conftest.RealAppDataWriteBlocked):
            open(fake_real / "x.json", "w", encoding="utf-8").close()
        # A best-effort engine writer that swallows OSError can't hide it:
        # the block is not an OSError, and it is recorded either way.
        with pytest.raises(conftest.RealAppDataWriteBlocked):
            try:
                open(fake_real / "y.json", "w", encoding="utf-8").close()
            except OSError:
                pass
        assert not fake_real.exists()
        assert len(conftest._BLOCKED_WRITES) == 3
    finally:
        conftest._GUARDED_ROOTS.pop()
        conftest._BLOCKED_WRITES.clear()  # expected here; must not fail this test
