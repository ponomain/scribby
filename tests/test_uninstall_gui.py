"""Windowed uninstall (the windowed uninstall design, option A).

unins000.exe (Inno Setup) shows the windows; uninstall.ps1, started hidden
with -FromUninstaller, still does every delete. These tests pin:

- uninstall.ps1's -FromUninstaller contract: no question, no pause, the
  machine lines ([PLAN]/[KEPT] for -DryRun; [STAGE]/[MOVED]/[FAILED]/[LEFT]/
  [KEPT]/[RESULT] for a real run), -KeepModels, -LogName, unins000.* left to Inno
  (but removed as part of the kit by a console run);
- setup.ps1's "Uninstall Scribby" shortcut pointing at unins000.exe when the
  installer put one there;
- the static shape of installer\\scribby.iss (uninstaller on, our own HKCU
  key, [Files]/[Dirs] flags, the [Code] flow, the en/ru texts).

Every script run is a COPY inside a sandbox under tmp_path (uninstall_harness);
nothing here runs the project's own scripts, an installer or unins000.exe.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from uninstall_harness import (
    FAKE_LIVE_FILES, FAKE_MODEL, LIST_SEPARATOR, POWERSHELL, PROJECT_ROOT, fake_install,
    is_strictly_inside, make_sandbox, make_shortcut, ps_quote, run_uninstall, run_uninstall_in_console,
    sandbox_env, snapshot,
)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script")

ISS = PROJECT_ROOT / "installer" / "scribby.iss"
INNO_FILES = ("unins000.exe", "unins000.dat", "unins000.msg")
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"
PLAN_HEADING = "# План: удаление Scribby в окне"


def _plan_doc():
    """The git-ignored local design doc with the uninstaller texts, or None.
    Found by its heading, so no private file name is written here."""
    for p in sorted(PROJECT_ROOT.glob("*.md")):
        if p.read_text(encoding="utf-8-sig", errors="replace").startswith(PLAN_HEADING):
            return p
    return None


def _out(r):
    return r.stdout + r.stderr


def _tagged(stdout, tag):
    """The payloads of the "[TAG] ..." lines, in order."""
    prefix = f"[{tag}] "
    return [line[len(prefix):] for line in stdout.splitlines() if line.startswith(prefix)]


def _plan(stdout):
    """{kind: [(path, bytes), ...]} of the [PLAN] lines."""
    result = {}
    for payload in _tagged(stdout, "PLAN"):
        kind, path, size = payload.split("|")
        result.setdefault(kind, []).append((path, int(size)))
    return result


def _add_inno_files(sb, names=INNO_FILES):
    for name in names:
        (sb.root / name).write_bytes(b"MZ")


@pytest.fixture
def sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    fake_install(sandbox)
    _add_inno_files(sandbox)
    return sandbox


# ---------------------------------------------------------------------------
# uninstall.ps1 -DryRun -FromUninstaller: the plan for the confirm window
# ---------------------------------------------------------------------------

def test_dry_run_from_uninstaller_prints_the_plan_and_changes_nothing(sb):
    before = snapshot(sb.base)
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert snapshot(sb.base) == before
    plan = _plan(r.stdout)
    assert set(plan) == {"program", "data", "temp", "shortcuts", "records", "entry", "models", "live"}, plan
    assert plan["program"][0][0] == str(sb.root) and plan["program"][0][1] > 0
    assert plan["data"][0][0] == str(sb.appdata / "Scribby") and plan["data"][0][1] > 0
    assert plan["temp"][0][1] > 0
    assert sorted(p for p, _ in plan["shortcuts"]) == sorted([str(sb.programs / "Scribby.lnk"),
                                                             str(sb.desktop / "Scribby.lnk")])
    assert plan["models"] == [(str(sb.hub), plan["models"][0][1])] and plan["models"][0][1] >= 2048
    assert plan["live"] == [(str(sb.documents / "Scribby Live transcripts"), len(FAKE_LIVE_FILES))]
    assert _tagged(r.stdout, "RESULT") == ["0"]
    assert "Type yes" not in r.stdout and "Press Enter" not in r.stdout


def test_dry_run_lists_kept_items(sb):
    (sb.root / "notes.txt").write_text("mine", encoding="ascii")
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert str(sb.root / "notes.txt") in _tagged(r.stdout, "KEPT")
    # unins000.* are Inno's: neither planned for deletion nor "kept".
    for name in INNO_FILES:
        assert str(sb.root / name) not in _tagged(r.stdout, "KEPT")


def test_dry_run_without_live_files_or_models_leaves_their_lines_out(tmp_path):
    sb = make_sandbox(tmp_path)
    fake_install(sb, shortcuts=False)
    shutil.rmtree(sb.temp / "Scribby")
    shutil.rmtree(sb.hub / FAKE_MODEL)
    shutil.rmtree(sb.hub / ".locks")
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    plan = _plan(r.stdout)
    assert "live" not in plan and "models" not in plan and "shortcuts" not in plan, plan


def test_from_uninstaller_output_is_utf8_for_a_cyrillic_path(tmp_path):
    """Inno's ExecAndLogOutput decodes the child's output as UTF-8 (setup.ps1
    ENC-1): a Cyrillic folder name must arrive intact in the [PLAN] lines."""
    base = tmp_path / "Пользователь Ж"
    base.mkdir()
    sb = make_sandbox(base, root_name="Скрибби")
    fake_install(sb)
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller", encoding="utf-8", errors="strict")
    assert r.returncode == 0, _out(r)
    plan = _plan(r.stdout)
    assert plan["program"][0][0] == str(sb.root), plan
    assert plan["data"][0][0] == str(sb.appdata / "Scribby"), plan


def test_console_run_keeps_its_code_page(sb):
    """Only -FromUninstaller switches the output to UTF-8."""
    text = (PROJECT_ROOT / "uninstall.ps1").read_text(encoding="utf-8-sig")
    m = re.search(r"if \(\$FromUninstaller\)\s*\{\s*try\s*\{\s*\$savedEncoding = \[Console\]::OutputEncoding\s*"
                  r"\[Console\]::OutputEncoding = New-Object System\.Text\.UTF8Encoding\(\$false\)", text)
    assert m, "the UTF-8 output switch is missing or not limited to -FromUninstaller"
    assert text.count("[Console]::OutputEncoding = ") == 2  # set + restore
    body = text[text.index("function Invoke-UninstallSafely"):]
    assert "[Console]::OutputEncoding = $savedEncoding" in body[body.index("} finally {"):]


def test_dry_run_reports_running_scribby_with_exit_2(sb):
    fake = sb.root / "venv_gui" / "Scripts" / "python.exe"
    ping = Path(r"C:\Windows\System32\PING.EXE")
    shutil.copyfile(ping, fake)
    proc = subprocess.Popen([str(fake), "-n", "60", "127.0.0.1"], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    finally:
        proc.kill()
        proc.wait(timeout=30)
    assert r.returncode == 2, _out(r)
    assert _tagged(r.stdout, "RESULT") == ["2"]
    assert not _tagged(r.stdout, "PLAN")


# ---------------------------------------------------------------------------
# uninstall.ps1 -FromUninstaller: the real run behind the progress window
# ---------------------------------------------------------------------------

def test_from_uninstaller_deletes_without_asking_and_leaves_inno_files(sb):
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert "Type yes" not in r.stdout
    assert _tagged(r.stdout, "STAGE") == ["live", "data", "models", "program", "entries"]
    assert _tagged(r.stdout, "RESULT") == ["0"]
    assert _tagged(r.stdout, "MOVED") == [f"{len(FAKE_LIVE_FILES)}|{sb.documents / 'Scribby Live transcripts'}"]
    assert not _tagged(r.stdout, "FAILED")
    # Inno removes its own files and then the empty folder.
    assert sorted(p.name for p in sb.root.iterdir()) == sorted(INNO_FILES)
    assert not (sb.appdata / "Scribby").exists() and not (sb.hub / FAKE_MODEL).exists()
    assert '"UninstallKey"' not in sb.registry_json.read_text(encoding="utf-8")


def test_from_uninstaller_never_waits_for_enter(sb):
    run = run_uninstall_in_console(sb, "-FromUninstaller")
    assert run["error"] is None and run["returncode"] == 0, run
    assert "Press Enter to close." not in run["stdout"]
    assert "[RESULT] 0" in run["stdout"]


def test_from_uninstaller_refusal_prints_result_and_does_not_wait(sb):
    run = run_uninstall_in_console(sb, "-FromUninstaller", "-Bogus")
    assert run["error"] is None and run["returncode"] == 3, run
    assert "Press Enter to close." not in run["stdout"]
    assert "[RESULT] 3" in run["stdout"]


def test_keep_models_leaves_the_models_and_reports_them(sb):
    r = run_uninstall(sb, "-FromUninstaller", "-KeepModels")
    assert r.returncode == 0, _out(r)
    assert (sb.hub / FAKE_MODEL).is_dir() and (sb.hub / ".locks" / FAKE_MODEL).is_dir()
    assert "models" not in _tagged(r.stdout, "STAGE")
    left = _tagged(r.stdout, "LEFT")
    assert len(left) == 1 and left[0].startswith(f"models|{sb.hub}|"), left
    assert int(left[0].rsplit("|", 1)[1]) >= 2048


def test_real_run_reports_kept_items_for_the_done_window(sb):
    # T16 finding 22: the real run lists what it kept (not only -DryRun), so
    # the done window can show it and the uninstaller keeps its log.
    (sb.root / "notes.txt").write_text("mine", encoding="ascii")
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert (sb.root / "notes.txt").is_file()
    kept = _tagged(r.stdout, "KEPT")
    assert kept.count(str(sb.root / "notes.txt")) == 1, kept
    for name in INNO_FILES:
        assert str(sb.root / name) not in kept
    lines = r.stdout.splitlines()
    assert lines.index(f"[KEPT] {sb.root / 'notes.txt'}") < lines.index("[RESULT] 0")


def test_real_run_without_foreign_files_reports_nothing_kept(sb):
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert not _tagged(r.stdout, "KEPT"), r.stdout


def test_console_run_prints_no_machine_kept_lines(sb):
    (sb.root / "notes.txt").write_text("mine", encoding="ascii")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not _tagged(r.stdout, "KEPT")
    assert "Not deleted (Scribby couldn't confirm it created them):" in r.stdout


# "Models were not touched" (UX review): the sentence is English text, so the
# windowed run sends "[NOTE] models-not-touched" in its place in the kept list
# and the window shows UnKeptModelsNotTouched there. The sandbox refuses a
# missing or relative -HubCache (its own guard), so the end-to-end path that
# adds the sentence cannot run here: the machine-line functions are run alone.
UNINSTALL_SRC = (PROJECT_ROOT / "uninstall.ps1").read_text(encoding="utf-8")


def _ps_function(name):
    body = UNINSTALL_SRC[UNINSTALL_SRC.index(f"\nfunction {name}(") + 1:]
    return body[:body.index("\nfunction ")]


def _models_not_touched_line():
    m = re.search(r"^\$script:ModelsNotTouched\s*=.*$", UNINSTALL_SRC, re.M)
    assert m
    return m.group(0)


@pytest.mark.parametrize("windowed", [True, False])
def test_models_not_touched_goes_as_a_marker_only_in_the_windowed_run(tmp_path, windowed):
    script = "\r\n".join([
        f"$FromUninstaller = ${str(windowed).lower()}",
        _models_not_touched_line(),
        _ps_function("Write-Machine"),
        _ps_function("Write-MachineKept"),
        r"Write-MachineKept 'C:\x\notes.txt'",
        "Write-MachineKept $script:ModelsNotTouched",
        r"Write-MachineKept 'C:\x\more.txt'",
    ])
    path = tmp_path / "kept.ps1"
    path.write_text(script, encoding="ascii")
    r = subprocess.run(POWERSHELL + ["-File", str(path)], capture_output=True, encoding="utf-8",
                       stdin=subprocess.DEVNULL, cwd=str(tmp_path), timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    if windowed:
        # Same list place as the old [KEPT] sentence.
        assert r.stdout.splitlines() == [r"[KEPT] C:\x\notes.txt", "[NOTE] models-not-touched",
                                         r"[KEPT] C:\x\more.txt"], r.stdout
    else:
        assert r.stdout == "", r.stdout


def test_models_not_touched_wiring_in_uninstall_ps1():
    # New-ModelPlan still puts the sentence into the kept list (the console
    # summary prints it as before); both machine lists go through the marker.
    assert "if (-not $Roots.Hub) { $Kept.Add($script:ModelsNotTouched); return $plan }" in \
        _ps_function("New-ModelPlan")
    for name in ("Write-MachinePlan", "Write-MachineResult"):
        body = _ps_function(name)
        assert "Write-MachineKept $item" in body and "Write-Machine 'KEPT'" not in body, name
    assert "Write-Machine 'NOTE' 'models-not-touched'" in _ps_function("Write-MachineKept")
    assert "$lines.Add('  ' + $item)" in _ps_function("Format-Summary")


def test_keep_models_with_only_lock_entries_reports_nothing_left(sb):
    shutil.rmtree(sb.hub / FAKE_MODEL)  # only .locks\<model> stays
    r = run_uninstall(sb, "-FromUninstaller", "-KeepModels")
    assert r.returncode == 0, _out(r)
    assert not _tagged(r.stdout, "LEFT"), r.stdout


# No safe folder for the Live recordings: Documents inside the program folder,
# the user profile inside %TEMP%\Scribby (as test_uninstall_flow does).
def _stranded_overrides(sb):
    return {"DocumentsRoot": sb.root / "Documents", "UserProfileRoot": sb.temp / "Scribby"}


def test_dry_run_reports_live_recordings_without_a_safe_folder(sb):
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller", overrides=_stranded_overrides(sb))
    assert r.returncode == 0, _out(r)
    plan = _plan(r.stdout)
    assert plan["live"] == [("", len(FAKE_LIVE_FILES))], plan
    assert plan["live-stranded"] == [(str(sb.temp / "Scribby" / "live_recordings"), len(FAKE_LIVE_FILES))], plan


def test_run_reports_stranded_live_recordings_apart_from_failures(sb):
    r = run_uninstall(sb, "-FromUninstaller", overrides=_stranded_overrides(sb))
    assert r.returncode == 4, _out(r)
    assert _tagged(r.stdout, "RESULT") == ["4"]
    assert _tagged(r.stdout, "STRANDED") == [str(sb.temp / "Scribby" / "live_recordings")]
    assert not _tagged(r.stdout, "FAILED"), r.stdout


def test_test_is_elevated_fails_closed():
    text = (PROJECT_ROOT / "uninstall.ps1").read_text(encoding="utf-8-sig")
    m = re.search(r"function Test-IsElevated \{(.*?)\n\}", text, re.S)
    assert m, "no Test-IsElevated"
    catch = m.group(1)[m.group(1).index("} catch {"):]
    assert "return $true" in catch and "return $false" not in catch


def test_keep_models_in_a_console_run_leaves_models_off_the_screen(sb):
    r = run_uninstall(sb, "-DryRun", "-KeepModels")
    assert r.returncode == 0, _out(r)
    assert "shared Hugging Face cache" not in r.stdout


def test_partial_run_reports_failed_paths_and_exit_4(sb):
    held = sb.root / "venv312" / "Lib" / "site-packages" / "mod.py"
    holder = subprocess.Popen(
        POWERSHELL + ["-Command", f"$f = [IO.File]::Open({ps_quote(held)}, 'Open', 'Read', 'None'); "
                      "[Console]::Out.WriteLine('ready'); [Console]::Out.Flush(); Start-Sleep 120"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=str(sb.base), text=True)
    try:
        assert holder.stdout.readline().strip() == "ready"
        r = run_uninstall(sb, "-FromUninstaller")
    finally:
        holder.kill()
        holder.wait(timeout=30)
    assert r.returncode == 4, _out(r)
    assert _tagged(r.stdout, "RESULT") == ["4"]
    assert _tagged(r.stdout, "FAILED") == [str(sb.root / "venv312")]
    # The kit stays for a retry, and so does the Installed apps entry.
    assert (sb.root / "uninstall.ps1").is_file() and (sb.root / "uninstall-manifest.txt").is_file()
    assert '"UninstallKey"' in sb.registry_json.read_text(encoding="utf-8")
    r2 = run_uninstall(sb, "-FromUninstaller")
    assert r2.returncode == 0, _out(r2)
    assert sorted(p.name for p in sb.root.iterdir()) == sorted(INNO_FILES)


def test_console_run_removes_inno_files_as_part_of_the_kit(sb):
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()
    assert "[STAGE]" not in r.stdout and "[RESULT]" not in r.stdout


def test_console_run_keeps_inno_files_while_a_retry_is_needed(sb):
    held = sb.root / "venv312" / "Lib" / "site-packages" / "mod.py"
    holder = subprocess.Popen(
        POWERSHELL + ["-Command", f"$f = [IO.File]::Open({ps_quote(held)}, 'Open', 'Read', 'None'); "
                      "[Console]::Out.WriteLine('ready'); [Console]::Out.Flush(); Start-Sleep 120"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=str(sb.base), text=True)
    try:
        assert holder.stdout.readline().strip() == "ready"
        r = run_uninstall(sb, "-Yes")
    finally:
        holder.kill()
        holder.wait(timeout=30)
    assert r.returncode == 4, _out(r)
    for name in INNO_FILES:
        assert (sb.root / name).is_file(), name


def test_only_inno_files_directly_in_the_root_are_special(sb):
    (sb.root / "gui_pyside" / "unins000.exe").write_bytes(b"MZ")
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    assert str(sb.root / "gui_pyside" / "unins000.exe") in _tagged(r.stdout, "KEPT")


@pytest.mark.parametrize("args", [["-LogName", "scribby-uninstall-20261207-120000.log"],
                                  ["-FromUninstaller", "-LogName", "..\\x.log"],
                                  ["-FromUninstaller", "-LogName", "scribby-setup-20261207-120000.log"],
                                  ["-FromUninstaller", "-LogName", "C:\\Temp\\scribby-uninstall-20261207-120000.log"],
                                  ["-FromUninstaller", "-LogName"]])
def test_bad_log_name_is_refused(sb, args):
    before = snapshot(sb.base)
    r = run_uninstall(sb, *args)
    assert r.returncode == 3, _out(r)
    assert snapshot(sb.base) == before


def test_old_uninstall_logs_go_the_current_one_stays(sb):
    old = sb.temp / "scribby-uninstall-20261201-101500.log"
    current = sb.temp / "scribby-uninstall-20261207-120000-0a1b2c3d.log"
    other = sb.temp / "scribby-uninstall-notes.txt"
    for f in (old, current, other):
        f.write_text("log\n", encoding="ascii")
    r = run_uninstall(sb, "-FromUninstaller", "-LogName", current.name)
    assert r.returncode == 0, _out(r)
    assert not old.exists() and current.is_file() and other.is_file()


def test_from_uninstaller_with_git_keeps_source_without_asking(tmp_path):
    sb = make_sandbox(tmp_path)
    fake_install(sb, git="dir")
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert "Delete Scribby's source code" not in r.stdout
    assert (sb.root / ".git" / "HEAD").is_file()


def test_script_refuses_elevation_and_never_names_the_inno_key():
    text = (PROJECT_ROOT / "uninstall.ps1").read_text(encoding="utf-8-sig")
    assert "_is1" not in text.replace("Scribby_is1 key is never touched", "")
    assert "WindowsBuiltInRole]::Administrator" in text
    m = re.search(r"if \(\$FromUninstaller -and \(Test-IsElevated\)\) \{(.*?)\}", text, re.S)
    assert m and "return 3" in m.group(1), "no elevated refusal under -FromUninstaller"


# ---------------------------------------------------------------------------
# setup.ps1: "Uninstall Scribby" opens the windowed uninstaller when present
# ---------------------------------------------------------------------------

def _run_setup_shortcuts(sb):
    script = sb.root / "setup.ps1"
    assert not is_strictly_inside(script, PROJECT_ROOT) and is_strictly_inside(script, sb.base), script
    cmd = POWERSHELL + ["-File", str(script), "-ShortcutsOnly", "-ShortcutDirs",
                        LIST_SEPARATOR.join(str(d) for d in (sb.programs, sb.desktop))]
    return subprocess.run(cmd, capture_output=True, encoding="oem", errors="replace",
                          env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=120)


def _read_lnk(sb, lnk):
    command = (f"$l = (New-Object -ComObject WScript.Shell).CreateShortcut({ps_quote(lnk)}); "
               "[Console]::Out.Write($l.TargetPath + '|' + $l.Arguments)")
    proc = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, encoding="utf-8",
                          env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=60, check=True)
    return proc.stdout.split("|", 1)


@pytest.fixture
def setup_sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    shutil.copyfile(PROJECT_ROOT / "setup.ps1", sandbox.root / "setup.ps1")
    for rel in ("venv_gui/Scripts/pythonw.exe", "gui_pyside/main.py", "assets/icon/scribby.ico"):
        (sandbox.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (sandbox.root / rel).write_bytes(b"x")
    return sandbox


def test_uninstall_shortcut_points_at_unins000_when_installed(setup_sb):
    (setup_sb.root / "unins000.exe").write_bytes(b"MZ")
    r = _run_setup_shortcuts(setup_sb)
    assert r.returncode == 0, _out(r)
    target, arguments = _read_lnk(setup_sb, setup_sb.root / "Uninstall Scribby.lnk")
    assert target.lower() == str(setup_sb.root / "unins000.exe").lower()
    assert arguments == "/SILENT /SCRIBBYUI"


def test_powershell_uninstall_shortcut_is_switched_to_unins000(setup_sb):
    r = _run_setup_shortcuts(setup_sb)  # no unins000.exe yet: the console shortcut
    assert r.returncode == 0, _out(r)
    target, _ = _read_lnk(setup_sb, setup_sb.root / "Uninstall Scribby.lnk")
    assert target.lower().endswith("\\powershell.exe")
    (setup_sb.root / "unins000.exe").write_bytes(b"MZ")
    r = _run_setup_shortcuts(setup_sb)
    assert r.returncode == 0, _out(r)
    assert "Not replaced" not in r.stdout, r.stdout
    target, arguments = _read_lnk(setup_sb, setup_sb.root / "Uninstall Scribby.lnk")
    assert target.lower().endswith("\\unins000.exe") and arguments == "/SILENT /SCRIBBYUI"


def test_foreign_unins_shaped_shortcut_elsewhere_is_not_own(setup_sb, tmp_path):
    other = tmp_path / "Other"
    other.mkdir()
    lnk = setup_sb.root / "Uninstall Scribby.lnk"
    make_shortcut(setup_sb, lnk, setup_sb.base / "x" / "unins000.exe", "/SILENT")
    r = _run_setup_shortcuts(setup_sb)
    assert r.returncode == 0, _out(r)
    assert "Not replaced" in r.stdout


def test_exact_unins_shortcut_outside_the_folder_is_not_own(setup_sb):
    # Same name and the exact arguments, but the target is another folder's
    # unins000.exe: never rewritten.
    lnk = setup_sb.root / "Uninstall Scribby.lnk"
    make_shortcut(setup_sb, lnk, setup_sb.base / "Other" / "unins000.exe", "/SILENT /SCRIBBYUI")
    r = _run_setup_shortcuts(setup_sb)
    assert r.returncode == 0, _out(r)
    assert "Not replaced" in r.stdout, r.stdout
    target, _ = _read_lnk(setup_sb, lnk)
    assert target.lower() == str(setup_sb.base / "Other" / "unins000.exe").lower()


# ---------------------------------------------------------------------------
# installer\scribby.iss: static shape
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def iss():
    return ISS.read_text(encoding="utf-8-sig")


def _section(text, name):
    m = re.search(rf"^\[{name}\]\s*$(.*?)(?=^\[\w+\]\s*$|\Z)", text, re.M | re.S | re.I)
    assert m, name
    return m.group(1)


def _routine(code, name):
    m = re.search(rf"^(?:procedure|function) {name}\b.*?(?=^(?:procedure|function) |\Z)", code, re.M | re.S)
    assert m, f"no routine {name}"
    return m.group(0)


def _messages(text):
    found = {}
    for line in _section(text, "CustomMessages").splitlines():
        m = re.match(r"^(en|ru)\.(\w+)=(.*)$", line)
        if m:
            found[(m.group(1), m.group(2))] = m.group(3)
    return found


def test_iss_turns_on_inno_uninstaller_without_its_registry_key(iss):
    setup = dict(re.findall(r"^(\w+)=(.*)$", _section(iss, "Setup"), re.M))
    assert setup["AppId"] == "Scribby"
    assert setup["Uninstallable"] == "yes"
    assert setup["CreateUninstallRegKey"] == "no"


def test_iss_uninstall_strings_start_unins000(iss):
    reg = _section(iss, "Registry")
    m = re.search(r'ValueName: "UninstallString"; ValueData: "((?:[^"]|"")*)"', reg)
    assert m and m.group(1).replace('""', '"') == '"{uninstallexe}" /SILENT /SCRIBBYUI'
    m = re.search(r'ValueName: "QuietUninstallString"; ValueData: "((?:[^"]|"")*)"', reg)
    assert m and m.group(1).replace('""', '"') == '"{uninstallexe}" /VERYSILENT'
    for line in reg.splitlines():
        if line.strip() and not line.startswith(";"):
            assert f'Subkey: "{UNINSTALL_KEY}";' in line and "uninsdelete" not in line, line


def test_iss_inno_never_deletes_files_only_the_empty_folder(iss):
    files = [ln for ln in _section(iss, "Files").splitlines() if ln.startswith("Source:")]
    for line in files:
        if "dontcopy" not in line:
            assert "uninsneveruninstall" in line, line
    dirs = [ln for ln in _section(iss, "Dirs").splitlines() if ln.strip() and not ln.startswith(";")]
    assert dirs == ['Name: "{app}"; Flags: uninsalwaysuninstall']


def test_iss_initialize_uninstall_refuses_admin_and_broken_installs(iss):
    code = _section(iss, "Code")
    body = _routine(code, "RunInitializeUninstall")
    assert "RunInitializeUninstall" in _routine(code, "InitializeUninstall")
    assert body.index("if IsAdmin then") < body.index("FileExists(")
    assert "CustomMessage('UnErrElevated')" in body
    assert "\\uninstall.ps1'" in body and "\\uninstall-manifest.txt'" in body
    assert "CustomMessage('UnErrBroken')" in body
    assert "RunUninstallDryRun" in body and "ShowConfirm" in body


def test_iss_dry_run_and_running_retry(iss):
    code = _section(iss, "Code")
    dry = _routine(code, "RunUninstallDryRun")
    assert "-DryRun -FromUninstaller" in _routine(code, "UninstallScriptParams") or "' -DryRun'" in dry
    assert "[PLAN] " in _routine(code, "OnUninstallLine") and "[KEPT] " in _routine(code, "OnUninstallLine")
    assert "CustomMessage('UnRunningBody')" in code
    assert "MB_RETRYCANCEL" in code


def test_iss_uninstall_step_aborts_on_failure(iss):
    code = _section(iss, "Code")
    step = _routine(code, "CurUninstallStepChanged")
    m = re.search(r"if CurUninstallStep = usUninstall then(.*?)else if CurUninstallStep = usPostUninstall then", step, re.S)
    assert m, step
    assert "RunUninstallReal" in m.group(1)
    assert "Abort;" in m.group(1)


def test_iss_uninstall_progress_reenables_the_window(iss):
    code = _section(iss, "Code")
    line = _routine(code, "OnUninstallLine")
    assert "EnableWindow(UninstallProgressForm.Handle, 1);" in line
    assert "[STAGE] " in line


def test_iss_uninstall_log_name_and_deletion(iss):
    code = _section(iss, "Code")
    body = _routine(code, "NewUninstallLogPath")
    assert "'scribby-uninstall-' + GetDateTimeString('yyyymmdd-hhnnss'" in body
    assert "FileExists(" in body
    done = _routine(code, "FinishUninstall")
    assert "DeleteFile(LogPath)" in done


def test_iss_detached_cleanup_of_the_temp_copy(iss):
    code = _section(iss, "Code")
    body = _routine(code, "StartTempCleanup")
    assert "external 'GetCurrentProcessId@kernel32.dll stdcall'" in code
    assert "GetCurrentProcessId" in body and "ParamStr(0)" in body
    assert "ewNoWait" in body and "SW_HIDE" in body
    assert "'_unins-done.tmp'" in _cleanup_command(iss)
    assert "Wait-Process" in _cleanup_command(iss)
    # Only a copy inside an is-*.tmp folder directly in %TEMP% is touched.
    shape = _routine(code, "IsInnoTempDir")
    assert "GetTempDir" in body and "IsInnoTempDir(Dir, Temp)" in body
    assert "'is-'" in shape and "'.tmp'" in shape and "ExtractFileDir(Dir), Temp" in shape
    # The uninstaller's own temp folder (finding 32) goes only with the same shape, never = Dir.
    tmp = _routine(code, "UninstallTmpDir")
    assert "ExpandConstant('{tmp}')" in tmp and "except" in tmp
    assert "IsInnoTempDir(Result, Temp)" in tmp and "CompareText(Result, Own) = 0" in tmp
    assert len(re.findall(r"\bExec\(", code)) == 1


def test_iss_very_silent_has_no_windows_and_deletes_models(iss):
    code = _section(iss, "Code")
    init = _routine(code, "RunInitializeUninstall")
    assert "ShowUi" in init
    assert "DeleteModels := True;" in init


# The keys of the plan table (texts changed since: REVIEWED_TEXTS below).
UN_KEYS = (
    "Title", "RunningBody", "ConfirmHead", "ItemProgram", "ItemData", "ItemTemp", "ItemShortcuts",
    "ItemRecords", "ItemEntry", "Kept", "LiveMove", "ModelsCheck", "ModelsWarn", "NoCancel", "BtnUninstall",
    "StLive", "StData", "StModels", "StProgram", "StFinish", "DoneTitle", "LeftHead", "LeftToken", "BtnToken",
    "LeftCaches", "LeftMic", "LeftModels", "PartTitle", "PartBody", "FailBody",
)


def test_iss_uninstall_texts_exist_in_en_and_ru(iss):
    messages = _messages(iss)
    for key in UN_KEYS:
        for lang in ("en", "ru"):
            assert (lang, "Un" + key) in messages, (lang, key)
            assert "[VERIFY" not in messages[(lang, "Un" + key)]
    assert messages[("ru", "UnDecimalSep")] == ","
    assert messages[("en", "UnDecimalSep")] == "."


NBSP = "\u00a0"
# Texts changed by the review of 2026-12-07 after the plan table was written;
# pinned here, and left out of the plan-table comparison below.
REVIEWED_TEXTS = {
    ("en", "UnItemData"): "Your Scribby data: settings, terminology presets, custom PII patterns, summary "
                          "templates, voice profiles — %1",
    ("ru", "UnItemData"): "Ваши данные Scribby: настройки, пресеты терминологии, свои PII-паттерны, шаблоны "
                          "саммари, голосовые профили — %1",
    ("en", "UnLeftToken"): "If you added a Hugging Face token, revoke it on the Hugging Face website.",
    ("ru", "UnLeftToken"): "Если вы добавляли токен Hugging Face, отзовите его на сайте Hugging Face.",
    ("ru", "UnKept"): "Сохранённые расшифровки и экспортированные файлы останутся.",
    ("en", "UnErrElevated"): "Please run the Scribby uninstaller as a normal user, not as administrator. Nothing "
                             "has been deleted.%n%nClose this window and uninstall Scribby from Settings → Apps → "
                             "Installed apps.",
    ("ru", "UnErrElevated"): "Запустите удаление Scribby как обычный пользователь, не от имени администратора. "
                             "Ничего не удалено.%n%nЗакройте это окно и удалите Scribby через Параметры → "
                             "Приложения → Установленные приложения.",
    ("ru", "UnErrBroken"): "Удалить Scribby нельзя: не хватает файлов, нужных для удаления. Ничего не удалено."
                           "%n%nЗапустите установщик Scribby ещё раз: он восстановит программу. Затем снова "
                           "удалите Scribby.",
    ("en", "UnPartBody"): "Some items couldn't be removed (for example, a file is in use). Close programs that may "
                          "use them, then press Retry. You can also finish later: Settings → Apps → Installed "
                          "apps → Scribby → Uninstall. Your transcripts are not affected.",
    ("ru", "UnPartBody"): "Часть файлов удалить не удалось (например, файл занят). Закройте программы, которые "
                          "могут их использовать, и нажмите «Повторить». Можно закончить и позже: Параметры → "
                          "Приложения → Установленные приложения → Scribby → Удалить. Расшифровки не затронуты.",
    ("en", "UnFailTitle"): "Scribby wasn't removed",
    ("ru", "UnFailTitle"): "Scribby не удалён",
    ("en", "UnLiveStay"): "Live recordings can't be moved to Documents (no safe folder there), so they stay in %1 "
                          "and Scribby will be only partly removed. Copy or delete that folder yourself.",
    ("ru", "UnLiveStay"): "Записи живого режима нельзя перенести в «Документы» (там нет подходящей папки). Они "
                          "останутся в %1, и Scribby будет удалён не полностью. Скопируйте или удалите эту "
                          "папку сами.",
    ("ru", "UnSizeGB"): "%1" + NBSP + "ГБ",
    ("ru", "UnSizeMB"): "%1" + NBSP + "МБ",
    ("ru", "UnSizeKB"): "%1" + NBSP + "КБ",
}


def test_iss_reviewed_uninstall_texts(iss):
    messages = _messages(iss)
    for key, text in REVIEWED_TEXTS.items():
        assert messages.get(key) == text, key


def test_iss_uninstall_texts_match_the_plan_table(iss):
    doc = _plan_doc()
    if doc is None:
        pytest.skip("the local design document is not in this checkout")
    table = doc.read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\w+) \| (.*?) \| (.*?) \|$", table, re.M)
    rows = [r for r in rows if r[0] in UN_KEYS]
    assert len(rows) == len(UN_KEYS)
    messages = _messages(iss)
    for key, en, ru in rows:
        ru = re.sub(r"\s*\[VERIFY[^\]]*\]", "", ru)
        if ("en", "Un" + key) not in REVIEWED_TEXTS:
            assert messages[("en", "Un" + key)] == en, key
        if ("ru", "Un" + key) not in REVIEWED_TEXTS:
            assert messages[("ru", "Un" + key)] == ru, key


# --- review fixes 2026-12-07 ----------------------------------------------------

def _uninstaller_code(iss):
    code = _section(iss, "Code")
    return code[code.index("Uninstaller (unins000.exe; windowed uninstall design"):]


def test_iss_real_run_trusts_only_a_matching_result_line(iss):
    code = _section(iss, "Code")
    result = _routine(code, "ScriptResult")
    assert "'[RESULT] ' + IntToStr(Rc)" in result and "Result := -1" in result
    for name in ("RunUninstallDryRun", "RunUninstallReal"):
        assert "ScriptResult(Rc)" in _routine(code, name), name


def test_iss_unknown_exit_code_after_the_real_run_is_a_partial_removal(iss):
    real = _routine(_section(iss, "Code"), "RunUninstallReal")
    # "Nothing was deleted" only for a confirmed refusal (3: before any delete).
    assert real.count("'UnFailBody'") == 1
    m = re.search(r"else if Res = 3 then\s*begin\s*UnScreen\(CustomMessage\('UnFailTitle'\), "
                  r"WithLog\(CustomMessage\('UnFailBody'\)\)", real)
    assert m, real
    # 4 is trusted only together with StrandedOnly (the no-Retry screen); any
    # other code - 1, -1 after a crash even when a [STRANDED] line came first,
    # a 4 with failures - ends on the partial-removal screen, the last branch.
    assert real.count("Res = 4") == 1 and "Rc = 4" not in real
    assert "else if (Res = 4) and StrandedOnly then" in real
    tail = real[real.rindex("else"):]
    assert "'UnPartBody'" in tail and "UnScreenPart" in tail


def test_iss_very_silent_never_shows_a_window(iss):
    un = _uninstaller_code(iss)
    flow = _routine(_section(iss, "Code"), "RunInitializeUninstall")
    assert "ShowUi := not HasParam('/VERYSILENT');" in flow
    assert flow.index("ShowUi := ") < flow.index("if IsAdmin then")
    lines = [ln.strip() for ln in un.splitlines()]
    for i, ln in enumerate(lines):
        if re.search(r"\b(MsgBox|SuppressibleMsgBox)\(", ln) and not ln.startswith("{"):
            assert lines[i - 1] == "if ShowUi then", ln
            assert "SuppressibleMsgBox(" in ln, ln
    assert "if ShowUi then\n    if not ShowConfirm then" in flow
    for name in ("RunUninstallDryRun", "RunUninstallReal"):
        body = _routine(_section(iss, "Code"), name)
        assert body.index("if not ShowUi then") < body.index("RunningRetry"), name
    assert "if ShowUi then\n    ShowDoneScreen;" in _routine(_section(iss, "Code"), "FinishUninstall")


def test_iss_temp_cleanup_passes_paths_outside_the_command_text(iss):
    code = _section(iss, "Code")
    body = _routine(code, "StartTempCleanup")
    assert "external 'SetEnvironmentVariableW@kernel32.dll stdcall'" in code
    for var in ("SCRIBBY_UNINS_PID", "SCRIBBY_UNINS_FILE", "SCRIBBY_UNINS_DIR"):
        assert f"SetEnvironmentVariable('{var}', " in body, var
        assert f"$env:{var}" in _cleanup_command(iss), var
    assert "'-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -Command \"' + " \
           "TempCleanupCommand + '\"'" in body
    assert "PsQuote" not in code
    # Started once: at the end of InitializeUninstall whatever it returned (a
    # No to Inno's own "Are you sure?" may skip DeinitializeUninstall), and
    # again (a no-op then) from DeinitializeUninstall and before an Abort.
    assert "CleanupStarted" in body
    assert "StartTempCleanup" not in _routine(code, "FinishUninstall")
    assert "StartTempCleanup;" in _routine(code, "DeinitializeUninstall")
    init = _routine(code, "InitializeUninstall")
    assert re.search(r"Result := RunInitializeUninstall;\s*(\{[^}]*\}\s*)*StartTempCleanup;\s*end;", init), init
    step = _routine(code, "CurUninstallStepChanged")
    assert step.index("StartTempCleanup;") < step.index("Abort;")
    # The real uninstall.ps1 run comes after it: the variables are removed
    # (NULL value) right after the cleanup's Exec and on every exit after
    # they were set, so no later Exec inherits them.
    assert "external 'SetEnvironmentVariableW@kernel32.dll stdcall'" in code
    clear = _routine(code, "ClearTempCleanupEnv")
    for var in ("SCRIBBY_UNINS_PID", "SCRIBBY_UNINS_FILE", "SCRIBBY_UNINS_DIR", "SCRIBBY_UNINS_TMP"):
        assert f"RemoveEnvironmentVariable('{var}', 0)" in clear, var
    assert "SetEnvironmentVariable('SCRIBBY_UNINS_TMP', InnoTmp)" in body
    assert "$env:SCRIBBY_UNINS_TMP" in _cleanup_command(iss)
    assert re.search(r"function RemoveEnvironmentVariable\(lpName: String; lpValue: Cardinal\): Integer;\s*"
                     r"external 'SetEnvironmentVariableW@kernel32\.dll stdcall';", code)
    assert body.count("ClearTempCleanupEnv;") == 2
    assert body.rindex("ClearTempCleanupEnv;") > body.index("ewNoWait")
    assert body.rstrip().endswith("ClearTempCleanupEnv;\nend;"), body[-120:]


def _cleanup_command(iss):
    body = _routine(_section(iss, "Code"), "TempCleanupCommand")
    body = body[body.index("Result :="):body.index("\nend;")]  # the code, not a following comment
    literals = re.findall(r"'((?:[^']|'')*)'", body)
    return "".join(lit.replace("''", "'") for lit in literals)


@pytest.mark.parametrize("extra", [False, True])
def test_temp_cleanup_command_with_quotes_and_cyrillic_in_the_path(iss, tmp_path, extra):
    """The detached cleanup, run as unins000.exe runs it (the paths in the
    environment): a folder name with every PowerShell single-quote character,
    "$(...)" and Cyrillic; only the uninstaller copy, its marker and the then
    empty folder go, after the watched process has ended."""
    import os
    cmd = _cleanup_command(iss)
    temp = tmp_path / "Темп ’q"
    folder = temp / "is-a’b‘c‚d‛e'$(f)Ж.tmp"
    folder.mkdir(parents=True)
    copy = folder / "_unins.tmp"
    copy.write_bytes(b"MZ")
    (folder / "_unins-done.tmp").write_bytes(b"")
    if extra:
        (folder / "other.txt").write_text("x", encoding="ascii")
    sibling = temp / "keep.txt"
    sibling.write_text("x", encoding="ascii")
    waiter = subprocess.Popen([r"C:\Windows\System32\PING.EXE", "-n", "3", "127.0.0.1"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    env = {k: v for k, v in os.environ.items() if "TOKEN" not in k.upper()}
    env.update({"SCRIBBY_UNINS_PID": str(waiter.pid), "SCRIBBY_UNINS_FILE": str(copy),
                "SCRIBBY_UNINS_DIR": str(folder)})
    try:
        r = subprocess.run(POWERSHELL + ["-NonInteractive", "-Command", cmd], capture_output=True,
                           encoding="utf-8", errors="replace", env=env, cwd=str(tmp_path),
                           stdin=subprocess.DEVNULL, timeout=120)
        assert waiter.poll() is not None, "the cleanup did not wait for the process"
    finally:
        waiter.kill()
        waiter.wait(timeout=30)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not copy.exists() and not (folder / "_unins-done.tmp").exists()
    assert sibling.is_file()
    if extra:
        assert (folder / "other.txt").is_file()
    else:
        assert not folder.exists()


def _hold_dir(path, seconds):
    """Open the folder without FILE_SHARE_DELETE for `seconds` (as an antivirus
    scan would), so RemoveDirectory fails until then. Returns the thread."""
    import ctypes
    import threading
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    # GENERIC_READ, FILE_SHARE_READ|WRITE (no DELETE), OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS
    h = k32.CreateFileW(str(path), 0x80000000, 0x1 | 0x2, None, 3, 0x02000000, None)
    assert h not in (None, wintypes.HANDLE(-1).value), ctypes.get_last_error()
    t = threading.Timer(seconds, lambda: k32.CloseHandle(h))
    t.start()
    return t


@pytest.mark.parametrize("inno_tmp_state", ["held-empty", "not-empty", "unset"])
def test_temp_cleanup_retries_the_folders_and_spares_a_non_empty_one(iss, tmp_path, inno_tmp_state):
    """T16 finding 32: both is-*.tmp folders stayed behind empty after an
    uninstall. The copy's folder and the uninstaller's own temp folder
    (SCRIBBY_UNINS_TMP) are retried while busy, and only ever deleted empty."""
    import os
    cmd = _cleanup_command(iss)
    temp = tmp_path / "Temp"
    folder = temp / "is-AAAA-uninstall.tmp"
    folder.mkdir(parents=True)
    copy = folder / "_unins.tmp"
    copy.write_bytes(b"MZ")
    inno_tmp = temp / "is-BBBB.tmp"
    inno_tmp.mkdir()
    if inno_tmp_state == "not-empty":
        (inno_tmp / "left.txt").write_text("x", encoding="ascii")
    env = {k: v for k, v in os.environ.items() if "TOKEN" not in k.upper()}
    if inno_tmp_state != "unset":
        env["SCRIBBY_UNINS_TMP"] = str(inno_tmp)
    waiter = subprocess.Popen([r"C:\Windows\System32\PING.EXE", "-n", "2", "127.0.0.1"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    env.update({"SCRIBBY_UNINS_PID": str(waiter.pid), "SCRIBBY_UNINS_FILE": str(copy),
                "SCRIBBY_UNINS_DIR": str(folder)})
    holds = [_hold_dir(folder, 4)]
    if inno_tmp_state == "held-empty":
        holds.append(_hold_dir(inno_tmp, 4))
        # The hold is real: a single delete attempt (the old code) fails now.
        with pytest.raises(OSError):
            os.rmdir(inno_tmp)
    try:
        r = subprocess.run(POWERSHELL + ["-NonInteractive", "-Command", cmd], capture_output=True,
                           encoding="utf-8", errors="replace", env=env, cwd=str(tmp_path),
                           stdin=subprocess.DEVNULL, timeout=120)
    finally:
        waiter.kill()
        waiter.wait(timeout=30)
        for t in holds:
            t.join(timeout=30)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not folder.exists(), "the copy's folder was not retried while it was busy"
    if inno_tmp_state == "held-empty":
        assert not inno_tmp.exists()
    elif inno_tmp_state == "not-empty":
        assert (inno_tmp / "left.txt").is_file()
    else:
        assert inno_tmp.is_dir()      # not named: not touched


def test_iss_log_is_parked_until_the_deleting_run(iss):
    """A start without /SILENT: Inno asks its own question after
    InitializeUninstall. A No there must not leave our log behind, so the log
    lives in memory from the end of InitializeUninstall until usUninstall."""
    code = _section(iss, "Code")
    flow = _routine(code, "RunInitializeUninstall")
    assert flow.rstrip().endswith("ParkUninstallLog;\n  Result := True;\nend;"), flow[-200:]
    step = _routine(code, "CurUninstallStepChanged")
    assert step.index("UnparkUninstallLog;") < step.index("RunUninstallReal")
    park = _routine(code, "ParkUninstallLog")
    assert "DeleteFile(" in park and "LogPath := '';" in park
    assert "LogBuffer" in _routine(code, "WriteLog")


def test_iss_stranded_live_recordings(iss):
    code = _section(iss, "Code")
    assert "'[STRANDED] '" in _routine(code, "OnUninstallLine")
    assert "'live-stranded'" in _routine(code, "ParsePlan")
    assert "'UnLiveStay'" in _routine(code, "ShowConfirm")
    real = _routine(code, "RunUninstallReal")
    m = re.search(r"else if \(Res = 4\) and StrandedOnly then\s*begin\s*UnScreen\(CustomMessage\('UnPartTitle'\), "
                  r"WithLog\(FmtMessage\(CustomMessage\('UnLiveStay'\), \[StrandedDir\]\)\), UnScreenStay\);\s*Exit;",
                  real)
    assert m, real
    screen = _routine(code, "UnScreen")
    assert "if Kind = UnScreenPart then" in screen  # Retry only on the partial screen


def test_iss_confirm_window_tab_order_and_icons(iss):
    code = _section(iss, "Code")
    confirm = _routine(code, "ShowConfirm")
    order = [confirm.index(s) for s in ("Memo := TNewMemo.Create", "Check := TNewCheckBox.Create",
                                        "OkBtn := NewUnButton", "CancelBtn := NewUnButton")]
    assert order == sorted(order)
    # The Live line (it holds a long path) is in the memo, which wraps anywhere.
    assert "Items := Items + #13#10 + Live" in confirm
    assert "mbInformation" in _routine(code, "RunningRetry") and "mbError" not in _routine(code, "RunningRetry")


def test_iss_fail_screen_has_its_own_title(iss):
    code = _section(iss, "Code")
    assert "UnScreen(CustomMessage('UnTitle')" not in code
    assert "UnScreen(CustomMessage('UnFailTitle'), WithLog(CustomMessage('UnFailBody')), UnScreenFail)" in code


def test_iss_new_uninstall_texts_exist(iss):
    messages = _messages(iss)
    for key in ("UnFailTitle", "UnLiveStay"):
        for lang in ("en", "ru"):
            assert (lang, key) in messages, (lang, key)


def test_iss_progress_form_is_never_touched_after_inno_frees_it(iss):
    # Inno frees UninstallProgressForm after the deleting step; from
    # usPostUninstall on any call on it fails with "Could not call proc",
    # which [Code]'s try/except does NOT catch (user hand test, 2026-12-08:
    # "Runtime error (at 184:259)", proc 184 = PlaceUnForm, before the Done
    # screen). The flag is cleared before usDone's screens, and the centering
    # also checks the form itself.
    code = _section(iss, "Code")
    step = _routine(code, "CurUninstallStepChanged")
    m = re.search(r"if CurUninstallStep in \[usPostUninstall, usDone\] then\s+ProgressFormReady := False;", step)
    assert m, step
    assert step.index("ProgressFormReady := False;") < step.index("FinishUninstall")
    place = _routine(code, "PlaceUnForm")
    assert re.search(r"if ProgressFormReady and \(UninstallProgressForm <> nil\) and not HasParam\('/VERYSILENT'\) then", place), place
    # Every other use of the form is gated by ProgressFormReady or UnUiProgress
    # (UnUiProgress is set only from ProgressFormReady and cleared after usUninstall).
    for name in ("SetUnStatus", "SetUnProgress", "OnUninstallLine"):
        assert "if UnUiProgress then" in _routine(code, name) or "if UnUiProgress and" in _routine(code, name), name


# --- T16 package 3: an honest summary (findings 22 and 33) ------------------

def _iss_messages_section(text):
    found = {}
    for line in _section(text, "Messages").splitlines():
        m = re.match(r"^(en|ru)\.(\w+)=(.*)$", line)
        if m:
            found[(m.group(1), m.group(2))] = m.group(3)
    return found


def test_iss_done_screen_comes_before_innos_own_message(iss):
    # A direct unins000.exe start (no /SILENT) shows Inno's "successfully
    # removed" after usPostUninstall; the done screen must come first, so it
    # shows in every windowed start (user decision 2026-12-08: option b, no
    # restart with /SILENT).
    step = _routine(_section(iss, "Code"), "CurUninstallStepChanged")
    assert re.search(r"else if CurUninstallStep = usPostUninstall then\s+FinishUninstall;", step), step
    assert "usDone then" not in step
    assert "{uninstallexe}" not in _section(iss, "Code")  # never restarts itself


def test_iss_real_run_kept_items_reach_the_done_screen_and_keep_the_log(iss):
    code = _section(iss, "Code")
    parse = _routine(code, "ParseResult")
    assert "'[KEPT] '" in parse and "KeptItems.Add(" in parse and "KeptItems.Clear;" in parse
    done = _routine(code, "ShowDoneScreen")
    assert "CustomMessage('UnKeptHead')" in done and "CustomMessage('UnKeptMore')" in done
    assert "KeptShown" in done and "WithLog(Body)" in done
    finish = _routine(code, "FinishUninstall")
    # The log is deleted only when nothing was kept.
    m = re.search(r"if HasKeptItems then(.*?)else(.*?)if ShowUi then", finish, re.S)
    assert m, finish
    assert "DeleteFile(LogPath)" not in m.group(1) and "DeleteFile(LogPath)" in m.group(2)
    assert "KeptItems.Free;" in _routine(code, "DeinitializeUninstall")


T16_TEXTS = {
    ("en", "UnKeptHead"): "Not deleted — Scribby couldn't confirm these are its own files, so it left them alone:",
    ("ru", "UnKeptHead"): "Не удалено — Scribby не смог убедиться, что это его файлы, поэтому не тронул их:",
    ("en", "UnKeptModelsNotTouched"): "Speech models were not touched: the Hugging Face folder setting is not "
                                      "a full path.",
    ("ru", "UnKeptModelsNotTouched"): "Модели распознавания не тронуты: путь к папке Hugging Face указан "
                                      "не полностью.",
    ("en", "UnKeptMore"): "…and %1 more. The full list is in the log.",
    ("ru", "UnKeptMore"): "…и ещё %1. Полный список — в логе.",
}


def test_iss_kept_texts(iss):
    messages = _messages(iss)
    for key, text in T16_TEXTS.items():
        assert messages.get(key) == text, key


def test_iss_inno_confirm_question_is_ours_in_en_and_ru(iss):
    messages = _iss_messages_section(iss)
    assert messages[("en", "ConfirmUninstall")] == (
        "Start removing %1 now?%n%nThis is the last question: once removal starts, it can't be cancelled.")
    assert messages[("ru", "ConfirmUninstall")] == (
        "Начать удаление %1?%n%nЭто последний вопрос. Начатое удаление отменить нельзя.")


def test_iss_models_not_touched_marker_is_shown_translated_in_the_kept_list(iss):
    code = _section(iss, "Code")
    # The output handler keeps the line; ParseResult turns it into a kept item
    # in the order it came (the same list place as the old [KEPT] sentence).
    assert "(Copy(T, 1, 7) = '[NOTE] ')" in _routine(code, "OnUninstallLine")
    parse = _routine(code, "ParseResult")
    assert re.search(r"else if UnLines\[I\] = '\[NOTE\] models-not-touched' then\s*\n(?:\s*\{[^}]*\}\s*\n)?"
                     r"\s*KeptItems\.Add\(CustomMessage\('UnKeptModelsNotTouched'\)\)", parse), parse
    messages = _messages(iss)
    for key in ("UnKeptHead", "UnKeptModelsNotTouched", "MsgErrExit5Damaged"):
        assert re.findall(r"%\d", messages[("en", key)]) == re.findall(r"%\d", messages[("ru", key)]), key
    # Never the English sentence of uninstall.ps1 in the window's own texts.
    assert "not an absolute path" not in iss


# --- T16 package 6: the uninstall flow feels alive (findings 23, 34, 25) ----

T16_PKG6_TEXTS = {
    ("en", "UnPreparing"): "Getting ready to uninstall Scribby...%nCounting the files to remove. "
                           "This usually takes a few seconds.",
    ("ru", "UnPreparing"): "Готовлюсь к удалению Scribby...%nСчитаю файлы, которые нужно удалить. "
                           "Обычно это занимает несколько секунд.",
    ("en", "UnStStart"): "Starting to uninstall...",
    ("ru", "UnStStart"): "Начинаю удаление...",
}


def test_iss_pkg6_texts(iss):
    messages = _messages(iss)
    for key, text in T16_PKG6_TEXTS.items():
        assert messages.get(key) == text, key


def test_iss_preparing_window_shows_before_the_dry_run(iss):
    # Finding 23: 35-90 s without any window before the confirm window.
    code = _section(iss, "Code")
    dry = _routine(code, "RunUninstallDryRun")
    assert dry.index("ShowPreparing;") < dry.index("RunUninstallScript(")
    # Closed before any other screen of a failed dry run; on success it stays
    # until the confirm window is active.
    assert dry.index("ClosePreparing;") < dry.index("RunningRetry") < dry.index("UnScreen(")
    assert dry.index("ParsePlan;") < dry.index("ClosePreparing;")
    show = _routine(code, "ShowPreparing")
    assert "if (not ShowUi) or (PrepForm <> nil) then" in show  # never under /VERYSILENT
    assert "CustomMessage('UnPreparing')" in show and "npbstMarquee" in show
    assert show.index("PrepForm.Show;") < show.index("BringUnFormForward(PrepForm);")
    assert "except" in show and "ClosePreparing;" in show[show.index("except"):]
    assert "ShowModal" not in show  # modeless: the dry run runs while it shows
    confirm = _routine(code, "ShowConfirm")
    assert confirm.index("Form.OnActivate := @ConfirmActivate;") < confirm.index("Form.ShowModal")
    assert "ClosePreparing;" in confirm[confirm.index("finally"):]
    assert "ClosePreparing;" in _routine(code, "ConfirmActivate")
    flow = _routine(code, "RunInitializeUninstall")
    assert flow.index("if not ShowConfirm then") < flow.index("ClosePreparing;") < flow.index("ParkUninstallLog;")
    assert "ClosePreparing;" in _routine(code, "DeinitializeUninstall")


def test_iss_windows_come_to_the_front_or_flash(iss):
    # Finding 34: the window opened behind a console (only a taskbar button).
    code = _section(iss, "Code")
    for api in ("SetForegroundWindow", "GetForegroundWindow", "GetAncestor", "FlashWindowEx"):
        assert f"external '{api}@user32.dll stdcall'" in code, api
    assert re.search(r"TFlashWInfo = record\s+cbSize: Cardinal;\s+hwnd: HWND;\s+dwFlags: Cardinal;\s+"
                     r"uCount: Cardinal;\s+dwTimeout: Cardinal;\s+end;", code)
    fwd = _routine(code, "BringUnFormForward")
    assert fwd.index("SetForegroundWindow(Form.Handle)") < fwd.index("if GetForegroundWindow = Form.Handle then")
    assert "Info.cbSize := 20;" in fwd and "FLASHW_ALL or FLASHW_TIMERNOFG" in fwd
    assert "GetAncestor(Form.Handle, GA_ROOTOWNER)" in fwd
    assert "except" in fwd  # a refused call never stops the uninstaller


def test_iss_progress_window_has_a_status_at_once(iss):
    # Finding 25: the first seconds of the progress window were empty.
    prep = _routine(_section(iss, "Code"), "PrepareUnProgress")
    assert prep.rstrip().endswith("SetUnStatus(CustomMessage('UnStStart'));\nend;")


# --- T16 package 7: a taskbar pin outlives its .lnk (finding 24) ------------
# User decision 3 (option b): the summary asks the user to unpin by hand;
# nothing edits Explorer's Taskband records. The pin folder is a sandbox
# folder with the real folder's tail (Test-IsTaskbarPinDir looks at the tail).

TASKBAR_TAIL = Path("Microsoft", "Internet Explorer", "Quick Launch", "User Pinned", "TaskBar")


def _pin_dir(sb):
    pins = sb.appdata / TASKBAR_TAIL
    pins.mkdir(parents=True, exist_ok=True)
    return pins


def _with_pins(sb, pins):
    return {"ShortcutDirs": [sb.programs, sb.desktop, pins]}


def _gui_target(sb):
    return sb.root / "venv_gui" / "Scripts" / "pythonw.exe"


def test_real_run_with_a_pinned_scribby_reports_the_pin(sb):
    pins = _pin_dir(sb)
    make_shortcut(sb, pins / "Scribby.lnk", _gui_target(sb), f'"{sb.root}\\gui_pyside\\main.py"')
    r = run_uninstall(sb, "-FromUninstaller", overrides=_with_pins(sb, pins))
    assert r.returncode == 0, _out(r)
    assert not (pins / "Scribby.lnk").exists()  # removed as before
    assert _tagged(r.stdout, "LEFT") == ["pin||0"], r.stdout
    lines = r.stdout.splitlines()
    assert lines.index("[LEFT] pin||0") < lines.index("[RESULT] 0")


def test_real_run_without_a_pin_reports_no_pin(sb):
    pins = _pin_dir(sb)  # the folder exists, no Scribby pin in it
    make_shortcut(sb, pins / "Other.lnk", "C:\\Other\\app.exe")
    r = run_uninstall(sb, "-FromUninstaller", overrides=_with_pins(sb, pins))
    assert r.returncode == 0, _out(r)
    assert "[LEFT] pin" not in r.stdout
    assert (pins / "Other.lnk").is_file()


def test_scribby_lnk_outside_the_pin_folder_is_no_pin(sb):
    # fake_install made Start menu and desktop Scribby.lnk: not pins.
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert "[LEFT] pin" not in r.stdout


def test_other_pin_into_the_scribby_folder_is_reported_but_not_deleted(sb):
    # A pin with another name that starts something inside the Scribby folder
    # (e.g. made from the running window): reported, never deleted (only
    # Scribby.lnk is Scribby's own name; uninstall semantics unchanged).
    pins = _pin_dir(sb)
    make_shortcut(sb, pins / "pythonw.lnk", _gui_target(sb))
    r = run_uninstall(sb, "-FromUninstaller", overrides=_with_pins(sb, pins))
    assert r.returncode == 0, _out(r)
    assert _tagged(r.stdout, "LEFT") == ["pin||0"], r.stdout
    assert (pins / "pythonw.lnk").is_file()


def test_dry_run_prints_no_pin_line(sb):
    pins = _pin_dir(sb)
    make_shortcut(sb, pins / "Scribby.lnk", _gui_target(sb), f'"{sb.root}\\gui_pyside\\main.py"')
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller", overrides=_with_pins(sb, pins))
    assert r.returncode == 0, _out(r)
    assert "[LEFT]" not in r.stdout
    assert (pins / "Scribby.lnk").is_file()


def test_console_summary_tells_to_unpin(sb):
    pins = _pin_dir(sb)
    make_shortcut(sb, pins / "Scribby.lnk", _gui_target(sb), f'"{sb.root}\\gui_pyside\\main.py"')
    r = run_uninstall(sb, "-Yes", overrides=_with_pins(sb, pins))
    assert r.returncode == 0, _out(r)
    assert "[LEFT]" not in r.stdout  # machine lines only for the windowed uninstaller
    assert "  The Scribby icon pinned to the taskbar: right-click it and choose Unpin from taskbar." in r.stdout


def test_console_summary_without_a_pin_has_no_unpin_line(sb):
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert "Unpin from taskbar" not in r.stdout


def test_iss_pin_left_reaches_the_done_screen(iss):
    code = _section(iss, "Code")
    parse = _routine(code, "ParseResult")
    assert "PinLeft := False;" in parse
    assert re.search(r"else if FieldOf\(P, 0\) = 'pin' then\s+PinLeft := True;", parse), parse
    done = _routine(code, "ShowDoneScreen")
    assert re.search(r"if PinLeft then\s+Body := Body \+ #13#10 \+ '• ' \+ CustomMessage\('UnLeftPin'\);", done), done
    # Inside the "Left on purpose" list, before the log line is added.
    assert done.index("CustomMessage('UnLeftHead')") < done.index("UnLeftPin") < done.index("WithLog(Body)")


def test_iss_unpin_texts_in_en_and_ru(iss):
    messages = _messages(iss)
    assert messages[("en", "UnLeftPin")] == (
        "Scribby is still pinned to the taskbar: right-click its icon and choose Unpin from taskbar.")
    assert messages[("ru", "UnLeftPin")] == (
        "Значок Scribby остался на панели задач: щёлкните его правой кнопкой и выберите "
        "«Открепить от панели задач».")


def test_nothing_edits_explorers_taskband_records():
    # User decision 3: the Taskband blob holds the user's other pins.
    for path in (PROJECT_ROOT / "uninstall.ps1", PROJECT_ROOT / "setup.ps1"):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if "taskband" in line.lower():
                assert line.lstrip().startswith("#"), line  # only in comments
    for line in ISS.read_text(encoding="utf-8-sig").splitlines():
        if "taskband" in line.lower():
            assert not re.search(r"\bReg\w*\(|^Root:", line.strip()), line
