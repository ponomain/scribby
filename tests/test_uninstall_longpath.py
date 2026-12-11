"""T16 finding 22: paths longer than MAX_PATH (260) and the uninstaller.

On the VM (LongPathsEnabled=0) two `t16-longpath` trees with 319/347-char
files stayed after an uninstall that said "Scribby has been removed". The
tech-lead triage found those trees were FOREIGN (not in the manifest, not a
known %APPDATA% name), so keeping them is by design, and the real defect was
that the windowed run did not list them (fixed in package 3: [KEPT] in the
real run's machine output, the Inno log kept when anything was kept).

These tests pin both halves on the host:
- an OWNED tree with a > 300-char file (inside venv312 / a known %APPDATA%
  folder) is really removed, console and -FromUninstaller, with nothing
  reported as failed or kept;
- a FOREIGN long tree (the VM fixture's shape) is kept AND listed, in the
  console summary and as [KEPT] machine lines, and nothing is left unlisted;
- a long owned file that cannot be deleted (held open) is never hidden behind
  a success: exit 4, "partly removed" / [FAILED];
- the C# walker (TreeWalk.List / Measure) lists the long entries and counts
  their bytes.

Every script run is a COPY inside a tmp_path sandbox (uninstall_harness).
Limitation: the host has LongPathsEnabled=1 and the tests never change it,
so the VM's LongPathsEnabled=0 condition is not reproduced here; the script
uses the \\\\?\\ form for every file call, which does not depend on that
setting [VERIFY on a LongPathsEnabled=0 machine: C1.4 of the VM protocol].
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uninstall_harness import call_ps, fake_install, is_strictly_inside, make_sandbox, ps_quote, run_uninstall

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]

INNO_FILES = ("unins000.exe", "unins000.dat", "unins000.msg")
LONG_FILE = "deep.bin"
LONG_FILE_BYTES = 4096
MIN_LEN = 300
DONE = "Scribby has been removed."
PARTLY = "Scribby was only partly removed."
KEPT_HEADING = "Not deleted (Scribby couldn't confirm it created them):"


def _lp(path) -> str:
    """The \\\\?\\ form, so Python reaches past MAX_PATH whatever the registry says."""
    p = os.fspath(path)
    return p if p.startswith("\\\\?\\") else "\\\\?\\" + p


def _exists(path) -> bool:
    return os.path.lexists(_lp(path))


def make_long_tree(top: Path, min_len: int = MIN_LEN) -> str:
    """top\\seg_00_xxx\\...\\deep.bin with the file's full path > min_len chars.
    Returns the file's plain (unprefixed) path. Skips if the host cannot."""
    folder = os.fspath(top)
    i = 0
    try:
        os.makedirs(_lp(folder), exist_ok=True)
        while len(folder) + 1 + len(LONG_FILE) <= min_len:
            folder += "\\" + f"seg_{i:02d}_" + "x" * 24
            os.mkdir(_lp(folder))
            i += 1
        target = folder + "\\" + LONG_FILE
        with open(_lp(target), "wb") as fh:
            fh.write(b"\0" * LONG_FILE_BYTES)
    except OSError as exc:  # pragma: no cover - host-dependent
        pytest.skip(f"this host cannot create a path longer than {min_len} chars: {exc}")
    assert len(target) > min_len
    assert _exists(target)
    return target


def _tagged(stdout, tag):
    prefix = f"[{tag}] "
    return [line[len(prefix):] for line in stdout.splitlines() if line.startswith(prefix)]


def _kept_block(stdout):
    lines = stdout.splitlines()
    if KEPT_HEADING not in lines:
        return []
    block = []
    for line in lines[lines.index(KEPT_HEADING) + 1:]:
        if not line.startswith("  "):
            break
        block.append(line.strip())
    return block


def _out(r):
    return r.stdout + r.stderr


def _leftovers(folder: Path, allowed=()) -> list[str]:
    """Top-level entries still in folder (prefixed listing), minus `allowed` names."""
    if not _exists(folder):
        return []
    return sorted(n for n in os.listdir(_lp(folder)) if n not in allowed)


@pytest.fixture
def sb(tmp_path):
    sandbox = make_sandbox(tmp_path)
    fake_install(sandbox)
    return sandbox


def make_long_name_file(folder: Path, suffix: str, min_len: int = MIN_LEN) -> str:
    """folder\\gggg...<suffix>: ONE long file name (<= 255) so the full path is
    > min_len. For %APPDATA%\\Scribby, where only files matching a known
    pattern directly in a known folder are Scribby's (a nested sub-folder is
    foreign by design: Get-KeptScan)."""
    base = os.fspath(folder)
    name_len = min(255, max(min_len + 1 - len(base) - 1, len(suffix) + 1))
    target = base + "\\" + "g" * (name_len - len(suffix)) + suffix
    if len(target) <= min_len:  # pragma: no cover - only with a very short tmp path
        pytest.skip(f"cannot reach {min_len} chars with one file name under {base}")
    try:
        os.makedirs(_lp(base), exist_ok=True)
        with open(_lp(target), "wb") as fh:
            fh.write(b"\0" * LONG_FILE_BYTES)
    except OSError as exc:  # pragma: no cover - host-dependent
        pytest.skip(f"this host cannot create a path longer than {min_len} chars: {exc}")
    return target


def _listed(kept, top) -> bool:
    """top is named in a kept list (a folder line reads '<top>\\ (N files)')."""
    top = os.fspath(top)
    return any(k == top or k.startswith(top + "\\") for k in kept)


@pytest.fixture
def owned_long(sb):
    """Owned long paths: a deep tree inside venv312 (program folder) and a
    long-named glossary file in %APPDATA%\\Scribby\\glossaries (*.json)."""
    prog = make_long_tree(sb.root / "venv312" / "Lib" / "site-packages" / "longpkg")
    data = make_long_name_file(sb.appdata / "Scribby" / "glossaries", ".json")
    for p in (prog, data):
        assert is_strictly_inside(p, sb.base)
    return prog, data


@pytest.fixture
def foreign_long(sb):
    """The VM fixture's shape: t16-longpath right in the program folder and
    in %APPDATA%\\Scribby (neither is a name Scribby creates)."""
    prog_top = sb.root / "t16-longpath"
    data_top = sb.appdata / "Scribby" / "t16-longpath"
    return prog_top, data_top, make_long_tree(prog_top, 319), make_long_tree(data_top, 347)


# ---------------------------------------------------------------------------
# Owned long paths are really removed
# ---------------------------------------------------------------------------

def test_console_run_removes_owned_long_paths(sb, owned_long):
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    for p in owned_long:
        assert not _exists(p), p
    assert not _exists(sb.root), _leftovers(sb.root)
    assert not _exists(sb.appdata / "Scribby"), _leftovers(sb.appdata / "Scribby")
    assert DONE in r.stdout.splitlines()
    assert KEPT_HEADING not in r.stdout and "Could not delete" not in r.stdout


def test_windowed_run_removes_owned_long_paths(sb, owned_long):
    for name in INNO_FILES:
        (sb.root / name).write_bytes(b"MZ")
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert _tagged(r.stdout, "RESULT") == ["0"]
    assert not _tagged(r.stdout, "FAILED"), r.stdout
    assert not _tagged(r.stdout, "KEPT"), r.stdout
    for p in owned_long:
        assert not _exists(p), p
    # Inno removes its own files and then the empty folder.
    assert _leftovers(sb.root, INNO_FILES) == []
    assert not _exists(sb.appdata / "Scribby")


def test_dry_run_counts_owned_long_file_sizes(sb, owned_long):
    """The plan's program/data sizes include the long files (walker reaches them)."""
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    sizes = {}
    for payload in _tagged(r.stdout, "PLAN"):
        kind, _path, size = payload.split("|")
        sizes[kind] = int(size)
    assert sizes["program"] >= LONG_FILE_BYTES, r.stdout
    assert sizes["data"] >= LONG_FILE_BYTES, r.stdout
    assert all(_exists(p) for p in owned_long)


# ---------------------------------------------------------------------------
# A long owned file that cannot go is never hidden behind a success
# ---------------------------------------------------------------------------

def _held(path):
    # Python's open() shares read/write but not delete: DeleteFile fails.
    return open(_lp(path), "rb")


def test_console_run_reports_a_locked_long_file(sb, owned_long):
    prog, _ = owned_long
    with _held(prog):
        r = run_uninstall(sb, "-Yes")
    assert r.returncode == 4, _out(r)
    assert _exists(prog)
    lines = r.stdout.splitlines()
    assert PARTLY in lines and DONE not in lines, r.stdout
    assert "Could not delete" in r.stdout


def test_windowed_run_reports_a_locked_long_file(sb, owned_long):
    prog, _ = owned_long
    with _held(prog):
        r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 4, _out(r)
    assert _tagged(r.stdout, "RESULT") == ["4"]
    failed = _tagged(r.stdout, "FAILED")
    assert failed, r.stdout
    # The failed entry (or a folder above it) is named.
    assert any(prog == f or prog.startswith(f + "\\") for f in failed), failed


# ---------------------------------------------------------------------------
# Foreign long trees (the VM fixture): kept by design, and always listed
# ---------------------------------------------------------------------------

def test_console_run_lists_foreign_long_trees(sb, foreign_long):
    prog_top, data_top, prog_file, data_file = foreign_long
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, _out(r)
    assert _exists(prog_file) and _exists(data_file)
    kept = _kept_block(r.stdout)
    assert _listed(kept, prog_top) and _listed(kept, data_top), r.stdout
    # Nothing else of Scribby is left, and nothing left is unlisted.
    assert _leftovers(sb.root) == ["t16-longpath"]
    assert _leftovers(sb.appdata / "Scribby") == ["t16-longpath"]


def test_windowed_run_lists_foreign_long_trees(sb, foreign_long):
    """[KEPT] lines are what make Inno keep its log and show the list
    (scribby.iss FinishUninstall: HasKeptItems)."""
    prog_top, data_top, prog_file, data_file = foreign_long
    for name in INNO_FILES:
        (sb.root / name).write_bytes(b"MZ")
    r = run_uninstall(sb, "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    assert _exists(prog_file) and _exists(data_file)
    kept = _tagged(r.stdout, "KEPT")
    assert _listed(kept, prog_top) and _listed(kept, data_top), r.stdout
    assert not _tagged(r.stdout, "FAILED"), r.stdout
    lines = r.stdout.splitlines()
    assert max(i for i, l in enumerate(lines) if l.startswith("[KEPT] ")) < lines.index("[RESULT] 0")
    assert _leftovers(sb.root, INNO_FILES) == ["t16-longpath"]
    assert _leftovers(sb.appdata / "Scribby") == ["t16-longpath"]


def test_dry_run_lists_foreign_long_trees(sb, foreign_long):
    prog_top, data_top, _, _ = foreign_long
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller")
    assert r.returncode == 0, _out(r)
    kept = _tagged(r.stdout, "KEPT")
    assert _listed(kept, prog_top) and _listed(kept, data_top), r.stdout


# ---------------------------------------------------------------------------
# The C# walker reaches past MAX_PATH
# ---------------------------------------------------------------------------

def test_walker_lists_and_measures_long_entries(sb):
    top = sb.base / "work" / "tree"
    long_file = make_long_tree(top)
    entries = call_ps(sb, f"Get-TreeEntries {ps_quote(top)}")
    by_path = {e["Path"]: e for e in entries}
    assert long_file in by_path, sorted(by_path)
    assert by_path[long_file]["Length"] == LONG_FILE_BYTES
    assert by_path[long_file]["IsDir"] is False
    # Every folder on the way is listed, and comes after its children.
    paths = [e["Path"] for e in entries]
    parent = os.path.dirname(long_file)
    assert paths.index(long_file) < paths.index(parent)
    assert not any(p.startswith("\\\\?\\") for p in paths), "listed paths must be plain"
    measured = call_ps(sb, "if (-not (Test-NativeHelpers)) { throw 'no native helpers' }; "
                           f"[ScribbyUninstall.TreeWalk]::Measure({ps_quote(top)})")
    assert measured == [LONG_FILE_BYTES, 1]
    size_and_count = call_ps(sb, f"@((Get-TreeSize {ps_quote(top)}), (Get-FileCount {ps_quote(top)}))")
    assert size_and_count == [LONG_FILE_BYTES, 1]
