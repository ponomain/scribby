"""Sandbox harness for the uninstall script tests.

uninstall.ps1 deletes data for good, so no test ever runs the project's own
copy. Every run goes through this module, which:

- builds a fake user profile inside the test's tmp_path (make_sandbox) and
  copies uninstall.ps1 into a fake program folder there;
- passes every hidden root parameter, sets SCRIBBY_UNINSTALL_TEST=1 and
  SCRIBBY_UNINSTALL_SANDBOX=<base> (the script's own test mode refuses any
  root outside that folder, and refuses a folder without SANDBOX_MARKER);
- points APPDATA, LOCALAPPDATA, TEMP, TMP, USERPROFILE and HF_HOME into
  <base>/_env, so a code path that wrongly falls back to $env: still lands
  in the sandbox (PowerShell may write its own caches there; snapshot()
  ignores that folder);
- asserts before every launch that the script is the sandbox copy, that it is
  not inside the project folder and that every root is inside the sandbox.
"""
from __future__ import annotations

import contextlib
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Literal

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_NAME = "uninstall.ps1"
SANDBOX_MARKER = ".scribby-uninstall-sandbox"
ENV_DIR = "_env"
ROOT_MARKERS = ("setup.ps1", "scribby_version.py", "gui_pyside/main.py")

POWERSHELL = [
    os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                 "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
    "-NoProfile", "-ExecutionPolicy", "Bypass",
]

# Hidden parameter name -> Sandbox attribute. ShortcutDirs is a list.
ROOT_PARAMS = {
    "ProgramRoot": "root",
    "AppDataRoot": "appdata",
    "TempRoot": "temp",
    "HubCache": "hub",
    "DocumentsRoot": "documents",
    "UserProfileRoot": "userprofile",
    "ShortcutDirs": ("programs", "desktop"),
    "RegistryValuesJson": "registry_json",
}
# powershell.exe -File cannot bind an array from the command line ("a,b" stays
# one string), so the script splits each ShortcutDirs value on this character
# (never valid inside a Windows path).
LIST_SEPARATOR = "|"

_DROPPED_ENV = {
    "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HF_TOKEN_PATH",
    "HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE", "XDG_CACHE_HOME",
    "SCRIBBY_UNINSTALL_TEST", "SCRIBBY_UNINSTALL_SANDBOX",
}


@dataclass
class Sandbox:
    base: Path          # holds SANDBOX_MARKER; every root lives inside it
    root: Path          # the fake program folder (uninstall.ps1 copy inside)
    appdata: Path       # stands for %APPDATA% (the script adds \Scribby)
    temp: Path          # stands for %TEMP%
    hub: Path           # the Hugging Face hub cache folder itself
    documents: Path
    userprofile: Path
    programs: Path      # Start menu Programs
    desktop: Path
    registry_json: Path

    @property
    def script(self) -> Path:
        return self.root / SCRIPT_NAME

    @property
    def downloads(self) -> Path:
        return self.userprofile / "Downloads"


def _norm(path: os.PathLike | str) -> str:
    return os.path.normcase(os.path.abspath(os.fspath(path)))


def is_strictly_inside(path: os.PathLike | str, base: os.PathLike | str) -> bool:
    p, b = _norm(path), _norm(base)
    try:
        return p != b and os.path.commonpath([p, b]) == b
    except ValueError:  # different drives
        return False


def is_really_inside(path: os.PathLike | str, base: os.PathLike | str) -> bool:
    """is_strictly_inside on the real paths: a junction or symlink on the way
    is resolved first, so a link inside the sandbox cannot lead out of it."""
    return is_strictly_inside(os.path.realpath(path), os.path.realpath(base))


def write_root_markers(folder: Path) -> None:
    """The three files the script requires in a program folder."""
    for rel in ROOT_MARKERS:
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# marker\n", encoding="ascii")


def make_sandbox(tmp_path: Path, root_name: str = "Scribby") -> Sandbox:
    base = tmp_path / "sandbox"
    user = base / "user"
    appdata = user / "AppData" / "Roaming"
    sb = Sandbox(
        base=base,
        root=user / root_name,
        appdata=appdata,
        temp=user / "AppData" / "Local" / "Temp",
        hub=user / ".cache" / "huggingface" / "hub",
        documents=user / "Documents",
        userprofile=user,
        programs=appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        desktop=user / "Desktop",
        registry_json=base / "registry.json",
    )
    for folder in (sb.root, sb.appdata, sb.temp, sb.hub, sb.documents,
                   sb.programs, sb.desktop, sb.downloads):
        folder.mkdir(parents=True, exist_ok=True)
    for rel in ("AppData/Roaming", "AppData/Local", "Temp", "user", "hf"):
        (base / ENV_DIR / rel).mkdir(parents=True, exist_ok=True)
    (base / SANDBOX_MARKER).write_text("", encoding="ascii")
    shutil.copyfile(PROJECT_ROOT / SCRIPT_NAME, sb.script)
    sb.registry_json.write_text("{}", encoding="ascii")
    return sb


# What fake_install() puts outside the program folder (names relative to
# the roots, so tests can check them).
FAKE_APPDATA_FILES = (
    "settings.json", ".settings-1a2b.tmp", "verified_model_hashes.json", "verified_summary_models.json",
    "glossaries/legal.json", "glossaries/.legal-3f.json.tmp", "pii_patterns/ids.json",
    "speaker_profiles/alice.json", "speaker_profiles/.profiles.lock", "summary_templates/meeting.md",
)
FAKE_LIVE_FILES = ("live_recording_x.wav", "live_recording_x_transcript_speakers.txt")
FAKE_CHUNK_DIR = "scribby_live_chunks_k3j"
FAKE_SETUP_LOG = "scribby-setup-20261126-101500.log"
FAKE_INSTALLER_LOG = "scribby-installer-20261127-101500.log"
FAKE_MODEL = "models--Systran--faster-whisper-tiny"
FAKE_MANIFEST = ("setup.ps1", "scribby_version.py", "gui_pyside/main.py", "gui_pyside/workers.py",
                 "README.md", SCRIPT_NAME, "uninstall-manifest.txt")
# The installer's private Python (<root>\python\, marker written last by
# installer-helper.ps1 InstallPython).
PYTHON_MARKER = "scribby-python.txt"
FAKE_PYTHON_FILES = ("python.exe", "pythonw.exe", "python312.dll", "Lib/os.py")


def registry_values(sb: Sandbox) -> dict[str, Any]:
    """The fake registry fake_install writes: three Scribby values, two
    others, and the installer's Installed apps entry (UninstallKey) for this
    root."""
    return {
        "MuiCache": [f"{sb.root}\\venv_gui\\Scripts\\pythonw.exe.FriendlyAppName",
                     f"{sb.root}\\python\\pythonw.exe.FriendlyAppName",
                     "C:\\Other\\app.exe.FriendlyAppName"],
        "Store": [f"{sb.root}\\venv312\\Scripts\\python.exe", f"{sb.root}2\\venv312\\Scripts\\python.exe"],
        "UninstallKey": {"InstallLocation": str(sb.root)},
    }


def write_private_python(folder: Path, marker: bool = True) -> None:
    """A fake installer Python in folder (normally <root>\\python)."""
    for rel in FAKE_PYTHON_FILES:
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"")
    if marker:
        (folder / PYTHON_MARKER).write_text("version=3.12.16\r\nsha256=x\r\n", encoding="ascii")


# IShellLinkW through ctypes: WScript.Shell loses letters outside the ANSI code
# page, and the scripts' own C# helper is the code under test.
# The numbers are vtable slots, in the order of shobjidl_core.h and objidl.h.


@contextlib.contextmanager
def _shell_link():
    """call(slot, *args) on IShellLinkW, and the same on its IPersistFile."""
    ole32 = ctypes.windll.ole32

    def guid(text):
        return ctypes.create_string_buffer(uuid.UUID(text).bytes_le, 16)

    def caller(pointer):
        def call(slot, *args):
            table = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            proto = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *(type(a) for a in args))
            hr = proto(table[slot])(pointer, *args)
            if hr < 0 and slot != 2:  # Release returns a count
                raise ctypes.WinError(hr)
        return call

    initialized = ole32.CoInitialize(None) >= 0
    link, file = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        hr = ole32.CoCreateInstance(guid("00021401-0000-0000-C000-000000000046"), None, 1,
                                    guid("000214F9-0000-0000-C000-000000000046"), ctypes.byref(link))
        assert hr == 0, hex(hr & 0xFFFFFFFF)
        caller(link)(0, guid("0000010B-0000-0000-C000-000000000046"), ctypes.pointer(file))
        yield caller(link), caller(file)
    finally:
        for pointer in (file, link):
            if pointer:
                caller(pointer)(2)
        if initialized:
            ole32.CoUninitialize()


def read_shortcut(lnk: Path) -> dict[str, str]:
    with _shell_link() as (link, file):
        file(5, ctypes.c_wchar_p(str(lnk)), ctypes.c_ulong(0))
        buffer = ctypes.create_unicode_buffer(4096)
        text, size, index = ctypes.cast(buffer, ctypes.c_wchar_p), ctypes.c_int(4096), ctypes.c_int()
        got = {}
        link(3, text, size, ctypes.c_void_p(), ctypes.c_ulong(0))
        got["Target"] = buffer.value
        link(10, text, size)
        got["Arguments"] = buffer.value
        link(8, text, size)
        got["WorkDir"] = buffer.value
        link(16, text, size, ctypes.pointer(index))
        got["Icon"] = f"{buffer.value},{index.value}"
        return got


def make_shortcut(sb: Sandbox, lnk: Path, target: os.PathLike | str, arguments: str = "") -> None:
    """A real .lnk, only ever inside the sandbox."""
    assert is_strictly_inside(lnk, sb.base) and is_really_inside(lnk, sb.base), lnk
    with _shell_link() as (link, file):
        link(20, ctypes.c_wchar_p(str(target)))
        link(11, ctypes.c_wchar_p(arguments))
        file(6, ctypes.c_wchar_p(str(lnk)), ctypes.c_int(1))
    assert lnk.is_file(), lnk


def fake_install(sb: Sandbox, git: Literal[None, "dir", "file"] = None, shortcuts: bool = True) -> None:
    """A complete fake install: the program folder (with the installer's
    private python\\), %APPDATA%\\Scribby, Live files, a chunk folder, a setup
    log and an installer log, one model in the hub, the fake registry and
    (unless shortcuts=False) the outside Scribby.lnk shortcuts."""
    write_root_markers(sb.root)
    for rel in FAKE_MANIFEST:
        target = sb.root / rel
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x\n", encoding="ascii")
    (sb.root / "uninstall-manifest.txt").write_text("\n".join(sorted(FAKE_MANIFEST)) + "\n", encoding="ascii")
    for venv in ("venv312", "venv_gui"):
        (sb.root / venv / "Scripts").mkdir(parents=True, exist_ok=True)
        (sb.root / venv / "Lib" / "site-packages").mkdir(parents=True, exist_ok=True)
        (sb.root / venv / "pyvenv.cfg").write_text("home = C:\\Python312\n", encoding="ascii")
        (sb.root / venv / "Scripts" / "python.exe").write_bytes(b"")
        (sb.root / venv / "Lib" / "site-packages" / "mod.py").write_text("x = 1\n", encoding="ascii")
    write_private_python(sb.root / "python")
    for cache in ("__pycache__", "gui_pyside/__pycache__", ".pytest_cache"):
        (sb.root / cache).mkdir(parents=True, exist_ok=True)
        (sb.root / cache / "a.cpython-312.pyc").write_bytes(b"\0" * 10)
    for lnk in ("Uninstall Scribby.lnk", "Transcribe (drag audio here).lnk"):
        (sb.root / lnk).write_bytes(b"L")

    scribby_appdata = sb.appdata / "Scribby"
    for rel in FAKE_APPDATA_FILES:
        target = scribby_appdata / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("{}", encoding="ascii")
    live = sb.temp / "Scribby" / "live_recordings"
    live.mkdir(parents=True, exist_ok=True)
    for name in FAKE_LIVE_FILES:
        (live / name).write_bytes(name.encode("ascii"))
    (sb.temp / FAKE_CHUNK_DIR).mkdir(exist_ok=True)
    (sb.temp / FAKE_CHUNK_DIR / "chunk_1.wav").write_bytes(b"RIFF")
    (sb.temp / FAKE_SETUP_LOG).write_text("log\n", encoding="ascii")
    (sb.temp / FAKE_INSTALLER_LOG).write_text("log\n", encoding="ascii")
    model = sb.hub / FAKE_MODEL / "snapshots" / "abc"
    model.mkdir(parents=True, exist_ok=True)
    (model / "model.bin").write_bytes(b"\0" * 2048)
    (sb.hub / ".locks" / FAKE_MODEL).mkdir(parents=True, exist_ok=True)
    (sb.hub / ".locks" / FAKE_MODEL / "abc.lock").write_bytes(b"")
    sb.registry_json.write_text(json.dumps(registry_values(sb)), encoding="utf-8")
    if shortcuts:
        target = sb.root / "venv_gui" / "Scripts" / "pythonw.exe"
        make_shortcut(sb, sb.programs / "Scribby.lnk", target, f'"{sb.root}\\gui_pyside\\main.py"')
        make_shortcut(sb, sb.desktop / "Scribby.lnk", target, f'"{sb.root}\\gui_pyside\\main.py"')

    if git == "dir":
        (sb.root / ".git" / "objects").mkdir(parents=True, exist_ok=True)
        (sb.root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="ascii")
    elif git == "file":
        (sb.root / ".git").write_text("gitdir: ../elsewhere/.git/worktrees/x\n", encoding="ascii")


def sandbox_env(sb: Sandbox, test_mode: bool = True) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k.upper() not in _DROPPED_ENV}
    fake = sb.base / ENV_DIR
    user = str(fake / "user")
    drive, rest = os.path.splitdrive(user)
    env.update({
        "APPDATA": str(fake / "AppData" / "Roaming"),
        "LOCALAPPDATA": str(fake / "AppData" / "Local"),
        "TEMP": str(fake / "Temp"),
        "TMP": str(fake / "Temp"),
        "TMPDIR": str(fake / "Temp"),  # first in tempfile.gettempdir(): never the real one
        "USERPROFILE": user,
        "HOMEDRIVE": drive,
        "HOMEPATH": rest,
        "HF_HOME": str(fake / "hf"),
    })
    if test_mode:
        env["SCRIBBY_UNINSTALL_TEST"] = "1"
        env["SCRIBBY_UNINSTALL_SANDBOX"] = str(sb.base)
    return env


def _assert_safe_script(sb: Sandbox) -> None:
    script = Path(sb.script)
    assert script.name == SCRIPT_NAME, script
    assert not is_strictly_inside(script, PROJECT_ROOT), f"refusing the project's own copy: {script}"
    assert not is_strictly_inside(PROJECT_ROOT, sb.base) and _norm(PROJECT_ROOT) != _norm(sb.base), \
        f"the sandbox must not contain the project folder: {sb.base}"
    assert is_strictly_inside(sb.base, tempfile.gettempdir()), \
        f"the sandbox must be a temporary folder: {sb.base}"
    assert is_really_inside(sb.base, tempfile.gettempdir()), f"the sandbox is reached through a link: {sb.base}"
    assert not is_really_inside(script, PROJECT_ROOT), f"refusing the project's own copy: {script}"
    assert is_strictly_inside(script, sb.base) and is_really_inside(script, sb.base), \
        f"script outside the sandbox: {script}"


def _root_args(sb: Sandbox, overrides: dict[str, Any] | None,
               allow_outside: Iterable[str]) -> list[str]:
    values: dict[str, Any] = {}
    for name, attr in ROOT_PARAMS.items():
        if isinstance(attr, tuple):
            values[name] = [getattr(sb, a) for a in attr]
        else:
            values[name] = getattr(sb, attr)
    for name, value in (overrides or {}).items():
        assert name in ROOT_PARAMS, f"unknown root parameter {name}"
        values[name] = value
    exempt = set(allow_outside)
    args: list[str] = []
    for name, value in values.items():
        if value is None:
            continue
        items = value if isinstance(value, list) else [value]
        for item in items:
            if name in exempt and (not os.path.isabs(item) or (is_strictly_inside(item, sb.base.parent)
                                                                and is_really_inside(item, sb.base.parent))):
                continue  # deliberately outside: still within this test's tmp_path
            # Lexically AND on the real path (no junction inside the sandbox leading out).
            assert is_strictly_inside(item, sb.base) and is_really_inside(item, sb.base), \
                f"{name} outside the sandbox: {item}"
        args += [f"-{name}", LIST_SEPARATOR.join(str(i) for i in items)]
    return args


def _skip_if_elevated(args: tuple[str, ...]) -> None:
    # uninstall.ps1 exits 3 for -FromUninstaller from an administrator, as on CI runners.
    if "-FromUninstaller" in args and ctypes.windll.shell32.IsUserAnAdmin():
        pytest.skip("uninstall.ps1 refuses -FromUninstaller when elevated")


def run_uninstall(sb: Sandbox, *args: str, stdin: str | None = None, timeout: int = 120,
                  overrides: dict[str, Any] | None = None, test_mode: bool = True,
                  allow_outside: Iterable[str] = (), encoding: str = "oem",
                  errors: str = "replace", before: str = "") -> subprocess.CompletedProcess:
    """Run the sandbox copy with every hidden root. overrides: parameter name
    -> value, None drops it. allow_outside: parameter names whose value may be
    relative or outside the sandbox (but then inside this test's tmp_path).
    encoding/errors: how stdout/stderr are decoded (a console run writes the
    OEM code page; -FromUninstaller writes UTF-8, as Inno reads it).
    before: PowerShell code run first in the same session."""
    _skip_if_elevated(args)
    _assert_safe_script(sb)
    script_args = _root_args(sb, overrides, allow_outside) + list(args)
    cmd = POWERSHELL + ["-File", str(sb.script)] + script_args
    if before:
        quoted = " ".join(a if a.startswith("-") else ps_quote(a) for a in script_args)
        cmd = POWERSHELL + ["-Command", f"{before}; & {ps_quote(sb.script)} {quoted}; exit $LASTEXITCODE"]
    kwargs: dict[str, Any] = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    return subprocess.run(cmd, capture_output=True, encoding=encoding, errors=errors,
                          env=sandbox_env(sb, test_mode), cwd=str(sb.base), timeout=timeout,
                          **kwargs)


# Runs inside its own hidden console (CREATE_NO_WINDOW), so the child's stdin
# is that console and [Console]::IsInputRedirected is false, exactly as for a
# double-clicked shortcut. stdout goes to a file. Keys are typed into the
# console input buffer (WriteConsoleInputW) only after the awaited text
# appeared, and the host records whether the child was still running after
# `hold` seconds: that is how a test sees "Press Enter to close." actually wait.
_CONSOLE_HOST = r'''
import ctypes, json, subprocess, sys, time
from ctypes import wintypes

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32 = ctypes.WinDLL("user32")
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
u32.VkKeyScanW.argtypes = [wintypes.WCHAR]
u32.VkKeyScanW.restype = ctypes.c_short


class KEY_EVENT_RECORD(ctypes.Structure):
    _fields_ = [("bKeyDown", wintypes.BOOL), ("wRepeatCount", wintypes.WORD),
                ("wVirtualKeyCode", wintypes.WORD), ("wVirtualScanCode", wintypes.WORD),
                ("UnicodeChar", wintypes.WCHAR), ("dwControlKeyState", wintypes.DWORD)]


class EVENT(ctypes.Union):
    _fields_ = [("KeyEvent", KEY_EVENT_RECORD)]


class INPUT_RECORD(ctypes.Structure):
    _fields_ = [("EventType", wintypes.WORD), ("Event", EVENT)]


def type_keys(text):
    h = k32.CreateFileW("CONIN$", 0xC0000000, 3, None, 3, 0, None)
    if h in (None, wintypes.HANDLE(-1).value):
        raise OSError(ctypes.get_last_error(), "CONIN$")
    recs = (INPUT_RECORD * (2 * len(text)))()
    for i, ch in enumerate(text):
        vk = 0x0D if ch == "\r" else (u32.VkKeyScanW(ch) & 0xFF)
        for j, down in enumerate((True, False)):
            rec = recs[2 * i + j]
            rec.EventType = 1  # KEY_EVENT
            key = rec.Event.KeyEvent
            key.bKeyDown, key.wRepeatCount, key.wVirtualKeyCode, key.UnicodeChar = down, 1, vk, ch
    done = wintypes.DWORD()
    ok = k32.WriteConsoleInputW(wintypes.HANDLE(h), recs, len(recs), ctypes.byref(done))
    k32.CloseHandle(wintypes.HANDLE(h))
    if not ok or done.value != len(recs):
        raise OSError(ctypes.get_last_error(), "WriteConsoleInputW")


cfg = json.load(open(sys.argv[1], encoding="utf-8"))
held, error, code = [], None, None
conin = open("CONIN$", "r")
with open(cfg["out"], "wb") as out:
    proc = subprocess.Popen(cfg["cmd"], stdin=conin, stdout=out, stderr=subprocess.STDOUT,
                            env=cfg["env"], cwd=cfg["cwd"])
    try:
        for wait_for, hold, keys in cfg["steps"]:
            deadline = time.monotonic() + cfg["timeout"]
            while wait_for.encode("ascii") not in open(cfg["out"], "rb").read():
                if proc.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("never printed: " + wait_for)
                time.sleep(0.1)
            time.sleep(hold)
            held.append(proc.poll() is None)
            type_keys(keys)
        code = proc.wait(timeout=cfg["timeout"])
    except Exception as exc:
        error = repr(exc)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=30)
json.dump({"returncode": code, "held": held, "error": error}, open(cfg["result"], "w", encoding="utf-8"))
'''


def run_in_console(work: Path, cmd: list[str], env: dict[str, str], cwd: Path,
                   steps: Iterable[tuple[str, float, str]] = (), timeout: int = 60) -> dict[str, Any]:
    """Run cmd with a real console as stdin (see _CONSOLE_HOST). steps:
    (text to wait for, seconds to wait after it, keys to type; "\\r" = Enter).
    Returns returncode (None if it had to be killed), held (per step: still
    running after the wait), error and stdout."""
    work.mkdir(parents=True, exist_ok=True)
    host, cfg_path = work / "console_host.py", work / "console_host.json"
    out, result = work / "console_out.txt", work / "console_result.json"
    steps = [list(s) for s in steps]
    host.write_text(_CONSOLE_HOST, encoding="utf-8")
    cfg_path.write_text(json.dumps({"cmd": cmd, "env": env, "cwd": str(cwd), "steps": steps,
                                    "timeout": timeout, "out": str(out), "result": str(result)}),
                        encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(host), str(cfg_path)], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW, stdin=subprocess.DEVNULL,
                   capture_output=True, timeout=timeout * (len(steps) + 1) + 60)
    data = json.loads(result.read_text(encoding="utf-8"))
    data["stdout"] = out.read_bytes().decode("oem", errors="replace")
    return data


def run_uninstall_in_console(sb: Sandbox, *args: str, steps: Iterable[tuple[str, float, str]] = (),
                             timeout: int = 60) -> dict[str, Any]:
    """run_uninstall, but with stdin a real console (not redirected), as when
    the shortcut is double-clicked. Host files live next to the sandbox."""
    _skip_if_elevated(args)
    _assert_safe_script(sb)
    cmd = POWERSHELL + ["-File", str(sb.script)] + _root_args(sb, None, ()) + list(args)
    return run_in_console(sb.base.parent / "console", cmd, sandbox_env(sb), sb.base, steps, timeout)


def ps_quote(value: os.PathLike | str) -> str:
    """A PowerShell single-quoted literal (no expansion of $ or wildcards)."""
    return "'" + os.fspath(value).replace("'", "''") + "'"


def hold_open(sb: Sandbox, path: os.PathLike | str) -> subprocess.Popen:
    """A helper powershell that holds `path` open with FileShare.None until
    killed; returns once the file is held."""
    proc = subprocess.Popen(
        POWERSHELL + ["-Command",
                      f"$f = [IO.File]::Open({ps_quote(path)}, 'Open', 'Read', 'None'); "
                      "[Console]::Out.WriteLine('ready'); [Console]::Out.Flush(); Start-Sleep 120"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        cwd=str(sb.base), text=True)
    assert proc.stdout.readline().strip() == "ready"
    return proc


def call_ps(sb: Sandbox, snippet: str, env: dict | None = None, timeout: int = 120) -> Any:
    """Dot-source the sandbox copy (functions only) and return the snippet's
    output as JSON. Non-ASCII is escaped inside PowerShell, so the console code
    page cannot garble paths. env: extra variables, None removes one.
    Empty output -> None."""
    _assert_safe_script(sb)
    command = (
        f". {ps_quote(sb.script)}; "
        f"$__j = $({snippet}) | ConvertTo-Json -Compress -Depth 6; "
        "if ($null -ne $__j) { [regex]::Replace([string]$__j, '[^\\x00-\\x7F]', "
        "{ param($m) '\\u{0:x4}' -f [int][char]$m.Value }) }"
    )
    run_env = sandbox_env(sb)
    for key, value in (env or {}).items():
        if value is None:
            run_env.pop(key, None)
        else:
            run_env[key] = value
    proc = subprocess.run(POWERSHELL + ["-Command", command], capture_output=True, encoding="oem",
                          errors="replace", env=run_env, cwd=str(sb.base),
                          stdin=subprocess.DEVNULL, timeout=timeout)
    if proc.returncode != 0 or proc.stderr.strip():
        raise RuntimeError(f"powershell failed ({proc.returncode}): {proc.stderr.strip()}")
    out = proc.stdout.strip()
    return json.loads(out) if out else None


def snapshot(path: Path) -> dict[str, tuple[bool, int, int]]:
    """relative path -> (is_link_or_junction, size, mtime_ns) for the whole
    tree, never following links. The top-level _env folder is skipped."""
    result: dict[str, tuple[bool, int, int]] = {}
    root = os.fspath(path)

    def walk(folder: str) -> None:
        with os.scandir(folder) as it:
            for entry in it:
                rel = os.path.relpath(entry.path, root)
                if folder == root and entry.name == ENV_DIR:
                    continue
                link = entry.is_symlink() or os.path.isjunction(entry.path)
                is_dir = entry.is_dir(follow_symlinks=False)
                if is_dir and not link:
                    # NTFS updates a folder's own timestamp lazily (it drifts by
                    # a millisecond with no change inside); its children are
                    # what count, so a folder records only that it exists.
                    result[rel] = (False, 0, 0)
                    walk(entry.path)
                else:
                    st = os.lstat(entry.path)  # fresh, not scandir's cached copy
                    result[rel] = (link, st.st_size, st.st_mtime_ns)

    if os.path.isdir(root):
        walk(root)
    return result


def make_junction(link: Path, target: Path) -> None:
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                   check=True, capture_output=True)
    assert os.path.isjunction(link), link
