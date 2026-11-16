# coding: utf-8
"""Single-speaker transcripts (2026-11-05 user request: "if there is only
one speaker, don't identify them -- just a plain transcript").

Two paths, both covered here with fakes only (no model/GPU/network):

1. The caller SAYS there is exactly one speaker (``--speakers 1``, or the
   equivalent ``--min-speakers 1 --max-speakers 1``): diarization is skipped
   entirely -- no pyannote pipeline load, no HF_TOKEN requirement, no hash
   check / disk-space preflight for the pyannote repo, no voice-embedding
   sidecar -- and every output is written without a speaker label.
2. Diarization ran (Auto/Range) but fewer than two distinct speakers ended
   up in the transcript: the outputs are written without speaker labels
   too. Two or more speakers keep the existing "Speaker N: " labels.

"No label" is encoded in ``_result.json`` as ``"speaker": ""`` (the key
stays, so the list schema every consumer reads is unchanged).
"""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from conftest import FakePipeline, FakeSegment, run_main  # noqa: E402
from fixtures.audio import write_tone_wav  # noqa: E402

# Captured at collection time, before any patch_engine stub replaces it.
import transcribe_with_speakers as _engine_module  # noqa: E402
_ORIGINAL_PREFLIGHT = _engine_module.preflight_check_disk_space

DIARIZATION_REPO = "pyannote/speaker-diarization-community-1"


class PipelineMustNotLoad(Exception):
    pass


def _two_segments():
    return [FakeSegment(0.0, 1.0, "hello there"), FakeSegment(1.0, 2.0, "second line")]


def _outputs(out_dir, base="clip"):
    folder = out_dir / base
    return {
        "txt": (folder / f"{base}_transcript_speakers.txt").read_text(encoding="utf-8"),
        "srt": (folder / f"{base}_transcript_speakers.srt").read_text(encoding="utf-8"),
        "vtt": (folder / f"{base}_transcript_speakers.vtt").read_text(encoding="utf-8"),
        "json": json.loads((folder / f"{base}_result.json").read_text(encoding="utf-8")),
        "speakers_json": folder / f"{base}_speakers.json",
    }


def _assert_unlabelled(outputs):
    assert outputs["txt"] == "hello there\nsecond line\n"
    assert outputs["srt"] == (
        "1\n00:00:00,000 --> 00:00:01,000\nhello there\n\n"
        "2\n00:00:01,000 --> 00:00:02,000\nsecond line\n\n"
    )
    assert outputs["vtt"] == (
        "WEBVTT\n\n"
        "1\n00:00:00.000 --> 00:00:01.000\nhello there\n\n"
        "2\n00:00:01.000 --> 00:00:02.000\nsecond line\n\n"
    )
    assert [e["speaker"] for e in outputs["json"]] == ["", ""]
    for entry in outputs["json"]:
        assert set(entry) == {"start", "end", "speaker", "text", "words"}


# ---------------------------------------------------------------- exact 1: diarization skipped

@pytest.mark.parametrize("speaker_args", [
    ["--speakers", "1"],
    ["--min-speakers", "1", "--max-speakers", "1"],
])
def test_exact_one_speaker_never_loads_the_diarization_pipeline(
    engine, monkeypatch, patch_engine, tmp_path, capsys, speaker_args
):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_two_segments(),
        pipeline_from_pretrained_raises=PipelineMustNotLoad("pyannote must not be loaded"),
        pipeline_call_raises=PipelineMustNotLoad("pyannote must not run"),
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir), *speaker_args,
    ])
    assert code is None
    _assert_unlabelled(_outputs(out_dir))
    out = capsys.readouterr().out
    assert "Loading speaker identification model" not in out
    assert "[PROGRESS]diarize" not in out


def test_exact_one_speaker_runs_without_hf_token(engine, monkeypatch, patch_engine, tmp_path, capsys):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments())
    monkeypatch.delenv("HF_TOKEN", raising=False)
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir), "--speakers", "1",
    ])
    assert code is None
    assert "Hugging Face token is not set" not in capsys.readouterr().out
    _assert_unlabelled(_outputs(out_dir))


def test_missing_hf_token_still_blocks_a_diarized_run(engine, monkeypatch, patch_engine, tmp_path, capsys):
    """The token gate is relaxed ONLY for the exact-one-speaker case."""
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments())
    monkeypatch.delenv("HF_TOKEN", raising=False)
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"), "--speakers", "2",
    ])
    assert code == 1
    assert "Hugging Face token is not set" in capsys.readouterr().out


def test_exact_one_speaker_hash_checks_only_the_whisper_repo(engine, monkeypatch, patch_engine, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments())
    checked = []
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain",
        lambda repo_id, label, hf_token, revision=None: checked.append(repo_id),
    )
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
        "--speakers", "1", "--model", "tiny",
    ])
    assert code is None
    assert checked == ["Systran/faster-whisper-tiny"]


def test_exact_one_speaker_disk_preflight_skips_the_diarization_repo(engine, monkeypatch, patch_engine, tmp_path):
    """Real preflight_check_disk_space (patch_engine stubs it), with only
    the per-repo check spied: the pyannote repo is not even looked at."""
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments())
    monkeypatch.setattr(engine, "preflight_check_disk_space", _ORIGINAL_PREFLIGHT)
    checked = []
    monkeypatch.setattr(
        engine, "check_disk_space_or_explain",
        lambda repo_id, required_gb, label: checked.append(repo_id),
    )
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
        "--speakers", "1", "--model", "tiny",
    ])
    assert code is None
    assert checked == ["Systran/faster-whisper-tiny"]


def test_diarized_run_disk_preflight_still_checks_both_repos(engine, monkeypatch, patch_engine, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments(), diarization_pairs=[])
    monkeypatch.setattr(engine, "preflight_check_disk_space", _ORIGINAL_PREFLIGHT)
    checked = []
    monkeypatch.setattr(
        engine, "check_disk_space_or_explain",
        lambda repo_id, required_gb, label: checked.append(repo_id),
    )
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"), "--model", "tiny",
    ])
    assert code is None
    assert checked == ["Systran/faster-whisper-tiny", DIARIZATION_REPO]




def test_exact_one_speaker_with_embeddings_flag_writes_no_sidecar(engine, monkeypatch, patch_engine, tmp_path, capsys):
    """No diarization -> no voice embedding exists -> no sidecar at all
    (absence = "speaker embeddings were not produced for this run")."""
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments())
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        "--speakers", "1", "--speaker-embeddings",
    ])
    assert code is None
    outputs = _outputs(out_dir)
    assert not outputs["speakers_json"].exists()
    assert "Speaker voice embeddings" not in capsys.readouterr().out


def test_range_one_to_three_still_runs_diarization(engine, monkeypatch, patch_engine, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_two_segments(),
        pipeline_from_pretrained_raises=PipelineMustNotLoad("loaded -- as it should be"),
    )
    with pytest.raises(PipelineMustNotLoad):
        run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
            "--min-speakers", "1", "--max-speakers", "3",
        ])


# ---------------------------------------------------------------- diarized, but < 2 speakers found

def test_auto_mode_one_speaker_found_writes_no_labels(engine, monkeypatch, patch_engine, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments(), diarization_pairs=[(0.0, 2.0, "SPEAKER_00")])
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    _assert_unlabelled(_outputs(out_dir))


def test_auto_mode_no_speaker_found_writes_no_unknown_labels(engine, monkeypatch, patch_engine, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments(), diarization_pairs=[])
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    _assert_unlabelled(_outputs(out_dir))


def test_one_speaker_plus_unattributed_gaps_is_still_unlabelled(engine, monkeypatch, patch_engine, tmp_path):
    """Speaker 1 + "Unknown" (a gap no diarization turn covers) is one
    voice, not two -- "Unknown:" lines would be just as noisy."""
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_two_segments(), diarization_pairs=[(0.0, 1.0, "SPEAKER_00")])
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    _assert_unlabelled(_outputs(out_dir))


def test_second_speaker_never_heard_at_a_segment_counts_as_single(engine, monkeypatch, patch_engine, tmp_path):
    """pyannote found two voices, but the second one never covers any
    transcript segment: the transcript itself would only ever show
    "Speaker 1:", so it is written unlabelled."""
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_two_segments(),
        diarization_pairs=[(0.0, 2.0, "SPEAKER_00"), (2.5, 2.6, "SPEAKER_01")],
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    _assert_unlabelled(_outputs(out_dir))


def test_two_speakers_keep_their_labels(engine, monkeypatch, patch_engine, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_two_segments(),
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00"), (1.0, 2.0, "SPEAKER_01")],
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    outputs = _outputs(out_dir)
    assert outputs["txt"] == "Speaker 1: hello there\nSpeaker 2: second line\n"
    assert [e["speaker"] for e in outputs["json"]] == ["Speaker 1", "Speaker 2"]


def test_auto_one_speaker_with_embeddings_flag_writes_empty_sidecar(engine, monkeypatch, patch_engine, tmp_path):
    """Diarization ran, so the flagged sidecar is still written (the
    existing "always written once flagged and diarization ran" contract),
    but with no labelled speaker to attach a voice to it is `{}` -- no
    biometric vector is stored that nothing in the app could ever use."""
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_two_segments(),
        diarization_pairs=[(0.0, 2.0, "SPEAKER_00")],
        speaker_embeddings=[[0.1, 0.2, 0.3]],
    )
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir), "--speaker-embeddings",
    ])
    assert code is None
    outputs = _outputs(out_dir)
    assert json.loads(outputs["speakers_json"].read_text(encoding="utf-8")) == {}


# ---------------------------------------------------------------- unit level

def test_build_result_segments_without_diarization_gives_empty_labels(engine):
    results, speaker_names = engine.build_result_segments(_two_segments(), None)
    assert [r["speaker"] for r in results] == ["", ""]
    assert speaker_names == {}


def test_writers_omit_the_prefix_for_an_unlabelled_entry(engine, tmp_path):
    results = [{"start": 0.0, "end": 1.0, "speaker": "", "text": "plain", "words": []}]
    engine.export_txt(results, str(tmp_path / "a.txt"))
    engine.export_srt(results, str(tmp_path / "a.srt"))
    engine.export_vtt(results, str(tmp_path / "a.vtt"))
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "plain\n"
    assert (tmp_path / "a.srt").read_text(encoding="utf-8").endswith("\nplain\n\n")
    assert (tmp_path / "a.vtt").read_text(encoding="utf-8").endswith("\nplain\n\n")
