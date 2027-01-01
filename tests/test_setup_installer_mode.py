"""setup.ps1 installer mode (-FromInstaller) and -RepairBroken.

Every run is a COPY of setup.ps1 inside a sandbox under tmp_path, never the
project folder. Runs use -DryRun or -VenvOnly only (no package installs), and
Invoke-WebRequest is replaced by a stub that throws, so the connectivity check
never touches the network. -VenvOnly creates real venvs from the base
interpreter of the running venv (python -m venv; ensurepip is offline).
"""
import hashlib
import json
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


def test_onnxruntime_gpu_is_installed_last_at_one_version(sb):
    """Both packages unpack into one folder: another order or version loses CUDA."""
    pins = dict(re.findall(r"(?m)^(onnxruntime(?:-gpu)?)==(\S+)$",
                           (sb.root / "requirements-engine.txt").read_text(encoding="utf-8")))
    assert pins["onnxruntime"] == pins["onnxruntime-gpu"]
    repair = f"--force-reinstall onnxruntime-gpu=={pins['onnxruntime-gpu']}"
    assert repair in (PROJECT_ROOT / "docs" / "troubleshooting.md").read_text(encoding="utf-8")
    out = _out(_run_setup(sb, "-DryRun"))
    assert 0 < out.index("requirements-engine.txt --disable") < out.index(repair), out


@pytest.mark.parametrize("gpu, pip_exit, pip_runs, said", [
    (True, 0, 1, "ONNX Runtime has CUDA support"),
    (True, 1, 2, "Reinstalling onnxruntime-gpu=="),  # retried by the second run
    (False, 0, 0, "ONNX Runtime has no CUDA support"),
], ids=["repaired", "pip-fails", "no-gpu"])
def test_second_run_repairs_onnxruntime_without_cuda(sb, gpu, pip_exit, pip_runs, said):
    """A finished venv where onnxruntime was installed over onnxruntime-gpu.
    torch, onnxruntime and pip in it are stand-ins."""
    assert _run_setup(sb, "-VenvOnly", "-SkipGui").returncode == 0
    site = sb.root / "venv312" / "Lib" / "site-packages"
    dll = site / "onnxruntime" / "capi" / "onnxruntime_providers_cuda.dll"
    dll.parent.mkdir(parents=True)
    (site / "onnxruntime" / "__init__.py").write_text(
        "def get_available_providers(): return ['CUDAExecutionProvider']\n", encoding="ascii")
    (site / "torch.py").write_text(
        "import types\n__version__ = '0'\n"
        f"cuda = types.SimpleNamespace(is_available=lambda: {gpu})\n", encoding="ascii")
    calls = sb.base / "pip-calls.txt"
    (site / "pip" / "__main__.py").write_text(
        f"import sys\nopen({str(calls)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        f"if {pip_exit}: sys.exit({pip_exit})\nopen({str(dll)!r}, 'w').close()\n", encoding="utf-8")
    requirements = hashlib.sha256((sb.root / "requirements-engine.txt").read_bytes()).hexdigest()
    (sb.root / "venv312" / "scribby-setup-complete.txt").write_text(
        f"requirements-sha256={requirements}\n", encoding="ascii")

    dry = _run_setup(sb, "-DryRun", "-SkipGui")
    assert dry.returncode == 0 and not calls.exists(), _out(dry)
    for _ in range(2):
        r = _run_setup(sb, "-SkipGui")
        assert r.returncode == 0 and said in _out(r), _out(r)
    commands = calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []
    assert len(commands) == pip_runs
    assert all("--no-deps --force-reinstall onnxruntime-gpu==" in c for c in commands), commands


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


@pytest.mark.parametrize("root_name", [None, "Scribby Test Folder"], ids=["plain", "spaces"])
def test_repair_broken_recreates_only_the_broken_venv(tmp_path, root_name):
    sb = make_sandbox(tmp_path, **({"root_name": root_name} if root_name else {}))
    _prepare(sb)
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


def test_broken_venv_without_repair_still_exits_3(sb):
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    _break_venv(sb.root / "venv312")
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 3, _out(r)
    assert "-Recreate" in _out(r)


# --- NET-5: -RecreateStale (installer, after it replaced the private Python) ----
# The installer used to pass -Recreate to every retry until a run reached the
# GUI stage, so a retry after a network drop in the engine stage deleted the
# venv312 (with torch) that the new Python had just built. -RecreateStale
# rebuilds only an environment that the current base Python did not create.

PY_MARKER = "scribby-python.txt"
VENV_PY_RECORD = "scribby-venv-python.txt"


@pytest.fixture(scope="module")
def private_python(tmp_path_factory):
    """A copy of the base interpreter, so a test can give it an installer marker."""
    dst = tmp_path_factory.mktemp("privpy") / "python"
    shutil.copytree(BASE_PYTHON.parent, dst, ignore=shutil.ignore_patterns(
        "__pycache__", "test", "tcl", "site-packages", "idlelib", "turtledemo"))
    return dst / BASE_PYTHON.name


def _install_python(py, date):
    """What installer-helper InstallPython leaves: a marker written fresh per install."""
    (py.parent / PY_MARKER).write_text(
        f"version=3.12.16\r\nsha256={'0' * 64}\r\ndate={date}\r\n", encoding="ascii")


INSTALLER_ARGS = ("-VenvOnly", "-FromInstaller", "-RepairBroken", "-RecreateStale")


def test_recreate_stale_keeps_venvs_built_by_the_current_python(sb, private_python):
    _install_python(private_python, "2026-12-07T19:54:44Z")
    r = _run_setup(sb, *INSTALLER_ARGS, python=private_python)
    assert r.returncode == 0, _out(r)
    eng, gui = sb.root / "venv312", sb.root / "venv_gui"
    assert _venv_works(eng) and _venv_works(gui)
    before = _stamp(eng) + _stamp(gui)
    # The retry after a failed run: nothing the same Python built is deleted.
    r = _run_setup(sb, *INSTALLER_ARGS, python=private_python)
    assert r.returncode == 0, _out(r)
    assert "Deleting" not in _out(r), _out(r)
    assert _stamp(eng) + _stamp(gui) == before


def test_recreate_stale_rebuilds_only_the_venv_of_the_replaced_python(sb, private_python):
    _install_python(private_python, "2026-12-01T10:00:00Z")
    r = _run_setup(sb, "-VenvOnly", python=private_python)  # both built by the old Python
    assert r.returncode == 0, _out(r)
    eng, gui = sb.root / "venv312", sb.root / "venv_gui"
    _install_python(private_python, "2026-12-07T19:54:44Z")  # the installer replaced it
    # First run: the engine venv is rebuilt, then the run "fails" before the GUI part.
    r = _run_setup(sb, *INSTALLER_ARGS, "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    assert f"Deleting {eng}" in _out(r), _out(r)
    eng_new = _stamp(eng)
    # Retry: the new engine venv is kept, the old GUI venv must still be rebuilt.
    r = _run_setup(sb, *INSTALLER_ARGS, python=private_python)
    out = _out(r)
    assert r.returncode == 0, out
    assert f"Deleting {eng}" not in out and f"Deleting {gui}" in out, out
    assert _stamp(eng) == eng_new and _venv_works(gui)


def test_recreate_stale_rebuilds_a_venv_without_record(sb, private_python):
    _install_python(private_python, "2026-12-07T19:54:44Z")
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    eng = sb.root / "venv312"
    (eng / VENV_PY_RECORD).unlink(missing_ok=True)  # built before records existed
    before = _stamp(eng)
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", python=private_python)  # manual run: unchanged
    assert r.returncode == 0 and "Deleting" not in _out(r), _out(r)
    assert _stamp(eng) == before
    r = _run_setup(sb, *INSTALLER_ARGS, "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    assert f"Deleting {eng}" in _out(r) and _venv_works(eng)
    # P4: no record is not "the Python was replaced".
    assert "venv312 has no record of the Python that built it" in _out(r), _out(r)
    assert "built by a different Python" not in _out(r) and "it was replaced" not in _out(r), _out(r)


def test_recreate_stale_rebuilds_a_half_deleted_venv(sb, private_python):
    _install_python(private_python, "2026-12-07T19:54:44Z")
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    eng = sb.root / "venv312"
    _install_python(private_python, "2026-12-08T08:00:00Z")
    # A deletion that stopped midway: pyvenv.cfg and Scripts already gone.
    (eng / "pyvenv.cfg").unlink()
    shutil.rmtree(eng / "Scripts")
    r = _run_setup(sb, *INSTALLER_ARGS, "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    assert _venv_works(eng)


def _build_with_old_python(sb, private_python, *args):
    """venv312 (and venv_gui unless -SkipGui) built by a Python the installer then replaced."""
    _install_python(private_python, "2026-12-01T10:00:00Z")
    r = _run_setup(sb, "-VenvOnly", *args, python=private_python)
    assert r.returncode == 0, _out(r)
    _install_python(private_python, "2026-12-07T19:54:44Z")
    return sb.root / "venv312"


def test_venv_record_falls_back_to_the_python_exe_hash(sb, private_python):
    # A base Python without the installer's scribby-python.txt (dev repo, own Python).
    (private_python.parent / PY_MARKER).unlink(missing_ok=True)
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    want = hashlib.sha256(private_python.read_bytes()).hexdigest()
    assert (sb.root / "venv312" / VENV_PY_RECORD).read_bytes() == f"base-python=python-sha256={want}\r\n".encode("ascii")


def test_venv_record_uses_the_installer_marker_hash(sb, private_python):
    _install_python(private_python, "2026-12-07T19:54:44Z")
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    want = hashlib.sha256((private_python.parent / PY_MARKER).read_bytes()).hexdigest()
    assert (sb.root / "venv312" / VENV_PY_RECORD).read_bytes() == f"base-python=marker-sha256={want}\r\n".encode("ascii")


def test_recreate_stale_without_repair_refuses_a_venv_without_cfg(sb, private_python):
    # -AllowNoCfg is tied to -RepairBroken: -RecreateStale alone never deletes a
    # folder that has no pyvenv.cfg.
    eng = _build_with_old_python(sb, private_python, "-SkipGui")
    (eng / "pyvenv.cfg").unlink()
    r = _run_setup(sb, "-VenvOnly", "-FromInstaller", "-RecreateStale", "-SkipGui", python=private_python)
    assert r.returncode == 3, _out(r)
    assert "has no pyvenv.cfg" in _out(r) and "Deleting" not in _out(r), _out(r)
    assert (eng / "Scripts" / "python.exe").is_file() and (eng / VENV_PY_RECORD).is_file()


def test_recreate_stale_refuses_a_venv_without_cfg_holding_a_foreign_file(sb, private_python):
    eng = _build_with_old_python(sb, private_python, "-SkipGui")
    (eng / "pyvenv.cfg").unlink()
    (eng / "notes.txt").write_text("mine\n", encoding="ascii")
    r = _run_setup(sb, *INSTALLER_ARGS, "-SkipGui", python=private_python)
    assert r.returncode == 3, _out(r)
    assert "has no pyvenv.cfg" in _out(r) and "Deleting" not in _out(r), _out(r)
    assert (eng / "notes.txt").read_text(encoding="ascii") == "mine\n"
    assert (eng / "Lib").is_dir() and (eng / "Scripts" / "python.exe").is_file()


@pytest.mark.parametrize("flags", [("-RecreateStale",), ()], ids=["recreate-stale", "from-installer-only"])
def test_disk_check_counts_a_stale_venv(sb, private_python, flags):
    _build_with_old_python(sb, private_python, "-SkipGui")
    r = _run_setup(sb, "-DryRun", "-FromInstaller", "-RepairBroken", *flags, "-SkipGui", python=private_python)
    out = _out(r)
    assert "no extra disk space check needed" not in out, out
    assert re.search(r"need about 10 GB|about 10 GB needed", out), out


def test_disk_check_skipped_for_a_venv_of_the_current_python(sb, private_python):
    _install_python(private_python, "2026-12-07T19:54:44Z")
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    r = _run_setup(sb, "-DryRun", *INSTALLER_ARGS[1:], "-SkipGui", python=private_python)
    assert r.returncode == 0, _out(r)
    assert "no extra disk space check needed" in _out(r), _out(r)


# Gap after NET-5: the installer replaced Python, the user closed it before
# setup.ps1 rebuilt the venvs, then ran the installer again. That run sees an
# up-to-date Python, does not replace it and so passes no -RecreateStale; the
# venv records still name the old Python, so -FromInstaller alone rebuilds them.

def test_from_installer_rebuilds_a_venv_of_a_replaced_python_without_flag(sb, private_python):
    eng = _build_with_old_python(sb, private_python, "-SkipGui")
    r = _run_setup(sb, "-VenvOnly", "-FromInstaller", "-RepairBroken", "-SkipGui", python=private_python)
    out = _out(r)
    assert r.returncode == 0, out
    assert f"Deleting {eng}" in out, out
    assert "venv312 was built by a different Python" in out and "has no record" not in out, out
    assert _venv_works(eng)
    want = hashlib.sha256((private_python.parent / PY_MARKER).read_bytes()).hexdigest()
    assert (eng / VENV_PY_RECORD).read_text(encoding="ascii").strip() == f"base-python=marker-sha256={want}"


def test_from_installer_keeps_a_venv_without_record_without_flag(sb, private_python):
    # Pre-NET-5 installs have no record: without -RecreateStale they are kept.
    eng = _build_with_old_python(sb, private_python, "-SkipGui")
    (eng / VENV_PY_RECORD).unlink()
    before = _stamp(eng)
    r = _run_setup(sb, "-VenvOnly", "-FromInstaller", "-RepairBroken", "-SkipGui", python=private_python)
    assert r.returncode == 0 and "Deleting" not in _out(r), _out(r)
    assert _stamp(eng) == before


@pytest.mark.parametrize("flags", [(), ("-RepairBroken",)], ids=["plain", "repair-broken"])
def test_manual_run_keeps_a_venv_of_a_replaced_python(sb, private_python, flags):
    # The dev-repo path (no -FromInstaller) never looks at the venv records.
    eng = _build_with_old_python(sb, private_python, "-SkipGui")
    before = _stamp(eng)
    r = _run_setup(sb, "-VenvOnly", *flags, "-SkipGui", python=private_python)
    out = _out(r)
    assert r.returncode == 0 and "Deleting" not in out, out
    assert "built by a different Python" not in out, out
    assert _stamp(eng) == before


def test_manual_run_does_not_hash_the_base_python_for_the_disk_check():
    # P4: the base-Python id is computed for the disk check only when a record
    # can matter (-RecreateStale or -FromInstaller).
    main = SETUP_SRC[SETUP_SRC.index("Say-Stage 'check'"):]
    main = main[:main.index("Test-DiskSpace $need")]
    assert re.search(r"if \(\$RecreateStale -or \$FromInstaller\) \{ Get-BasePythonId \$python \}", main), main


# --- security-audit follow-ups (task 13) ------------------------------------


def _env_dump_python(sb):
    """A stand-in 3.12 interpreter that records the pip variables it sees."""
    dump = sb.base / "fakepy" / "env.txt"
    fake = sb.base / "fakepy" / "python.cmd"
    fake.parent.mkdir(parents=True, exist_ok=True)
    fake.write_text(
        "@echo off\r\n"
        f'echo INDEX=[%PIP_INDEX_URL%] EXTRA=[%PIP_EXTRA_INDEX_URL%] LINKS=[%PIP_FIND_LINKS%] '
        f'TRUSTED=[%PIP_TRUSTED_HOST%] CONFIG=[%PIP_CONFIG_FILE%] PROXY=[%PIP_PROXY%] '
        f'NOCACHE=[%PIP_NO_CACHE_DIR%] >> "{dump}"\r\n'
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
    assert "NOCACHE=[1]" in seen, seen  # no pip cache left behind by the installer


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


def test_old_setup_logs_are_pruned_before_a_new_one(tmp_path):
    """System-boundary F1: one log per run piled up in %TEMP% until uninstall."""
    logs = [f"scribby-setup-2026120{d}-120000.log" for d in range(1, 8)]
    others = ["scribby-setup-notes.log", "scribby-installer-20261201-120000.log"]
    for name in logs + others:
        (tmp_path / name).write_text("x", encoding="utf-8")
    funcs = ""
    for name in ("function Get-TempDir", "function Remove-OldSetupLogs"):
        body = SETUP_SRC[SETUP_SRC.index(name):]
        funcs += body[:body.index("\n}\n") + 3]
    assert "        Remove-OldSetupLogs\n        $script:LogFile = Join-Path (Get-TempDir)" in SETUP_SRC
    r = subprocess.run(POWERSHELL + ["-Command", funcs + "\nRemove-OldSetupLogs"], capture_output=True,
                       text=True, env=dict(os.environ, TEMP=str(tmp_path)),
                       stdin=subprocess.DEVNULL, timeout=120)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(logs[-4:] + others)


# --- T16 package 4: damaged install (finding 26, user decision 1 = b) ----------
# A run killed midway (power loss) left venv312 with this Python's record and
# no completion marker; some package files were truncated while their
# dist-info stayed, so pip said "already satisfied" and only pip check failed
# (exit 5) on every retry. NET-5 keeps such a venv on purpose (a network
# retry must not download torch again), so the rebuild is the user's choice:
# the installer's "Reinstall cleanly" passes -RecreateVenv <the named venv>.


def test_recreate_venv_rebuilds_only_the_named_venv(sb, private_python):
    _install_python(private_python, "2026-12-07T19:54:44Z")
    r = _run_setup(sb, *INSTALLER_ARGS, python=private_python)
    assert r.returncode == 0, _out(r)
    eng, gui = sb.root / "venv312", sb.root / "venv_gui"
    junk = eng / "Lib" / "site-packages" / "truncated-by-power-loss.txt"
    junk.write_text("x", encoding="ascii")
    gui_before = _stamp(gui)
    # A plain retry (NET-5) keeps both.
    r = _run_setup(sb, *INSTALLER_ARGS, python=private_python)
    assert r.returncode == 0 and "Deleting" not in _out(r), _out(r)
    assert junk.is_file()
    r = _run_setup(sb, *INSTALLER_ARGS, "-RecreateVenv", "venv312", python=private_python)
    out = _out(r)
    assert r.returncode == 0, out
    assert f"Deleting {eng} (-RecreateVenv)" in out and f"Deleting {gui}" not in out, out
    assert not junk.exists() and _venv_works(eng) and (eng / VENV_PY_RECORD).is_file()
    assert _stamp(gui) == gui_before


@pytest.mark.parametrize("name", ["venv313", "..\\venv312", "C:\\Windows"])
def test_recreate_venv_accepts_only_the_two_venv_names(sb, name):
    eng = sb.root / "venv312"
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    before = _stamp(eng)
    r = _run_setup(sb, "-VenvOnly", "-SkipGui", "-RecreateVenv", ps_quote(name))
    assert r.returncode != 0, _out(r)
    assert "Deleting" not in _out(r), _out(r)
    assert _stamp(eng) == before


def test_recreate_venv_dry_run_deletes_nothing_and_counts_disk_space(sb):
    r = _run_setup(sb, "-VenvOnly", "-SkipGui")
    assert r.returncode == 0, _out(r)
    eng = sb.root / "venv312"
    before = _stamp(eng)
    r = _run_setup(sb, "-DryRun", "-FromInstaller", "-RepairBroken", "-SkipGui", "-RecreateVenv", "venv312")
    out = _out(r)
    assert r.returncode == 0, out
    assert f"would delete the folder {eng} (-RecreateVenv)" in out, out
    assert "no extra disk space check needed" not in out, out
    assert _stamp(eng) == before


def test_recreate_venv_is_installer_only_and_hidden():
    params = SETUP_SRC[SETUP_SRC.index("param("):SETUP_SRC.index("Set-StrictMode")]
    assert re.search(r"\[Parameter\(DontShow\)\]\s*\n\s*\[ValidateSet\('venv312', 'venv_gui'\)\]\s*\n\s*"
                     r"\[string\[\]\]\$RecreateVenv", params), params


def _routine_ps(name):
    body = SETUP_SRC[SETUP_SRC.index(f"function {name}"):]
    return body[:body.index("\n}\n") + 3]


def test_every_exit_5_names_the_failed_venv():
    """The installer offers "Reinstall cleanly" only for the venv setup.ps1
    names in "[BROKEN-ENV] <name>" (with -FromInstaller only)."""
    stop = _routine_ps("Stop-EnvCheckFailed")
    assert "if ($FromInstaller) { Say ('[BROKEN-ENV] ' + $Name) }" in stop
    assert "Stop-Setup 5 $Message $Hints" in stop
    # No other exit 5 left: each one goes through Stop-EnvCheckFailed.
    assert not re.search(r"Stop-Setup 5 '", SETUP_SRC)
    calls = re.findall(r"Stop-EnvCheckFailed \$(\w+) ", SETUP_SRC)
    assert sorted(calls) == ["EngineVenvName", "EngineVenvName", "GuiVenvName", "GuiVenvName"], calls


def test_no_hint_ends_in_an_empty_log_path():
    """Finding 28: no "The log has the details: " with nothing after it."""
    assert "'The log has the details: ' + $script:LogFile" not in SETUP_SRC
    assert "('Read the pip error above; the full log is in: ' + $script:LogFile)," not in SETUP_SRC
    hint = _routine_ps("Get-LogHint")
    command = (hint + "\n$script:LogFile = $null; [Console]::Out.Write(@(Get-LogHint).Count); "
               "$script:LogFile = 'C:\\x.log'; [Console]::Out.Write('|' + (@(Get-LogHint) -join ''))")
    r = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=120)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "0|The log has the details: C:\\x.log", r.stdout


# --- T16 package 5 -------------------------------------------------------------

def test_pip_writes_no_log_file_but_its_output_reaches_the_setup_log(tmp_path):
    """Finding 19: "--log" made pip write a DEBUG log (~50 MB) into the setup
    log. Without it, pip's own stdout AND stderr lines (a failure's text) are
    still on the console (the installer reads them there: [STAGE], pip check
    "Details:") and in the setup log; the exit code is passed through."""
    assert "'--log'" not in SETUP_SRC and '"--log"' not in SETUP_SRC
    fake = tmp_path / "fake py" / "python.cmd"
    fake.parent.mkdir()
    fake.write_text("@echo ARGS %*\r\n@echo pip-error-line 1>&2\r\n@exit /b 3\r\n", encoding="ascii")
    log = tmp_path / "setup log.log"
    log.write_text("start\n", encoding="utf-8")
    funcs = "\n".join(_routine_ps(n) for n in ("Write-Log", "Invoke-NativeLogged", "Invoke-Pip"))
    command = (funcs + f"\n$DryRun = $false; $script:LogFile = {ps_quote(log)}; "
               f"$rc = Invoke-Pip {ps_quote(fake)} @('install', 'x'); [Console]::Out.WriteLine('RC=' + $rc)")
    r = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=120)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert "RC=3" in out and "pip-error-line" in out and "ARGS -m pip install x" in out, out
    text = log.read_text(encoding="utf-8-sig")
    assert "ARGS -m pip install x --disable-pip-version-check --retries 3 --timeout 60" in text, text
    assert "pip-error-line" in text, text
    assert "--log" not in text
    assert [p.name for p in log.parent.iterdir()] == ["fake py", "setup log.log"]


# --- installer i18n, task 4: -UiLanguage --------------------------------------

def _ui_settings(sb):
    (sb.root / "installer").mkdir(exist_ok=True)
    shutil.copyfile(PROJECT_ROOT / "installer" / "set_ui_language.py", sb.root / "installer" / "set_ui_language.py")
    return Path(sandbox_env(sb, test_mode=False)["APPDATA"]) / "Scribby" / "settings.json"


def test_ui_language_written_after_success(sb):
    settings = _ui_settings(sb)
    r = _run_setup(sb, "-VenvOnly", "-SkipEngine", "-UiLanguage", "de")
    assert r.returncode == 0, _out(r)
    assert "Interface language set to de" in _out(r), _out(r)
    assert json.loads(settings.read_text(encoding="utf-8"))["ui_language"] == "de"


def test_ui_language_failure_only_warns(sb):
    settings = _ui_settings(sb)
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_bytes(b"not json")
    r = _run_setup(sb, "-VenvOnly", "-SkipEngine", "-UiLanguage", "de")
    assert r.returncode == 0, _out(r)
    assert "Could not save the interface language (de)" in _out(r), _out(r)
    assert settings.read_bytes() == b"not json"


def test_ui_language_not_written_on_dry_run(sb):
    settings = _ui_settings(sb)
    r = _run_setup(sb, "-DryRun", "-UiLanguage", "de")
    assert r.returncode == 0, _out(r)
    assert not settings.exists() and "Interface language" not in _out(r), _out(r)
