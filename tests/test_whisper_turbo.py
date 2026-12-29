# coding: utf-8
"""Whisper Large v3 Turbo: its own repository, and no translation."""
import os
import sys

import pytest

from conftest import FakeWhisperModel, run_main
from fixtures.audio import write_silence_wav

GUI_PYSIDE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui_pyside")
if GUI_PYSIDE_DIR not in sys.path:
    sys.path.insert(0, GUI_PYSIDE_DIR)

import params  # noqa: E402

TURBO_REPO = "dropbox-dash/faster-whisper-large-v3-turbo"


@pytest.fixture
def loaded(engine, monkeypatch, patch_engine):
    """The model names given to WhisperModel."""
    patch_engine(segments=[])
    names = []

    class Recording(FakeWhisperModel):
        def __init__(self, model_name, **kwargs):
            names.append(model_name)
            super().__init__(model_name, **kwargs)

    monkeypatch.setattr(engine, "WhisperModel", Recording)
    return names


def _argv(tmp_path, *extra):
    wav = write_silence_wav(tmp_path / "clip.wav")
    return ["transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
            "--speakers", "1", "--model", "large-v3-turbo", *extra]


def test_turbo_is_loaded_and_verified_from_its_own_pinned_repo(engine, monkeypatch, tmp_path, loaded):
    verified = []
    monkeypatch.setattr(engine, "verify_download_hash_or_explain",
                        lambda repo_id, label, token, revision=None: verified.append((repo_id, revision)))

    assert run_main(engine, monkeypatch, _argv(tmp_path)) is None

    # faster-whisper's own "large-v3-turbo" name leads to a different repo.
    assert loaded == [TURBO_REPO]
    revision = "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf"
    assert FakeWhisperModel._last_revision == revision
    assert verified == [(TURBO_REPO, revision)]


def test_disk_space_and_offline_checks_look_at_the_turbo_repo(engine, monkeypatch, capsys):
    spaces = []
    monkeypatch.setattr(engine, "check_disk_space_or_explain", lambda repo_id, gb, label: spaces.append((repo_id, gb)))
    monkeypatch.setattr(engine, "hub_offline_mode", lambda: False)
    engine.preflight_check_disk_space("large-v3-turbo", diarize=False)
    assert spaces == [(TURBO_REPO, 1.6)]

    monkeypatch.setattr(engine, "hub_offline_mode", lambda: True)
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache", lambda *a, **k: None)
    with pytest.raises(SystemExit):
        engine.offline_preflight_or_explain("large-v3-turbo", diarize=False)
    assert TURBO_REPO in capsys.readouterr().out


def test_translate_with_turbo_stops_before_any_model_loads(engine, monkeypatch, tmp_path, loaded, capsys):
    assert run_main(engine, monkeypatch, _argv(tmp_path, "--task", "translate")) == 1
    assert "--model large-v3 " in capsys.readouterr().out
    assert loaded == []


def test_gui_copy_of_the_repo_table_matches_the_engine(engine):
    assert params.WHISPER_REPO_OVERRIDES == engine.WHISPER_REPO_OVERRIDES
    assert set(params.MODELS) == set(engine.WHISPER_MODEL_REVISIONS)
