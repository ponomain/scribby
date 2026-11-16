"""The public README.md and SECURITY.md must describe the app's network use and
model pinning the way the code actually behaves (pre-publication security gate,
2026-11-16).

Two claims had drifted from the code:

* the security check was described as running "only when you run the check",
  but SecurityTab.__init__ (gui_pyside/security_tab.py) starts it on every GUI
  start once the last result is older than SECURITY_CHECK_INTERVAL_SEC, and
  Offline mode is off by default -- so a fresh install contacts osv.dev,
  pypi.org, services.nvd.nist.gov and huggingface.co without a click;
* "downloaded model files are pinned to specific revisions" without the
  exception that some Whisper sizes have no entry in WHISPER_MODEL_REVISIONS.

The code is read with `ast` only (no GUI or torch import), so this runs in the
engine suite.
"""
import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DOCS = ["README.md", "SECURITY.md"]


def _flat(text):
    return " ".join(text.split())


def _security_tab_autostarts_check():
    tree = ast.parse((REPO_ROOT / "gui_pyside" / "security_tab.py").read_text(encoding="utf-8"))
    for cls in ast.walk(tree):
        if isinstance(cls, ast.ClassDef) and cls.name == "SecurityTab":
            for fn in cls.body:
                if isinstance(fn, ast.FunctionDef) and fn.name == "__init__":
                    for node in ast.walk(fn):
                        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                                and node.func.attr == "start_security_check"):
                            return True
    return False


def _whisper_sizes_and_pins():
    tree = ast.parse((REPO_ROOT / "transcribe_with_speakers.py").read_text(encoding="utf-8"))
    pinned = None
    choices = None
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "WHISPER_MODEL_REVISIONS"):
            pinned = set(ast.literal_eval(node.value).keys())
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument"
                and any(isinstance(a, ast.Constant) and a.value == "--model" for a in node.args)):
            for kw in node.keywords:
                if kw.arg == "choices":
                    choices = list(ast.literal_eval(kw.value))
    assert pinned is not None and choices, "WHISPER_MODEL_REVISIONS / --model choices not found"
    return choices, pinned


def test_security_tab_still_autostarts_the_check():
    """Guards the premise of the next test: if the auto-start is ever removed,
    the docs may say "only when you run the check" again."""
    assert _security_tab_autostarts_check()


@pytest.mark.parametrize("name", PUBLIC_DOCS)
def test_docs_disclose_the_automatic_security_check(name):
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    if _security_tab_autostarts_check():
        assert "Only when you run the check" not in flat, name
        assert "24 hours" in flat and "automatically" in flat, (
            f"{name} must say the GUI runs the (online) security check automatically "
            f"at start-up when the last check is older than 24 hours"
        )


@pytest.mark.parametrize("name", PUBLIC_DOCS)
def test_docs_name_every_unpinned_whisper_size(name):
    choices, pinned = _whisper_sizes_and_pins()
    unpinned = [c for c in choices if c not in pinned]
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    for size in unpinned:
        assert f"`{size}`" in flat, f"{name} claims pinned models but does not name unpinned `{size}`"
    if unpinned:
        assert "not pinned" in flat, name


def test_security_md_names_every_use_of_the_token():
    """security_check.py sends the token to Hugging Face's whoami-v2 endpoint
    (role check) and to the gated repos' model API (access check); SECURITY.md
    must not say the token is used only for the diarization download."""
    source = (REPO_ROOT / "security_check.py").read_text(encoding="utf-8")
    flat = _flat((REPO_ROOT / "SECURITY.md").read_text(encoding="utf-8"))
    assert "used only to download the gated diarization pipeline" not in flat
    if "api/whoami-v2" in source:
        assert "token's role" in flat
    if "def check_gated_model_access" in source:
        assert "your access to that pipeline" in flat
