# coding: utf-8
"""Tests for feature-roadmap.md B2 (persistent speaker identification),
engine half -- speaker-identity-plan.md Section 5.

Scope: `extract_speaker_embeddings()` (pure function, unit-tested
directly) and the `--speaker-embeddings` CLI flag's effect on main()
(sidecar `<name>_speakers.json` written only when the flag is passed).
The GUI half (gui_pyside/speaker_profiles.py -- storage, matching,
consent UI) is covered separately in gui_pyside/tests/.

Same hermetic-by-default shape as the rest of the suite -- no real
Whisper/pyannote model, see conftest.py's patch_engine/FakeDiarizationResult.
"""
import json

from fixtures.audio import write_tone_wav


# ---------------------------------------------------------------- extract_speaker_embeddings (unit)

def test_extract_speaker_embeddings_maps_raw_labels_to_readable_names(engine):
    from conftest import FakeDiarizationResult, _FakeAnnotation, _FakeTurn

    diarization = FakeDiarizationResult(
        _FakeAnnotation([(_FakeTurn(0.0, 1.0), "SPEAKER_00"), (_FakeTurn(1.0, 2.0), "SPEAKER_01")]),
        speaker_embeddings=[[0.1, 0.2], [0.3, 0.4]],
    )
    speaker_names = {"SPEAKER_00": "Speaker 1", "SPEAKER_01": "Speaker 2"}

    result = engine.extract_speaker_embeddings(diarization, speaker_names)

    assert result == {"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]}
    # Plain Python floats, not numpy scalars -- json.dump() and the GUI's
    # stdlib-only cosine_similarity() both assume this.
    assert all(isinstance(x, float) for v in result.values() for x in v)


def test_extract_speaker_embeddings_none_embeddings_returns_empty_dict(engine):
    """Legacy pyannote path / genuinely no speakers -- speaker_embeddings
    is None. Must not raise."""
    from conftest import FakeDiarizationResult, _FakeAnnotation, _FakeTurn

    diarization = FakeDiarizationResult(
        _FakeAnnotation([(_FakeTurn(0.0, 1.0), "SPEAKER_00")]), speaker_embeddings=None)

    result = engine.extract_speaker_embeddings(diarization, {"SPEAKER_00": "Speaker 1"})

    assert result == {}


def test_extract_speaker_embeddings_missing_speaker_diarization_attr_returns_empty_dict(engine):
    """Older pyannote without .speaker_diarization -- can't reliably map
    embedding rows to labels, so this must degrade to {} rather than
    guess an ordering."""
    class _NoAnnotationResult:
        speaker_embeddings = [[0.1, 0.2]]

    result = engine.extract_speaker_embeddings(_NoAnnotationResult(), {"SPEAKER_00": "Speaker 1"})

    assert result == {}


def test_extract_speaker_embeddings_skips_labels_with_no_readable_name(engine):
    """A raw label present in .labels() but absent from speaker_names
    (shouldn't normally happen -- speaker_names is built from the same
    diarization_segments -- but must not crash if it does) is silently
    skipped, not an error."""
    from conftest import FakeDiarizationResult, _FakeAnnotation, _FakeTurn

    diarization = FakeDiarizationResult(
        _FakeAnnotation([(_FakeTurn(0.0, 1.0), "SPEAKER_00"), (_FakeTurn(1.0, 2.0), "SPEAKER_01")]),
        speaker_embeddings=[[0.1, 0.2], [0.3, 0.4]],
    )

    result = engine.extract_speaker_embeddings(diarization, {"SPEAKER_00": "Speaker 1"})

    assert result == {"Speaker 1": [0.1, 0.2]}


# ---------------------------------------------------------------- --speaker-embeddings CLI wiring

def test_speaker_embeddings_flag_off_by_default_no_sidecar_written(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=[FakeSegment(0.0, 1.0, "hello")],
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00")],
        speaker_embeddings=[[0.1, 0.2]],
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    speakers_path = out_dir / "clip" / "clip_speakers.json"
    assert not speakers_path.exists()


def test_speaker_embeddings_flag_on_writes_sidecar_matching_extract_function(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    # Two speakers: a single-speaker transcript has no labels to key a
    # voiceprint to and gets `{}` (2026-11-05, tests/test_single_speaker.py).
    patch_engine(
        segments=[FakeSegment(0.0, 1.0, "hello"), FakeSegment(1.0, 2.0, "hi")],
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00"), (1.0, 2.0, "SPEAKER_01")],
        speaker_embeddings=[[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        "--speaker-embeddings",
    ])
    assert code is None
    speakers_path = out_dir / "clip" / "clip_speakers.json"
    assert speakers_path.is_file()
    data = json.loads(speakers_path.read_text(encoding="utf-8"))
    assert data == {"Speaker 1": [0.1, 0.2, 0.3], "Speaker 2": [0.4, 0.5, 0.6]}


def test_speaker_embeddings_flag_on_with_no_embeddings_writes_empty_object(engine, monkeypatch, patch_engine, tmp_path):
    """Flag on, but the pipeline returned no embeddings (e.g. legacy path)
    -- the sidecar is still written (same "always write once flagged"
    contract as VTT/JSON), just as `{}`, not skipped -- an absent file
    should never mean "the feature ran but found nothing", only "the
    feature wasn't asked to run"."""
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=[FakeSegment(0.0, 1.0, "hello")],
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00")],
        speaker_embeddings=None,
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        "--speaker-embeddings",
    ])
    assert code is None
    speakers_path = out_dir / "clip" / "clip_speakers.json"
    assert speakers_path.is_file()
    assert json.loads(speakers_path.read_text(encoding="utf-8")) == {}
