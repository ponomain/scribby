"""setup.ps1 shortcuts: "Uninstall Scribby" is always created in the program
folder; Start menu / desktop "Scribby" shortcuts only with -CreateShortcut;
an existing .lnk that is not Scribby's own is never overwritten.

Every run is a COPY of setup.ps1 inside a sandbox under tmp_path, always with
the hidden -ShortcutsOnly hook and sandbox -ShortcutDirs: the real Start menu
and desktop are never written (the conftest guard checks that too).
"""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

from uninstall_harness import (
    LIST_SEPARATOR, POWERSHELL, PROJECT_ROOT, _norm, is_strictly_inside, make_sandbox,
    make_shortcut, ps_quote, sandbox_env, snapshot,
)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script")

UNINSTALL_LNK = "Uninstall Scribby.lnk"
POWERSHELL_TAIL = "\\WindowsPowerShell\\v1.0\\powershell.exe"


def _prepare(sb):
    shutil.copyfile(PROJECT_ROOT / "setup.ps1", sb.root / "setup.ps1")
    for rel in ("venv_gui/Scripts/pythonw.exe", "gui_pyside/main.py", "assets/icon/scribby.ico"):
        (sb.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (sb.root / rel).write_bytes(b"x")


@pytest.fixture
def sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    _prepare(sandbox)
    return sandbox


def _run_setup(sb, *args, dirs=True):
    script = sb.root / "setup.ps1"
    assert not is_strictly_inside(script, PROJECT_ROOT) and is_strictly_inside(script, sb.base), script
    cmd = POWERSHELL + ["-File", str(script), "-ShortcutsOnly"]
    if dirs:
        for d in (sb.programs, sb.desktop):
            assert is_strictly_inside(d, sb.base), d
        cmd += ["-ShortcutDirs", LIST_SEPARATOR.join(str(d) for d in (sb.programs, sb.desktop))]
    return subprocess.run(cmd + list(args), capture_output=True, encoding="oem", errors="replace",
                          env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=120)


def _read_lnk(sb, lnk):
    command = (f"$l = (New-Object -ComObject WScript.Shell).CreateShortcut({ps_quote(lnk)}); "
               "[pscustomobject]@{Target=$l.TargetPath; Arguments=$l.Arguments; "
               "WorkDir=$l.WorkingDirectory; Icon=$l.IconLocation} | ConvertTo-Json -Compress")
    proc = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, encoding="utf-8",
                          env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=60, check=True)
    return json.loads(proc.stdout)


def _out(r):
    return r.stdout + r.stderr


def _assert_uninstall_lnk(sb, root):
    lnk = _read_lnk(sb, root / UNINSTALL_LNK)
    assert lnk["Target"].lower().endswith(POWERSHELL_TAIL.lower()), lnk
    assert lnk["Arguments"] == f'-NoProfile -ExecutionPolicy Bypass -File "{root}\\uninstall.ps1"', lnk
    assert _norm(lnk["WorkDir"]) == _norm(sandbox_env(sb)["USERPROFILE"]), lnk
    assert _norm(lnk["Icon"].rsplit(",", 1)[0]) == _norm(root / "assets" / "icon" / "scribby.ico"), lnk


def test_uninstall_shortcut_always_created(sb):  # without -CreateShortcut
    r = _run_setup(sb)
    assert r.returncode == 0, _out(r)
    _assert_uninstall_lnk(sb, sb.root)
    assert not (sb.programs / "Scribby.lnk").exists() and not (sb.desktop / "Scribby.lnk").exists()


def test_create_shortcut_adds_start_menu_and_desktop(sb):
    r = _run_setup(sb, "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    _assert_uninstall_lnk(sb, sb.root)
    for folder in (sb.programs, sb.desktop):
        lnk = _read_lnk(sb, folder / "Scribby.lnk")
        assert _norm(lnk["Target"]) == _norm(sb.root / "venv_gui" / "Scripts" / "pythonw.exe"), lnk
        assert lnk["Arguments"] == f'"{sb.root}\\gui_pyside\\main.py"', lnk


def test_dry_run_creates_no_shortcut(sb):
    before = snapshot(sb.base)
    r = _run_setup(sb, "-DryRun", "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    assert snapshot(sb.base) == before
    assert r.stdout.count("[dry-run] would create shortcut") == 3, r.stdout


def test_foreign_scribby_lnk_not_overwritten(sb):  # F4
    foreign = sb.desktop / "Scribby.lnk"
    make_shortcut(sb, foreign, "C:\\Other\\app.exe", "--open")
    data = foreign.read_bytes()
    r = _run_setup(sb, "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    assert foreign.read_bytes() == data
    assert f"[warn] Not replaced: {foreign} already exists and is not a Scribby shortcut." in r.stdout
    lnk = _read_lnk(sb, sb.programs / "Scribby.lnk")
    assert is_strictly_inside(lnk["Target"], sb.root), lnk


def test_foreign_uninstall_lnk_not_overwritten(sb):  # F4, in the program folder
    foreign = sb.root / UNINSTALL_LNK
    make_shortcut(sb, foreign, "C:\\Other\\app.exe")
    data = foreign.read_bytes()
    r = _run_setup(sb)
    assert r.returncode == 0, _out(r)
    assert foreign.read_bytes() == data
    assert f"[warn] Not replaced: {foreign}" in r.stdout


def test_folder_named_like_the_shortcut_is_kept(sb):
    (sb.root / UNINSTALL_LNK).mkdir()
    r = _run_setup(sb)
    assert r.returncode == 0, _out(r)
    assert (sb.root / UNINSTALL_LNK).is_dir()
    assert "[warn] Not replaced:" in r.stdout


@pytest.mark.parametrize("where", ["old copy", "this root"])
def test_own_scribby_lnk_is_refreshed(tmp_path, sb, where):
    old = tmp_path / "Old Scribby" if where == "old copy" else sb.root
    lnk_path = sb.desktop / "Scribby.lnk"
    make_shortcut(sb, lnk_path, old / "venv_gui" / "Scripts" / "pythonw.exe", f'"{old}\\gui_pyside\\old.py"'
                  if where == "this root" else f'"{old}\\gui_pyside\\main.py"')
    r = _run_setup(sb, "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    assert "Not replaced" not in r.stdout, r.stdout
    lnk = _read_lnk(sb, lnk_path)
    assert _norm(lnk["Target"]) == _norm(sb.root / "venv_gui" / "Scripts" / "pythonw.exe"), lnk
    assert lnk["Arguments"] == f'"{sb.root}\\gui_pyside\\main.py"', lnk


def test_rerun_after_folder_move_fixes_uninstall_shortcut(sb):
    r = _run_setup(sb)
    assert r.returncode == 0, _out(r)
    moved = sb.root.with_name("Scribby moved")
    os.rename(sb.root, moved)
    sb.root = moved
    r = _run_setup(sb)
    assert r.returncode == 0, _out(r)
    assert "Not replaced" not in r.stdout, r.stdout
    _assert_uninstall_lnk(sb, moved)


def test_hook_needs_sandbox_dirs(sb):
    # Without -ShortcutDirs the hook would mean the real Start menu: refused.
    before = snapshot(sb.base)
    r = _run_setup(sb, "-CreateShortcut", dirs=False)
    assert r.returncode == 6, _out(r)
    assert "-ShortcutsOnly needs -ShortcutDirs." in r.stdout
    assert snapshot(sb.base) == before


# --- T16 finding 21: one taskbar identity for the shortcuts and the window ---

def _main_py_app_id():
    # Text, not an import: gui_pyside\main.py needs Qt (venv_gui).
    text = (PROJECT_ROOT / "gui_pyside" / "main.py").read_text(encoding="utf-8")
    found = re.findall(r'^APP_USER_MODEL_ID = "([^"]+)"$', text, re.M)
    assert len(found) == 1, found
    return found[0]


def _setup_app_id():
    text = (PROJECT_ROOT / "setup.ps1").read_text(encoding="utf-8-sig")
    found = re.findall(r"^\$ScribbyAppUserModelId = '([^']+)'$", text, re.M)
    assert len(found) == 1, found
    return found[0]


def _read_app_id(sb, lnk):
    # Read through the shell (Shell.Application), not setup.ps1's own helper.
    command = (f"$f = (New-Object -ComObject Shell.Application).NameSpace({ps_quote(lnk.parent)}); "
               f"[string]$f.ParseName({ps_quote(lnk.name)}).ExtendedProperty('System.AppUserModel.ID')")
    proc = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, encoding="utf-8",
                          env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=60, check=True)
    return proc.stdout.strip()


def test_app_user_model_id_is_the_same_in_setup_and_the_gui():
    app_id = _setup_app_id()
    assert app_id == _main_py_app_id()
    # Fixed text: no user name, path or version; Windows' limits (<= 128
    # characters, no spaces).
    assert re.fullmatch(r"[A-Za-z0-9]+(\.[A-Za-z0-9]+){1,3}", app_id) and len(app_id) <= 128, app_id
    assert app_id == "Scribby.GUI.1"  # changing it splits existing pins from the window


def test_scribby_shortcuts_carry_the_app_user_model_id(sb):
    r = _run_setup(sb, "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    assert "one of its settings could not be written" not in r.stdout, r.stdout
    for folder in (sb.programs, sb.desktop):
        lnk_path = folder / "Scribby.lnk"
        assert _read_app_id(sb, lnk_path) == _main_py_app_id(), lnk_path
        # Same target, arguments, working folder and icon as before.
        lnk = _read_lnk(sb, lnk_path)
        assert _norm(lnk["Target"]) == _norm(sb.root / "venv_gui" / "Scripts" / "pythonw.exe"), lnk
        assert lnk["Arguments"] == f'"{sb.root}\\gui_pyside\\main.py"', lnk
        assert _norm(lnk["WorkDir"]) == _norm(sb.root), lnk
        assert _norm(lnk["Icon"].rsplit(",", 1)[0]) == _norm(sb.root / "assets" / "icon" / "scribby.ico"), lnk
    # The uninstall shortcut is not Scribby's window: no identity.
    assert _read_app_id(sb, sb.root / UNINSTALL_LNK) == ""


def test_refreshed_shortcut_gets_the_app_user_model_id(sb):
    # A Scribby.lnk from an older setup (no identity) is refreshed with it.
    lnk_path = sb.desktop / "Scribby.lnk"
    make_shortcut(sb, lnk_path, sb.root / "venv_gui" / "Scripts" / "pythonw.exe", f'"{sb.root}\\gui_pyside\\main.py"')
    assert _read_app_id(sb, lnk_path) == ""
    r = _run_setup(sb, "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    assert _read_app_id(sb, lnk_path) == _main_py_app_id()


def test_foreign_scribby_lnk_gets_no_app_user_model_id(sb):
    foreign = sb.desktop / "Scribby.lnk"
    make_shortcut(sb, foreign, "C:\\Other\\app.exe", "--open")
    r = _run_setup(sb, "-CreateShortcut")
    assert r.returncode == 0, _out(r)
    assert _read_app_id(sb, foreign) == ""


def test_a_failed_app_user_model_id_is_only_a_warning():
    # Add-Type can be blocked (constrained language mode): the shortcut is
    # already saved and setup.ps1 goes on with a warning, never stops.
    text = (PROJECT_ROOT / "setup.ps1").read_text(encoding="utf-8-sig")
    body = text[text.index("function Set-OwnShortcut {"):text.index("# Start menu and desktop, or the -ShortcutDirs")]
    m = re.search(r"\$lnk\.Save\(\)\s+if \(\$AppUserModelId\) \{.*?try \{\s+Set-ShortcutAppUserModelId \$Path "
                  r"\$AppUserModelId\s+\} catch \{\s+Say-Warn \(", body, re.S)
    assert m, body
    # Only Scribby.lnk passes an identity.
    calls = re.findall(r"^\s*Set-OwnShortcut .*$", text, re.M)
    assert [c for c in calls if c.rstrip().endswith("$ScribbyAppUserModelId")] == [
        c for c in calls if "'Scribby'" in c], calls
    assert len([c for c in calls if "$ScribbyAppUserModelId" in c]) == 1, calls


def test_shortcut_dirs_without_hook_refused(sb):
    script = sb.root / "setup.ps1"
    assert is_strictly_inside(script, sb.base)
    before = snapshot(sb.base)
    r = subprocess.run(POWERSHELL + ["-File", str(script), "-DryRun", "-ShortcutDirs", str(sb.desktop)],
                       capture_output=True, encoding="oem", errors="replace",
                       env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                       stdin=subprocess.DEVNULL, timeout=120)
    assert r.returncode == 6, _out(r)
    assert snapshot(sb.base) == before
