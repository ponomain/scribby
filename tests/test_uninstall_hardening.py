"""Review fixes for the uninstall script: links swapped in after the plan,
names Windows would normalise (trailing dot or space), test-mode containment
on real paths, entries that vanish or cannot be read, the temp folder the app
really uses, setup's leftover requirement files, the pinned taskbar folder,
and Scribby running from another copy.

Every run is a sandbox copy (uninstall_harness); every junction target lives
inside this test's tmp_path.
"""
import os
import re
import subprocess
import threading

import pytest

import sys

from uninstall_harness import (
    PROJECT_ROOT, call_ps, fake_install, make_junction, make_sandbox, ps_quote, run_uninstall,
    sandbox_env,
)

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]

TASKBAR = "Microsoft\\Internet Explorer\\Quick Launch\\User Pinned\\TaskBar"


def _long(path):
    return "\\\\?\\" + os.fspath(path)


def _out(r):
    return r.stdout + r.stderr


@pytest.fixture
def sb(tmp_path):
    return make_sandbox(tmp_path)


@pytest.fixture
def installed(sb):
    fake_install(sb, shortcuts=False)
    return sb


@pytest.fixture
def denied(sb):
    """deny(folder): the current user may no longer list folder; undone after.
    Skips if folder stays listable: an elevated process with SeBackupPrivilege
    enabled reads past a deny entry, and so would uninstall.ps1."""
    user = os.environ["USERNAME"]
    folders = []

    def deny(folder):
        subprocess.run(["icacls", str(folder), "/deny", f"{user}:(RD)"], check=True, capture_output=True)
        folders.append(folder)
        try:
            os.listdir(folder)
        except PermissionError:
            return
        pytest.skip("a deny entry does not stop this process from listing a folder (elevated, SeBackupPrivilege)")

    yield deny
    for folder in folders:
        subprocess.run(["icacls", str(folder), "/remove:d", user], capture_output=True)


# 1. A junction swapped in between the plan and the delete --------------------

def test_entry_below_a_swapped_in_junction_is_refused(sb):
    base = sb.base / "work"
    (base / "tree").mkdir(parents=True)
    sentinel = sb.base / "sentinel"
    sentinel.mkdir()
    (sentinel / "keep.txt").write_text("keep")
    make_junction(base / "tree" / "mid", sentinel)
    target = base / "tree" / "mid" / "keep.txt"
    result = call_ps(sb, f"Remove-OwnedEntry {ps_quote(target)} {ps_quote(base)}; $script:CouldNotDelete")
    assert result == [False, str(target)]
    assert (sentinel / "keep.txt").read_text() == "keep"


# 2. Trailing dots and spaces are kept as they are ------------------------------

def test_walker_does_not_enter_a_sibling_junction_via_a_trailing_dot(sb):
    base = sb.base / "work"
    tree = base / "tree"
    tree.mkdir(parents=True)
    sentinel = sb.base / "sentinel"
    sentinel.mkdir()
    (sentinel / "keep.txt").write_text("keep")
    os.mkdir(_long(tree / "x."))
    with open(_long(tree / "x.") + "\\own.txt", "wb") as f:
        f.write(b"x")
    make_junction(tree / "x", sentinel)
    assert call_ps(sb, f"Remove-OwnedTree {ps_quote(tree)} {ps_quote(base)}") is True
    assert (sentinel / "keep.txt").read_text() == "keep"
    assert not tree.exists()


def test_user_folder_with_trailing_space_is_kept(installed):
    sb = installed
    os.mkdir(_long(sb.root / "notes "))
    with open(_long(sb.root / "notes ") + "\\mine.txt", "wb") as f:
        f.write(b"mine")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert os.path.exists(_long(sb.root / "notes ") + "\\mine.txt")
    assert f"{sb.root}\\notes \\ (1 files)" in _out(r)


def test_trailing_dot_file_in_owned_cache_is_deleted(installed):
    sb = installed
    with open(_long(sb.root / "__pycache__" / "odd."), "wb") as f:
        f.write(b"x")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()


# 3. Test mode: containment holds on real paths ---------------------------------

def test_test_mode_refuses_a_root_reached_through_a_junction(installed, tmp_path):
    sb = installed
    outside = tmp_path / "outside"
    (outside / "Temp").mkdir(parents=True)
    make_junction(sb.base / "escape", outside)
    sneaky = sb.base / "escape" / "Temp"
    with pytest.raises(AssertionError):  # the harness itself refuses it
        run_uninstall(sb, "-DryRun", overrides={"TempRoot": sneaky})
    r = run_uninstall(sb, "-DryRun", overrides={"TempRoot": sneaky}, allow_outside=("TempRoot",))
    assert r.returncode == 3, _out(r)
    assert "Refusing to uninstall: -TempRoot is outside the sandbox" in _out(r)


# 4. Entries vanishing while they are listed ------------------------------------

def test_busy_temp_folder_does_not_stop_the_plan(installed):
    sb = installed
    stop = threading.Event()

    def churn(n):
        i = 0
        while not stop.is_set():
            p = sb.temp / f"tmp{n}_{i % 100}.tmp"
            try:
                p.write_bytes(b"x")
                p.unlink()
            except OSError:
                pass
            i += 1

    threads = [threading.Thread(target=churn, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    try:
        results = [run_uninstall(sb, "-DryRun") for _ in range(5)]
    finally:
        stop.set()
        for t in threads:
            t.join()
    assert [r.returncode for r in results] == [0] * 5, [_out(r) for r in results if r.returncode]


# 5. An unreadable folder is kept and listed ------------------------------------

def test_unreadable_folders_are_listed_as_kept(installed, denied):
    sb = installed
    mine = sb.root / "my_private"
    mine.mkdir()
    (mine / "a.txt").write_text("mine")
    backup = sb.appdata / "Scribby" / "backup"
    backup.mkdir()
    (backup / "a.txt").write_text("mine")
    denied(mine)
    denied(backup)
    r = run_uninstall(sb, "-Yes")
    out = _out(r)
    assert r.returncode == 0, out
    assert "Not deleted (Scribby couldn't confirm it created them):" in out
    assert f"  {mine}" in out.splitlines()
    assert f"  {backup}" in out.splitlines()
    assert not (sb.root / "venv312").exists()


# 6. setup.ps1 creates "Uninstall Scribby" before installing the engine ---------

def test_setup_creates_the_uninstall_shortcut_before_the_install_steps():
    text = (PROJECT_ROOT / "setup.ps1").read_text(encoding="ascii")
    main = text[text.index("\n$exitCode = 0"):]
    shortcut = main.index("New-UninstallShortcut")
    assert shortcut < main.index("Install-Engine $python")
    assert shortcut < main.index("Install-Gui $python")
    assert "Test-Connectivity" in main[:shortcut]  # still after the read-only checks


# 7. Live files where the app writes them (tempfile.gettempdir order) -----------

def test_real_mode_temp_folders_follow_python_order(sb):
    tmpdir = sb.base / "user" / "tmpdir"
    tmpdir.mkdir()
    env = {"SCRIBBY_UNINSTALL_TEST": None, "TMPDIR": str(tmpdir)}
    temps = call_ps(sb, "@((Get-UninstallRoots).Temps)", env=env)
    assert temps == [str(tmpdir), str(sb.base / "_env" / "Temp")]
    # TMPDIR missing or not a folder: TEMP, once.
    env["TMPDIR"] = str(sb.base / "nope")
    # One item: ConvertTo-Json unrolls it.
    assert call_ps(sb, "@((Get-UninstallRoots).Temps)", env=env) == str(sb.base / "_env" / "Temp")


def test_live_files_in_a_second_temp_folder_are_moved(installed):
    sb = installed
    other = sb.base / "user" / "tmpdir"
    (other / "Scribby" / "live_recordings").mkdir(parents=True)
    (other / "Scribby" / "live_recordings" / "rec_other.wav").write_bytes(b"RIFF")
    (other / "scribby_live_chunks_q").mkdir()
    (other / "scribby_live_chunks_q" / "chunk_0.wav").write_bytes(b"RIFF")
    r = run_uninstall(sb, "-Yes", overrides={"TempRoot": [sb.temp, other]})
    assert r.returncode == 0, _out(r)
    dest = sb.documents / "Scribby Live transcripts"
    assert (dest / "rec_other.wav").read_bytes() == b"RIFF"
    assert (dest / "live_recording_x.wav").exists()
    assert not (other / "Scribby").exists()
    assert not (other / "scribby_live_chunks_q").exists()
    assert other.is_dir()


# 8. setup.ps1's leftover requirement files -------------------------------------

def test_setup_requirement_leftovers_are_removed(installed):
    sb = installed
    hexid = "0123456789abcdef0123456789abcdef"
    ours = [f"scribby-gui-requirements-{hexid}.txt", f"scribby-llama-requirement-{hexid}.txt"]
    foreign = [f"scribby-gui-requirements-{hexid}0.txt", "scribby-llama-requirement-x.txt"]
    for name in ours + foreign:
        (sb.temp / name).write_text("x")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert [n for n in ours if (sb.temp / n).exists()] == []
    assert [n for n in foreign if (sb.temp / n).exists()] == foreign


# 9. The pinned taskbar folder --------------------------------------------------

def test_real_mode_shortcut_folders_include_the_pinned_taskbar(sb):
    dirs = call_ps(sb, "@((Get-UninstallRoots).ShortcutDirs)", env={"SCRIBBY_UNINSTALL_TEST": None})
    assert str(sb.base / "_env" / "AppData" / "Roaming") + "\\" + TASKBAR in dirs


# 10. Scribby running from another copy -----------------------------------------

def _proc(pid, name, exe=None, cmd=None, parent=0):
    return {"ProcessId": pid, "ParentProcessId": parent, "Name": name, "ExecutablePath": exe, "CommandLine": cmd}


def _select(sb, records, scope=None):
    import json
    data = ps_quote(json.dumps(records))
    extra = f" {ps_quote(scope)}" if scope is not None else ""
    return sorted(call_ps(sb, f"@(Select-ScribbyProcesses @(({data} | ConvertFrom-Json) | Write-Output) "
                              f"'C:\\Scribby' 999{extra} | ForEach-Object {{ $_.ProcessId }})") or [])


OTHER_COPY = [
    _proc(1, "pythonw.exe", "D:\\Old Scribby\\venv_gui\\Scripts\\pythonw.exe"),
    _proc(2, "python.exe", "C:\\Py312\\python.exe", 'python "D:\\Copy\\gui_pyside\\main.py"'),
    _proc(3, "python.exe", "C:\\Py312\\python.exe", "python gui_pyside\\main.py"),
    _proc(4, "ffmpeg.exe", "C:\\tools\\ffmpeg.exe", None, parent=1),
    _proc(10, "python.exe", "D:\\Old Scribby\\venv312\\Scripts\\python.exe"),
    _proc(11, "python.exe", "C:\\Py312\\python.exe", "python D:\\x\\notgui_pyside\\main.py"),
    _proc(12, "python.exe", "C:\\Py312\\python.exe", "python D:\\x\\gui_pyside\\main.pyc"),
    _proc(13, "python.exe", "D:\\x\\venv_guix\\Scripts\\python.exe"),
    _proc(14, "Code.exe", "C:\\Code\\Code.exe", "Code.exe D:\\Copy\\gui_pyside\\main.py"),
]


def test_scribby_from_another_folder_counts_as_running(sb):
    assert _select(sb, OTHER_COPY) == [1, 2, 3, 4]


def test_other_copy_rule_is_limited_to_the_scope(sb):
    records = OTHER_COPY + [
        _proc(20, "pythonw.exe", f"{sb.base}\\copy\\venv_gui\\Scripts\\pythonw.exe"),
        _proc(21, "python.exe", "C:\\Py312\\python.exe", f'python "{sb.base}\\copy\\gui_pyside\\main.py"'),
    ]
    assert _select(sb, records, scope=str(sb.base)) == [20, 21]


def test_test_mode_ignores_scribby_running_outside_the_sandbox(sb):
    # In test mode the scope is the sandbox, so a real Scribby (or the GUI test
    # suite in venv_gui) running on this machine never trips a sandbox run.
    script = re.search(r"function Get-ScribbyProcesses.*?\n}", (PROJECT_ROOT / "uninstall.ps1")
                       .read_text(encoding="ascii"), re.S).group(0)
    assert "SCRIBBY_UNINSTALL_SANDBOX" in script
    assert call_ps(sb, f"@(Get-ScribbyProcesses {ps_quote(sb.root)}).Count") == 0


# 11. A base folder swapped for a junction while the question waited -----------

def _roots_snippet(sb):
    """Set the hidden roots after dot-sourcing, as run_uninstall passes them."""
    values = {
        "ProgramRoot": sb.root, "AppDataRoot": sb.appdata, "TempRoot": sb.temp, "HubCache": sb.hub,
        "DocumentsRoot": sb.documents, "UserProfileRoot": sb.userprofile,
        "ShortcutDirs": f"{sb.programs}|{sb.desktop}", "RegistryValuesJson": sb.registry_json,
    }
    return "".join(f"${name} = {ps_quote(value)}; " for name, value in values.items())


def _swap_snippet(folder, moved):
    """PowerShell: move folder to moved and leave a junction to it in its place."""
    return (f"[IO.Directory]::Move({ps_quote(folder)}, {ps_quote(moved)}); "
            f"$null = New-Item -ItemType Junction -Path {ps_quote(folder)} -Target {ps_quote(moved)}; ")


def _swapped_run(sb, folder, moved, steps):
    return call_ps(sb, _roots_snippet(sb) + "$plan = New-UninstallPlan (Get-UninstallRoots); "
                   + _swap_snippet(folder, moved)
                   + "$live = [pscustomobject]@{ Moved = @(); Failed = @(); Stranded = @(); NotMoved = @() }; "
                   + steps + "; @($script:CouldNotDelete)")


def test_live_destination_swapped_for_a_junction_after_the_plan(installed):  # review S2
    sb = installed
    dest = sb.documents / "Scribby Live transcripts"
    elsewhere = sb.base / "elsewhere"
    elsewhere.mkdir()
    live = sb.temp / "Scribby" / "live_recordings"
    before = sorted(p.name for p in live.iterdir())
    lines = call_ps(sb, _roots_snippet(sb) + "$plan = New-UninstallPlan (Get-UninstallRoots); "
                    f"$null = New-Item -ItemType Junction -Path {ps_quote(dest)} -Target {ps_quote(elsewhere)}; "
                    "$live = Move-LiveFiles $plan; "
                    "@(Format-Summary ([pscustomobject]@{ Plan = $plan; Root = 'C:\\S'; Live = $live; "
                    "SourceKept = $false; GitFileRemoved = $false }))")
    assert list(elsewhere.iterdir()) == []
    assert sorted(p.name for p in live.iterdir()) == before
    assert lines[0] == "Scribby was only partly removed."
    at = lines.index(f"Live recordings and transcripts could not be moved. They are still in {live}")
    assert lines[at + 1] == "Move them yourself, then run the uninstaller again."
    assert not [l for l in lines if l.startswith("Could not delete")]


def test_program_root_swapped_for_a_junction_is_not_emptied(installed):
    sb = installed
    moved = sb.base / "moved_root"
    result = _swapped_run(sb, sb.root, moved, "$null = Remove-ProgramFiles $plan $true")
    assert (moved / "venv312" / "Lib" / "site-packages" / "mod.py").exists()
    assert (moved / "gui_pyside" / "workers.py").exists()
    assert (moved / "__pycache__" / "a.cpython-312.pyc").exists()
    assert str(sb.root) in (result if isinstance(result, list) else [result])


def test_appdata_scribby_swapped_for_a_junction_is_not_emptied(installed):
    sb = installed
    moved = sb.base / "moved_appdata"
    result = _swapped_run(sb, sb.appdata / "Scribby", moved, "Remove-OutsideItems $plan $live")
    assert (moved / "settings.json").exists()
    assert (moved / "speaker_profiles" / "alice.json").exists()
    assert str(sb.appdata / "Scribby") in (result if isinstance(result, list) else [result])


def test_temp_scribby_swapped_for_a_junction_is_not_moved_or_emptied(installed):
    sb = installed
    moved = sb.base / "moved_temp"
    _swapped_run(sb, sb.temp / "Scribby", moved,
                 "$live = Move-LiveFiles $plan; Remove-OutsideItems $plan $live")
    for name in ("live_recording_x.wav", "live_recording_x_transcript_speakers.txt"):
        assert (moved / "live_recordings" / name).exists()
    assert not (sb.documents / "Scribby Live transcripts" / "live_recording_x.wav").exists()


def test_live_folder_swapped_for_a_junction_is_not_moved_from(installed):
    sb = installed
    live = sb.temp / "Scribby" / "live_recordings"
    moved = sb.base / "moved_live"
    # Review S1: a failed move is reported as NotMoved (the folder), not as
    # "Could not delete"; the snippet outputs NotMoved in place of that list.
    result = _swapped_run(sb, live, moved,
                          "$r = Move-LiveFiles $plan; $bad = $script:CouldNotDelete.Count; "
                          "$script:CouldNotDelete.Clear(); "
                          "foreach ($x in @($r.NotMoved)) { $script:CouldNotDelete.Add($x) }; "
                          "if ($bad -gt 0 -or -not $script:LiveMoveFailed) { $script:CouldNotDelete.Add('WRONG') }")
    assert (moved / "live_recording_x.wav").exists()
    assert not (sb.documents / "Scribby Live transcripts" / "live_recording_x.wav").exists()
    not_moved = result if isinstance(result, list) else [result]
    assert not_moved == [str(live)], not_moved


# 12. The harness keeps TMPDIR inside the sandbox -------------------------------

def test_sandbox_env_points_tmpdir_at_the_fake_temp(sb):
    assert sandbox_env(sb)["TMPDIR"] == str(sb.base / "_env" / "Temp")


# 13. Env roots ending in a dot or space are normalised -------------------------

def test_env_roots_with_a_trailing_dot_or_space_are_normalised(sb):
    fake = sb.base / "_env"
    env = {"SCRIBBY_UNINSTALL_TEST": None, "TMPDIR": str(fake / "Temp") + ".",
           "TEMP": str(fake / "Temp") + " ", "APPDATA": str(fake / "AppData" / "Roaming") + "."}
    roots = call_ps(sb, "Get-UninstallRoots | Select-Object Temp, Temps, AppData, AppDataBase", env=env)
    assert roots["Temps"] == [str(fake / "Temp")]
    assert roots["Temp"] == str(fake / "Temp")
    assert roots["AppDataBase"] == str(fake / "AppData" / "Roaming")
    assert roots["AppData"] == str(fake / "AppData" / "Roaming" / "Scribby")
    # The plan of that temp folder lists it instead of stopping.
    assert call_ps(sb, "@((Get-UninstallRoots).Temps | ForEach-Object { (New-TempPlan $_ "
                       "(New-Object System.Collections.Generic.List[string])).Temp })", env=env) == str(fake / "Temp")


# 14. \\?\GLOBALROOT and other device paths are not absolute -------------------

def test_device_paths_are_not_absolute(sb):
    cases = {
        "C:\\x": True, "\\\\srv\\share\\x": True, "\\\\?\\C:\\x": True, "\\\\?\\UNC\\srv\\share\\x": True,
        "\\\\?\\GLOBALROOT\\Device\\HarddiskVolume3\\x": False, "\\\\?\\globalroot\\x": False,
        "\\\\.\\C:\\x": False, "\\\\.\\GLOBALROOT\\x": False, "\\\\?\\Volume{0}\\x": False,
    }
    got = call_ps(sb, "@(" + ", ".join(f"(Test-IsAbsolutePath {ps_quote(p)})" for p in cases) + ")")
    assert dict(zip(cases, got)) == cases


def test_globalroot_hub_cache_is_not_touched(sb):
    env = {"SCRIBBY_UNINSTALL_TEST": None, "HF_HUB_CACHE": "\\\\?\\GLOBALROOT\\Device\\HarddiskVolume3\\hub"}
    assert call_ps(sb, "Get-HubCachePath", env=env) is None
