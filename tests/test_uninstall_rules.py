"""The uninstall script's classifiers: pure decisions, no deletion.

Every call is dot-sourced from a sandbox copy of the script
(uninstall_harness.call_ps). Folders and shortcuts used here live in the
sandbox; process and registry inputs are synthetic records.
"""
import json
import sys

import pytest

from uninstall_harness import (
    PROJECT_ROOT, call_ps, is_strictly_inside, make_junction, make_sandbox, ps_quote, write_private_python,
)

pytestmark = [
    pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script"),
    pytest.mark.slow,
]


@pytest.fixture
def sb(tmp_path):
    return make_sandbox(tmp_path)


def _array(sb, snippet):
    """Snippet output as a list (ConvertTo-Json gives a bare value for one item)."""
    got = call_ps(sb, snippet)
    if got is None:
        return []
    return got if isinstance(got, list) else [got]


# --------------------------------------------------------------------------
# Registry values
# --------------------------------------------------------------------------

ROOT = "C:\\S"


@pytest.mark.parametrize("name,expected", [
    ("C:\\S\\venv312\\Scripts\\python.exe", True),
    ("c:\\s\\VENV_GUI\\scripts\\pythonw.exe.FriendlyAppName", True),
    ("C:\\S\\venv_gui\\Scripts\\pythonw.exe.ApplicationCompany", True),
    ("C:\\S\\venv312x\\Scripts\\python.exe", False),       # boundary
    ("C:\\S2\\venv312\\Scripts\\python.exe", False),       # other root
    ("C:\\S\\venv312", False),                             # the folder name alone
    ("C:\\S\\gui_pyside\\main.py", False),
    ("D:\\S\\venv312\\python.exe", False),
    ("C:\\Python312\\python.exe", False),                  # shared base interpreter
])
@pytest.mark.parametrize("root", [ROOT, ROOT + "\\"])
def test_registry_filter(sb, name, expected, root):
    got = _array(sb, f"Select-ScribbyRegistryValues @({ps_quote(name)}, 'C:\\other') {ps_quote(root)}")
    assert got == ([name] if expected else [])


def test_registry_filter_wildcard_characters_are_literal(sb):
    root = "C:\\S [old]"
    names = ["C:\\S [old]\\venv312\\a.exe", "C:\\S o\\venv312\\a.exe", "C:\\S [old]*\\venv312\\a.exe"]
    snippet = "Select-ScribbyRegistryValues @(" + ", ".join(ps_quote(n) for n in names) + f") {ps_quote(root)}"
    assert _array(sb, snippet) == [names[0]]


def test_registry_filter_empty_input(sb):
    assert _array(sb, f"Select-ScribbyRegistryValues @() {ps_quote(ROOT)}") == []


@pytest.mark.parametrize("name,expected", [
    (f"{ROOT}\\python\\pythonw.exe.FriendlyAppName", True),
    ("c:\\s\\PYTHON\\python.exe", True),
    ("C:\\S\\python\\Lib\\venv\\scripts\\nt\\python.exe", True),
    ("C:\\S\\pythonx\\python.exe", False),                # boundary
    ("C:\\S\\python", False),                             # the folder name alone
    ("C:\\S2\\python\\python.exe", False),                # other root
    ("C:\\S\\.scribby-python-new-1a2b3c4d\\python\\python.exe", False),
])
@pytest.mark.parametrize("root", [ROOT, ROOT + "\\"])
def test_registry_filter_python_prefix(sb, name, expected, root):
    got = _array(sb, f"Select-ScribbyRegistryValues @({ps_quote(name)}, 'C:\\other') {ps_quote(root)}")
    assert got == ([name] if expected else [])


# --------------------------------------------------------------------------
# The installer: its Installed apps entry and its private Python
# --------------------------------------------------------------------------

@pytest.mark.parametrize("location,expected", [
    (ROOT, True),
    (ROOT + "\\", True),
    ("c:\\s", True),
    (ROOT + "2", False),
    ("C:\\S\\python", False),
    ("C:\\", False),
    ("C:\\Other\\Scribby", False),
    ("S", False),                                         # relative: never resolved
    ("\\S", False),
    ("", False),
    (None, False),
])
def test_own_uninstall_entry_rule(sb, location, expected):
    value = "$null" if location is None else ps_quote(location)
    assert call_ps(sb, f"Test-OwnUninstallEntry {value} {ps_quote(ROOT)}") is expected


def test_own_python_dir_rule(sb):
    marked = sb.base / "a" / "python"
    write_private_python(marked)
    unmarked = sb.base / "b" / "python"
    write_private_python(unmarked, marker=False)
    marker_is_dir = sb.base / "c" / "python"
    write_private_python(marker_is_dir, marker=False)
    (marker_is_dir / "scribby-python.txt").mkdir()
    as_file = sb.base / "d" / "python"
    as_file.parent.mkdir()
    as_file.write_text("version=3.12.16\n", encoding="ascii")
    linked = sb.base / "e" / "python"
    linked.parent.mkdir()
    make_junction(linked, marked)
    cases = [(marked, True), (unmarked, False), (marker_is_dir, False), (as_file, False),
             (linked, False), (sb.base / "missing" / "python", False)]
    for path, expected in cases:
        assert call_ps(sb, f"Test-OwnPythonDir {ps_quote(path)}") is expected, path


def test_installer_names_match_the_installer(sb):
    """The names uninstall.ps1 looks for are the ones the installer writes."""
    helper = (PROJECT_ROOT / "installer" / "installer-helper.ps1").read_text(encoding="utf-8")
    iss = (PROJECT_ROOT / "installer" / "scribby.iss").read_text(encoding="utf-8")
    got = call_ps(sb, "@($PythonMarkerName, $InstallerLogPattern, $UninstallEntryKey)")
    assert got == ["scribby-python.txt", "scribby-installer-*.log",
                   "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Scribby"]
    assert "Join-Path $newPy 'scribby-python.txt'" in helper
    assert "$pyDir = Join-Path $rootPath 'python'" in helper
    assert "'scribby-installer-' + GetDateTimeString('yyyymmdd-hhnnss'" in iss
    assert ("Root: HKCU; Subkey: \"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Scribby\"; "
            "ValueType: string; ValueName: \"InstallLocation\"; ValueData: \"{app}\"") in iss


# --------------------------------------------------------------------------
# Live chunk folders
# --------------------------------------------------------------------------

def _own_chunk_dir(sb, path):
    return call_ps(sb, f"Test-OwnChunkDir {ps_quote(path)}")


def test_chunk_dir_rule(sb):
    temp = sb.temp
    only = temp / "scribby_live_chunks_a"
    only.mkdir()
    (only / "chunk_1.wav").write_bytes(b"RIFF")
    (only / "chunk_20.wav").write_bytes(b"RIFF")
    assert _own_chunk_dir(sb, only) is True

    extra = temp / "scribby_live_chunks_b"
    extra.mkdir()
    (extra / "chunk_1.wav").write_bytes(b"RIFF")
    (extra / "notes.txt").write_text("mine")
    assert _own_chunk_dir(sb, extra) is False

    subdir = temp / "scribby_live_chunks_c"
    (subdir / "chunk_2.wav").mkdir(parents=True)
    assert _own_chunk_dir(sb, subdir) is False

    sentinel = sb.base / "sentinel"
    sentinel.mkdir()
    linked = temp / "scribby_live_chunks_d"
    linked.mkdir()
    make_junction(linked / "chunk_3.wav", sentinel)
    assert _own_chunk_dir(sb, linked) is False

    top_link = temp / "scribby_live_chunks_e"
    make_junction(top_link, only)
    assert _own_chunk_dir(sb, top_link) is False

    empty = temp / "scribby_live_chunks_f"
    empty.mkdir()
    assert _own_chunk_dir(sb, empty) is True

    upper = temp / "scribby_live_chunks_g"
    upper.mkdir()
    (upper / "CHUNK_1.WAV").write_bytes(b"RIFF")
    assert _own_chunk_dir(sb, upper) is False

    assert _own_chunk_dir(sb, temp / "scribby_live_chunks_missing") is False


# --------------------------------------------------------------------------
# Shortcuts
# --------------------------------------------------------------------------

def _make_shortcut(sb, lnk, target, arguments=""):
    assert is_strictly_inside(lnk, sb.base)
    call_ps(sb, "$s = New-Object -ComObject WScript.Shell; "
                f"$l = $s.CreateShortcut({ps_quote(lnk)}); $l.TargetPath = {ps_quote(target)}; "
                f"$l.Arguments = {ps_quote(arguments)}; $l.Save()")
    assert lnk.is_file()


def _points_inside(sb, lnk, root):
    return call_ps(sb, f"Test-ShortcutPointsInside {ps_quote(lnk)} {ps_quote(root)}")


def test_shortcut_rule(sb):
    root = sb.root
    (root / "venv_gui" / "Scripts").mkdir(parents=True)
    pythonw = root / "venv_gui" / "Scripts" / "pythonw.exe"
    pythonw.write_bytes(b"")
    (root / "gui_pyside").mkdir()
    main = root / "gui_pyside" / "main.py"
    main.write_text("#")
    other_root = root.parent / (root.name + "2")
    (other_root / "gui_pyside").mkdir(parents=True)
    (other_root / "gui_pyside" / "main.py").write_text("#")
    outside_exe = sb.base / "tools" / "python.exe"
    outside_exe.parent.mkdir()
    outside_exe.write_bytes(b"")

    ours = sb.programs / "Scribby.lnk"
    _make_shortcut(sb, ours, pythonw, f'"{main}"')
    assert _points_inside(sb, ours, root) is True

    sibling = sb.desktop / "Scribby.lnk"
    _make_shortcut(sb, sibling, other_root / "gui_pyside" / "main.py")
    assert _points_inside(sb, sibling, root) is False

    args_only = sb.desktop / "args-only.lnk"
    _make_shortcut(sb, args_only, outside_exe, f'"{main}" --flag')
    assert _points_inside(sb, args_only, root) is True

    unquoted = sb.desktop / "unquoted.lnk"
    _make_shortcut(sb, unquoted, outside_exe, f"{main}")
    assert _points_inside(sb, unquoted, root) is True

    second_arg = sb.desktop / "second-arg.lnk"
    _make_shortcut(sb, second_arg, outside_exe, f'--flag "{main}"')
    assert _points_inside(sb, second_arg, root) is False

    foreign = sb.desktop / "foreign.lnk"
    _make_shortcut(sb, foreign, outside_exe)
    before = foreign.stat().st_mtime_ns
    assert _points_inside(sb, foreign, root) is False
    assert foreign.stat().st_mtime_ns == before  # read only, never saved

    assert _points_inside(sb, sb.desktop / "missing.lnk", root) is False


@pytest.mark.parametrize("text,expected", [
    ('"C:\\S\\x.py"', True), ("C:\\S\\x.py", True), (' "C:\\S\\sub\\x" ', True),
    ("C:\\S", False), ('"C:\\S2\\x"', False), ("", False), ("x.py", False), ('"', False),
])
def test_path_arg_inside(sb, text, expected):
    assert call_ps(sb, f"Test-PathArgInside {ps_quote(text)} {ps_quote(ROOT)}") is expected


# --------------------------------------------------------------------------
# Processes
# --------------------------------------------------------------------------

def _proc(pid, parent, name, exe=None, cmd=None):
    return {"ProcessId": pid, "ParentProcessId": parent, "Name": name,
            "ExecutablePath": exe, "CommandLine": cmd}


def _select(sb, records, root="C:\\Scribby", self_pid=999):
    data = ps_quote(json.dumps(records))
    return sorted(_array(sb, f"@(Select-ScribbyProcesses @(({data} | ConvertFrom-Json) | Write-Output) "
                             f"{ps_quote(root)} {self_pid} | ForEach-Object {{ $_.ProcessId }})"))


def test_process_rule_synthetic(sb):
    records = [
        _proc(1, 0, "wininit.exe"),
        _proc(10, 1, "explorer.exe", "C:\\Windows\\explorer.exe"),
        _proc(20, 10, "python.exe", "C:\\Scribby\\venv_gui\\Scripts\\python.exe",
              '"C:\\Scribby\\venv_gui\\Scripts\\python.exe" gui_pyside\\main.py'),
        _proc(21, 20, "python.exe", "C:\\Py312\\python.exe"),                    # base interpreter
        _proc(22, 21, "ffmpeg.exe", "C:\\tools\\ffmpeg.exe"),                    # engine child
        _proc(30, 10, "python.exe", "C:\\Py312\\python.exe",
              '"C:\\Py312\\python.exe" "C:\\Scribby\\gui_pyside\\main.py"'),
        _proc(33, 10, "python3.12.exe", "C:\\Py312\\python3.12.exe",
              "python3.12.exe C:\\Scribby\\transcribe_with_speakers.py a.wav"),
        _proc(31, 10, "python.exe", "C:\\Py312\\python.exe", "python C:\\Scribby2\\x.py"),
        _proc(32, 10, "pythonw.exe", "C:\\Scribby\\venv312x\\Scripts\\pythonw.exe"),
        _proc(34, 10, "python.exe", "C:\\Py312\\python.exe", "python -c print(1) C:\\Scribby\\notes.txt"),
        _proc(40, 10, "powershell.exe", "C:\\Windows\\powershell.exe",
              'powershell -File "C:\\Scribby\\uninstall.ps1"'),                  # not python
        _proc(41, 10, "Code.exe", "C:\\Code\\Code.exe", "Code.exe C:\\Scribby\\gui_pyside\\main.py"),
        _proc(50, 10, "cmd.exe", "C:\\Windows\\cmd.exe"),
        _proc(999, 50, "powershell.exe", "C:\\Windows\\powershell.exe",
              'powershell -File "C:\\Scribby\\uninstall.ps1"'),                  # self
        _proc(60, 61, "pythonw.exe", "C:\\Scribby\\venv312\\Scripts\\pythonw.exe"),
        _proc(61, 60, "python.exe", "C:\\Py312\\python.exe"),                    # PID cycle
        _proc(70, 10, "python.exe", None, None),                                 # access denied
    ]
    assert _select(sb, records) == [20, 21, 22, 30, 33, 60, 61]


def test_process_rule_private_python(sb):
    records = [
        _proc(10, 1, "explorer.exe", "C:\\Windows\\explorer.exe"),
        _proc(20, 10, "pythonw.exe", "C:\\Scribby\\python\\pythonw.exe"),      # installer's Python
        _proc(21, 20, "ffmpeg.exe", "C:\\tools\\ffmpeg.exe"),
        _proc(30, 10, "python.exe", "C:\\scribby\\PYTHON\\python.exe"),
        _proc(40, 10, "python.exe", "C:\\Scribby\\pythonx\\python.exe"),      # boundary
        _proc(41, 10, "python.exe", "C:\\Scribby2\\python\\python.exe"),      # other root
        _proc(42, 10, "python.exe", "C:\\Scribby\\python\\Lib\\x\\python.exe"),  # not the folder itself
        _proc(43, 10, "pip.exe", "C:\\Scribby\\python\\Scripts\\pip.exe"),    # not python(w).exe
    ]
    assert _select(sb, records) == [20, 21, 30]


def test_process_rule_excludes_own_chain(sb):
    records = [
        _proc(5, 0, "python.exe", "C:\\Scribby\\venv_gui\\Scripts\\python.exe"),  # launched us
        _proc(6, 5, "cmd.exe", "C:\\Windows\\cmd.exe"),
        _proc(999, 6, "powershell.exe", "C:\\Windows\\powershell.exe"),
        _proc(7, 5, "python.exe", "C:\\Py312\\python.exe"),                     # sibling of our chain
    ]
    assert _select(sb, records) == [7]


def test_process_rule_ancestor_cycle_terminates(sb):
    records = [
        _proc(998, 999, "cmd.exe"),
        _proc(999, 998, "powershell.exe"),
        _proc(5, 1, "python.exe", "C:\\Scribby\\venv312\\Scripts\\python.exe"),
    ]
    assert _select(sb, records) == [5]


def test_process_rule_root_with_special_characters(sb):
    root = "C:\\Users\\x\\Scribby [old] $a"
    records = [
        _proc(5, 1, "python.exe", "C:\\Py\\python.exe", f'python "{root}\\gui_pyside\\main.py"'),
        _proc(6, 1, "python.exe", "C:\\Py\\python.exe", 'python "C:\\Users\\x\\Scribby o $a\\main.py"'),
        _proc(7, 1, "python.exe", f"{root}\\venv_gui\\Scripts\\python.exe"),
    ]
    assert _select(sb, records, root=root) == [5, 7]


def test_real_process_list_has_no_sandbox_scribby(sb):
    assert _array(sb, f"Get-ScribbyProcesses {ps_quote(sb.root)}") == []


# --------------------------------------------------------------------------
# Live destination and free names
# --------------------------------------------------------------------------

def _destination(sb, documents, protected):
    arr = "@(" + ", ".join(ps_quote(p) for p in protected) + ")"
    return call_ps(sb, f"Get-LiveDestination {ps_quote(documents)} {ps_quote(sb.userprofile)} {arr}")


def test_live_destination(sb):
    protected = [sb.root, sb.appdata / "Scribby", sb.temp / "Scribby", sb.hub]
    in_documents = str(sb.documents / "Scribby Live transcripts")
    fallback = str(sb.userprofile / "Scribby-saved" / "Live transcripts")

    assert _destination(sb, sb.documents, protected) == in_documents
    # Documents inside the program folder -> fallback.
    assert _destination(sb, sb.root / "docs", protected) == fallback
    # The destination would contain a protected folder (Scribby installed in it).
    assert _destination(sb, sb.documents, protected + [sb.documents / "Scribby Live transcripts" / "Scribby"]) == fallback
    # The destination equals a protected folder.
    assert _destination(sb, sb.documents, protected + [sb.documents / "Scribby Live transcripts"]) == fallback
    # Documents is the folder that holds %APPDATA%\Scribby (inside it is fine, the
    # destination is a sibling) but here Documents\... is that folder itself.
    assert _destination(sb, sb.appdata, protected + [sb.appdata / "Scribby Live transcripts"]) == fallback
    # Unknown Documents -> fallback.
    assert _destination(sb, "", protected) == fallback
    # Both bad: a protected folder holds both candidates.
    assert _destination(sb, sb.documents, protected + [sb.userprofile]) is None


def test_live_destination_refuses_files_and_links_on_the_way(sb):  # review S1, S2
    protected = [sb.root, sb.appdata / "Scribby", sb.temp / "Scribby", sb.hub]
    fallback = str(sb.userprofile / "Scribby-saved" / "Live transcripts")
    elsewhere = sb.base / "elsewhere"
    elsewhere.mkdir()
    # A file at the destination, and a file in place of Documents.
    (sb.documents / "Scribby Live transcripts").write_text("x")
    assert _destination(sb, sb.documents, protected) == fallback
    (sb.documents / "Scribby Live transcripts").unlink()
    (sb.base / "DocsFile").write_text("x")
    assert _destination(sb, sb.base / "DocsFile", protected) == fallback
    # A junction at the destination, and one above it (Documents itself).
    make_junction(sb.documents / "Scribby Live transcripts", elsewhere)
    assert _destination(sb, sb.documents, protected) == fallback
    make_junction(sb.base / "LinkedDocs", elsewhere)
    assert _destination(sb, sb.base / "LinkedDocs", protected) == fallback
    # Both candidates unusable: the no-safe-folder path.
    (sb.userprofile / "Scribby-saved").write_text("x")
    assert _destination(sb, sb.documents, protected) is None
    # A plain, not yet existing destination is still fine.
    (sb.userprofile / "Scribby-saved").unlink()
    assert _destination(sb, sb.base / "NewDocs", protected) == str(sb.base / "NewDocs" / "Scribby Live transcripts")


@pytest.mark.parametrize("tag, is_link", [
    (0xA0000003, True),   # IO_REPARSE_TAG_MOUNT_POINT (junction)
    (0xA000000C, True),   # IO_REPARSE_TAG_SYMLINK
    (0xA000001D, True),   # IO_REPARSE_TAG_LX_SYMLINK (name surrogate)
    (0x9000001A, False),  # IO_REPARSE_TAG_CLOUD (OneDrive placeholder)
    (0x9000601A, False),  # IO_REPARSE_TAG_CLOUD_6
    (0x80000017, False),  # IO_REPARSE_TAG_WOF
    (-1, True),           # tag could not be read: fail closed
])
def test_reparse_tag_is_link(sb, tag, is_link):
    assert call_ps(sb, f"Test-ReparseTagIsLink {tag}") is is_link


def test_reparse_tag_of_a_real_junction(sb):
    target = sb.base / "target"
    target.mkdir()
    make_junction(sb.base / "j", target)
    assert call_ps(sb, f"Get-ReparseTag {ps_quote(sb.base / 'j')}") == 0xA0000003
    assert call_ps(sb, f"Get-ReparseTag {ps_quote(target)}") == 0


@pytest.mark.parametrize("source_kept, partial, expected", [
    (False, False, "Scribby has been removed."),
    (True, False, "Scribby has been uninstalled. Its source code and git history were kept in C:\\S."),
    # User decision (a) 2026-11-27: a partial result never starts "has been removed".
    (False, True, "Scribby was only partly removed."),
    (True, True, "Scribby was only partly removed. Its source code and git history were kept in C:\\S."),
])
def test_summary_first_line(sb, source_kept, partial, expected):
    held = "$script:CouldNotDelete.Add('C:\\S\\venv312'); " if partial else ""
    state = ("[pscustomobject]@{ Plan = [pscustomobject]@{ Kept = @(); LiveDestination = $null }; "
             "Root = 'C:\\S'; Live = [pscustomobject]@{ Moved = @(); Failed = @(); Stranded = @(); NotMoved = @() }; "
             f"SourceKept = ${str(source_kept).lower()}; GitFileRemoved = $false }}")
    lines = _array(sb, f"{held}@(Format-Summary ({state}))")
    assert lines[0] == expected
    assert ("Scribby has been removed." in lines) == (not partial and not source_kept)


def test_free_name(sb):
    folder = sb.documents
    assert call_ps(sb, f"Get-FreeName {ps_quote(folder)} 'a.wav'") == "a.wav"
    (folder / "a.wav").write_bytes(b"")
    assert call_ps(sb, f"Get-FreeName {ps_quote(folder)} 'a.wav'") == "a (2).wav"
    (folder / "a (2).wav").write_bytes(b"")
    assert call_ps(sb, f"Get-FreeName {ps_quote(folder)} 'a.wav'") == "a (3).wav"
    (folder / "notes").mkdir()
    assert call_ps(sb, f"Get-FreeName {ps_quote(folder)} 'notes'") == "notes (2)"
    (folder / "x [1].txt").write_text("")
    assert call_ps(sb, f"Get-FreeName {ps_quote(folder)} 'x [1].txt'") == "x [1] (2).txt"
