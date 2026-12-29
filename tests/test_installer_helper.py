"""installer\\installer-helper.ps1: the checkable logic of the .exe installer.

The helper prints one machine-readable "CODE|field|field" line per result on
stdout (UTF-8, no BOM) and nothing else; the Inno Pascal code parses them.
Everything here runs in tmp_path: no real Scribby installation, no network
(-SkipNetwork), no download, no process is stopped. The InstallPython happy
path uses the spike archive only if it is present with the pinned hash.
"""

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

import uninstall_harness as uh
from uninstall_harness import POWERSHELL, PROJECT_ROOT

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script")

HELPER = PROJECT_ROOT / "installer" / "installer-helper.ps1"
PY_VERSION = "3.12.16"
PY_SHA256 = "96694b50dcfde13d56e40346ddaa552a9cd650290e9b933cecf83c1d82226960"
SPIKE_ARCHIVE = Path(r"C:\scribby-spike\download\py.tar.gz")
VCRUNTIME_DLLS = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
GOOD_SMI = "NVIDIA GeForce RTX 5070 Ti Laptop GPU, 581.42"
PREFLIGHT_CODES = ("BLOCK|", "WARN|", "END")


def _uninstaller_refused_lines():
    """The exact parametrized lines of test_uninstall_sync's refusal test."""
    import test_uninstall_sync as tus

    for mark in getattr(tus.test_manifest_with_parent_reference_is_refused, "pytestmark", []):
        if mark.name == "parametrize" and mark.args[0] == "line":
            return list(mark.args[1])
    raise AssertionError("test_manifest_with_parent_reference_is_refused lost its parametrize list")


@pytest.fixture
def env(tmp_path):
    """The real environment minus any token, with profile folders in tmp_path."""
    fake = tmp_path / "_env"
    clean = {k: v for k, v in os.environ.items() if k.upper() not in uh._DROPPED_ENV}
    clean.update({
        "APPDATA": str(fake / "AppData" / "Roaming"),
        "LOCALAPPDATA": str(fake / "AppData" / "Local"),
        "TEMP": str(fake / "Temp"),
        "TMP": str(fake / "Temp"),
        "USERPROFILE": str(fake / "user"),
        "HF_HOME": str(fake / "hf"),
    })
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "USERPROFILE"):
        Path(clean[key]).mkdir(parents=True, exist_ok=True)
    return clean


def run_helper(env, action, *args, timeout=180):
    cmd = POWERSHELL + ["-File", str(HELPER), "-Action", action, *[str(a) for a in args]]
    r = subprocess.run(cmd, capture_output=True, env=env, timeout=timeout)
    out = r.stdout.decode("utf-8")  # strict: the helper promises UTF-8
    assert not out.startswith("\ufeff"), "stdout must not start with a BOM"
    return r.returncode, out.splitlines(), r.stderr.decode("utf-8", errors="replace")


def _drive(path):
    return os.path.splitdrive(str(path))[0].upper()


@pytest.fixture
def system32(tmp_path):
    folder = tmp_path / "System32"
    folder.mkdir()
    for name in VCRUNTIME_DLLS:
        (folder / name).write_bytes(b"MZ")
    return folder


def preflight(env, root, system32, **over):
    drive = _drive(root)
    opts = {
        "MinDriverMajor": 580, "MinFreeGbApp": 13, "MinFreeGbProfile": 11, "NoNvidiaPolicy": "warn",
        "NvidiaSmiOutput": GOOD_SMI, "FreeGbJson": json.dumps({drive: 500}), "ProcessesJson": "[]",
        "LongPathsEnabled": 1, "System32Dir": system32,
    }
    opts.update(over)
    # -UnreachableHosts fakes the network check (no host is contacted);
    # without it the network is skipped entirely.
    args = ["-Root", root] if "UnreachableHosts" in opts else ["-Root", root, "-SkipNetwork"]
    for key, value in opts.items():
        args += [f"-{key}", value]
    code, lines, err = run_helper(env, "Preflight", *args)
    assert code == 0, (lines, err)
    assert lines and lines[-1] == "END", (lines, err)
    assert all(line.startswith(PREFLIGHT_CODES) for line in lines), lines
    return lines


@pytest.fixture
def root(tmp_path):
    folder = tmp_path / "Programs" / "Scribby"
    folder.mkdir(parents=True)
    return folder


# --------------------------------------------------------------------------
# Preflight
# --------------------------------------------------------------------------

def test_preflight_clean_machine_prints_only_end(env, root, system32):
    assert preflight(env, root, system32) == ["END"]


@pytest.mark.parametrize("policy", ["warn", "block"])
def test_preflight_no_nvidia_warns_or_blocks(env, root, system32, policy):
    lines = preflight(env, root, system32, NvidiaSmiOutput="", NoNvidiaPolicy=policy)
    expected = "WARN|no_nvidia" if policy == "warn" else "BLOCK|no_nvidia"
    assert expected in lines and len(lines) == 2, lines


def test_preflight_old_driver_warns(env, root, system32):
    lines = preflight(env, root, system32, NvidiaSmiOutput="NVIDIA GeForce RTX 3060, 566.03")
    assert lines == ["WARN|driver_old|566", "END"]


def test_preflight_disk_blocks_with_numbers(env, root, system32):
    drive = _drive(root)
    lines = preflight(env, root, system32, FreeGbJson=json.dumps({drive: 5}))
    assert f"BLOCK|disk_app|5|13|{drive}" in lines, lines


def test_preflight_profile_disk_warns(env, root, system32):
    drive = _drive(root)
    # Same drive for the app and the profile: the warning needs room for both (13 + 11).
    lines = preflight(env, root, system32, FreeGbJson=json.dumps({drive: 20.5}))
    assert lines == [f"WARN|disk_profile|20.5|{drive}", "END"]


def test_preflight_running_scribby_blocks(env, root, system32):
    procs = [r"C:\Windows\explorer.exe", str(root / "venv_gui" / "Scripts" / "pythonw.exe")]
    assert "BLOCK|running" in preflight(env, root, system32, ProcessesJson=json.dumps(procs))


@pytest.mark.parametrize("sub", ["venv312\\Scripts\\python.exe", "python\\python.exe"])
def test_preflight_running_engine_or_private_python_blocks(env, root, system32, sub):
    procs = [{"ExecutablePath": str(root / sub)}]
    assert "BLOCK|running" in preflight(env, root, system32, ProcessesJson=json.dumps(procs))


def test_preflight_other_copy_not_running(env, root, system32):
    other = Path(str(root) + "2") / "venv_gui" / "Scripts" / "pythonw.exe"
    lines = preflight(env, root, system32, ProcessesJson=json.dumps([str(other), str(root / "x.exe")]))
    assert "BLOCK|running" not in lines


def test_preflight_long_path(env, tmp_path, system32):
    long_root = tmp_path / ("p" * max(1, 80 - len(str(tmp_path)))) / "Scribby"
    assert len(str(long_root)) + 200 > 259
    lines = preflight(env, long_root, system32, LongPathsEnabled=0)
    assert f"BLOCK|path_long|{len(str(long_root))}" in lines
    assert not any(l.startswith("BLOCK|path_long") for l in preflight(env, long_root, system32))


@pytest.mark.parametrize("missing", [["msvcp140.dll"], ["msvcp140.dll", "vcruntime140_1.dll"]])
def test_preflight_vcruntime_missing_blocks_and_names_the_files(env, root, system32, missing):
    for name in missing:
        (system32 / name).unlink()
    assert f"BLOCK|no_vcruntime|{','.join(missing)}" in preflight(env, root, system32)


def test_preflight_several_blocks_together(env, root, system32):
    drive = _drive(root)
    (system32 / "vcruntime140.dll").unlink()
    procs = [str(root / "venv_gui" / "Scripts" / "pythonw.exe")]
    lines = preflight(env, root, system32, FreeGbJson=json.dumps({drive: 5}), ProcessesJson=json.dumps(procs),
                      NvidiaSmiOutput="", NoNvidiaPolicy="block")
    expected = {f"BLOCK|disk_app|5|13|{drive}", "BLOCK|running", "BLOCK|no_vcruntime|vcruntime140.dll",
                "BLOCK|no_nvidia"}
    assert expected <= set(lines), lines
    assert sum(l.startswith("BLOCK|") for l in lines) >= 4, lines


# The four hosts whose loss blocks the install (installer-helper.ps1 NetworkHosts).
BLOCKING_HOSTS = ["pypi.org", "download.pytorch.org", "github.com", "release-assets.githubusercontent.com"]
TORCH_FILES_HOST = "download-r2.pytorch.org"


def test_preflight_all_hosts_reachable_no_network_line(env, root, system32):
    lines = preflight(env, root, system32, UnreachableHosts="nothing.invalid")
    assert lines == ["END"], lines


def test_preflight_torch_file_host_unreachable_only_warns(env, root, system32):
    """User decision 2026-12-07: an unreachable download-r2.pytorch.org is a
    WARNING, never a BLOCK -- released installers must survive a PyTorch CDN
    move."""
    lines = preflight(env, root, system32, UnreachableHosts=TORCH_FILES_HOST)
    assert lines == [f"WARN|no_torch_files|{TORCH_FILES_HOST}", "END"], lines
    assert not any(l.startswith("BLOCK|") for l in lines), lines


@pytest.mark.parametrize("host", BLOCKING_HOSTS)
def test_preflight_other_host_unreachable_blocks(env, root, system32, host):
    lines = preflight(env, root, system32, UnreachableHosts=host)
    assert lines == [f"BLOCK|no_network|{host}", "END"], lines


def test_preflight_all_hosts_unreachable_blocks_four_warns_one(env, root, system32):
    lines = preflight(env, root, system32, UnreachableHosts=",".join(BLOCKING_HOSTS + [TORCH_FILES_HOST]))
    assert {l for l in lines if l.startswith("BLOCK|")} == {f"BLOCK|no_network|{h}" for h in BLOCKING_HOSTS}, lines
    assert f"WARN|no_torch_files|{TORCH_FILES_HOST}" in lines, lines


def test_bad_arguments_exit_2(env, root):
    code, lines, _ = run_helper(env, "Nope", "-Root", root)
    assert code == 2 and lines and lines[0].startswith("ERROR|")
    code, lines, _ = run_helper(env, "Preflight", "-Root", root, "-MinDriverMajor", "580",
                                "-NoNvidiaPolicy", "maybe", "-SkipNetwork")
    assert code == 2 and lines and lines[0].startswith("ERROR|")
    code, lines, _ = run_helper(env, "CompareVersion", "-Root", "relative\\x", "-New", "0.1.0")
    assert code == 2
    code, lines, _ = run_helper(env, "InstallPython", "-Root", root, "-Archive", root / "none.tar.gz",
                                "-Version", PY_VERSION, "-Sha256", "abc")
    assert code == 2 and lines and lines[0].startswith("FAIL|")


# --------------------------------------------------------------------------
# CheckPython / InstallPython
# --------------------------------------------------------------------------

def _check_python(env, root):
    code, lines, err = run_helper(env, "CheckPython", "-Root", root, "-Version", PY_VERSION, "-Sha256", PY_SHA256)
    assert code == 0, (lines, err)
    return lines


def _marker(root, version, sha=PY_SHA256):
    (root / "python").mkdir(parents=True, exist_ok=True)
    (root / "python" / "scribby-python.txt").write_text(
        f"version={version}\nsha256={sha}\ndate=2026-12-05T00:00:00Z\n", encoding="ascii")


def test_check_python_missing_and_mismatch(env, root):
    assert _check_python(env, root) == ["MISSING"]
    (root / "python").mkdir()
    assert _check_python(env, root) == ["MISSING"]
    _marker(root, "3.12.15")
    assert _check_python(env, root) == ["MISMATCH|3.12.15"]
    _marker(root, PY_VERSION, sha="0" * 64)
    assert _check_python(env, root) == [f"MISMATCH|{PY_VERSION}"]
    _marker(root, PY_VERSION)  # marker right, but no python.exe that answers
    assert _check_python(env, root) == [f"MISMATCH|{PY_VERSION}"]


def _old_python(root):
    (root / "python").mkdir(parents=True)
    (root / "python" / "python.exe").write_bytes(b"old")
    _marker(root, "3.12.15")
    return sorted(p.relative_to(root) for p in root.rglob("*"))


def _install(env, root, archive, sha, *extra, version=PY_VERSION):
    code, lines, err = run_helper(env, "InstallPython", "-Root", root, "-Archive", archive,
                                  "-Version", version, "-Sha256", sha, *extra)
    assert code == 0, (lines, err)
    return lines


def _make_tar_gz(path, members):
    with tarfile.open(path, "w:gz") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("members, wrong_hash, reason", [
    ({"python/python.exe": b"x"}, True, "FAIL|hash_mismatch"),
    (None, False, "FAIL|"),  # random bytes with their real hash: any FAIL reason
    ({"other/readme.txt": b"x"}, False, "FAIL|bad_archive"),
    ({"python/python.exe": b"not a program"}, False, "FAIL|version_check"),
], ids=["wrong_hash", "garbage", "no_python_folder", "not_a_program"])
def test_install_python_bad_archive_keeps_old(env, root, tmp_path, members, wrong_hash, reason):
    before = _old_python(root)
    archive = tmp_path / "py.tar.gz"
    if members is None:
        archive.write_bytes(os.urandom(4096))
        sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    else:
        sha = _make_tar_gz(archive, members)
    lines = _install(env, root, archive, "0" * 64 if wrong_hash else sha)
    if reason == "FAIL|":
        assert len(lines) == 1 and lines[0].startswith(reason), lines
    else:
        assert lines == [reason]
    assert sorted(p.relative_to(root) for p in root.rglob("*")) == before
    assert (root / "python" / "python.exe").read_bytes() == b"old"


def test_install_python_cleanup_never_follows_a_junction(env, root, tmp_path):
    # A leftover folder of an interrupted run is removed, but a junction in it
    # is removed as a link: the folder it points to survives.
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "victim.txt").write_text("keep")
    leftover = root / ".scribby-python-old-deadbeef"
    leftover.mkdir()
    (leftover / "old.txt").write_text("x")
    link = leftover / "link"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], check=True, capture_output=True)
    try:
        archive = tmp_path / "py.tar.gz"
        archive.write_bytes(os.urandom(2048))
        lines = _install(env, root, archive, hashlib.sha256(archive.read_bytes()).hexdigest())
        assert lines == ["FAIL|extract_failed"], lines
        assert not leftover.exists()
        assert (outside / "victim.txt").read_text() == "keep"
    finally:
        if os.path.isjunction(link):
            os.rmdir(link)


def _launcher_archive_or_skip(path):
    """An archive whose python\\python.exe really answers "<version> 64": the
    venv launcher of this test run plus a pyvenv.cfg pointing at its base
    Python. Returns (sha256, version)."""
    if sys.prefix == sys.base_prefix or sys.maxsize <= 2**32:
        pytest.skip("needs a 64-bit venv interpreter to borrow its launcher")
    cfg = f"home = {sys.base_prefix}\r\ninclude-system-site-packages = false\r\n".encode("utf-8")
    sha = _make_tar_gz(path, {"python/python.exe": Path(sys.executable).read_bytes(),
                              "python/pyvenv.cfg": cfg})
    return sha, ".".join(str(n) for n in sys.version_info[:3])


def test_install_python_swap_replaces_old_and_removes_parked(env, root, tmp_path):
    _old_python(root)
    archive = tmp_path / "py.tar.gz"
    sha, version = _launcher_archive_or_skip(archive)
    assert _install(env, root, archive, sha, version=version) == ["OK"]
    assert sorted(p.name for p in root.iterdir()) == ["python"]  # no temp or parked folder left
    assert (root / "python" / "python.exe").read_bytes() != b"old"


def test_install_python_failed_place_restores_old(env, root, tmp_path):
    before = _old_python(root)
    archive = tmp_path / "py.tar.gz"
    sha, version = _launcher_archive_or_skip(archive)
    assert _install(env, root, archive, sha, "-FailMove", "place", version=version) == ["FAIL|swap_failed"]
    assert sorted(p.relative_to(root) for p in root.rglob("*")) == before


def test_install_python_failed_place_and_undo_keeps_old_parked(env, root, tmp_path):
    # Swap and its undo both fail: python\ is gone, so the parked old folder is
    # the only copy left and must survive (orphaned but recoverable).
    _old_python(root)
    archive = tmp_path / "py.tar.gz"
    sha, version = _launcher_archive_or_skip(archive)
    lines = _install(env, root, archive, sha, "-FailMove", "place,restore", version=version)
    assert lines == ["FAIL|swap_failed"], lines
    assert not (root / "python").exists()
    parked = list(root.glob(".scribby-python-old-*"))
    assert len(parked) == 1, sorted(p.name for p in root.iterdir())
    assert (parked[0] / "python.exe").read_bytes() == b"old"
    assert "version=3.12.15" in (parked[0] / "scribby-python.txt").read_text(encoding="ascii")
    assert not list(root.glob(".scribby-python-new-*"))


def _spike_archive_or_skip():
    if not SPIKE_ARCHIVE.is_file():
        pytest.skip(f"{SPIKE_ARCHIVE} is not present (the test never downloads)")
    if hashlib.sha256(SPIKE_ARCHIVE.read_bytes()).hexdigest() != PY_SHA256:
        pytest.skip(f"{SPIKE_ARCHIVE} does not have the pinned SHA256")
    return SPIKE_ARCHIVE


@pytest.mark.slow
def test_install_python_real_archive_in_cyrillic_root(env, tmp_path):
    archive = _spike_archive_or_skip()
    root = tmp_path / "Тест Пользователь" / "Programs" / "Scribby"
    _old_python(root)
    assert _install(env, root, archive, PY_SHA256) == ["OK"]
    assert not (root / "python" / "scribby-python.txt").read_text(encoding="ascii").count("3.12.15")
    marker = dict(line.split("=", 1) for line in
                  (root / "python" / "scribby-python.txt").read_text(encoding="ascii").splitlines())
    assert marker["version"] == PY_VERSION and marker["sha256"] == PY_SHA256 and marker["date"]
    assert (root / "python" / "python.exe").stat().st_size > 1000
    assert sorted(p.name for p in root.iterdir()) == ["python"]  # no temp or old folder left
    assert _check_python(env, root) == ["OK"]


# --------------------------------------------------------------------------
# PruneStale
# --------------------------------------------------------------------------

def _manifests(root, tmp_path, old, new):
    (root / "uninstall-manifest.txt").write_text("# header\n" + "".join(l + "\n" for l in old), encoding="utf-8")
    new_path = tmp_path / "new-manifest.txt"
    new_path.write_text("# header\n" + "".join(l + "\n" for l in new), encoding="utf-8")
    return new_path


def _prune(env, root, new_manifest):
    code, lines, err = run_helper(env, "PruneStale", "-Root", root, "-NewManifest", new_manifest)
    assert code == 0, (lines, err)
    assert all(l.startswith(("REMOVED|", "SKIPPED|")) for l in lines), lines
    return lines


def test_prune_stale_removes_only_dropped_files(env, root, tmp_path):
    for name in ("a.py", "b.py", "uninstall-manifest.txt"):
        (root / name).write_text("x")
    (root / "sub").mkdir()
    (root / "sub" / "c.py").write_text("x")
    new = _manifests(root, tmp_path, ["a.py", "b.py", "sub/c.py", "uninstall-manifest.txt"],
                     ["a.py", "uninstall-manifest.txt"])
    lines = _prune(env, root, new)
    assert sorted(lines) == ["REMOVED|b.py", "REMOVED|sub\\c.py"]
    assert (root / "a.py").exists() and not (root / "b.py").exists() and not (root / "sub" / "c.py").exists()
    assert (root / "sub").is_dir()  # folders are never deleted
    assert _prune(env, root, new) == ["SKIPPED|b.py|missing", "SKIPPED|sub\\c.py|missing"]  # idempotent


def test_prune_stale_refuses_empty_or_missing_new_manifest(env, root, tmp_path):
    (root / "a.py").write_text("x")
    new = _manifests(root, tmp_path, ["a.py"], [])
    code, lines, _ = run_helper(env, "PruneStale", "-Root", root, "-NewManifest", new)
    assert code == 1 and lines[0].startswith("ERROR|") and (root / "a.py").exists()
    code, lines, _ = run_helper(env, "PruneStale", "-Root", root, "-NewManifest", tmp_path / "none.txt")
    assert code == 2 and (root / "a.py").exists()


def test_prune_stale_never_leaves_the_root(env, root, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    for name in ("outside.txt", "victim.txt"):
        (outside / name).write_text("keep")
    (root.parent / "outside.txt").write_text("keep")
    (root / "somedir").mkdir()
    (root / "somedir" / "inner.txt").write_text("keep")
    link = root / "link"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], check=True, capture_output=True)
    try:
        assert os.path.isjunction(link)
        old = ["..\\outside.txt", str(outside / "outside.txt"), "link\\victim.txt", "link", "somedir"]
        new = _manifests(root, tmp_path, old, ["keep.py"])
        lines = _prune(env, root, new)
        assert sorted(lines) == sorted([
            "SKIPPED|..\\outside.txt|unsafe_path",
            f"SKIPPED|{outside / 'outside.txt'}|unsafe_path",
            "SKIPPED|link\\victim.txt|link",
            "SKIPPED|link|link",
            "SKIPPED|somedir|directory",
        ]), lines
        assert (outside / "outside.txt").read_text() == "keep"
        assert (outside / "victim.txt").read_text() == "keep"
        assert (root.parent / "outside.txt").read_text() == "keep"
        assert (root / "somedir" / "inner.txt").read_text() == "keep"
        assert os.path.isjunction(link)
    finally:
        if os.path.isjunction(link):
            os.rmdir(link)  # removes the junction itself, never its target
    assert (outside / "victim.txt").exists()


@pytest.mark.parametrize("line", _uninstaller_refused_lines())
def test_manifest_rules_match_uninstaller(env, root, tmp_path, line):
    (root / "x").write_text("keep")
    new = _manifests(root, tmp_path, [line], ["keep.py"])
    lines = _prune(env, root, new)
    assert len(lines) == 1 and lines[0].startswith("SKIPPED|") and lines[0].endswith("|unsafe_path"), lines
    assert (root / "x").read_text() == "keep"


# --------------------------------------------------------------------------
# CompareVersion
# --------------------------------------------------------------------------

def _compare(env, root, installed, new):
    if installed is not None:
        (root / "scribby_version.py").write_text(f'"""doc"""\n\n__version__ = "{installed}"\n', encoding="utf-8")
    code, lines, err = run_helper(env, "CompareVersion", "-Root", root, "-New", new)
    assert code == 0, (lines, err)
    assert len(lines) == 1, lines
    return lines[0]


def test_compare_version_numeric_and_unknown(env, root):
    assert _compare(env, root, None, "0.1.0") == "NONE"
    assert _compare(env, root, "0.10.0", "0.9.0") == "OLDER|0.10.0"
    assert _compare(env, root, "0.9.0", "0.10.0") == "NEWER"
    assert _compare(env, root, "0.10.0", "0.10.0") == "SAME"
    assert _compare(env, root, "1.0.0", "0.99.99") == "OLDER|1.0.0"
    assert _compare(env, root, "dev", "0.1.0") == "UNKNOWN|dev"


def test_compare_version_unknown_text_is_sanitized(env, root):
    line = _compare(env, root, "x|y" + "z" * 60, "0.1.0")
    assert line.startswith("UNKNOWN|") and line.count("|") == 1 and len(line) <= len("UNKNOWN|") + 40
    (root / "scribby_version.py").write_text("nothing here\n", encoding="utf-8")
    code, lines, _ = run_helper(env, "CompareVersion", "-Root", root, "-New", "0.1.0")
    assert code == 0 and len(lines) == 1 and lines[0].startswith("UNKNOWN|")


# --------------------------------------------------------------------------
# UiLanguage
# --------------------------------------------------------------------------

def _ui_language(env, culture, settings=None):
    if settings is not None:
        f = Path(env["APPDATA"]) / "Scribby" / "settings.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(settings)
    code, lines, err = run_helper(env, "UiLanguage", "-UiCulture", culture)
    assert code == 0 and len(lines) == 1, (lines, err)
    return lines[0]


def test_ui_language_prefers_settings(env):
    assert _ui_language(env, "de-DE", b'{"ui_language": "fr"}') == "UILANG|fr|settings"


@pytest.mark.parametrize("settings", [b'{"ui_language": "xx"}', b"{}", b"[1]"])
def test_ui_language_unknown_or_missing_value_is_en(env, settings):
    assert _ui_language(env, "ru-RU", settings) == "UILANG|en|settings"


# The app starts in English with such a file (user decision 2026-12-20), not in the Windows language.
@pytest.mark.parametrize("settings", [b'{"ui_language": "fr"', b'\xef\xbb\xbf{"ui_language": "fr"}', b"  ",
                                      b'{"ui_language": "\xff"}'])
def test_ui_language_unreadable_settings_are_en(env, settings):
    assert _ui_language(env, "ru-RU", settings) == "UILANG|en|settings"


@pytest.mark.parametrize("culture, expected", [
    ("zh-CN", "zh_CN|windows"), ("zh-SG", "zh_CN|windows"), ("zh-TW", "en|fallback"),
    ("pt-PT", "pt_BR|windows"), ("pt-BR", "pt_BR|windows"), ("hi-IN", "hi|windows"),
    ("ar-SA", "ar|windows"), ("de-AT", "de|windows"), ("ja-JP", "en|fallback"),
])
def test_ui_language_from_windows_culture(env, culture, expected):
    assert _ui_language(env, culture) == "UILANG|" + expected


def test_ui_language_never_writes(env):
    f = Path(env["APPDATA"]) / "Scribby" / "settings.json"
    f.parent.mkdir(parents=True)
    f.write_bytes(b'{"ui_language": "es", "other": 1}')
    os.utime(f, (1_000_000_000, 1_000_000_000))
    assert _ui_language(env, "en-US") == "UILANG|es|settings"
    assert f.read_bytes() == b'{"ui_language": "es", "other": 1}'
    assert f.stat().st_mtime == 1_000_000_000


# --------------------------------------------------------------------------
# Review focus 1: Cyrillic and spaces
# --------------------------------------------------------------------------

def test_helper_paths_with_cyrillic_and_spaces(env, tmp_path, system32):
    root = tmp_path / "Тест Пользователь" / "Programs" / "Scribby"
    root.mkdir(parents=True)
    assert _check_python(env, root) == ["MISSING"]
    _marker(root, "3.12.15")
    assert _check_python(env, root) == ["MISMATCH|3.12.15"]
    (root / "заметки файл.txt").write_text("x")
    (root / "оставить.txt").write_text("x")
    new = _manifests(root, tmp_path, ["заметки файл.txt", "оставить.txt", "..\\Чужой.txt"], ["оставить.txt"])
    lines = _prune(env, root, new)
    assert sorted(lines) == sorted(["REMOVED|заметки файл.txt", "SKIPPED|..\\Чужой.txt|unsafe_path"]), lines
    assert (root / "оставить.txt").exists() and not (root / "заметки файл.txt").exists()
    assert _compare(env, root, "0.1.0", "0.1.0") == "SAME"
    assert preflight(env, root, system32) == ["END"]


# --- security-audit follow-ups (task 13) ------------------------------------

HELPER_SRC = HELPER.read_text(encoding="utf-8")


def _ps_function(name):
    body = HELPER_SRC[HELPER_SRC.index(f"function {name}"):]
    return body[:body.index("\nfunction ", 1)] if "\nfunction " in body[1:] else body


def test_install_python_unpacks_exactly_the_hashed_stream():
    # One open of the archive (others may read, nobody may write); the hashed
    # stream is rewound and fed to tar, the path is never reopened.
    body = _ps_function("Invoke-InstallPython")
    assert "Get-FileHash" not in body
    assert body.count("$Archive, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read") == 1
    assert "ComputeHash($archiveStream)" in body and "$archiveStream.Position = 0" in body
    assert "Install-PythonFromStream $rootPath $want $sha $archiveStream" in body
    unpack = _ps_function("Install-PythonFromStream")
    assert "Invoke-Tool $tar '-x -f -' $temp $ArchiveStream 600" in unpack
    assert "$Archive" not in unpack.replace("$ArchiveStream", "")


def test_install_python_refuses_an_archive_open_for_writing(env, root, tmp_path):
    # Another process holds the archive open with write access: the helper's
    # read-only, deny-write open fails, so bytes that could still change are
    # never hashed or unpacked (before the fix: hashed, then unpacked by path).
    archive = tmp_path / "py.tar.gz"
    data = os.urandom(2048)
    archive.write_bytes(data)
    with open(archive, "r+b"):
        code, lines, err = run_helper(env, "InstallPython", "-Root", root, "-Archive", archive,
                                      "-Version", PY_VERSION, "-Sha256", hashlib.sha256(data).hexdigest())
    assert code == 1 and len(lines) == 1 and lines[0].startswith("FAIL|"), (code, lines, err)
    assert lines[0] != "FAIL|extract_failed"
    assert not (root / "python").exists()


def test_install_python_extracts_under_utf8_console(env, root, tmp_path):
    # Under console code page 65001 no UTF-8 BOM may precede the archive on
    # tar's stdin. A new hidden console keeps chcp away from the caller's.
    archive = tmp_path / "py.tar.gz"
    sha = _make_tar_gz(archive, {"other/readme.txt": b"x"})
    cmd = POWERSHELL + ["-File", str(HELPER), "-Action", "InstallPython", "-Root", str(root),
                        "-Archive", str(archive), "-Version", PY_VERSION, "-Sha256", sha]
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW  # wShowWindow stays 0: SW_HIDE
    r = subprocess.run("cmd.exe /d /c chcp 65001 >nul & " + subprocess.list2cmdline(cmd),
                       capture_output=True, env=env, timeout=180, startupinfo=si,
                       creationflags=subprocess.CREATE_NEW_CONSOLE)
    err = r.stderr.decode("utf-8", errors="replace")
    assert r.stdout.decode("utf-8").splitlines() == ["FAIL|bad_archive"], err


def test_nvidia_smi_fixed_locations_before_path():
    body = _ps_function("Get-NvidiaSmiText")
    sys32 = body.index("(Join-Path (Get-NativeSystem32) 'nvidia-smi.exe')")
    nvsmi = body.index(r"NVIDIA Corporation\NVSMI\nvidia-smi.exe")
    path = body.index("Get-Command nvidia-smi")
    assert sys32 < nvsmi < path
    # PATH only when no fixed location exists.
    assert re.search(r"if \(-not @\(\$candidates \| Where-Object \{ \[IO\.File\]::Exists\(\$_\) \}\)\) \{\s*\n\s*\$cmd = Get-Command nvidia-smi", body), body


def test_children_never_inherit_the_working_folder():
    body = _ps_function("Invoke-Tool")
    assert "if (-not $WorkDir) { $WorkDir = [IO.Path]::GetTempPath() }" in body
    assert re.search(r"^\s*\$psi\.WorkingDirectory = \$WorkDir\s*$", body, re.M), body
