"""End-to-end runs of uninstall.ps1: plan screen, answers, process check,
deletion outside and inside the program folder, the git question, summary.

Every run is a COPY of the script inside a sandbox under tmp_path (see
uninstall_harness.py); the project's own uninstall.ps1 is never executed.
Helper processes a test starts are killed by that test (finally); the
script itself never kills anything.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time

import pytest

from uninstall_harness import (
    FAKE_APPDATA_FILES, FAKE_CHUNK_DIR, FAKE_INSTALLER_LOG, FAKE_LIVE_FILES, FAKE_MODEL, FAKE_PYTHON_FILES,
    FAKE_SETUP_LOG, POWERSHELL, PROJECT_ROOT, PYTHON_MARKER, call_ps, fake_install, make_junction,
    make_sandbox, make_shortcut, ps_quote, registry_values, run_uninstall, run_uninstall_in_console,
    snapshot, write_private_python, write_root_markers,
)

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]

PING = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "PING.EXE")


@pytest.fixture
def sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    fake_install(sandbox)
    return sandbox


@pytest.fixture
def git_sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    fake_install(sandbox, git="dir")
    return sandbox


def _out(result):
    return result.stdout + result.stderr


def _dest(sb):
    return sb.documents / "Scribby Live transcripts"


def _start(args, **kwargs):
    return subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, **kwargs)


def _stop(proc):
    proc.kill()
    proc.wait(timeout=30)


def _hold_open(sb, path):
    """A helper powershell that holds `path` open with FileShare.None until killed."""
    proc = subprocess.Popen(
        POWERSHELL + ["-Command",
                      f"$f = [IO.File]::Open({ps_quote(path)}, 'Open', 'Read', 'None'); "
                      "[Console]::Out.WriteLine('ready'); [Console]::Out.Flush(); Start-Sleep 120"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        cwd=str(sb.base), text=True)
    assert proc.stdout.readline().strip() == "ready"
    return proc


KEPT_HEADING = "Not deleted (Scribby couldn't confirm it created them):"


def _kept_block(stdout):
    lines = stdout.splitlines()
    if KEPT_HEADING not in lines:
        return []
    start = lines.index(KEPT_HEADING) + 1
    block = []
    for line in lines[start:]:
        if not line.startswith("  "):
            break
        block.append(line.strip())
    return block


# ---------------------------------------------------------------------------
# Task 5: plan, first screen, -DryRun, cancel, process check
# ---------------------------------------------------------------------------

def test_dry_run_changes_nothing(sb):  # spec case 9
    before = snapshot(sb.base)
    r = run_uninstall(sb, "-DryRun")
    assert r.returncode == 0, _out(r)
    assert snapshot(sb.base) == before
    assert "Scribby uninstaller" in r.stdout and "Type yes" not in r.stdout


@pytest.mark.parametrize("stdin", ["no\n", "\n", None, "yes please\n", "y\n"])
def test_non_yes_answer_cancels(sb, stdin):  # spec case 9
    before = snapshot(sb.base)
    r = run_uninstall(sb, stdin=stdin)
    assert r.returncode == 1, _out(r)
    assert "Cancelled. Nothing was deleted." in r.stdout
    assert snapshot(sb.base) == before


def test_screen_lists_sizes_and_destination(sb):
    r = run_uninstall(sb, "-DryRun")
    out = r.stdout
    assert r.returncode == 0, _out(r)
    assert f"  Scribby program files and Python environments  {sb.root}  " in out
    assert "(Scribby's own files are removed even if you edited them.)" in out
    assert "summary templates, voice profiles      %APPDATA%\\Scribby  " in out
    assert re.search(r"Temporary files and setup logs +%TEMP%   \d+ KB", out)
    assert str(sb.programs / "Scribby.lnk") in out and str(sb.desktop / "Scribby.lnk") in out
    assert "Windows records that name the Scribby folder" in out
    assert re.search(r"shared Hugging Face cache \(\d+\.\d GB\)\.", out)
    assert re.search(r"  Systran/faster-whisper-tiny  \d+ KB", out)
    assert "Live recordings and transcripts in %TEMP%\\Scribby will be moved to:" in out
    assert f"  {_dest(sb)}" in out
    assert "Python environments and caches" not in out


def test_screen_checkout_variant(git_sb):
    r = run_uninstall(git_sb, "-DryRun")
    assert r.returncode == 0, _out(r)
    assert f"  Python environments and caches           {git_sb.root}  " in r.stdout
    assert "you will be asked" in r.stdout and "about them separately after this." in r.stdout
    assert "Scribby program files" not in r.stdout


def test_screen_leaves_out_empty_lines(tmp_path):
    sb = make_sandbox(tmp_path)
    write_root_markers(sb.root)
    (sb.root / "uninstall-manifest.txt").write_text("setup.ps1\n", encoding="ascii")
    r = run_uninstall(sb, "-DryRun")
    assert r.returncode == 0, _out(r)
    for absent in ("%APPDATA%", "Temporary files", "Shortcuts", "Windows records",
                   "Hugging Face cache", "will be moved to"):
        assert absent not in r.stdout, absent
    assert "Your transcripts and exports in other folders are not touched." in r.stdout


def test_running_venv_python_blocks(sb):  # spec case 8
    fake = sb.root / "venv_gui" / "Scripts" / "python.exe"
    shutil.copyfile(PING, fake)
    proc = _start([str(fake), "-n", "60", "127.0.0.1"])
    try:
        before = snapshot(sb.base)
        r = run_uninstall(sb, "-Yes")
        assert r.returncode == 2, _out(r)
        assert f"Scribby is still running (process python.exe, PID {proc.pid})." in r.stdout
        assert "Close Scribby and run the uninstaller again. Nothing was deleted." in r.stdout
        assert snapshot(sb.base) == before
    finally:
        _stop(proc)


def test_python_running_a_root_script_blocks(sb):
    sleeper = sb.root / "gui_pyside" / "sleeper.py"
    sleeper.write_text("import time\ntime.sleep(60)\n", encoding="ascii")
    # The base interpreter: a venv launcher would leave its child running on kill.
    proc = _start([getattr(sys, "_base_executable", sys.executable), str(sleeper)])
    try:
        before = snapshot(sb.base)
        r = run_uninstall(sb, "-Yes")
        assert r.returncode == 2, _out(r)
        assert "Scribby is still running" in r.stdout
        assert snapshot(sb.base) == before
    finally:
        _stop(proc)


def test_non_python_with_root_in_cmdline_does_not_block(sb):
    proc = _start([POWERSHELL[0], "-NoProfile", "-Command", f"Start-Sleep 60 # {sb.root}\\x.py"])
    try:
        r = run_uninstall(sb, "-DryRun")
        assert r.returncode == 0, _out(r)
    finally:
        _stop(proc)


@pytest.mark.parametrize("args", [["-Bogus"], ["-DryRun:maybe"], ["extra"], ["-GitAnswer"],
                                  ["-ProgramRoot", "C:\\x"]])
def test_bad_parameters_exit_3_not_1(sb, args):  # coordinator decision 1
    before = snapshot(sb.base)
    r = run_uninstall(sb, "-Yes", *args)
    assert r.returncode == 3, _out(r)
    assert "Refusing to uninstall:" in r.stdout
    assert snapshot(sb.base) == before


def test_unexpected_error_before_deleting_exits_3(sb):  # coordinator decision 1
    sb.registry_json.write_text("{ not json", encoding="ascii")
    before = snapshot(sb.base)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 3, _out(r)
    assert "Refusing to uninstall: unexpected error:" in r.stdout and "Nothing was deleted." in r.stdout
    assert len([l for l in r.stdout.splitlines() if "unexpected error" in l]) == 1
    assert snapshot(sb.base) == before


def test_unexpected_error_after_deleting_started_exits_4(sb):  # coordinator decision 1
    snippet = ("function Invoke-Uninstall { $script:DeletionStarted = $true; throw 'boom' }; "
               "Invoke-UninstallSafely 6>$null")
    assert call_ps(sb, snippet) == 4
    snippet = "function Invoke-Uninstall { throw 'boom' }; Invoke-UninstallSafely 6>$null"
    assert call_ps(sb, snippet) == 3


# ---------------------------------------------------------------------------
# Task 6: everything outside the program folder
# ---------------------------------------------------------------------------

def test_live_files_moved_with_collision(sb):  # spec case 4
    dest = _dest(sb)
    dest.mkdir(parents=True)
    (dest / "live_recording_x.wav").write_bytes(b"older")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert (dest / "live_recording_x.wav").read_bytes() == b"older"
    assert (dest / "live_recording_x (2).wav").read_bytes() == b"live_recording_x.wav"
    assert (dest / FAKE_LIVE_FILES[1]).is_file()
    assert not (sb.temp / "Scribby").exists()
    assert f"Moved 2 Live files to {dest}" in r.stdout


def test_live_fallback_when_documents_inside_root(sb):
    r = run_uninstall(sb, "-Yes", overrides={"DocumentsRoot": sb.root / "Documents"})
    assert r.returncode == 0, _out(r)
    fallback = sb.userprofile / "Scribby-saved" / "Live transcripts"
    assert sorted(p.name for p in fallback.iterdir()) == sorted(FAKE_LIVE_FILES)
    assert not (sb.temp / "Scribby").exists() and not sb.root.exists()


def test_live_both_destinations_bad_keeps_temp_scribby(sb):
    # Documents inside the program folder, the user profile inside %TEMP%\Scribby.
    overrides = {"DocumentsRoot": sb.root / "Documents", "UserProfileRoot": sb.temp / "Scribby"}
    r = run_uninstall(sb, "-Yes", overrides=overrides)
    live = sb.temp / "Scribby" / "live_recordings"
    assert sorted(p.name for p in live.iterdir()) == sorted(FAKE_LIVE_FILES)
    assert "will be moved to" not in r.stdout and "Moved " not in r.stdout
    # User decision (b) 2026-11-27: the files were not saved, so this is a
    # partial result (exit 4, decision (a) first line), with the folder named.
    assert r.returncode == 4, _out(r)
    lines = r.stdout.splitlines()
    assert "Scribby was only partly removed." in lines
    assert "Scribby has been removed." not in r.stdout
    assert (f"Live recordings and transcripts were not moved: no safe folder was found "
            f"for them. They are still in {live}") in lines
    # Scribby created them, and they are not "in use": neither list names them.
    assert str(live) not in "\n".join(_kept_block(r.stdout))
    assert not [l for l in lines if l.startswith("Could not delete")]
    # User decision (d) 2026-11-27: the next step, on its own line right after
    # the folder, so the path stays copyable.
    at = lines.index(f"Live recordings and transcripts were not moved: no safe folder was found "
                     f"for them. They are still in {live}")
    assert lines[at + 1] == "Move them yourself, then run the uninstaller again."
    # The uninstaller stays for that second run.
    assert (sb.root / "uninstall.ps1").is_file() and (sb.root / "Uninstall Scribby.lnk").is_file()

    # The user does as told; the second run finishes the job.
    saved = sb.base / "saved by hand"
    saved.mkdir()
    for f in live.iterdir():
        shutil.move(str(f), str(saved / f.name))
    r2 = run_uninstall(sb, "-Yes", overrides=overrides)
    assert r2.returncode == 0, _out(r2)
    assert "Scribby has been removed." in r2.stdout.splitlines()
    assert "partly" not in r2.stdout and "not moved" not in r2.stdout
    assert not sb.root.exists() and not (sb.temp / "Scribby").exists()
    assert sorted(p.name for p in saved.iterdir()) == sorted(FAKE_LIVE_FILES)


def test_screen_warns_when_live_files_cannot_be_moved(sb):
    # User decision (e) 2026-11-27: the first screen says so before the
    # question, also in -DryRun; nothing else on the screen changes.
    overrides = {"DocumentsRoot": sb.root / "Documents", "UserProfileRoot": sb.temp / "Scribby"}
    live = sb.temp / "Scribby" / "live_recordings"
    r = run_uninstall(sb, "-DryRun", overrides=overrides)
    assert r.returncode == 0, _out(r)
    lines = r.stdout.splitlines()
    at = lines.index("Live recordings and transcripts will not be moved: no safe folder was found for them. They are in:")
    assert lines[at + 1] == f"  {live}"
    assert lines[at + 2] == "To move them yourself first, cancel now."
    assert lines[at + 3] == "Your transcripts and exports in other folders are not touched."
    assert "will be moved to:" not in r.stdout
    r = run_uninstall(sb, stdin="no\n", overrides=overrides)
    assert r.returncode == 1 and "Cancelled. Nothing was deleted." in r.stdout
    assert "They are in:" in r.stdout
    assert sorted(p.name for p in live.iterdir()) == sorted(FAKE_LIVE_FILES)


def test_live_move_failure_keeps_temp_scribby(sb):  # Review Focus 4
    live = sb.temp / "Scribby" / "live_recordings"
    for name in ("a_live.wav", "b_live.wav", "c_live.wav"):
        (live / name).write_bytes(name.encode("ascii"))
    holder = _hold_open(sb, live / "b_live.wav")
    try:
        r = run_uninstall(sb, "-Yes")
    finally:
        _stop(holder)
    assert r.returncode == 4, _out(r)
    assert (_dest(sb) / "a_live.wav").is_file()
    assert sorted(p.name for p in live.iterdir()) == sorted(["b_live.wav", "c_live.wav", *FAKE_LIVE_FILES])
    assert f"Moved 1 Live files to {_dest(sb)}" in r.stdout
    lines = r.stdout.splitlines()
    assert "  a_live.wav" in lines
    # Review S1 2026-11-27: a failed move is reported as not moved, with the
    # folder and the next step; it is not blamed on a program.
    at = lines.index(f"The other Live recordings and transcripts could not be moved. They are still in {live}")
    assert lines[at + 1] == "Move them yourself, then run the uninstaller again."
    assert "Could not delete" not in r.stdout and "no safe folder" not in r.stdout
    # The rest of the uninstall still ran, but the kit for a second run stayed.
    assert not (sb.root / "venv312").exists()
    assert (sb.root / "uninstall.ps1").is_file() and (sb.root / "setup.ps1").is_file()
    r2 = run_uninstall(sb, "-Yes")  # now nothing holds the file
    assert r2.returncode == 0, _out(r2)
    assert not (sb.temp / "Scribby").exists() and not sb.root.exists()


def _fallback(sb):
    return sb.userprofile / "Scribby-saved" / "Live transcripts"


@pytest.mark.parametrize("in_the_way", ["file at destination", "file above destination"])
def test_live_destination_blocked_by_a_file_uses_the_fallback(tmp_path, in_the_way):  # review S1
    sb = make_sandbox(tmp_path)
    if in_the_way == "file above destination":
        documents = sb.userprofile / "Docs"
        documents.write_text("a file, not a folder")
    else:
        documents = sb.documents
        (documents / "Scribby Live transcripts").write_text("x")
    fake_install(sb)
    r = run_uninstall(sb, "-Yes", overrides={"DocumentsRoot": documents})
    assert r.returncode == 0, _out(r)
    lines = r.stdout.splitlines()
    assert lines[lines.index("Live recordings and transcripts in %TEMP%\\Scribby will be moved to:") + 1] \
        == f"  {_fallback(sb)}"
    assert sorted(p.name for p in _fallback(sb).iterdir()) == sorted(FAKE_LIVE_FILES)
    assert "Scribby has been removed." in lines


def test_live_destination_junction_is_refused(sb):  # review S2
    # A junction into the model folder the uninstaller deletes: the files
    # would be moved there and deleted with it. (A junction above the
    # destination is a rules test: the sandbox guard refuses a linked root.)
    make_junction(_dest(sb), sb.hub / FAKE_MODEL / "snapshots")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert sorted(p.name for p in _fallback(sb).iterdir()) == sorted(FAKE_LIVE_FILES)
    assert f"Moved 2 Live files to {_fallback(sb)}" in r.stdout
    assert not (sb.hub / FAKE_MODEL).exists()


def test_unknown_outside_files_kept_and_listed(sb):  # spec case 2
    appdata = sb.appdata / "Scribby"
    (appdata / "notes.txt").write_text("mine")
    (appdata / "glossaries" / "sub").mkdir()
    (appdata / "glossaries" / "sub" / "deep.json").write_text("{}")
    (appdata / "mystuff").mkdir()
    for i in range(3):
        (appdata / "mystuff" / f"{i}.txt").write_text("x")
    (sb.temp / "Scribby" / "other.txt").write_text("mine")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    for rel in FAKE_APPDATA_FILES:
        assert not (appdata / rel).exists(), rel
    assert not (appdata / "pii_patterns").exists()
    assert (appdata / "notes.txt").is_file() and (appdata / "glossaries" / "sub" / "deep.json").is_file()
    assert (sb.temp / "Scribby" / "other.txt").is_file()
    kept = _kept_block(r.stdout)
    assert str(appdata / "notes.txt") in kept
    assert f"{appdata / 'glossaries' / 'sub'}\\ (1 files)" in kept
    assert f"{appdata / 'mystuff'}\\ (3 files)" in kept
    assert str(sb.temp / "Scribby" / "other.txt") in kept


def test_chunk_dir_with_foreign_file_kept(sb):  # spec case 5
    foreign = sb.temp / "scribby_live_chunks_zz"
    foreign.mkdir()
    (foreign / "chunk_1.wav").write_bytes(b"RIFF")
    (foreign / "notes.txt").write_text("mine")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not (sb.temp / FAKE_CHUNK_DIR).exists() and not (sb.temp / FAKE_SETUP_LOG).exists()
    assert (foreign / "notes.txt").is_file() and (foreign / "chunk_1.wav").is_file()
    assert f"{foreign}\\ (2 files)" in _kept_block(r.stdout)


def test_foreign_cache_entries_kept(sb):  # spec case 6
    hub = sb.hub
    (hub / "models--other--x" / "snapshots").mkdir(parents=True)
    (hub / "models--other--x" / "snapshots" / "f").write_text("x")
    (hub / "xet").mkdir()
    (hub / "xet" / "f").write_text("x")
    (hub / "token").write_text("not a real token")
    (hub / "stored_tokens").write_text("[]")
    (hub / "snapshots" / "abc").mkdir(parents=True)
    (hub / "snapshots" / "abc" / "f").write_text("x")
    (hub / ".locks" / "models--other--x").mkdir()
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not (hub / FAKE_MODEL).exists() and not (hub / ".locks" / FAKE_MODEL).exists()
    for rel in ("models--other--x/snapshots/f", "xet/f", "token", "stored_tokens", "snapshots/abc/f"):
        assert (hub / rel).is_file(), rel
    assert (hub / ".locks" / "models--other--x").is_dir()


def test_models_junction_target_survives(sb):  # spec case 3
    sentinel = sb.base / "sentinel"
    sentinel.mkdir()
    (sentinel / "keep.bin").write_text("keep")
    link = sb.hub / "models--Systran--faster-whisper-small"
    make_junction(link, sentinel)
    inner_sentinel = sb.base / "sentinel2"
    inner_sentinel.mkdir()
    (inner_sentinel / "keep.bin").write_text("keep")
    make_junction(sb.hub / FAKE_MODEL / "snapshots" / "linked", inner_sentinel)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert os.path.isjunction(link) and (sentinel / "keep.bin").read_text() == "keep"
    assert not (sb.hub / FAKE_MODEL).exists() and (inner_sentinel / "keep.bin").read_text() == "keep"
    assert str(link) in _kept_block(r.stdout)


def test_foreign_shortcut_kept(sb):  # spec case 7
    other = sb.base / "Other" / "app.exe"
    other.parent.mkdir()
    other.write_bytes(b"")
    make_shortcut(sb, sb.desktop / "Scribby.lnk", other)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not (sb.programs / "Scribby.lnk").exists()
    assert (sb.desktop / "Scribby.lnk").is_file()
    assert str(sb.desktop / "Scribby.lnk") in _kept_block(r.stdout)


def test_registry_json_filtered(sb):  # spec case 13
    values = registry_values(sb)
    values["Store"].append(f"{str(sb.root).upper()}\\VENV_GUI\\Scripts\\pythonw.exe")
    sb.registry_json.write_text(json.dumps(values), encoding="utf-8")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert json.loads(sb.registry_json.read_text(encoding="utf-8")) == {
        "MuiCache": ["C:\\Other\\app.exe.FriendlyAppName"],
        "Store": [f"{sb.root}2\\venv312\\Scripts\\python.exe"],
    }


def test_registry_code_unreachable_in_test_mode():
    text = (PROJECT_ROOT / "uninstall.ps1").read_text(encoding="ascii")
    rest = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    registry = re.compile(r"(?i)HKCU:|HKEY_|Registry::|\bRegistry\]::|\bRemove-ItemProperty\b|\.DeleteValue\s*\("
                          r"|\.DeleteSubKey(Tree)?\s*\(|\bRemove-Item\b[^\n]*HKCU")
    # The only two functions that touch the registry; each leaves through
    # its test-mode branch before the first registry call.
    for name, leaves in (("Remove-RegistryValues", "return $found.ToArray()"),
                         ("Remove-UninstallEntry", "return $true")):
        start = rest.index(f"function {name}")
        end = rest.index("\nfunction ", start + 1)
        body, rest = rest[start:end], rest[:start] + rest[end:]
        test_branch = body.index("if ($Roots.TestMode)")
        first_registry = registry.search(body).start()
        assert test_branch < first_registry, name
        assert leaves in body[test_branch:first_registry], name
    assert registry.findall(rest) == []


# ---------------------------------------------------------------------------
# Task 7: the program folder, the git question, the summary
# ---------------------------------------------------------------------------

def test_full_install_without_git_removes_root(sb):  # spec case 1
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()
    assert not (sb.appdata / "Scribby").exists() and not (sb.temp / "Scribby").exists()
    assert not (sb.temp / FAKE_CHUNK_DIR).exists() and not (sb.temp / FAKE_SETUP_LOG).exists()
    assert not (sb.hub / FAKE_MODEL).exists()
    assert not (sb.programs / "Scribby.lnk").exists() and not (sb.desktop / "Scribby.lnk").exists()
    assert "Scribby has been removed." in r.stdout and "Left on purpose:" in r.stdout
    assert KEPT_HEADING not in r.stdout and "Could not delete" not in r.stdout
    assert "Press Enter to close." not in r.stdout


@pytest.mark.parametrize("answer", ["yes\n", "  YES \n"])
def test_typed_yes_proceeds(sb, answer):
    r = run_uninstall(sb, stdin=answer)
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()
    assert "Press Enter to close." not in r.stdout  # input is redirected


def test_unknown_files_in_root_kept(sb):  # spec case 2
    (sb.root / "notes.txt").write_text("mine")
    (sb.root / "gui_pyside" / "my.py").write_text("mine")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert (sb.root / "notes.txt").is_file() and (sb.root / "gui_pyside" / "my.py").is_file()
    for rel in ("setup.ps1", "README.md", "gui_pyside/main.py", "gui_pyside/workers.py", "uninstall.ps1",
                "venv312", "venv_gui", "__pycache__", "gui_pyside/__pycache__", ".pytest_cache",
                "Uninstall Scribby.lnk", "Transcribe (drag audio here).lnk"):
        assert not (sb.root / rel).exists(), rel
    kept = _kept_block(r.stdout)
    assert str(sb.root / "notes.txt") in kept and str(sb.root / "gui_pyside" / "my.py") in kept


def test_big_unknown_folder_listed_once(sb):  # Review Focus 5
    audio = sb.root / "MyAudio"
    (audio / "sub").mkdir(parents=True)
    for i in range(499):
        (audio / f"{i}.wav").write_bytes(b"")
    (audio / "sub" / "x.wav").write_bytes(b"")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert r.stdout.count("MyAudio") == 1
    assert f"{audio}\\ (500 files)" in _kept_block(r.stdout)
    assert len(list(audio.iterdir())) == 500


def test_junction_in_venv_target_survives(sb):  # spec case 3
    sentinel = sb.base / "sentinel"
    sentinel.mkdir()
    (sentinel / "keep.txt").write_text("keep")
    make_junction(sb.root / "venv312" / "Lib" / "linked", sentinel)
    other = sb.base / "other_env"
    (other / "Scripts").mkdir(parents=True)
    (other / "pyvenv.cfg").write_text("home = x\n")
    shutil.rmtree(sb.root / "venv_gui")
    make_junction(sb.root / "venv_gui", other)
    r = run_uninstall(sb, "-Yes")
    assert not (sb.root / "venv312").exists()
    assert (sentinel / "keep.txt").read_text() == "keep"
    assert os.path.isjunction(sb.root / "venv_gui") and (other / "pyvenv.cfg").is_file()
    assert str(sb.root / "venv_gui") in _kept_block(r.stdout)
    assert r.returncode == 0, _out(r)


def test_venv_without_pyvenv_cfg_kept(sb):
    (sb.root / "venv_gui" / "pyvenv.cfg").unlink()
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert (sb.root / "venv_gui" / "Scripts" / "python.exe").is_file()
    assert not (sb.root / "venv312").exists()
    assert f"{sb.root / 'venv_gui'}\\ (2 files)" in _kept_block(r.stdout)


def test_rerun_and_partial_install(tmp_path, git_sb):  # spec case 10
    for _ in range(2):  # git checkout, source kept: a second run has nothing left to do
        r = run_uninstall(git_sb, "-Yes")
        assert r.returncode == 0, _out(r)
        assert (git_sb.root / "uninstall.ps1").is_file()
    partial = make_sandbox(tmp_path / "partial")
    write_root_markers(partial.root)
    (partial.root / "uninstall-manifest.txt").write_text(
        "gui_pyside/main.py\nscribby_version.py\nsetup.ps1\nuninstall-manifest.txt\nuninstall.ps1\n")
    (partial.root / "venv312").mkdir()
    (partial.root / "venv312" / "pyvenv.cfg").write_text("home = x\n")
    r = run_uninstall(partial, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not partial.root.exists()


def test_failure_keeps_the_uninstaller_for_a_second_run(sb):
    held = sb.root / "venv312" / "Lib" / "site-packages" / "mod.py"
    holder = _hold_open(sb, held)
    try:
        r = run_uninstall(sb, "-Yes")
    finally:
        _stop(holder)
    assert r.returncode == 4, _out(r)
    # User decision (a) 2026-11-27: exit 4 never claims a full removal.
    assert "Scribby was only partly removed." in r.stdout.splitlines()
    assert "Scribby has been removed." not in r.stdout
    failed = [l for l in r.stdout.splitlines() if l.startswith("Could not delete")]
    assert len(failed) == 1 and str(sb.root / "venv312") in failed[0]
    assert "mod.py" not in failed[0]  # collapsed to the top folder that could not go
    assert not (sb.root / "venv_gui").exists() and not (sb.root / "README.md").exists()
    for rel in ("uninstall.ps1", "uninstall-manifest.txt", "setup.ps1", "scribby_version.py",
                "gui_pyside/main.py", "Uninstall Scribby.lnk"):
        assert (sb.root / rel).is_file(), rel
    r2 = run_uninstall(sb, "-Yes")
    assert r2.returncode == 0, _out(r2)
    assert "Scribby has been removed." in r2.stdout.splitlines()
    assert "partly" not in r2.stdout
    assert not sb.root.exists()


@pytest.mark.parametrize("how", [("-Yes", "-GitAnswer", "no"), ("-Yes",)])
def test_git_dir_answer_no_and_yes_flag(git_sb, how):  # spec case 11a
    r = run_uninstall(git_sb, *how)
    assert r.returncode == 0, _out(r)
    assert (git_sb.root / ".git" / "HEAD").is_file() and (git_sb.root / "setup.ps1").exists()
    assert (git_sb.root / "uninstall.ps1").is_file() and (git_sb.root / "README.md").is_file()
    assert not (git_sb.root / "venv312").exists() and not (git_sb.root / "__pycache__").exists()
    assert not (git_sb.root / "Uninstall Scribby.lnk").exists()
    assert r.stdout.count(f"Its source code and git history were kept in {git_sb.root}.") == 1
    assert "Scribby has been removed." not in r.stdout
    if "-GitAnswer" not in how:
        assert "This folder is a git checkout" not in r.stdout  # -Yes never answers it


@pytest.mark.parametrize("stdin", ["yes\nno\n", "yes\n"])
def test_git_question_typed_no_or_nothing_keeps_source(git_sb, stdin):
    r = run_uninstall(git_sb, stdin=stdin)
    assert r.returncode == 0, _out(r)
    assert "This folder is a git checkout. Delete Scribby's source code and git history too?" in r.stdout
    assert (git_sb.root / ".git" / "HEAD").is_file() and (git_sb.root / "setup.ps1").is_file()


def test_git_dir_answer_yes(git_sb):  # spec case 11b
    objects = git_sb.root / ".git" / "objects" / "ab"
    objects.mkdir(parents=True)
    obj = objects / "cdef"
    obj.write_bytes(b"blob")
    os.chmod(obj, stat.S_IREAD)
    subprocess.run(["attrib", "+R", str(objects)], check=True, capture_output=True)
    (git_sb.root / "notes.txt").write_text("mine")
    r = run_uninstall(git_sb, stdin="yes\nyes\n")
    assert r.returncode == 0, _out(r)
    assert not (git_sb.root / ".git").exists() and not (git_sb.root / "setup.ps1").exists()
    assert not (git_sb.root / "uninstall.ps1").exists()
    assert (git_sb.root / "notes.txt").read_text() == "mine"
    assert "Scribby has been removed." in r.stdout


def test_git_file_only_file_removed(tmp_path):  # spec case 11c
    sb = make_sandbox(tmp_path)
    fake_install(sb, shortcuts=False)
    main_git = sb.base / "main" / ".git" / "worktrees" / "x"
    main_git.mkdir(parents=True)
    (main_git / "HEAD").write_text("ref\n")
    (sb.root / ".git").write_text(f"gitdir: {main_git}\n")
    r = run_uninstall(sb, "-Yes", "-GitAnswer", "yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()
    assert (main_git / "HEAD").read_text() == "ref\n"
    assert 'This was a git worktree: run "git worktree prune" in the main repository.' in r.stdout


def test_cwd_inside_root_reports_could_not_delete(sb):  # Review Focus 1
    proc = _start([PING, "-n", "60", "127.0.0.1"], cwd=str(sb.root / "gui_pyside"))
    try:
        time.sleep(0.5)
        r = run_uninstall(sb, "-Yes")
    finally:
        _stop(proc)
    assert r.returncode == 4, _out(r)
    failed = [l for l in r.stdout.splitlines() if l.startswith("Could not delete (in use or access denied):")]
    assert len(failed) == 1 and str(sb.root / "gui_pyside") in failed[0]
    assert not (sb.appdata / "Scribby").exists() and not (sb.root / "venv312").exists()
    assert sb.root.exists()


@pytest.mark.parametrize("name", ["Scr [1] ibby", "O'Brien $x", "\u0418\u0432\u0430\u043d Scribby"])
def test_unusual_root_names(tmp_path, name):  # Review Focus 3
    sb = make_sandbox(tmp_path, root_name=name)
    fake_install(sb)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()
    assert not (sb.programs / "Scribby.lnk").exists()
    assert json.loads(sb.registry_json.read_text(encoding="utf-8"))["MuiCache"] == \
        ["C:\\Other\\app.exe.FriendlyAppName"]


def test_forbidden_root_exit_3_end_to_end(sb):  # spec case 12
    write_root_markers(sb.userprofile)
    before = snapshot(sb.base)
    r = run_uninstall(sb, "-Yes", overrides={"ProgramRoot": sb.userprofile})
    assert r.returncode == 3, _out(r)
    assert snapshot(sb.base) == before


# ---------------------------------------------------------------------------
# Installer task 12: the private python\, the Installed apps entry, the
# installer log
# ---------------------------------------------------------------------------

ENTRY_LINE = "  The Scribby entry in Settings > Apps > Installed apps"


def _registry(sb):
    return json.loads(sb.registry_json.read_text(encoding="utf-8"))


def test_python_dir_with_marker_is_removed(git_sb):
    # Checkout variant: the root stays, so python\ itself is what goes.
    r = run_uninstall(git_sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not (git_sb.root / "python").exists()
    assert (git_sb.root / "setup.ps1").is_file()
    assert KEPT_HEADING not in r.stdout


def test_python_dir_counts_in_the_program_size(tmp_path):
    sizes = []
    for name, with_python in (("a", False), ("b", True)):
        sb = make_sandbox(tmp_path / name)
        write_root_markers(sb.root)
        (sb.root / "uninstall-manifest.txt").write_text("setup.ps1\n", encoding="ascii")
        if with_python:
            write_private_python(sb.root / "python")
            (sb.root / "python" / "python312.dll").write_bytes(b"\0" * 5 * 1024 * 1024)
        r = run_uninstall(sb, "-DryRun")
        assert r.returncode == 0, _out(r)
        sizes.append(re.search(rf"{re.escape(str(sb.root))}  (\d+) (KB|MB)", r.stdout).groups())
    assert sizes[0][1] == "KB" and sizes[1] == ("5", "MB")


def _add_pycache(folder):
    (folder / "Lib" / "__pycache__").mkdir(parents=True, exist_ok=True)
    (folder / "Lib" / "__pycache__" / "os.cpython-312.pyc").write_bytes(b"\0" * 10)


def test_python_dir_without_marker_is_kept(sb):
    (sb.root / "python" / PYTHON_MARKER).unlink()
    _add_pycache(sb.root / "python")  # review F2: not walked, so its cache stays too
    (sb.root / "python" / "Lib" / "empty").mkdir()  # nor its empty folders
    (sb.root / "python" / "DLLs").mkdir()
    before = snapshot(sb.root / "python")
    assert "Lib\\empty" in before and "DLLs" in before
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert snapshot(sb.root / "python") == before
    assert f"{sb.root / 'python'}\\ ({len(FAKE_PYTHON_FILES) + 1} files)" in _kept_block(r.stdout)
    assert not (sb.root / "venv312").exists() and not (sb.root / "setup.ps1").exists()


def test_python_junction_is_not_followed(sb):
    outside = sb.base / "outside_python"
    write_private_python(outside)
    _add_pycache(outside)
    shutil.rmtree(sb.root / "python")
    make_junction(sb.root / "python", outside)
    before = snapshot(outside)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert os.path.isjunction(sb.root / "python")
    assert snapshot(outside) == before
    assert str(sb.root / "python") in _kept_block(r.stdout)


@pytest.mark.parametrize("shape", ["python is a file", "marker is a folder"])
def test_python_not_a_marked_folder_is_kept(sb, shape):
    python = sb.root / "python"
    if shape == "python is a file":
        shutil.rmtree(python)
        python.write_text("version=3.12.16\n", encoding="ascii")
    else:
        (python / PYTHON_MARKER).unlink()
        (python / PYTHON_MARKER).mkdir()
        (python / PYTHON_MARKER / "inside.txt").write_text("x")
        _add_pycache(python)
        (python / "Lib" / "empty").mkdir()  # the empty-folder sweep leaves it
    before = snapshot(sb.root)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert {k: v for k, v in snapshot(sb.root).items() if k.startswith("python")} == \
        {k: v for k, v in before.items() if k.startswith("python")}
    kept = _kept_block(r.stdout)
    assert str(python) in kept or any(line.startswith(f"{python}\\ (") for line in kept), kept


@pytest.mark.parametrize("entry,removed", [
    ("root", True),
    ("ROOT\\", True),
    ("root2", False),
    ("elsewhere", False),
    ("no InstallLocation", False),
    ("empty", False),
    ("number", False),
    ("list", False),
    ("not an object", False),
])
def test_uninstall_key_removed_only_for_this_root(sb, entry, removed):
    values = registry_values(sb)
    values["UninstallKey"] = {
        "number": {"InstallLocation": 5},
        "list": {"InstallLocation": [str(sb.root)]},
        "not an object": str(sb.root),
        "root": {"InstallLocation": str(sb.root)},
        "ROOT\\": {"InstallLocation": str(sb.root).upper() + "\\"},
        "root2": {"InstallLocation": f"{sb.root}2"},
        "elsewhere": {"InstallLocation": "C:\\Program Files\\Scribby"},
        "no InstallLocation": {"DisplayName": "Scribby"},
        "empty": {"InstallLocation": ""},
    }[entry]
    sb.registry_json.write_text(json.dumps(values), encoding="utf-8")
    dry = run_uninstall(sb, "-DryRun")
    assert dry.returncode == 0, _out(dry)
    assert (ENTRY_LINE in dry.stdout.splitlines()) is removed
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    after = _registry(sb)
    if removed:
        assert "UninstallKey" not in after
    else:
        assert after["UninstallKey"] == values["UninstallKey"]
    assert after["MuiCache"] == ["C:\\Other\\app.exe.FriendlyAppName"]  # python\ prefix too
    assert after["Store"] == [f"{sb.root}2\\venv312\\Scripts\\python.exe"]


def test_uninstall_key_stays_until_nothing_is_left_to_retry(sb):
    # The Installed apps entry is how a user runs the uninstaller again.
    holder = _hold_open(sb, sb.root / "venv312" / "Lib" / "site-packages" / "mod.py")
    try:
        r = run_uninstall(sb, "-Yes")
    finally:
        _stop(holder)
    assert r.returncode == 4, _out(r)
    assert _registry(sb)["UninstallKey"] == {"InstallLocation": str(sb.root)}
    r2 = run_uninstall(sb, "-Yes")
    assert r2.returncode == 0, _out(r2)
    assert "UninstallKey" not in _registry(sb) and not sb.root.exists()


def test_value_delete_failure_keeps_the_key_and_the_script(sb):  # review F1
    # A registry file that cannot be written stands for DeleteValue failing.
    os.chmod(sb.registry_json, stat.S_IREAD)
    try:
        r = run_uninstall(sb, "-Yes")
    finally:
        os.chmod(sb.registry_json, stat.S_IREAD | stat.S_IWRITE)
    assert r.returncode == 4, _out(r)
    failed = [l for l in r.stdout.splitlines() if l.startswith("Could not delete")]
    assert len(failed) == 1 and "pythonw.exe.FriendlyAppName" in failed[0], failed
    assert "CurrentVersion\\Uninstall\\Scribby" not in failed[0]  # never even tried
    assert (sb.root / "uninstall.ps1").is_file() and (sb.root / "Uninstall Scribby.lnk").is_file()
    assert _registry(sb)["UninstallKey"] == {"InstallLocation": str(sb.root)}
    r2 = run_uninstall(sb, "-Yes")
    assert r2.returncode == 0, _out(r2)
    assert _registry(sb) == {"MuiCache": ["C:\\Other\\app.exe.FriendlyAppName"],
                             "Store": [f"{sb.root}2\\venv312\\Scripts\\python.exe"]}


def test_key_goes_when_only_the_empty_root_is_left(sb):  # review F1
    # Something holds the root folder itself: everything in it, the script
    # included, is gone, so the entry would start a missing uninstaller.
    proc = _start([PING, "-n", "60", "127.0.0.1"], cwd=str(sb.root))
    try:
        time.sleep(0.5)
        r = run_uninstall(sb, "-Yes")
    finally:
        _stop(proc)
    assert r.returncode == 4, _out(r)
    assert sb.root.is_dir() and not (sb.root / "uninstall.ps1").exists()
    assert not any(sb.root.iterdir())
    assert "UninstallKey" not in _registry(sb)


def test_link_inside_python_is_unlinked_not_followed(sb):  # review F3
    outside = sb.base / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep")
    make_junction(sb.root / "python" / "Lib" / "linked", outside)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists()
    assert (outside / "keep.txt").read_text() == "keep"


def test_locked_file_in_python_keeps_marker_for_a_second_run(sb):  # review F3
    holder = _hold_open(sb, sb.root / "python" / "python312.dll")
    try:
        r = run_uninstall(sb, "-Yes")
    finally:
        _stop(holder)
    assert r.returncode == 4, _out(r)
    assert (sb.root / "python" / PYTHON_MARKER).is_file()
    assert (sb.root / "python" / "python312.dll").is_file()
    assert not (sb.root / "python" / "python.exe").exists()
    assert (sb.root / "uninstall.ps1").is_file()
    assert _registry(sb)["UninstallKey"] == {"InstallLocation": str(sb.root)}
    r2 = run_uninstall(sb, "-Yes")
    assert r2.returncode == 0, _out(r2)
    assert not sb.root.exists() and "UninstallKey" not in _registry(sb)


def test_marker_that_is_a_symlink_is_kept(sb):  # review F3
    elsewhere = sb.base / "elsewhere_marker.txt"
    elsewhere.write_text("version=3.12.16\n")
    marker = sb.root / "python" / PYTHON_MARKER
    marker.unlink()
    try:
        os.symlink(elsewhere, marker)
    except OSError as exc:  # no symlink privilege (Developer Mode off)
        pytest.skip(f"cannot create a symbolic link here: {exc}")
    before = snapshot(sb.root / "python")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert snapshot(sb.root / "python") == before and elsewhere.read_text() == "version=3.12.16\n"
    assert any(l.startswith(f"{sb.root / 'python'}\\ (") for l in _kept_block(r.stdout))


LEFTOVERS_LINE = "    (and Python files left over from an interrupted install)"


def test_interrupted_install_leftovers(sb):  # coordinator open question 1
    own = [sb.root / ".scribby-python-new-1a2b3c4d", sb.root / ".scribby-python-old-0f0f0f0f"]
    for folder in own:
        write_private_python(folder / "python", marker=False)
    outside = sb.base / "outside_leftover"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep")
    link = sb.root / ".scribby-python-old-deadbeef"
    make_junction(link, outside)
    other_names = [sb.root / ".scribby-python-new-ABCDEF12", sb.root / ".scribby-python-new-1a2b3c4",
                   sb.root / ".scribby-python-tmp-1a2b3c4d", sb.root / ".scribby-python-new-1a2b3c4d.bak"]
    for folder in other_names:
        folder.mkdir()
        (folder / "f.txt").write_text("mine")
    as_file = sb.root / ".scribby-python-new-99999999"
    as_file.write_text("mine")
    dry = run_uninstall(sb, "-DryRun")
    assert dry.returncode == 0, _out(dry)
    lines = dry.stdout.splitlines()
    program = next(i for i, l in enumerate(lines) if l.startswith("  Scribby program files and Python environments"))
    assert lines[program + 1] == LEFTOVERS_LINE
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    for folder in own:
        assert not folder.exists(), folder
    assert os.path.isjunction(link) and (outside / "keep.txt").read_text() == "keep"
    for folder in other_names:
        assert (folder / "f.txt").read_text() == "mine", folder
    assert as_file.read_text() == "mine"
    kept = _kept_block(r.stdout)
    assert str(link) in kept and str(as_file) in kept
    for folder in other_names:
        assert f"{folder}\\ (1 files)" in kept, folder


def test_no_leftovers_line_without_leftovers(git_sb):
    r = run_uninstall(git_sb, "-DryRun")
    assert r.returncode == 0, _out(r)
    assert LEFTOVERS_LINE not in r.stdout.splitlines()


@pytest.mark.parametrize("with_python", [True, False])
def test_left_on_purpose_python_line(sb, with_python):  # coordinator open question 2
    if not with_python:
        shutil.rmtree(sb.root / "python")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    lines = r.stdout.splitlines()
    short = "  pip's download cache and the NVIDIA driver's cache: shared with other programs."
    full = "  Python 3.12, pip's download cache and the NVIDIA driver's cache: shared with other programs."
    assert (short in lines, full in lines) == ((True, False) if with_python else (False, True))


def test_installer_log_is_a_temp_file(sb):
    other = sb.temp / "scribby-installer-notes.txt"
    other.write_text("mine")
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not (sb.temp / FAKE_INSTALLER_LOG).exists()
    assert other.read_text() == "mine"


def test_installer_log_alone_shows_the_temp_line(tmp_path):
    sb = make_sandbox(tmp_path)
    write_root_markers(sb.root)
    (sb.root / "uninstall-manifest.txt").write_text("setup.ps1\n", encoding="ascii")
    (sb.temp / FAKE_INSTALLER_LOG).write_text("log\n", encoding="ascii")
    r = run_uninstall(sb, "-DryRun")
    assert r.returncode == 0, _out(r)
    assert re.search(r"Temporary files and setup logs +%TEMP%   \d+ KB", r.stdout)
    assert ENTRY_LINE not in r.stdout


def test_installed_copy_with_cyrillic_and_space_root(tmp_path):
    sb = make_sandbox(tmp_path, root_name="\u0418\u0432\u0430\u043d Scribby")
    fake_install(sb)
    dry = run_uninstall(sb, "-DryRun")
    assert dry.returncode == 0, _out(dry)
    assert ENTRY_LINE in dry.stdout.splitlines()
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert not sb.root.exists() and not (sb.temp / FAKE_INSTALLER_LOG).exists()
    assert _registry(sb) == {"MuiCache": ["C:\\Other\\app.exe.FriendlyAppName"],
                             "Store": [f"{sb.root}2\\venv312\\Scripts\\python.exe"]}


# ---------------------------------------------------------------------------
# Double-click window: every message waits for Enter. These runs get a real
# console as stdin (run_uninstall_in_console), as a double-clicked shortcut
# does; "held" proves the script was still waiting 2 s after printing
# "Press Enter to close.", and the exit code arrives only after Enter.
# ---------------------------------------------------------------------------

PAUSE = "Press Enter to close."
ENTER_AT_PAUSE = (PAUSE, 2.0, "\r")


def _assert_paused_after(run, message, code):
    assert run["error"] is None, run
    assert run["returncode"] == code, run
    assert run["held"][-1] is True, run
    out = run["stdout"]
    assert message in out and PAUSE in out, out
    assert out.index(message) < out.index(PAUSE), out
    assert out.count(PAUSE) == 1, out


def test_refusal_waits_for_enter(sb):
    before = snapshot(sb.base)
    run = run_uninstall_in_console(sb, "-Bogus", steps=[ENTER_AT_PAUSE])
    _assert_paused_after(run, "Refusing to uninstall: unknown parameter '-Bogus'", 3)
    assert snapshot(sb.base) == before


def test_cancel_waits_for_enter(sb):
    before = snapshot(sb.base)
    run = run_uninstall_in_console(sb, steps=[("Type yes to delete", 0, "no\r"), ENTER_AT_PAUSE])
    _assert_paused_after(run, "Cancelled. Nothing was deleted.", 1)
    assert snapshot(sb.base) == before


def test_still_running_waits_for_enter(sb):
    fake = sb.root / "venv_gui" / "Scripts" / "python.exe"
    shutil.copyfile(PING, fake)
    proc = _start([str(fake), "-n", "120", "127.0.0.1"])
    try:
        before = snapshot(sb.base)
        run = run_uninstall_in_console(sb, steps=[ENTER_AT_PAUSE])
        _assert_paused_after(run, "Close Scribby and run the uninstaller again. Nothing was deleted.", 2)
        assert snapshot(sb.base) == before
    finally:
        _stop(proc)


def test_unexpected_error_waits_for_enter(sb):
    sb.registry_json.write_text("{ not json", encoding="ascii")
    before = snapshot(sb.base)
    run = run_uninstall_in_console(sb, steps=[ENTER_AT_PAUSE])
    _assert_paused_after(run, "Refusing to uninstall: unexpected error:", 3)
    assert snapshot(sb.base) == before


def test_summary_waits_for_enter(sb):
    run = run_uninstall_in_console(sb, steps=[("Type yes to delete", 0, "yes\r"), ENTER_AT_PAUSE])
    _assert_paused_after(run, "Scribby has been removed.", 0)
    assert not sb.root.exists()


@pytest.mark.parametrize("args, code", [(["-Yes", "-Bogus"], 3), (["-DryRun"], 0)])
def test_yes_and_dry_run_do_not_wait(sb, args, code):
    run = run_uninstall_in_console(sb, *args)
    assert run["error"] is None and run["returncode"] == code, run
    assert PAUSE not in run["stdout"], run["stdout"]
