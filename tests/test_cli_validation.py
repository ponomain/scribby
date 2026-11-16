"""Adversarial input matrix, part 1: CLI argument handling.

argparse's `choices=` already rejects bad --model/--compute-type/--device
values (that part of the matrix is fine and tested here as a sanity check).
The interesting findings are the numeric speaker-count flags, which have
*no* validation at all.
"""
import sys

import pytest


def parse(engine, monkeypatch, argv_tail):
    monkeypatch.setattr(sys, "argv", ["transcribe_with_speakers.py"] + argv_tail)
    return engine.parse_args()


def test_model_choice_is_validated_by_argparse(engine, monkeypatch, capsys):
    with pytest.raises(SystemExit) as ei:
        parse(engine, monkeypatch, ["a.wav", "--model", "not-a-real-model"])
    assert ei.value.code == 2  # argparse's usage-error exit code


def test_device_choice_is_validated_by_argparse(engine, monkeypatch):
    with pytest.raises(SystemExit):
        parse(engine, monkeypatch, ["a.wav", "--device", "tpu"])


def test_negative_speaker_count_is_accepted_unvalidated(engine, monkeypatch):
    """FINDING (P3, fix: test-level / validation gap): --speakers has no
    range check. A negative or zero count sails through argparse and would
    be handed straight to pyannote as num_speakers=-5, which is nonsensical
    input the CLI should reject with a clear message instead of forwarding
    to the diarization pipeline."""
    args = parse(engine, monkeypatch, ["a.wav", "--speakers", "-5"])
    assert args.speakers == -5  # accepted -- this is the bug, not the spec


def test_zero_speaker_count_is_accepted_unvalidated(engine, monkeypatch):
    args = parse(engine, monkeypatch, ["a.wav", "--speakers", "0"])
    assert args.speakers == 0


def test_contradictory_min_max_speakers_accepted_unvalidated(engine, monkeypatch):
    """FINDING (P3): --min-speakers 10 --max-speakers 2 is a contradictory
    range but argparse (and main()) never cross-checks the two values —
    both get forwarded to pyannote as-is."""
    args = parse(engine, monkeypatch, ["a.wav", "--min-speakers", "10", "--max-speakers", "2"])
    assert args.min_speakers == 10
    assert args.max_speakers == 2


def test_min_greater_than_max_without_exact_speakers_is_rejected(
    engine, monkeypatch, capsys, tmp_path, patch_engine
):
    """main()'s own cross-check (distinct from parse_args() above, which
    intentionally does no validation) DOES catch a contradictory
    min/max range when there's no --speakers to make it moot."""
    from conftest import run_main
    from fixtures.audio import write_tone_wav

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=[])
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav),
        "--min-speakers", "10", "--max-speakers", "2",
    ])
    assert code == 1
    out = capsys.readouterr().out
    assert "cannot be greater than" in out


def test_exact_speakers_with_contradictory_min_max_is_not_rejected(
    engine, monkeypatch, capsys, tmp_path, patch_engine
):
    """BUG (fixed): main() used to reject a perfectly valid
    "--speakers 3 --min-speakers 10 --max-speakers 2" call because it
    cross-checked --min-speakers/--max-speakers unconditionally, even
    though num_speakers (from --speakers) takes priority over min/max
    further down and those two flags are never even read once an exact
    count is given -- a plausible real shape (a GUI/wrapper script that
    always forwards min/max defaults alongside an explicit exact count)
    was being blocked by a contradiction in flags that get silently
    ignored anyway. Now the min/max cross-check only applies when
    --speakers is absent."""
    from conftest import run_main
    from fixtures.audio import write_tone_wav

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=[], diarization_pairs=[])
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav),
        "--speakers", "3", "--min-speakers", "10", "--max-speakers", "2",
        "--output-dir", str(tmp_path / "out"),
    ])
    assert code is None
    out = capsys.readouterr().out
    assert "cannot be greater than" not in out


def test_beam_size_negative_accepted_unvalidated(engine, monkeypatch):
    args = parse(engine, monkeypatch, ["a.wav", "--beam-size", "-1"])
    assert args.beam_size == -1


def test_missing_audio_argument_exits_cleanly(engine, monkeypatch, capsys):
    """No crash/traceback for the simplest possible bad invocation."""
    from conftest import run_main
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py"])
    assert code == 1
    out = capsys.readouterr().out
    assert "No audio file path specified" in out


def test_nonexistent_audio_path_exits_cleanly(engine, monkeypatch, capsys, tmp_path):
    from conftest import run_main
    missing = tmp_path / "does_not_exist.wav"
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(missing)])
    assert code == 1
    out = capsys.readouterr().out
    assert "File not found" in out


def test_detect_hardware_flag_short_circuits_before_token_check(engine, monkeypatch, capsys):
    """--detect-hardware must work even with no HF_TOKEN set and no file
    given -- it's meant to run on first launch before the user has done any
    setup at all."""
    from conftest import run_main
    monkeypatch.delenv("HF_TOKEN", raising=False)
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", "--detect-hardware"])
    assert code is None  # returns normally, does not sys.exit
    out = capsys.readouterr().out
    assert '"cuda_available"' in out


def test_missing_hf_token_exits_cleanly_with_instructions(engine, monkeypatch, capsys, tmp_path):
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    monkeypatch.delenv("HF_TOKEN", raising=False)
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])
    assert code == 1
    out = capsys.readouterr().out
    assert "Hugging Face token is not set" in out


def test_empty_string_hf_token_treated_as_missing(engine, monkeypatch, capsys, tmp_path):
    """FINDING check: os.environ.get("HF_TOKEN") returning "" is falsy, so
    an accidentally-empty env var (e.g. `setx HF_TOKEN ""`) is correctly
    treated the same as unset, not silently passed to pyannote as an empty
    token."""
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    monkeypatch.setenv("HF_TOKEN", "")
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])
    assert code == 1
