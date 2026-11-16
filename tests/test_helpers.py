"""Unit tests for the small pure-ish helper functions in
transcribe_with_speakers.py. No hardware, no network, no mocking needed."""
import pytest


def test_format_timestamp_basic(engine):
    assert engine.format_timestamp(0) == "00:00:00,000"
    assert engine.format_timestamp(61.5) == "00:01:01,500"
    assert engine.format_timestamp(3661.25) == "01:01:01,250"


def test_format_timestamp_beyond_24_hours(engine):
    # Long recordings (interviews split across hours, or a mis-fed file)
    # should not wrap/crash even past 24h.
    ts = engine.format_timestamp(100000)  # ~27.7 hours
    assert ts.startswith("27:")


def test_format_timestamp_negative_seconds_is_unvalidated(engine):
    """FINDING (P4, cosmetic): format_timestamp does no bounds checking.
    Negative input (which can arise from bad segment data) silently produces
    a nonsensical-but-not-crashing timestamp instead of raising or clamping.
    Documented here as a characterization test, not a desired behavior."""
    ts = engine.format_timestamp(-5)
    # Whatever it produces, it must not raise — this pins current behavior.
    assert isinstance(ts, str)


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


def test_get_speaker_at_time_no_match_returns_unknown(engine):
    class Turn:
        def __init__(self, start, end):
            self.start, self.end = start, end

    segments = [(Turn(0, 5), "SPEAKER_00")]
    assert engine.get_speaker_at_time(segments, 99.0) == "Unknown"


def test_get_speaker_at_time_empty_list_returns_unknown(engine):
    assert engine.get_speaker_at_time([], 1.0) == "Unknown"


def test_emit_progress_clamps_out_of_range_values(engine, capsys):
    engine.emit_progress("stage", 150)
    engine.emit_progress("stage", -30)
    out = capsys.readouterr().out
    lines = [l for l in out.splitlines() if l.startswith("[PROGRESS]")]
    assert lines[0] == "[PROGRESS]stage|100.0"
    assert lines[1] == "[PROGRESS]stage|0.0"


def test_prompt_presets_all_have_none_option(engine):
    assert "none" in engine.PROMPT_PRESETS
    assert engine.PROMPT_PRESETS["none"] is None
    assert engine.PROMPT_PRESETS["android"] and "Kotlin" in engine.PROMPT_PRESETS["android"]


def test_detect_hardware_survives_torch_cuda_exception(engine, monkeypatch):
    """FINDING check: detect_hardware() wraps torch.cuda calls in a bare
    except Exception, so a broken CUDA install must not crash --detect-hardware."""
    def boom():
        raise RuntimeError("simulated broken CUDA driver")

    monkeypatch.setattr(engine.torch.cuda, "is_available", boom)
    info = engine.detect_hardware()
    assert info["cuda_available"] is False
    assert info["gpu_name"] is None


def test_detect_hardware_reports_cpu_count(engine):
    info = engine.detect_hardware()
    assert info["cpu_count"] == engine.os.cpu_count()
