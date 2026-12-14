"""Unit tests for the small pure-ish helper functions in
transcribe_with_speakers.py. No hardware, no network, no mocking needed."""
import pytest


@pytest.mark.parametrize("seconds, expected", [
    (0, "00:00:00,000"),
    (61.5, "00:01:01,500"),
    (3661.25, "01:01:01,250"),
    (100000, "27:46:40,000"),  # past 24 h the hour field keeps counting, no wrap
])
def test_format_timestamp(engine, seconds, expected):
    assert engine.format_timestamp(seconds) == expected


@pytest.mark.parametrize("entry_format", ["triple", "pair"])
def test_get_speaker_at_time_supports_both_pyannote_formats(engine, entry_format):
    class Turn:
        def __init__(self, start, end):
            self.start = start
            self.end = end

    if entry_format == "triple":
        # old pyannote: (segment, track_id, speaker)
        segments = [(Turn(0, 5), "track0", "SPEAKER_00"), (Turn(5, 10), "track1", "SPEAKER_01")]
    else:
        # community-1: (segment, speaker)
        segments = [(Turn(0, 5), "SPEAKER_00"), (Turn(5, 10), "SPEAKER_01")]

    assert engine.get_speaker_at_time(segments, 2.0) == "SPEAKER_00"
    assert engine.get_speaker_at_time(segments, 7.0) == "SPEAKER_01"


@pytest.mark.parametrize("has_turn", [True, False])
def test_get_speaker_at_time_without_a_covering_turn_returns_unknown(engine, has_turn):
    class Turn:
        def __init__(self, start, end):
            self.start, self.end = start, end

    segments = [(Turn(0, 5), "SPEAKER_00")] if has_turn else []
    assert engine.get_speaker_at_time(segments, 99.0) == "Unknown"


def test_emit_progress_clamps_out_of_range_values(engine, capsys):
    engine.emit_progress("stage", 150)
    engine.emit_progress("stage", -30)
    out = capsys.readouterr().out
    lines = [l for l in out.splitlines() if l.startswith("[PROGRESS]")]
    assert lines[0] == "[PROGRESS]stage|100.0"
    assert lines[1] == "[PROGRESS]stage|0.0"


def test_detect_hardware_survives_torch_cuda_exception(engine, monkeypatch):
    """FINDING check: detect_hardware() wraps torch.cuda calls in a bare
    except Exception, so a broken CUDA install must not crash --detect-hardware."""
    def boom():
        raise RuntimeError("simulated broken CUDA driver")

    monkeypatch.setattr(engine.torch.cuda, "is_available", boom)
    info = engine.detect_hardware()
    assert info["cuda_available"] is False
    assert info["gpu_name"] is None
