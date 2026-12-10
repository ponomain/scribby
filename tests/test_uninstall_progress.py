"""T16 package 6: the uninstall flow feels alive (findings 23, 25).

- The C# walker (TreeWalk) lists exactly what the PowerShell walker lists,
  in the same order, and never enters a link.
- The windowed deleting run does not count the program folder's size again.
- That run reports "[PROGRESS] program <percent>" while the program files go.

Everything runs on a sandbox copy of uninstall.ps1 (uninstall_harness);
every tree and junction target lives inside the sandbox.
"""
import os
import re
import sys

import pytest

from uninstall_harness import call_ps, fake_install, make_junction, make_sandbox, ps_quote, run_uninstall

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]


@pytest.fixture
def sb(tmp_path):
    return make_sandbox(tmp_path)


def _tree(sb):
    """A tree with nested folders, odd names, a long path and two junctions
    to a sentinel folder outside the tree (inside the sandbox)."""
    tree = sb.base / "work" / "tree"
    sentinel = sb.base / "sentinel"
    (sentinel / "deep").mkdir(parents=True)
    (sentinel / "deep" / "big.bin").write_bytes(b"\0" * 50_000)
    (tree / "a" / "b").mkdir(parents=True)
    (tree / "a" / "f.txt").write_bytes(b"12345")
    (tree / "a" / "b" / "g").write_bytes(b"gg")
    (tree / "empty").mkdir()
    odd = tree / "Scribby [old] it's $HOME Иван"
    odd.mkdir()
    (odd / "x[1].txt").write_bytes(b"x" * 7)
    make_junction(tree / "link", sentinel)
    make_junction(tree / "a" / "b" / "deeper", sentinel)
    long = "\\\\?\\" + str(tree / "long")
    os.mkdir(long)
    for i in range(10):
        long += "\\" + f"segment_{i:02d}_" + "x" * 20
        os.mkdir(long)
    with open(long + "\\deep.txt", "wb") as fh:
        fh.write(b"d" * 3)
    assert len(long) - 4 > 260
    return tree, sentinel


def test_native_helpers_load(sb):
    assert call_ps(sb, "Test-NativeHelpers") is True


@pytest.mark.parametrize("skip", ["$false", "$true"])
def test_native_walker_lists_exactly_what_the_powershell_walker_lists(sb, skip):
    tree, _ = _tree(sb)
    native = call_ps(sb, f"Get-TreeEntries {ps_quote(tree)} {skip}")
    fallback = call_ps(sb, f"$script:NativeHelpers = $false; Get-TreeEntries {ps_quote(tree)} {skip}")
    assert native == fallback
    paths = [e["Path"] for e in native]
    assert not any("sentinel" in p or "big.bin" in p for p in paths)
    by_path = {e["Path"]: e for e in native}
    assert by_path[str(tree / "link")] == {"Path": str(tree / "link"), "IsDir": True, "IsReparse": True, "Length": 0}
    assert any(p.endswith("\\deep.txt") for p in paths)


def test_sizes_and_counts_never_follow_a_junction(sb):
    tree, _ = _tree(sb)
    native = call_ps(sb, f"@((Get-TreeSize {ps_quote(tree)}), (Get-FileCount {ps_quote(tree)}))")
    fallback = call_ps(sb, f"$script:NativeHelpers = $false; "
                           f"@((Get-TreeSize {ps_quote(tree)}), (Get-FileCount {ps_quote(tree)}))")
    # 5 + 2 + 7 + 3 bytes; files: f.txt, g, x[1].txt, deep.txt and the two links.
    assert native == fallback == [17, 6]


def test_native_walker_missing_root_throws(sb):
    missing = sb.base / "work" / "nope"
    with pytest.raises(RuntimeError, match="not found"):
        call_ps(sb, f"Get-TreeEntries {ps_quote(missing)}")


def test_native_delete_walk_unlinks_junctions_and_keeps_their_target(sb):
    tree, sentinel = _tree(sb)
    assert call_ps(sb, f"Remove-OwnedTree {ps_quote(tree)} {ps_quote(tree.parent)}") is True
    assert not tree.exists()
    assert (sentinel / "deep" / "big.bin").stat().st_size == 50_000


def test_sizes_are_counted_only_where_they_are_shown(sb):
    cases = {"": True, "$DryRun = $true;": True, "$FromUninstaller = $true;": False,
             "$FromUninstaller = $true; $DryRun = $true;": True}
    for prefix, expected in cases.items():
        assert call_ps(sb, f"{prefix} Test-CountSizes") is expected, prefix


def _fill_venv(sb, files=300):
    site = sb.root / "venv312" / "Lib" / "site-packages"
    for i in range(files):
        pkg = site / f"pkg{i // 30}"
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / f"m{i}.py").write_bytes(b"x" * 1000)


def _lines(stdout, tag):
    return [ln[len(tag) + 3:] for ln in stdout.splitlines() if ln.startswith(f"[{tag}] ")]


def test_dry_run_from_uninstaller_still_counts_the_program_size(sb):
    fake_install(sb)
    _fill_venv(sb)
    r = run_uninstall(sb, "-DryRun", "-FromUninstaller", encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    program = [ln for ln in _lines(r.stdout, "PLAN") if ln.startswith("program|")]
    assert len(program) == 1 and int(program[0].rsplit("|", 1)[1]) > 300_000
    assert _lines(r.stdout, "PROGRESS") == []


def test_real_run_from_uninstaller_reports_progress_without_counting_sizes(sb):
    fake_install(sb)
    _fill_venv(sb)
    r = run_uninstall(sb, "-FromUninstaller", encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not sb.root.exists()
    # No size on the plan screen this run writes to the log.
    line = next(ln for ln in r.stdout.splitlines() if "Scribby program files and Python environments" in ln)
    assert line.rstrip().endswith(str(sb.root)), line
    assert not re.search(r"\d (KB|MB|GB)$", line)
    progress = _lines(r.stdout, "PROGRESS")
    assert progress[0] == "program 0" and progress[-1] == "program 100"
    values = [int(p.split()[1]) for p in progress]
    assert all(p.startswith("program ") for p in progress)
    assert values == sorted(values) and len(values) == len(set(values))
    assert len(values) >= 10  # it moves while the venv goes, not in one jump
    # Between the program stage and the next one.
    out = r.stdout.splitlines()
    first = out.index("[PROGRESS] program 0")
    assert out.index("[STAGE] program") < first < out.index("[PROGRESS] program 100") < out.index("[STAGE] entries")


def test_console_run_prints_no_progress_lines_and_shows_sizes(sb):
    fake_install(sb)
    r = run_uninstall(sb, "-Yes")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "[PROGRESS]" not in r.stdout
    assert re.search(rf"{re.escape(str(sb.root))}  \d+ KB", r.stdout)


def test_no_progress_without_the_csharp_walker(sb):
    fake_install(sb)
    _fill_venv(sb, files=30)
    # Read-only: the plan of the sandbox's program folder, then the count.
    plan = ("$FromUninstaller = $true; "
            f"$program = New-ProgramPlan {ps_quote(sb.root)} (New-Object System.Collections.Generic.List[string]); "
            "$plan = [pscustomobject]@{ Program = $program; HasGit = $false }; ")
    with_native = call_ps(sb, plan + "Get-ProgramEntryCount $plan $false")
    # venv312 (30 files in 1 package + Scripts, Lib, ...), venv_gui, python\, caches, source.
    assert with_native > 40
    assert call_ps(sb, plan + "$script:NativeHelpers = $false; Get-ProgramEntryCount $plan $false") == 0
    # The windowed run's plan has no program size: -1, "not counted".
    assert call_ps(sb, plan + "$program.Size") == -1
