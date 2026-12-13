"""Release-readiness guards (2026-11-07).

1. The shipped code must not hardcode the developer's checkout location
   (gui_pyside/main.py and workers.py derive BASE_DIR from their own file
   location; test_shipped_files_carry_no_dev_machine_path pins that no
   shipped file names the development checkout).
2. User-visible text (string literals that are not docstrings, the launcher
   scripts) must not point users at internal documents that are not
   published with the source.
3. Python source as a whole (comments and docstrings too) must not name
   those unpublished documents either.
"""
import ast
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

# Shipped code, scripts and data -- tests, throwaway harnesses and the
# unpublished internal documents themselves are excluded.
_SHIPPED_PY = sorted(
    [p for p in REPO_ROOT.glob("*.py")]
    + [p for p in (REPO_ROOT / "gui_pyside").glob("*.py")
       if p.name not in {"harness.py", "logic_check.py", "logic_check_task.py"}]
)
_DEV_PATH_RE = re.compile(r"Local Projects[\\/]+Scribby", re.IGNORECASE)
_INTERNAL_DOC_RE = re.compile(
    r"HANDOFF|SECURITY-TRUST-BOUNDARY|SYSTEM-BOUNDARY|feature-roadmap|-plan\.md|"
    r"design_handoff|CLAUDE\.md|whisper-cuda-troubleshooting|\.claude[\\/]"
)


def _non_docstring_literals(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    bare = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            bare.add(id(node.value))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and id(node) not in bare):
            yield node.lineno, node.value


def test_shipped_files_carry_no_dev_machine_path():
    offenders = []
    for path in _SHIPPED_PY + [REPO_ROOT / "run_transcribe.ps1"]:
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _DEV_PATH_RE.search(line):
                offenders.append(f"{path.name}:{i}")
    assert offenders == []


def test_user_visible_strings_do_not_cite_unpublished_docs():
    offenders = [
        f"{path.relative_to(REPO_ROOT)}:{lineno}: {_INTERNAL_DOC_RE.findall(text)}"
        for path in _SHIPPED_PY
        for lineno, text in _non_docstring_literals(path)
        if _INTERNAL_DOC_RE.search(text)
    ]
    assert offenders == []


def test_launcher_scripts_do_not_cite_unpublished_docs():
    text = (REPO_ROOT / "run_transcribe.ps1").read_text(encoding="utf-8")
    assert not _INTERNAL_DOC_RE.search(text)


def test_retired_bat_launcher_stays_deleted():
    # run_transcribe.bat was deleted 2026-11-16: cmd.exe expands %VAR% in a
    # dropped file name before a .bat runs (env-var disclosure). The launcher
    # is run_transcribe.ps1 via powershell -File; don't bring a .bat back.
    assert not (REPO_ROOT / "run_transcribe.bat").exists()
    assert not list(REPO_ROOT.glob("*.bat"))


# --------------------------------------------------------------------------
# Published non-Python files (scripts, requirements, repo docs, issue
# templates). Every line counts here, comments included: these files are
# read by users as they are. To guard a new public file, add one entry below.
# A pattern that matches nothing is skipped (an optional file not written yet).
# ascii_only: Windows PowerShell 5.1 reads a .ps1 without a BOM in the ANSI
# code page, so any non-ASCII byte can turn into garbage or a parse error.
# --------------------------------------------------------------------------
_PUBLIC_TEXT_FILES = (
    # (glob relative to the project folder, ascii_only)
    ("setup.ps1", True),
    ("run_transcribe.ps1", True),
    ("uninstall.ps1", True),
    ("uninstall-manifest.txt", False),
    ("requirements-engine.txt", False),
    ("requirements-gui.txt", False),
    ("README.md", False),
    ("NOTICE.md", False),
    ("SECURITY.md", False),
    ("CHANGELOG.md", False),
    ("CONTRIBUTING.md", False),
    ("docs/*.md", False),
    (".github/ISSUE_TEMPLATE/*.yml", False),
    (".github/ISSUE_TEMPLATE/*.yaml", False),
    (".github/ISSUE_TEMPLATE/*.md", False),
)

# Private documents (.gitignore keeps them out of the published tree).
_PRIVATE_DOC_RE = re.compile(
    r"HANDOFF|SECURITY-TRUST-BOUNDARY|SYSTEM-BOUNDARY|feature-roadmap|"
    r"[\w.-]+-plan\.md|design_handoff|CLAUDE\.md|live-consent-legal-brief|"
    r"release-readiness-plan|qa-adversarial-findings|WORKLOG|"
    r"whisper-cuda-troubleshooting|\.claude[\\/]"
)
# Paths that exist only on the development machine.
_DEV_MACHINE_PATH_RE = re.compile(
    # "ma[y]" matches the same text as the plain name; the character class
    # keeps the developer's account name out of the public repo as a literal.
    r"C:[\\/]+Local Projects|C:[\\/]+Local AI engineer|Users[\\/]+ma[y]\b|C:[\\/]+Whisper\b",
    re.IGNORECASE,
)


def _public_text_files():
    seen = {}
    for pattern, ascii_only in _PUBLIC_TEXT_FILES:
        for path in sorted(REPO_ROOT.glob(pattern)):
            if path.is_file():
                seen[path] = seen.get(path, False) or ascii_only
    return sorted(seen.items())


def _lines(path):
    return path.read_text(encoding="utf-8-sig", errors="replace").splitlines()


def test_public_file_list_is_not_empty():
    # Guards the guard: a broken pattern list must not pass vacuously.
    assert _public_text_files(), "no public file matched _PUBLIC_TEXT_FILES"


def test_public_files_do_not_name_private_documents():
    offenders = [
        f"{path.relative_to(REPO_ROOT)}:{i}: {_PRIVATE_DOC_RE.findall(line)}"
        for path, _ in _public_text_files()
        for i, line in enumerate(_lines(path), 1)
        if _PRIVATE_DOC_RE.search(line)
    ]
    assert offenders == []


def test_public_files_carry_no_dev_machine_path():
    offenders = [
        f"{path.relative_to(REPO_ROOT)}:{i}: {_DEV_MACHINE_PATH_RE.findall(line)}"
        for path, _ in _public_text_files()
        for i, line in enumerate(_lines(path), 1)
        if _DEV_MACHINE_PATH_RE.search(line)
    ]
    assert offenders == []


def test_powershell_scripts_are_pure_ascii():
    offenders = []
    for path, ascii_only in _public_text_files():
        if not ascii_only:
            continue
        for i, line in enumerate(path.read_bytes().split(b"\n"), 1):
            bad = sorted({b for b in line if b > 0x7F})
            if bad:
                offenders.append(f"{path.relative_to(REPO_ROOT)}:{i}: bytes {[hex(b) for b in bad]}")
    assert offenders == []


# Security gate D4: a token typed on a command line lands in shell history.
_TOKEN_ON_COMMAND_LINE_RE = re.compile(
    r"(?i:setx\s+(/M\s+)?\"?HF_TOKEN)"        # setx HF_TOKEN "hf_..."
    r"|(?i:\$env:HF_TOKEN\s*=)"               # $env:HF_TOKEN = "hf_..."
    r"|--token[\s=]+\"?hf_"                   # hf auth login --token hf_...
    r"|\bHF_TOKEN\s*=\s*\"?hf_[A-Za-z0-9]{4,}"  # HF_TOKEN=hf_xxxx
)


@pytest.mark.parametrize("name", ["README.md", "docs/speaker-labels.md", "setup.ps1", "summarize.py",
                                  "transcribe_with_speakers.py", "hf_token.py"])
def test_no_token_on_the_command_line_advice(name):
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    assert _TOKEN_ON_COMMAND_LINE_RE.findall(text) == []
    assert "setx HF_TOKEN" not in text


def test_token_regex_catches_the_old_advice():
    for bad in ['setx HF_TOKEN "hf_abc"', "$env:HF_TOKEN = 'x'", "hf auth login --token hf_abc"]:
        assert _TOKEN_ON_COMMAND_LINE_RE.search(bad), bad


# --------------------------------------------------------------------------
# Python source, comments and docstrings included: a public reader must not
# meet pointers to documents that are never published. Walks the file tree
# (no git needed); the untracked developer harnesses are skipped, and the
# test files below hold private names on purpose, as pattern fixtures.
# --------------------------------------------------------------------------
_SOURCE_PRIVATE_NAME_RE = re.compile(
    _PRIVATE_DOC_RE.pattern + r"|[\w.]-plan\b|local-biometric-data"
)
_UNTRACKED_DEV_FILES = {"harness.py", "logic_check.py", "logic_check_task.py"}
_PRIVATE_NAME_FIXTURE_FILES = (
    "test_release_portability*.py",
    "test_gitignore_hygiene.py",
    "test_public_docs_accuracy.py",
)


def _python_sources():
    paths = set(REPO_ROOT.glob("*.py"))
    for folder in ("gui_pyside", "tests"):
        paths.update(p for p in (REPO_ROOT / folder).rglob("*.py")
                     if "__pycache__" not in p.parts)
    return sorted(
        p for p in paths
        if p.name not in _UNTRACKED_DEV_FILES
        and not any(p.match(g) for g in _PRIVATE_NAME_FIXTURE_FILES)
    )


def test_python_source_scan_covers_every_tree():
    # Guards the guard: an empty or partial walk must not pass vacuously.
    folders = {p.relative_to(REPO_ROOT).parts[0] if len(p.relative_to(REPO_ROOT).parts) > 1
               else "." for p in _python_sources()}
    assert {".", "gui_pyside", "tests"} <= folders
    assert REPO_ROOT / "tests" / "test_release_portability.py" not in _python_sources()


def test_python_sources_do_not_name_private_documents():
    offenders = [
        f"{path.relative_to(REPO_ROOT)}:{i}: {_SOURCE_PRIVATE_NAME_RE.findall(line)}"
        for path in _python_sources()
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if _SOURCE_PRIVATE_NAME_RE.search(line)
    ]
    assert offenders == []


def _comment_text(line):
    """The text of a full-line `#` comment, without the marker, or None."""
    stripped = line.strip()
    return stripped[1:].strip() if stripped.startswith("#") else None


def _split_comment_hits(text):
    """Private names split across two ADJACENT full-line comments, which the
    per-line scan above can't see (commit 7d207da removed one: a comment
    line ending in "(SECURITY-TRUST-" followed by "# BOUNDARY.md's ..."). The
    two comment texts are joined with nothing when the first ends with a
    hyphen (a word broken at its own hyphen), else with one space; a hit is
    reported only when neither line matches on its own, so a name already
    caught per line is not counted twice. Returns [(line_number, joined)]."""
    lines = text.splitlines()
    hits = []
    for i in range(len(lines) - 1):
        first, second = _comment_text(lines[i]), _comment_text(lines[i + 1])
        if first is None or second is None:
            continue
        joined = first + ("" if first.endswith("-") else " ") + second
        if (_SOURCE_PRIVATE_NAME_RE.search(joined)
                and not _SOURCE_PRIVATE_NAME_RE.search(first)
                and not _SOURCE_PRIVATE_NAME_RE.search(second)):
            hits.append((i + 1, joined))
    return hits


def test_python_sources_do_not_name_private_documents_across_comment_lines():
    offenders = [
        f"{path.relative_to(REPO_ROOT)}:{i}: {joined}"
        for path in _python_sources()
        for i, joined in _split_comment_hits(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


@pytest.mark.parametrize("text, hit", [
    # The exact shape commit 7d207da removed from settings_tab.py.
    ("    # codebase's existing discipline elsewhere (SECURITY-TRUST-\n"
     "    # BOUNDARY.md's strip_bidi_controls() scope decision documented\n", True),
    ("# details are in the release-readiness-\n# plan.md file\n", True),
    ("# see SYSTEM-\n# BOUNDARY.md section 2a\n", True),
    ("# see HANDOFF.md\n# and more\n", False),        # caught per line, not twice
    ("# the trust-\n# boundary of the engine\n", False),
    ("x = 1  # SECURITY-TRUST-\n# BOUNDARY.md\n", False),  # trailing comment: not a full-line comment
    ("# SECURITY-TRUST-\n\n# BOUNDARY.md\n", False),      # not adjacent
])
def test_split_comment_guard(text, hit):
    assert bool(_split_comment_hits(text)) is hit


@pytest.mark.parametrize("text, hit", [
    ("# see speaker-identity-plan Section 2", True),
    ("(feature-roadmap.md Phase A #4)", True),
    ("per .claude/skills/local-biometric-data", True),
    ("qa-adversarial-findings-2026-09-14.md finding #5", True),
    ("SYSTEM-BOUNDARY.md section 2a", True),
    ("# the plan for this release", False),
    ("see SECURITY.md and README.md", False),
    ("a work plan, not a -plan suffix", False),
])
def test_source_private_name_pattern(text, hit):
    assert bool(_SOURCE_PRIVATE_NAME_RE.search(text)) is hit


# Built by concatenation so the developer's account name never appears as a
# literal in the public repo; the resulting strings are unchanged.
_DEV_USER = "ma" + "y"


@pytest.mark.parametrize("text, private, dev_path", [
    ("see HANDOFF.md section 3", True, False),
    ("details in release-readiness-plan.md", True, False),
    ("ui-localization-plan.md", True, False),
    ("live-consent-legal-brief", True, False),
    ("read CLAUDE.md", True, False),
    (r"cd C:\Local Projects\Scribby", False, True),
    (r"C:\Local AI engineer\WORKLOG.md", True, True),
    ("C:\\Users\\" + _DEV_USER + "\\AppData", False, True),
    ("C:/Whisper/venv", False, True),
    ("see SECURITY.md to report a vulnerability", False, False),
    ("C:\\Users\\" + _DEV_USER + "or\\x and C:\\Whisperer", False, False),
    ("a plan.md file", False, False),
])
def test_guard_patterns(text, private, dev_path):
    assert bool(_PRIVATE_DOC_RE.search(text)) is private
    assert bool(_DEV_MACHINE_PATH_RE.search(text)) is dev_path
