"""The uninstall script's walker never follows a link, and only
Remove-OwnedEntry deletes. Every call is dot-sourced from a sandbox copy of
the script (uninstall_harness.call_ps); every tree and every junction
target ("sentinel") below lives inside that sandbox.
"""
import os
import re
import sys

import pytest

from uninstall_harness import PROJECT_ROOT, call_ps, is_strictly_inside, make_junction, make_sandbox, ps_quote

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]


@pytest.fixture
def sb(tmp_path):
    return make_sandbox(tmp_path)


@pytest.fixture
def work(sb):
    """base for deletions, a tree in it, and a sentinel folder OUTSIDE base
    but inside the sandbox."""
    base = sb.base / "work"
    tree = base / "tree"
    (tree / "a").mkdir(parents=True)
    (tree / "a" / "f").write_text("f")
    (tree / "top.txt").write_text("t")
    sentinel = sb.base / "sentinel"
    sentinel.mkdir()
    (sentinel / "keep.txt").write_text("keep")
    for p in (base, tree, sentinel):
        assert is_strictly_inside(p, sb.base)
    return base, tree, sentinel


def _remove_tree(sb, tree, base):
    return call_ps(sb, f"Remove-OwnedTree {ps_quote(tree)} {ps_quote(base)}")


def test_junction_inside_tree_is_unlinked_not_followed(sb, work):
    base, tree, sentinel = work
    make_junction(tree / "link", sentinel)
    make_junction(tree / "a" / "deeper", sentinel)
    assert _remove_tree(sb, tree, base) is True
    assert not tree.exists()
    assert (sentinel / "keep.txt").read_text() == "keep"


def test_top_level_junction_is_skipped(sb, work):
    base, tree, sentinel = work
    link = base / "linked"
    make_junction(link, sentinel)
    result = call_ps(sb, f"Remove-OwnedTree {ps_quote(link)} {ps_quote(base)}; "
                         "$script:SkippedLinks")
    assert result == [False, str(link)]
    assert os.path.isjunction(link)
    assert (sentinel / "keep.txt").read_text() == "keep"


def test_file_symlink_inside_tree_is_unlinked(sb, work):
    base, tree, sentinel = work
    try:
        os.symlink(sentinel / "keep.txt", tree / "a" / "flink")
    except OSError:
        pytest.skip("creating a file symlink needs a privilege this account lacks")
    assert _remove_tree(sb, tree, base) is True
    assert (sentinel / "keep.txt").read_text() == "keep"


def test_entry_outside_base_is_refused(sb, work):
    base, _, sentinel = work
    outside = sentinel / "keep.txt"
    result = call_ps(sb, f"Remove-OwnedEntry {ps_quote(outside)} {ps_quote(base)}; "
                         "$script:CouldNotDelete")
    assert result == [False, str(outside)]
    assert outside.exists()


def test_tree_outside_base_is_refused(sb, work):
    base, _, sentinel = work
    assert _remove_tree(sb, sentinel, base) is False
    assert (sentinel / "keep.txt").exists()


def test_dotdot_escape_is_refused(sb, work):
    base, _, sentinel = work
    sneaky = f"{base}\\..\\sentinel\\keep.txt"
    assert call_ps(sb, f"Remove-OwnedEntry {ps_quote(sneaky)} {ps_quote(base)}") is False
    assert (sentinel / "keep.txt").exists()


def test_equal_to_base_is_refused(sb, work):
    base, tree, _ = work
    assert call_ps(sb, f"Remove-OwnedEntry {ps_quote(base)} {ps_quote(base)}") is False
    assert _remove_tree(sb, base, base) is False
    assert (tree / "a" / "f").exists()


def test_missing_entry_counts_as_removed(sb, work):
    base, tree, _ = work
    assert call_ps(sb, f"Remove-OwnedEntry {ps_quote(tree / 'nope')} {ps_quote(base)}") is True
    assert _remove_tree(sb, tree / "nope", base) is True


def test_non_empty_folder_is_not_deleted_by_the_entry_primitive(sb, work):
    base, tree, _ = work
    result = call_ps(sb, f"Remove-OwnedEntry {ps_quote(tree / 'a')} {ps_quote(base)}; "
                         "$script:CouldNotDelete")
    assert result == [False, str(tree / "a")]
    assert (tree / "a" / "f").exists()


def test_read_only_file_is_deleted(sb, work):  # like .git\objects
    base, tree, _ = work
    f = tree / "a" / "f"
    os.chmod(f, 0o444)
    assert call_ps(sb, f"Remove-OwnedEntry {ps_quote(f)} {ps_quote(base)}") is True
    assert not f.exists()


def test_dry_run_never_deletes(sb, work):
    base, tree, _ = work
    f = tree / "top.txt"
    with pytest.raises(RuntimeError, match="never run in -DryRun"):
        call_ps(sb, f"$DryRun = $true; Remove-OwnedEntry {ps_quote(f)} {ps_quote(base)}")
    assert f.exists()


def test_special_characters_in_names(sb, work):
    base, _, _ = work
    tree = base / "Scribby [old] it's $HOME \u0418\u0432\u0430\u043d"
    (tree / "[a]").mkdir(parents=True)
    (tree / "[a]" / "x[1].txt").write_text("x")
    (tree / "a").mkdir()
    (tree / "a" / "keep").write_text("k")
    assert _remove_tree(sb, tree, base) is True
    assert not tree.exists()


def test_long_path_is_deleted(sb, work):
    base, _, _ = work
    deep_root = base / "deep"
    deep_root.mkdir()
    long = "\\\\?\\" + str(deep_root)
    for i in range(12):
        long += "\\" + f"segment_{i:02d}_" + "x" * 20
        os.mkdir(long)
    with open(long + "\\deep.txt", "w") as fh:
        fh.write("x")
    os.chmod(long + "\\deep.txt", 0o444)
    assert len(long) - 4 > 300
    assert _remove_tree(sb, deep_root, base) is True
    assert not deep_root.exists()


def test_long_path_prefix(sb):
    result = call_ps(sb, "@((ConvertTo-LongPath 'C:\\a\\b'), (ConvertTo-LongPath '\\\\srv\\share\\x'))")
    assert result == ["\\\\?\\C:\\a\\b", "\\\\?\\UNC\\srv\\share\\x"]


def test_walker_order_is_post_order_and_does_not_descend_links(sb, work):
    base, tree, sentinel = work
    (tree / "a" / "b").mkdir()
    (tree / "a" / "b" / "g").write_text("gg")
    make_junction(tree / "a" / "link", sentinel)
    entries = call_ps(sb, f"Get-TreeEntries {ps_quote(tree)}")
    paths = [e["Path"] for e in entries]
    assert str(tree) not in paths
    for child, parent in ((tree / "a" / "f", tree / "a"), (tree / "a" / "b" / "g", tree / "a" / "b"),
                          (tree / "a" / "b", tree / "a"), (tree / "a" / "link", tree / "a")):
        assert paths.index(str(child)) < paths.index(str(parent))
    assert not any("keep.txt" in p for p in paths)
    by_path = {e["Path"]: e for e in entries}
    assert by_path[str(tree / "a" / "link")] == {
        "Path": str(tree / "a" / "link"), "IsDir": True, "IsReparse": True, "Length": 0}
    assert by_path[str(tree / "a" / "b" / "g")]["Length"] == 2
    assert by_path[str(tree / "a")]["IsDir"] is True


def test_is_reparse_point(sb, work):
    base, tree, sentinel = work
    make_junction(base / "j", sentinel)
    result = call_ps(sb, f"@((Test-IsReparsePoint {ps_quote(base / 'j')}), "
                         f"(Test-IsReparsePoint {ps_quote(tree)}), "
                         f"(Test-IsReparsePoint {ps_quote(base / 'missing')}))")
    assert result == [True, False, False]


def _function_bodies(text):
    """Function name -> its text (functions are top-level in the script)."""
    bodies, name, start = {}, None, 0
    lines = text.splitlines()
    for i, line in enumerate(lines + ["function __END__"]):
        m = re.match(r"function\s+([\w-]+)", line)
        if m:
            if name:
                bodies[name] = "\n".join(lines[start:i])
            name, start = m.group(1), i
    return bodies


def _code_only(text):
    """Drop full-line comments and <# #> blocks (code is what counts)."""
    text = re.sub(r"<#.*?#>", "", text, flags=re.S)
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


_DELETE_RE = re.compile(r"(?i)::Delete\s*\(|\.Delete\s*\(")
_FORBIDDEN_RE = re.compile(
    r"(?i)\bRemove-Item\b|\brmdir\b|\brd\b|\bdel\b|\berase\b|\bri\b|\brm\b|-Recurse\b"
    r"|\bcmd(\.exe)?\s+/c"
)
_ONLY_IN = {
    re.compile(r"(?i)::Move\s*\(|\bMove-Item\b|\.MoveTo\s*\("): "Move-LiveFiles",
    re.compile(r"(?i)\bRemove-ItemProperty\b"): "Remove-RegistryValues",
}


def test_only_one_delete_site():
    text = _code_only((PROJECT_ROOT / "uninstall.ps1").read_text(encoding="ascii"))
    bodies = _function_bodies(text)
    assert "Remove-OwnedEntry" in bodies
    outside = text.replace(bodies["Remove-OwnedEntry"], "")
    assert _DELETE_RE.findall(bodies["Remove-OwnedEntry"]), "the delete primitive lost its Delete calls"
    assert _DELETE_RE.findall(outside) == []
    assert _FORBIDDEN_RE.findall(text) == []
    for pattern, owner in _ONLY_IN.items():
        rest = text.replace(bodies.get(owner, "\0"), "")
        assert pattern.findall(rest) == [], f"{pattern.pattern} outside {owner}"
