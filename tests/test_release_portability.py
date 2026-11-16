"""Release-readiness guards (2026-11-07).

1. The shipped code must not hardcode the developer's checkout location:
   security_check.py derives its venv paths from its own file location, the
   same way gui_pyside/main.py and workers.py already derive BASE_DIR.
2. User-visible text (string literals that are not docstrings, the pinned
   baseline's note, the launcher scripts) must not point users at internal
   documents that are not published with the source.
"""
import ast
import json
import os
import re
from pathlib import Path

import pytest

import security_check as sc

REPO_ROOT = Path(__file__).resolve().parent.parent
_ROOT = os.path.dirname(os.path.abspath(sc.__file__))

# The checkout this project was developed in. The paths resolved from the
# file location must be exactly the ones the old hardcoded constants named.
_DEV_ROOT = r"C:\Local Projects\Scribby"


def test_venv_paths_are_derived_from_the_module_location():
    assert sc.VENV_PYTHON == os.path.join(_ROOT, "venv312", "Scripts", "python.exe")
    assert sc.VENV_GUI_PYTHON == os.path.join(_ROOT, "venv_gui", "Scripts", "python.exe")
    assert sc.VENV_GUI_SITE_PACKAGES == os.path.join(_ROOT, "venv_gui", "Lib", "site-packages")
    assert sc.KNOWN_IOC_PATHS == [
        os.path.join(_ROOT, "venv312", "Lib", "site-packages", "lightning", "_runtime"),
    ]


@pytest.mark.skipif(
    os.path.normcase(_ROOT) != os.path.normcase(_DEV_ROOT),
    reason="only meaningful in the original development checkout",
)
def test_resolved_paths_unchanged_on_the_development_machine():
    assert sc.VENV_PYTHON == r"C:\Local Projects\Scribby\venv312\Scripts\python.exe"
    assert sc.VENV_GUI_PYTHON == r"C:\Local Projects\Scribby\venv_gui\Scripts\python.exe"
    assert sc.VENV_GUI_SITE_PACKAGES == r"C:\Local Projects\Scribby\venv_gui\Lib\site-packages"
    assert sc.KNOWN_IOC_PATHS == [
        r"C:\Local Projects\Scribby\venv312\Lib\site-packages\lightning\_runtime",
    ]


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


def test_pinned_baseline_note_does_not_cite_unpublished_docs():
    lock = json.loads((REPO_ROOT / "pinned-packages.lock.json").read_text(encoding="utf-8"))
    assert not _INTERNAL_DOC_RE.search(lock["note"])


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
    ("requirements-engine.txt", False),
    ("requirements-gui.txt", False),
    ("README.md", False),
    ("NOTICE.md", False),
    ("SECURITY.md", False),
    ("CHANGELOG.md", False),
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
    r"C:[\\/]+Local Projects|C:[\\/]+Local AI engineer|Users[\\/]+USER\b|C:[\\/]+Whisper\b",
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


@pytest.mark.parametrize("name", ["README.md", "setup.ps1", "security_check.py",
                                  "transcribe_with_speakers.py", "hf_token.py"])
def test_no_token_on_the_command_line_advice(name):
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    assert _TOKEN_ON_COMMAND_LINE_RE.findall(text) == []
    assert "setx HF_TOKEN" not in text


def test_token_regex_catches_the_old_advice():
    for bad in ['setx HF_TOKEN "hf_abc"', "$env:HF_TOKEN = 'x'", "hf auth login --token hf_abc"]:
        assert _TOKEN_ON_COMMAND_LINE_RE.search(bad), bad


@pytest.mark.parametrize("text, private, dev_path", [
    ("see HANDOFF.md section 3", True, False),
    ("details in release-readiness-plan.md", True, False),
    ("ui-localization-plan.md", True, False),
    ("live-consent-legal-brief", True, False),
    ("read CLAUDE.md", True, False),
    (r"cd C:\Local Projects\Scribby", False, True),
    (r"C:\Local AI engineer\WORKLOG.md", True, True),
    (r"C:\Users\USER\AppData", False, True),
    ("C:/Whisper/venv", False, True),
    ("see SECURITY.md to report a vulnerability", False, False),
    (r"C:\Users\USERNAME\x and C:\Whisperer", False, False),
    ("a plan.md file", False, False),
])
def test_guard_patterns(text, private, dev_path):
    assert bool(_PRIVATE_DOC_RE.search(text)) is private
    assert bool(_DEV_MACHINE_PATH_RE.search(text)) is dev_path
