# coding: utf-8
"""hf_access.py (the first-run token flow's Qt-free state module) keeps its
own copies of the engine's pyannote repo id and pinned revision: the GUI
cannot import transcribe_with_speakers.py (torch). They must stay equal, or
the GUI's "pipeline already cached" skip and the Start-time access check
would look at a different repo/commit than the engine downloads.

The engine file is read with ast (no torch import). Also pins that
hf_access imports in venv312 without PySide6 and stays local."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import hf_access  # noqa: E402


def _engine_constants():
    tree = ast.parse((ROOT / "transcribe_with_speakers.py").read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("DIARIZATION_REPO_ID", "DIARIZATION_PIPELINE_REVISION") and isinstance(node.value, ast.Constant):
                found[name] = node.value.value
    return found


def test_constants_equal_the_engine():
    engine = _engine_constants()
    assert engine == {
        "DIARIZATION_REPO_ID": hf_access.DIARIZATION_REPO_ID,
        "DIARIZATION_PIPELINE_REVISION": hf_access.DIARIZATION_PIPELINE_REVISION,
    }


def test_model_link_points_at_the_engine_repo():
    assert hf_access.MODEL_URL == "https://huggingface.co/" + _engine_constants()["DIARIZATION_REPO_ID"]
    for url in (hf_access.SIGNUP_URL, hf_access.MODEL_URL, hf_access.TOKENS_URL):
        assert url.startswith("https://huggingface.co/") and "?" not in url and "#" not in url


def test_hf_access_needs_no_qt():
    src = (ROOT / "hf_access.py").read_text(encoding="utf-8")
    assert "PySide6" not in src and "import torch" not in src


def test_local_state_is_local_in_the_engine_venv(tmp_path):
    missing = str(tmp_path / "none")
    assert hf_access.local_state(False, False, environ={}, token_path=missing).state is hf_access.AccessState.NO_TOKEN
    assert hf_access.local_state(False, True, environ={}, token_path=missing).state is hf_access.AccessState.NOT_NEEDED
    found = hf_access.local_state(False, False, environ={"HF_TOKEN": "hf_abcdefgh"}, token_path=missing)
    assert (found.state, found.source) == (hf_access.AccessState.TOKEN_UNCHECKED, "env")
