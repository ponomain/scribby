"""uninstall.ps1 refuses to run anywhere it could hit the wrong folder.

Every run is a COPY of the script inside a sandbox under tmp_path (see
uninstall_harness.py); the project's own uninstall.ps1 is never executed.
Exit code 3 = refused; snapshot() proves nothing changed.
"""
import sys

import pytest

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
