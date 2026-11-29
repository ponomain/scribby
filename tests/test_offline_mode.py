# coding: utf-8
"""Offline mode in the engine (2026-11-22): the GUI's Settings -> General ->
Offline mode starts every engine child with HF_HUB_OFFLINE=1 (the CLI user
sets the variable by hand). huggingface_hub reads it at import, so these
tests switch it on by patching huggingface_hub.constants.HF_HUB_OFFLINE --
the very value the engine's hub_offline_mode() and huggingface_hub's own
HTTP guard read -- which also makes any stray request fail inside the hub.

Pinned here:
- no token is required offline (a cached pipeline loads without one), the
  OAuth refresh in hf_token.get_hf_token_for_request() is skipped, and the
  pipeline gets token=False rather than an implicit-token lookup;
- a model missing from the cache stops the run with one explicit message
  naming it (pre-flight AND at load time), exit 1, no traceback;
- the integrity check never calls model_info offline: a stored stamp is used
  as online; with no stamp the run proceeds with a NOTE;
- online behaviour is unchanged (no pre-flight lookup, cache misses still
  propagate).
"""
import hashlib
import io

import huggingface_hub
import huggingface_hub.constants
import pytest
from huggingface_hub.errors import LocalEntryNotFoundError

from conftest import FakePipeline, run_main
from fixtures.audio import write_silence_wav

import hf_token


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", True)


@pytest.fixture
def no_model_info(engine, monkeypatch):
    class Boom:
        def model_info(self, *a, **k):
            pytest.fail("model_info must not be called in offline mode")

    monkeypatch.setattr(engine.huggingface_hub, "HfApi", Boom)


@pytest.fixture
def everything_cached(engine, monkeypatch, tmp_path):
    present = tmp_path / "cached.bin"
    present.write_bytes(b"x")
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache", lambda *a, **k: str(present))


def _batch_argv(tmp_path, *extra):
    wav = write_silence_wav(tmp_path / "clip.wav")
    return ["transcribe_with_speakers.py", *extra, "--output-dir", str(tmp_path / "out"), str(wav)]


# ---------------------------------------------------------------- detection

def test_hub_offline_mode_follows_huggingface_hubs_own_flag(engine, monkeypatch):
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False)
    assert engine.hub_offline_mode() is False
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", True)
    assert engine.hub_offline_mode() is True


# ---------------------------------------------------------------- token

def test_request_token_skips_the_oauth_refresh_offline(offline, monkeypatch, tmp_path):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    path = tmp_path / "token"
    path.write_text("hf_from_file", encoding="utf-8")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: str(path))
    monkeypatch.setattr(huggingface_hub, "get_token", lambda: pytest.fail("no refresh offline"))
    assert hf_token.get_hf_token_for_request() == "hf_from_file"


def test_offline_diarized_run_needs_no_token(engine, monkeypatch, tmp_path, patch_engine, offline,
                                             everything_cached, capsys):
    patch_engine(segments=[])
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tokens = []
    real = FakePipeline.from_pretrained.__func__

    def from_pretrained(cls, model_name, token=None, revision=None):
        tokens.append(token)
        return real(cls, model_name, token=token, revision=revision)

    monkeypatch.setattr(FakePipeline, "from_pretrained", classmethod(from_pretrained))

    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))

    out = capsys.readouterr().out
    assert code is None, out
    assert "token is not set" not in out
    assert "Offline mode" in out
    assert tokens == [False], "no token offline -> token=False, never an implicit-token lookup"


def test_online_diarized_run_without_token_still_fails(engine, monkeypatch, tmp_path, patch_engine, capsys):
    patch_engine(segments=[])
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False)
    assert run_main(engine, monkeypatch, _batch_argv(tmp_path)) == 1
    assert "token is not set" in capsys.readouterr().out


# ---------------------------------------------------------------- missing model: pre-flight

def _only_missing(engine, monkeypatch, tmp_path, missing_repo):
    present = tmp_path / "cached.bin"
    present.write_bytes(b"x")
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None, **k: None if repo_id == missing_repo else str(present))


@pytest.mark.parametrize("missing_repo, label", [
    ("Systran/faster-whisper-large-v3", "speech-recognition model"),
    ("pyannote/speaker-diarization-community-1", "speaker-identification model"),
])
def test_offline_missing_model_exits_with_a_clear_message(engine, monkeypatch, tmp_path, patch_engine,
                                                          offline, capsys, missing_repo, label):
    patch_engine(segments=[])
    _only_missing(engine, monkeypatch, tmp_path, missing_repo)
    decoded = []
    monkeypatch.setattr(engine, "decode_audio_or_explain", lambda *a: decoded.append(a))

    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))

    out = capsys.readouterr().out
    assert code == 1
    assert "Offline mode is on" in out and missing_repo in out and label in out
    assert "Settings -> General -> Offline mode" in out
    assert "Traceback" not in out
    assert decoded == [], "the check runs before the audio is decoded"


def test_offline_single_speaker_run_does_not_need_the_pyannote_model(engine, monkeypatch, tmp_path,
                                                                    patch_engine, offline):
    patch_engine(segments=[])
    _only_missing(engine, monkeypatch, tmp_path, "pyannote/speaker-diarization-community-1")
    assert run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1")) is None


def test_offline_preflight_checks_the_pinned_revisions(engine, monkeypatch, offline):
    seen = []
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache",
                        lambda repo_id, filename, revision=None, **k: seen.append((repo_id, filename, revision)))
    with pytest.raises(SystemExit):
        engine.offline_preflight_or_explain("large-v3", diarize=True)
    assert seen[0] == ("Systran/faster-whisper-large-v3", "model.bin", engine.WHISPER_MODEL_REVISIONS["large-v3"])


def test_offline_preflight_is_a_no_op_online(engine, monkeypatch):
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False)
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache",
                        lambda *a, **k: pytest.fail("no cache lookup online"))
    engine.offline_preflight_or_explain("large-v3", diarize=True)


def test_offline_skips_the_disk_space_check(engine, monkeypatch, offline):
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir",
                        lambda: pytest.fail("nothing is downloaded offline, free space is irrelevant"))
    engine.preflight_check_disk_space("large-v3", diarize=True)


def test_offline_live_session_missing_model_exits_cleanly(engine, monkeypatch, patch_engine, offline, capsys):
    patch_engine(segments=[])
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache", lambda *a, **k: None)
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--live-session", "--model", "small",
        "--device", "cpu", "--compute-type", "int8",
    ])
    out = capsys.readouterr().out
    assert code == 1
    assert "Systran/faster-whisper-small" in out and "Offline mode is on" in out


# ---------------------------------------------------------------- missing model: at load time

def test_offline_cache_miss_while_loading_whisper_is_explained(engine, monkeypatch, tmp_path, patch_engine,
                                                               offline, everything_cached, capsys):
    patch_engine(segments=[], whisper_construct_raises=LocalEntryNotFoundError("not cached"))
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    out = capsys.readouterr().out
    assert code == 1
    assert "Offline mode is on" in out and "Systran/faster-whisper-large-v3" in out


def test_offline_cache_miss_while_loading_the_pipeline_is_explained(engine, monkeypatch, tmp_path,
                                                                    patch_engine, offline, everything_cached,
                                                                    capsys):
    wrapped = RuntimeError("pyannote wrapper")
    wrapped.__cause__ = LocalEntryNotFoundError("segmentation/pytorch_model.bin not cached")
    patch_engine(segments=[], pipeline_from_pretrained_raises=wrapped)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))
    out = capsys.readouterr().out
    assert code == 1
    assert "Offline mode is on" in out and "pyannote/speaker-diarization-community-1" in out
    assert "no internet connection" not in out


def test_online_cache_miss_still_propagates(engine, monkeypatch, tmp_path, patch_engine, everything_cached):
    # Model cached, so no download is announced: the error propagates as
    # before. A failed first-run download is tests/test_model_download_lines.py.
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False)
    patch_engine(segments=[], whisper_construct_raises=LocalEntryNotFoundError("connection problem"))
    with pytest.raises(LocalEntryNotFoundError):
        run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))


# ---------------------------------------------------------------- integrity check offline

REPO = "Systran/faster-whisper-tiny"
REV = "d90ca5fe260221311c53c58e660288d3deb8d356"


@pytest.fixture
def stamps_path(engine, monkeypatch, tmp_path):
    path = tmp_path / "Scribby" / "verified_model_hashes.json"
    monkeypatch.setattr(engine, "MODEL_HASH_STAMPS_PATH", str(path))
    return path


def test_offline_without_a_stamp_proceeds_with_a_note(engine, offline, no_model_info, stamps_path, capsys):
    engine.verify_download_hash_or_explain(REPO, "the 'tiny' speech-recognition model", False, revision=REV)
    out = capsys.readouterr().out
    assert "NOTE: Offline mode" in out and "unchecked" in out
    assert not stamps_path.exists(), "nothing is stamped as verified offline"


def _stamp(engine, weights, sha):
    import os

    st = os.stat(weights)
    engine._save_hash_stamps({f"{REPO}@{REV}": {"model.bin": {
        "sha256": sha, "path": str(weights), "size": st.st_size, "mtime_ns": st.st_mtime_ns}}})


def test_offline_with_a_stamp_accepts_an_unchanged_file_silently(engine, monkeypatch, tmp_path, offline,
                                                                 no_model_info, stamps_path, capsys):
    weights = tmp_path / "model.bin"
    weights.write_bytes(b"weights")
    _stamp(engine, weights, hashlib.sha256(b"weights").hexdigest())
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache", lambda *a, **k: str(weights))
    monkeypatch.setattr(engine, "_sha256_of_file", lambda *a, **k: pytest.fail("unchanged: no re-hash"))

    engine.verify_download_hash_or_explain(REPO, "the 'tiny' speech-recognition model", False, revision=REV)
    assert "NOTE" not in capsys.readouterr().out


def test_offline_with_a_stamp_still_catches_a_changed_file(engine, monkeypatch, tmp_path, offline,
                                                           no_model_info, stamps_path, capsys):
    weights = tmp_path / "model.bin"
    weights.write_bytes(b"weights")
    _stamp(engine, weights, hashlib.sha256(b"weights").hexdigest())
    weights.write_bytes(b"tampered weights")  # size changes -> full re-hash against the stamp
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache", lambda *a, **k: str(weights))

    with pytest.raises(SystemExit) as excinfo:
        engine.verify_download_hash_or_explain(REPO, "the 'tiny' speech-recognition model", False, revision=REV)
    assert excinfo.value.code == 1
    assert "does not match" in capsys.readouterr().out
