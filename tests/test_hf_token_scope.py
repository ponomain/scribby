# coding: utf-8
"""E2 + A3 (SECURITY-TRUST-BOUNDARY.md section 14 (a)/(e), 2026-11-10): the
user's Hugging Face token goes ONLY to the gated pyannote repo.

- Public Whisper repos (Systran/faster-whisper-*): WhisperModel gets
  use_auth_token=False (faster-whisper hands it to snapshot_download as
  token=False) and the hash check's model_info gets token=False. With
  token=None huggingface_hub would send the implicit token AND may run
  get_token(), i.e. an OAuth refresh request.
- The token is resolved (hf_token.get_hf_token_for_request(), which may
  itself refresh an OAuth token over the network) only when the run
  diarizes. Exact = 1 and --live-session never resolve it.
"""
import io

import pytest

from conftest import FakePipeline, FakeWhisperModel, run_main
from fixtures.audio import write_silence_wav


@pytest.fixture
def recorded(engine, monkeypatch):
    calls = {"resolve": 0, "verify": [], "pipeline_token": []}

    def resolve():
        calls["resolve"] += 1
        return "hf_dummy_token_for_tests"

    monkeypatch.setattr(engine.hf_token_source, "get_hf_token_for_request", resolve)
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain",
        lambda repo_id, label, hf_token, revision=None: calls["verify"].append((repo_id, hf_token)),
    )
    real_from_pretrained = FakePipeline.from_pretrained.__func__

    def from_pretrained(cls, model_name, token=None, revision=None):
        calls["pipeline_token"].append(token)
        return real_from_pretrained(cls, model_name, token=token, revision=revision)

    monkeypatch.setattr(FakePipeline, "from_pretrained", classmethod(from_pretrained))
    return calls


def test_single_speaker_run_never_resolves_or_sends_the_token(engine, monkeypatch, tmp_path, patch_engine, recorded):
    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[])

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--speakers", "1", "--output-dir", str(tmp_path / "out"), str(wav),
    ])

    assert code is None
    assert recorded["resolve"] == 0, "Exact = 1 must not call get_token() (possible OAuth refresh)"
    assert FakeWhisperModel._last_use_auth_token is False
    assert recorded["verify"] == [("Systran/faster-whisper-large-v3", False)]


def test_single_speaker_run_works_without_any_token(engine, monkeypatch, tmp_path, patch_engine):
    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[])
    monkeypatch.delenv("HF_TOKEN", raising=False)

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--speakers", "1", "--output-dir", str(tmp_path / "out"), str(wav),
    ])

    assert code is None


def test_live_session_never_resolves_or_sends_the_token(engine, monkeypatch, patch_engine, recorded):
    patch_engine(segments=[])
    monkeypatch.setattr("sys.stdin", io.StringIO(""))

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--live-session", "--model", "small",
        "--device", "cpu", "--compute-type", "int8",
    ])

    assert code is None
    assert recorded["resolve"] == 0
    assert FakeWhisperModel._last_use_auth_token is False
    assert recorded["verify"] == [("Systran/faster-whisper-small", False)]


def test_diarizing_run_sends_the_token_only_to_pyannote(engine, monkeypatch, tmp_path, patch_engine, recorded):
    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--output-dir", str(tmp_path / "out"), str(wav),
    ])

    assert code is None
    assert recorded["resolve"] == 1
    assert FakeWhisperModel._last_use_auth_token is False
    assert recorded["verify"] == [
        ("Systran/faster-whisper-large-v3", False),
        ("pyannote/speaker-diarization-community-1", "hf_dummy_token_for_tests"),
    ]
    assert recorded["pipeline_token"] == ["hf_dummy_token_for_tests"]


def test_faster_whisper_forwards_use_auth_token_false_as_token_false(monkeypatch):
    """The installed faster-whisper's download_model() must turn
    use_auth_token=False into snapshot_download(token=False) -- if an upgrade
    drops that, the Whisper download would send the implicit token again."""
    import faster_whisper.utils as fw_utils

    seen = {}
    monkeypatch.setattr(fw_utils.huggingface_hub, "snapshot_download",
                        lambda repo_id, **kw: seen.update(kw) or "C:\\fake")
    fw_utils.download_model("tiny", revision="abc", use_auth_token=False)
    assert seen["token"] is False


def test_hash_check_passes_token_false_through_to_model_info(engine, monkeypatch, tmp_path):
    seen = {}

    class FakeApi:
        def model_info(self, repo_id, **kw):
            seen.update(kw)
            raise RuntimeError("stop here")  # fails open, nothing else to do

    monkeypatch.setattr(engine, "MODEL_HASH_STAMPS_PATH", str(tmp_path / "stamps.json"))
    monkeypatch.setattr(engine.huggingface_hub, "HfApi", FakeApi)
    engine.verify_download_hash_or_explain("Systran/faster-whisper-tiny", "the model", False, revision="r1")
    assert seen["token"] is False
