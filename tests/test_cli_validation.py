"""Adversarial input matrix, part 1: CLI argument handling.

argparse's `type=int` accepts any integer and checks no flag combinations,
so main() validates the numeric and cross-flag cases itself before any model
is loaded.
"""
import huggingface_hub.constants
import pytest

from conftest import run_main
from fixtures.audio import write_silence_wav, write_tone_wav


@pytest.mark.parametrize("flags, message", [
    (["--speakers", "-5"], "--speakers must be a positive integer (got -5)"),
    (["--speakers", "0"], "--speakers must be a positive integer (got 0)"),
    (["--min-speakers", "10", "--max-speakers", "2"], "cannot be greater than"),
    (["--beam-size", "-1"], "--beam-size must be at least 1 (got -1)"),
    (["--beam-size", "0"], "--beam-size must be at least 1 (got 0)"),
    (["--device", "cpu", "--compute-type", "float16"], "is not supported on --device cpu"),
    (["--device", "cpu", "--compute-type", "int8_float16"], "is not supported on --device cpu"),
])
def test_invalid_flag_values_exit_1_with_a_message(engine, monkeypatch, capsys, tmp_path, patch_engine,
                                                   flags, message):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=[])
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"), *flags,
    ])
    assert code == 1
    assert message in capsys.readouterr().out
    assert not (tmp_path / "out").exists()


def test_exact_speakers_with_contradictory_min_max_is_not_rejected(
    engine, monkeypatch, capsys, tmp_path, patch_engine
):
    """--speakers takes priority over min/max, which are then never read, so
    their contradiction must not block the run (a wrapper may always forward
    min/max defaults alongside an exact count)."""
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


def test_missing_audio_argument_exits_cleanly(engine, monkeypatch, capsys):
    """No crash/traceback for the simplest possible bad invocation."""
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py"])
    assert code == 1
    out = capsys.readouterr().out
    assert "No audio file path specified" in out


def test_nonexistent_audio_path_exits_cleanly(engine, monkeypatch, capsys, tmp_path):
    missing = tmp_path / "does_not_exist.wav"
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(missing)])
    assert code == 1
    out = capsys.readouterr().out
    assert "File not found" in out


def test_detect_hardware_flag_short_circuits_before_token_check(engine, monkeypatch, capsys):
    """--detect-hardware must work even with no HF_TOKEN set and no file
    given -- it's meant to run on first launch before the user has done any
    setup at all."""
    monkeypatch.delenv("HF_TOKEN", raising=False)
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", "--detect-hardware"])
    assert code is None  # returns normally, does not sys.exit
    out = capsys.readouterr().out
    assert '"cuda_available"' in out


@pytest.mark.parametrize("token, flags", [
    (None, []),
    ("", []),  # e.g. `setx HF_TOKEN ""`: must count as unset, not reach pyannote as a token
    (None, ["--speakers", "2"]),  # only exactly one speaker lifts the token gate
])
def test_online_diarized_run_without_a_token_exits_with_instructions(
    engine, monkeypatch, capsys, tmp_path, patch_engine, token, flags
):
    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[])
    if token is None:
        monkeypatch.delenv("HF_TOKEN", raising=False)
    else:
        monkeypatch.setenv("HF_TOKEN", token)
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False)
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav), *flags])
    assert code == 1
    assert "Hugging Face token is not set" in capsys.readouterr().out
