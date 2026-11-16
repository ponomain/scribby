# coding: utf-8
"""Tests for feature-roadmap.md Phase A #1 (--task translate / "_en" output
suffix) and #2 (VTT export). Same hermetic-by-default shape as the rest of
the suite -- no real Whisper/pyannote model, see conftest.py's patch_engine.
"""
import json
import os

import pytest

from fixtures.audio import write_tone_wav


def _happy_segments(engine):
    from conftest import FakeSegment
    return [FakeSegment(0.0, 1.0, "hello"), FakeSegment(1.0, 2.5, "world")]


# ---------------------------------------------------------------- --task wiring

def test_task_defaults_to_transcribe(engine, monkeypatch):
    import sys
    monkeypatch.setattr(sys, "argv", ["transcribe_with_speakers.py", "a.wav"])
    args = engine.parse_args()
    assert args.task == "transcribe"


def test_task_choices_reject_bad_value(engine, monkeypatch):
    import sys
    monkeypatch.setattr(sys, "argv", ["transcribe_with_speakers.py", "a.wav", "--task", "summarize"])
    with pytest.raises(SystemExit):
        engine.parse_args()


def test_task_translate_is_forwarded_to_whisper_transcribe(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main, FakeWhisperModel

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_happy_segments(engine))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--task", "translate",
        "--output-dir", str(tmp_path / "out"),
    ])
    assert code is None
    assert FakeWhisperModel._last_task == "translate"


def test_task_transcribe_default_is_forwarded_too(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main, FakeWhisperModel

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_happy_segments(engine))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])
    assert code is None
    assert FakeWhisperModel._last_task == "transcribe"


# ---------------------------------------------------------------- "_en" filename suffix

def test_translate_run_gets_en_suffix_on_all_four_files(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=_happy_segments(engine))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--task", "translate", "--output-dir", str(out_dir),
    ])
    assert code is None

    # The suffix is applied to base_name before the --output-dir subfolder
    # is derived from it too, so the subfolder itself is "clip_en", not "clip".
    produced_dir = out_dir / "clip_en"
    assert produced_dir.is_dir()
    produced = sorted(os.listdir(produced_dir))
    assert produced == [
        "clip_en_result.json", "clip_en_transcript_speakers.srt",
        "clip_en_transcript_speakers.txt", "clip_en_transcript_speakers.vtt",
    ]


def test_transcribe_and_translate_runs_coexist_without_overwriting(engine, monkeypatch, patch_engine, tmp_path):
    """A translate run for the same source file must not collide with a
    plain transcribe run's already-written output -- the "_en" suffix is
    exactly what keeps the two side by side instead of one clobbering the
    other."""
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"

    patch_engine(segments=[FakeSegment(0.0, 1.0, "original language text")])
    code1 = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code1 is None

    patch_engine(segments=[FakeSegment(0.0, 1.0, "translated english text")])
    code2 = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--task", "translate", "--output-dir", str(out_dir),
    ])
    assert code2 is None

    original_txt = out_dir / "clip" / "clip_transcript_speakers.txt"
    translated_txt = out_dir / "clip_en" / "clip_en_transcript_speakers.txt"
    assert "original language text" in original_txt.read_text(encoding="utf-8")
    assert "translated english text" in translated_txt.read_text(encoding="utf-8")


def test_translate_without_output_dir_suffixes_filename_next_to_source(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=_happy_segments(engine))
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav), "--task", "translate"])
    assert code is None
    assert (tmp_path / "clip_en_transcript_speakers.txt").exists()
    assert (tmp_path / "clip_en_transcript_speakers.srt").exists()
    assert (tmp_path / "clip_en_transcript_speakers.vtt").exists()
    assert (tmp_path / "clip_en_result.json").exists()
    # The original clip.wav itself must obviously survive untouched.
    assert wav.exists()


# ---------------------------------------------------------------- VTT exporter (unit)

def test_export_vtt_writes_header_and_dot_timecode(engine, tmp_path):
    results = [
        {"start": 0.0, "end": 1.5, "speaker": "Speaker 1", "text": "hello", "words": []},
        {"start": 1.5, "end": 3.25, "speaker": "Speaker 2", "text": "world", "words": []},
    ]
    vtt_path = tmp_path / "out.vtt"
    engine.export_vtt(results, str(vtt_path))

    content = vtt_path.read_text(encoding="utf-8")
    assert content.startswith("WEBVTT\n\n")
    # Dot separator, not SRT's comma.
    assert "00:00:00.000 --> 00:00:01.500" in content
    assert "00:00:01.500 --> 00:00:03.250" in content
    assert "," not in content.split("\n\n", 1)[1].split(" --> ")[0]
    assert "Speaker 1: hello" in content
    assert "Speaker 2: world" in content


def test_export_vtt_includes_cue_index_numbers(engine, tmp_path):
    """Not required by the WebVTT spec, but this project keeps the exporter
    a near-mirror of export_srt for maintainability -- see _write_vtt_block's
    docstring."""
    results = [{"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "one", "words": []}]
    vtt_path = tmp_path / "out.vtt"
    engine.export_vtt(results, str(vtt_path))
    lines = vtt_path.read_text(encoding="utf-8").splitlines()
    # WEBVTT, blank, "1", timecode, text, (trailing blank)
    assert lines[2] == "1"


def test_export_vtt_empty_results_still_writes_header_only(engine, tmp_path):
    vtt_path = tmp_path / "out.vtt"
    engine.export_vtt([], str(vtt_path))
    assert vtt_path.read_text(encoding="utf-8") == "WEBVTT\n\n"


def test_format_timestamp_vtt_matches_srt_except_separator(engine):
    for seconds in (0, 61.5, 3661.25, 100000):
        srt = engine.format_timestamp(seconds)
        vtt = engine.format_timestamp_vtt(seconds)
        assert vtt == srt.replace(",", ".")


# ---------------------------------------------------------------- VTT generated end-to-end

def test_live_run_produces_valid_vtt_alongside_txt_srt_json(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=_happy_segments(engine))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None

    folder = out_dir / "clip"
    vtt_path = folder / "clip_transcript_speakers.vtt"
    json_path = folder / "clip_result.json"
    assert vtt_path.exists()

    vtt_content = vtt_path.read_text(encoding="utf-8")
    assert vtt_content.startswith("WEBVTT\n\n")
    # No diarization_pairs configured for this test -> no speaker covers any
    # segment, i.e. fewer than two speakers: since 2026-11-05 such a
    # transcript is written without speaker labels (it used to read
    # "Unknown: hello" -- see tests/test_single_speaker.py).
    assert "\nhello\n" in vtt_content
    assert "\nworld\n" in vtt_content
    assert "Unknown" not in vtt_content

    # The VTT must describe exactly the same entries as the JSON result --
    # both are exported from the same in-memory `results` list.
    results = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(results) == 2
    for entry in results:
        assert entry["speaker"] == ""
        assert f"\n{entry['text']}\n" in vtt_content
