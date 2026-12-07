"""setup.ps1 installer mode (-FromInstaller) and -RepairBroken.

Every run is a COPY of setup.ps1 inside a sandbox under tmp_path, never the
project folder. Runs use -DryRun or -VenvOnly only (no package installs), and
Invoke-WebRequest is replaced by a stub that throws, so the connectivity check
never touches the network. -VenvOnly creates real venvs from the base
interpreter of the running venv (python -m venv; ensurepip is offline).
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from uninstall_harness import (
    POWERSHELL, PROJECT_ROOT, is_strictly_inside, make_junction, make_sandbox, ps_quote, sandbox_env,
)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script")

BASE_PYTHON = Path(getattr(sys, "_base_executable", sys.executable))
SETUP_SRC = (PROJECT_ROOT / "setup.ps1").read_text(encoding="utf-8")


def _prepare(sb):
    shutil.copyfile(PROJECT_ROOT / "setup.ps1", sb.root / "setup.ps1")
    # Real requirements files: -DryRun parses their torch / llama / nvidia pins.
    for name in ("requirements-engine.txt", "requirements-gui.txt"):
        shutil.copyfile(PROJECT_ROOT / name, sb.root / name)
    for rel in ("transcribe_with_speakers.py", "gui_pyside/main.py", "assets/icon/scribby.ico"):
        (sb.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (sb.root / rel).write_bytes(b"x")


@pytest.fixture
def sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    _prepare(sandbox)
    return sandbox


def _run_setup(sb, *args, python=BASE_PYTHON, timeout=300, extra_env=None):
    script = sb.root / "setup.ps1"
    assert not is_strictly_inside(script, PROJECT_ROOT) and is_strictly_inside(script, sb.base), script
    # EAP Stop: an unknown parameter must fail the run, not end it with exit 0.
    command = ("$ErrorActionPreference = 'Stop'; "
               "function global:Invoke-WebRequest { throw 'offline (test stub)' }; "
               f"& {ps_quote(script)} -PythonExe {ps_quote(python)} {' '.join(args)}; exit $LASTEXITCODE")
    env = sandbox_env(sb, test_mode=False)
    env.update(extra_env or {})
    return subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, encoding="oem",
                          errors="replace", env=env, cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=timeout)


def _out(r):
    return r.stdout + r.stderr


def _fake_python(sb, version="3 11 9 True"):
    """A stand-in interpreter that reports a non-3.12 version."""
    fake = sb.base / "fakepy" / "python.cmd"
    fake.parent.mkdir(parents=True, exist_ok=True)
    fake.write_text(f"@echo {version}\r\n", encoding="ascii")
    return fake


def _venv_works(venv):
    r = subprocess.run([str(venv / "Scripts" / "python.exe"), "-c", "import sys; print(sys.version_info[:2])"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    return r.returncode == 0 and "(3, 12)" in r.stdout


def _break_venv(venv):
    cfg = venv / "pyvenv.cfg"
    text = cfg.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^home\s*=.*$", r"home = C:\\nonexistent-scribby-python", text)
    cfg.write_text(text, encoding="utf-8")
    assert not _venv_works(venv)


def _stamp(venv):
    return [(p, p.stat().st_mtime_ns) for p in (venv, venv / "pyvenv.cfg", venv / "Scripts" / "python.exe")]


def test_from_installer_prints_stage_lines(sb):
    r = _run_setup(sb, "-DryRun", "-FromInstaller")
    out = _out(r)
    assert r.returncode == 0, out
    for stage in ("[STAGE] check", "[STAGE] shortcuts", "[STAGE] summary"):
        assert stage in out, stage
    for part in ("engine", "gui"):
        for i in range(1, 5):
            assert f"[STAGE] {part} {i}/4" in out, (part, i, out)
    assert out.index("[STAGE] check") < out.index("[STAGE] engine 1/4") < out.index("[STAGE] gui 1/4") \
        < out.index("[STAGE] summary")


def test_stage_lines_absent_without_flag(sb):
    r = _run_setup(sb, "-DryRun")
    assert r.returncode == 0, _out(r)
    assert "[STAGE]" not in _out(r)


def test_from_installer_hides_manual_hints(sb):
    fake = _fake_python(sb)
    plain = _run_setup(sb, "-DryRun", python=fake)
    assert plain.returncode == 2 and "python.org" in _out(plain), _out(plain)  # the hint exists without the flag
    r = _run_setup(sb, "-DryRun", "-FromInstaller", python=fake)
    out = _out(r)
    assert r.returncode == 2, out
    assert "python.org" not in out and ".\\setup.ps1 -CreateShortcut" not in out
    # Show-NextSteps is not reachable without a real install: check its guard statically.
    body = SETUP_SRC[SETUP_SRC.index("function Show-NextSteps"):]
    body = body[:body.index("\nfunction ")] if "\nfunction " in body else body
    hint = body.index("Run  .\\setup.ps1 -CreateShortcut")
    assert re.search(r"if \(-not \$CreateShortcut -and -not \$FromInstaller\)", body[:hint]), body[:hint]


def test_from_installer_disables_pip_cache():
    body = SETUP_SRC[SETUP_SRC.index("function Test-InterferingEnvironment"):]
    body = body[:body.index("\nfunction ")]
    assert re.search(r"if \(\$FromInstaller\)\s*\{[^}]*Set-ProcessEnv 'PIP_NO_CACHE_DIR' '1'", body), body


def test_repair_broken_recreates_only_the_broken_venv(sb):
    r = _run_setup(sb, "-VenvOnly")
    assert r.returncode == 0, _out(r)
    eng, gui = sb.root / "venv312", sb.root / "venv_gui"
    assert _venv_works(eng) and _venv_works(gui)
    _break_venv(eng)
    gui_before = _stamp(gui)
    r = _run_setup(sb, "-VenvOnly", "-RepairBroken")
    assert r.returncode == 0, _out(r)
    assert _venv_works(eng)
    assert _stamp(gui) == gui_before


def _stages(out):
    return [line.strip() for line in out.splitlines() if line.strip().startswith("[STAGE] ")]


def test_stage_names_are_unique():
    # A -CreateShortcut run reads the real Start menu / desktop .lnk files
    # (Get-ShortcutState), so it is not run here: check the literals instead.
    names = re.findall(r"Say-Stage '([^']+)'", SETUP_SRC)
    assert len(names) == len(set(names)), names
    assert "shortcuts" in names and "shortcuts-final" in names
    # The late one belongs to Install-Shortcuts (called after the GUI install).
    body = SETUP_SRC[SETUP_SRC.index("function Install-Shortcuts"):]
    assert "Say-Stage 'shortcuts-final'" in body[:body.index("\n}")]


def test_stage_lines_not_repeated_in_a_run(sb):
    r = _run_setup(sb, "-DryRun", "-FromInstaller")
    assert r.returncode == 0, _out(r)
    stages = _stages(_out(r))
    assert len(stages) == len(set(stages)), stages


@pytest.mark.parametrize("skip, absent, present", [("-SkipGui", "gui", "engine"), ("-SkipEngine", "engine", "gui")])
def test_skipped_part_prints_no_stage(sb, skip, absent, present):
    r = _run_setup(sb, "-DryRun", "-FromInstaller", skip)
    out = _out(r)
    assert r.returncode == 0, out
    stages = _stages(out)
    assert not [s for s in stages if s.startswith(f"[STAGE] {absent} ")], stages
    assert [f"[STAGE] {present} {i}/4" for i in range(1, 5)] == [s for s in stages if s.startswith(f"[STAGE] {present} ")]


def test_repair_broken_empty_venv_folder_is_rebuilt(sb):
    r = _run_setup(sb, "-VenvOnly")
    assert r.returncode == 0, _out(r)
    eng, gui = sb.root / "venv312", sb.root / "venv_gui"
    shutil.rmtree(eng)
    eng.mkdir()  # half-created: no pyvenv.cfg at all
    gui_before = _stamp(gui)
    r = _run_setup(sb, "-VenvOnly", "-RepairBroken")
    assert r.returncode == 0, _out(r)
    assert _venv_works(eng) and _stamp(gui) == gui_before


def test_repair_broken_refuses_folder_with_foreign_file(sb):
    r = _run_setup(sb, "-VenvOnly")
    assert r.returncode == 0, _out(r)
    eng, gui = sb.root / "venv312", sb.root / "venv_gui"
    (eng / "pyvenv.cfg").unlink()  # broken and without pyvenv.cfg ...
    (eng / "notes.txt").write_text("mine\n", encoding="ascii")  # ... and holding a foreign file
    assert not _venv_works(eng)
    gui_before = _stamp(gui)
    r = _run_setup(sb, "-VenvOnly", "-RepairBroken")
    assert r.returncode == 3, _out(r)
    assert "has no pyvenv.cfg" in _out(r)
    assert (eng / "notes.txt").read_text(encoding="ascii") == "mine\n" and (eng / "Lib").is_dir()
    assert _stamp(gui) == gui_before


def test_repair_broken_dry_run_deletes_nothing(sb):
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    eng = sb.root / "venv312"
    _break_venv(eng)
    cfg = (eng / "pyvenv.cfg").read_bytes()
    r = _run_setup(sb, "-DryRun", "-RepairBroken", "-SkipGui")
    assert r.returncode == 0, _out(r)
    assert f"[dry-run] would delete the folder {eng} (-RepairBroken)" in r.stdout, r.stdout
    assert (eng / "pyvenv.cfg").read_bytes() == cfg and (eng / "Scripts" / "python.exe").is_file()


def test_repair_broken_in_a_folder_with_spaces(tmp_path):
    sandbox = make_sandbox(tmp_path, root_name="Scribby Test Folder")
    _prepare(sandbox)
    assert " " in str(sandbox.root)
    r = _run_setup(sandbox, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    eng = sandbox.root / "venv312"
    _break_venv(eng)
    r = _run_setup(sandbox, "-VenvOnly", "-SkipGui", "-RepairBroken")
    assert r.returncode == 0, _out(r)
    assert _venv_works(eng)


def test_broken_venv_without_repair_still_exits_3(sb):
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    _break_venv(sb.root / "venv312")
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 3, _out(r)
    assert "-Recreate" in _out(r)


# --- security-audit follow-ups (task 13) ------------------------------------


def _env_dump_python(sb):
    """A stand-in 3.12 interpreter that records the pip variables it sees."""
    dump = sb.base / "fakepy" / "env.txt"
    fake = sb.base / "fakepy" / "python.cmd"
    fake.parent.mkdir(parents=True, exist_ok=True)
    fake.write_text(
        "@echo off\r\n"
        f'echo INDEX=[%PIP_INDEX_URL%] EXTRA=[%PIP_EXTRA_INDEX_URL%] LINKS=[%PIP_FIND_LINKS%] '
        f'TRUSTED=[%PIP_TRUSTED_HOST%] CONFIG=[%PIP_CONFIG_FILE%] PROXY=[%PIP_PROXY%] >> "{dump}"\r\n'
        "echo 3 12 16 True\r\n",
        encoding="ascii",
    )
    return fake, dump


PIP_ENV = {
    "PIP_INDEX_URL": "https://index.invalid/simple",
    "PIP_EXTRA_INDEX_URL": "https://extra.invalid/simple",
    "PIP_FIND_LINKS": "https://links.invalid/",
    "PIP_TRUSTED_HOST": "index.invalid",
    "PIP_PROXY": "http://proxy.invalid:8080",
}


def test_from_installer_ignores_pip_config_and_index_variables(sb):
    fake, dump = _env_dump_python(sb)
    _run_setup(sb, "-DryRun", "-FromInstaller", python=fake, extra_env=PIP_ENV)
    seen = dump.read_text(encoding="ascii", errors="replace").splitlines()[0]
    # Children see no index/link/trust override and no pip config file
    # (pip skips all config files when PIP_CONFIG_FILE == os.devnull == "nul").
    assert "INDEX=[] EXTRA=[] LINKS=[] TRUSTED=[] CONFIG=[nul]" in seen, seen
    # The proxy does not change which packages are installed: kept for company networks.
    assert "PROXY=[http://proxy.invalid:8080]" in seen, seen


def test_manual_run_keeps_pip_variables(sb):
    fake, dump = _env_dump_python(sb)
    _run_setup(sb, "-DryRun", python=fake, extra_env=PIP_ENV)
    seen = dump.read_text(encoding="ascii", errors="replace").splitlines()[0]
    assert "INDEX=[https://index.invalid/simple]" in seen and "CONFIG=[]" in seen, seen


def test_repair_broken_never_follows_a_nested_junction(sb, tmp_path):
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    eng = sb.root / "venv312"
    _break_venv(eng)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "victim.txt").write_text("keep", encoding="ascii")
    link = eng / "Lib" / "linked"
    make_junction(link, outside)
    try:
        r = _run_setup(sb, "-VenvOnly", "-SkipGui", "-RepairBroken")
        assert r.returncode == 0, _out(r)
        assert _venv_works(eng)
        assert (outside / "victim.txt").read_text(encoding="ascii") == "keep"
        assert not link.exists()
    finally:
        if os.path.isjunction(link):
            os.rmdir(link)


def test_nvidia_smi_fixed_locations_before_path():
    body = SETUP_SRC[SETUP_SRC.index("function Test-NvidiaDriver"):]
    body = body[:body.index("\nfunction ")]
    sys32 = body.index("System32")
    nvsmi = body.index("NVSMI")
    path = body.index("Get-Command nvidia-smi")
    assert sys32 < nvsmi < path, body
    # PATH is consulted only when no fixed location exists.
    assert re.search(r"if \(-not \$smiPath\)\s*\{[^}]*Get-Command nvidia-smi", body), body


# --- installer task 15 findings (NET-1, ENC-1, UX-4) --------------------------

# "Не удалось связаться" built from code points inside PowerShell, so the
# command line itself carries only ASCII.
_RU_CODES = "0x041D,0x0435,0x0020,0x0443,0x0434,0x0430,0x043B,0x043E,0x0441,0x044C"
_RU_TEXT = "Не удалось"


def _run_setup_bytes(sb, *args):
    """Like _run_setup, but the Invoke-WebRequest stub throws a localized
    (Russian) message, as Windows does, and stdout comes back as raw bytes."""
    script = sb.root / "setup.ps1"
    assert not is_strictly_inside(script, PROJECT_ROOT) and is_strictly_inside(script, sb.base), script
    command = ("$ErrorActionPreference = 'Stop'; "
               "function global:Invoke-WebRequest { throw (-join [char[]](" + _RU_CODES + ")) }; "
               f"& {ps_quote(script)} -PythonExe {ps_quote(BASE_PYTHON)} {' '.join(args)}; exit $LASTEXITCODE")
    return subprocess.run(POWERSHELL + ["-Command", command], capture_output=True,
                          env=sandbox_env(sb, test_mode=False), cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=300)


def test_from_installer_output_is_utf8(sb):
    """ENC-1: Inno's ExecAndLogOutput decodes the output as UTF-8; a localized
    Windows error text in a [warn] line must arrive intact."""
    r = _run_setup_bytes(sb, "-DryRun", "-FromInstaller")
    out = r.stdout.decode("utf-8")  # strict
    assert r.returncode == 0, out
    assert f"[warn] Could not reach PyPI (pypi.org): {_RU_TEXT}" in out, out


def test_output_encoding_switch_is_installer_only_and_restored():
    main = SETUP_SRC[SETUP_SRC.index("# Main\n"):] if "# Main\n" in SETUP_SRC else SETUP_SRC
    m = re.search(r"if \(\$FromInstaller\)\s*\{\s*try\s*\{\s*\$SavedOutputEncoding = \[Console\]::OutputEncoding\s*"
                  r"\[Console\]::OutputEncoding = New-Object System\.Text\.UTF8Encoding\(\$false\)", main)
    assert m, "the UTF-8 output switch is missing or not limited to -FromInstaller"
    assert SETUP_SRC.count("[Console]::OutputEncoding = ") == 2  # set + restore
    fin = main[main.rindex("} finally {"):]
    assert "[Console]::OutputEncoding = $SavedOutputEncoding" in fin


def test_connectivity_check_probes_the_pytorch_file_host(sb):
    """NET-1: the PyTorch index links its wheel files to download-r2; the
    check names that host, and -SkipEngine drops both PyTorch probes."""
    assert "$TorchFilesHost = 'download-r2.pytorch.org'" in SETUP_SRC
    r = _run_setup_bytes(sb, "-DryRun")
    out = r.stdout.decode("utf-8", errors="replace")
    assert r.returncode == 0, out
    assert "Could not reach PyTorch downloads (download-r2.pytorch.org)" in out, out
    r = _run_setup_bytes(sb, "-DryRun", "-SkipEngine")
    out = r.stdout.decode("utf-8", errors="replace")
    assert r.returncode == 0, out
    assert "download-r2.pytorch.org" not in out and "download.pytorch.org" not in out, out


def test_connectivity_any_http_answer_counts_only_for_the_file_host():
    body = SETUP_SRC[SETUP_SRC.index("function Test-Connectivity"):]
    body = body[:body.index("\nfunction ")]
    any_answer = re.findall(r"Name = '([^']+)';[^}]*AnyAnswer = \$true", body)
    assert any_answer == ["PyTorch downloads"], any_answer
    assert re.search(r"catch \[System\.Net\.WebException\]\s*\{\s*if \(-not \(\$t\.AnyAnswer -and \$null -ne "
                     r"\$_\.Exception\.Response\)\) \{ throw \}", body), body


def _short_path(path):
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, 1024)
    return buf.value if 0 < n < 1024 else str(path)


def test_temp_dir_is_shown_in_its_long_form(tmp_path):
    """UX-4: with a space in the account name %TEMP% is an 8.3 path; the log
    path setup.ps1 prints must be the long one."""
    long_dir = tmp_path / "Scribby test user" / "Temp"
    long_dir.mkdir(parents=True)
    short = _short_path(long_dir)
    if short == str(long_dir):
        pytest.skip("8.3 names are not generated on this volume")
    body = SETUP_SRC[SETUP_SRC.index("function Get-TempDir"):]
    body = body[:body.index("\n}\n") + 3]
    command = (body + "\n$r = Get-TempDir; "
               "[Console]::Out.Write(($r.ToCharArray() | ForEach-Object { [int]$_ }) -join ',')")
    env = dict(os.environ, TEMP=short)
    r = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, text=True,
                       env=env, stdin=subprocess.DEVNULL, timeout=120)
    assert r.returncode == 0, r.stderr
    got = "".join(chr(int(c)) for c in r.stdout.strip().split(",") if c)
    assert got.lower() == str(long_dir).lower(), (got, short)
    assert "Join-Path (Get-TempDir) ('scribby-setup-'" in SETUP_SRC
    assert "Join-Path $env:TEMP" not in SETUP_SRC
