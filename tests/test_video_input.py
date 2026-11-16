"""feature-roadmap.md C5: transcription from video files.

No extraction step exists (or is needed): faster_whisper's decode_audio
(PyAV with bundled FFmpeg libraries) opens video containers directly and
decodes their first audio stream, and both Whisper and pyannote receive the
already-decoded waveform. These tests lock that in against REAL containers
built in-process with PyAV (fixtures/video.py), plus the one known failure
mode: a video with no audio track at all.

Only WhisperModel/Pipeline are faked (via the shared `patch_engine`
fixture); container parsing and audio decoding are real.
"""
import pytest

from fixtures.video import (
    CONTAINER_CASES,
    dominant_frequency,
    first_available_encoder,
    require_encoder,
    write_video_file,
)

SR = 16000


def _write_case(tmp_path, ext, vcodec_candidates, acodec, **kwargs):
    """Builds one container case, skipping (not failing) when this PyAV
    build lacks the needed encoder -- a missing encoder is an environment
    gap, not an engine bug."""
    vcodec = first_available_encoder(*vcodec_candidates)
    acodec = first_available_encoder(acodec)
    if vcodec is None or acodec is None:
        pytest.skip(f"no encoder available for {vcodec_candidates}/{acodec} in this PyAV build")
    return write_video_file(tmp_path / f"clip{ext}", vcodec, acodec, **kwargs)


@pytest.mark.parametrize(
    "ext,vcodecs,acodec",
    [c[1:] for c in CONTAINER_CASES],
    ids=[c[0] for c in CONTAINER_CASES],
)
def test_decode_audio_reads_audio_track_out_of_video_container(engine, tmp_path, ext, vcodecs, acodec):
    path = _write_case(tmp_path, ext, vcodecs, acodec, audio_freqs=(440.0,), duration_s=1.0)

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert len(waveform) / SR == pytest.approx(1.0, abs=0.2)
    assert abs(dominant_frequency(waveform, SR) - 440.0) < 10.0, "decoded signal is not the muxed tone"


def test_m4v_named_mp4_family_file_decodes(engine, tmp_path):
    """`.m4v` is advertised in the GUI but has no CONTAINER_CASES row: its
    default *muxer* in libav is raw MPEG-4 video, so a real iTunes-style
    .m4v (an MP4-family container with an M4V name) is built with an
    explicit mp4 muxer."""
    vcodec, acodec = require_encoder("libx264", "mpeg4"), require_encoder("aac")
    path = write_video_file(tmp_path / "clip.m4v", vcodec, acodec, audio_freqs=(440.0,), fmt="mp4")

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert len(waveform) / SR == pytest.approx(1.0, abs=0.2)
    assert abs(dominant_frequency(waveform, SR) - 440.0) < 10.0


def test_audio_only_mp4_still_decodes(engine, tmp_path):
    """An .mp4 with no video stream (AAC-in-MP4, what many phone voice
    recorders produce) is the same container family and must keep working."""
    acodec = require_encoder("aac")
    path = write_video_file(tmp_path / "voice.mp4", None, acodec, audio_freqs=(440.0,))

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert abs(dominant_frequency(waveform, SR) - 440.0) < 10.0


def test_main_transcribes_video_file_end_to_end(engine, monkeypatch, patch_engine, tmp_path):
    """Whole main() on an .mp4 with the REAL decode_audio: all output files
    are written and nothing about the input being a video changes the flow."""
    from conftest import FakeSegment, run_main

    src = _write_case(tmp_path, ".mp4", ("libx264", "mpeg4"), "aac")
    out_dir = tmp_path / "out"
    patch_engine(
        segments=[FakeSegment(0.0, 1.0, "hello from a video")],
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00")],
        decode_audio_fn=engine.decode_audio,
    )

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(src), "--output-dir", str(out_dir),
    ])

    assert code is None
    txt_files = list(out_dir.rglob("*_transcript_speakers.txt"))
    assert len(txt_files) == 1
    assert "hello from a video" in txt_files[0].read_text(encoding="utf-8")


# ------------------------------------------------------ no audio track


def test_video_without_audio_track_gets_an_explicit_message(engine, tmp_path, capsys):
    """KNOWN DEFECT (fixed): PyAV's stream selection raises a bare
    `IndexError: tuple index out of range` for a container with no audio
    stream, and decode_audio_or_explain() used to blame corruption / an
    unsupported format -- wrong for a perfectly valid video. The original
    exception is still re-raised unchanged (same contract as every other
    unreadable-file case in test_input_validation.py)."""
    vcodec = require_encoder("libx264", "mpeg4")
    path = write_video_file(tmp_path / "silent.mp4", vcodec, "aac", audio_freqs=())

    with pytest.raises(IndexError):
        engine.decode_audio_or_explain(str(path), SR)

    out = capsys.readouterr().out
    assert "no audio track" in out
    assert "corrupted" not in out
    assert "not a supported audio/video format" not in out


@pytest.mark.parametrize(
    "ext,vcodecs,acodec",
    [c[1:] for c in CONTAINER_CASES],
    ids=[c[0] for c in CONTAINER_CASES],
)
def test_muted_video_gets_the_no_audio_message_in_every_advertised_container(engine, tmp_path, capsys, ext, vcodecs, acodec):
    """The muted-video probe must recognise the container under the
    allowlist for mov/mkv/webm/avi too, not just mp4 -- a container missing
    from the allowlist would be refused up front and fall to the generic
    "corrupted" message."""
    vcodec = require_encoder(*vcodecs)
    path = write_video_file(tmp_path / f"silent{ext}", vcodec, acodec, audio_freqs=())

    with pytest.raises(IndexError):
        engine.decode_audio_or_explain(str(path), SR)

    out = capsys.readouterr().out
    assert "no audio track" in out
    assert "corrupted" not in out


def test_video_without_audio_track_fails_before_model_load(engine, monkeypatch, patch_engine, tmp_path, capsys):
    """Through main(): the explained failure fires up front, before the
    (potentially multi-GB) Whisper model is constructed."""
    from conftest import FakeWhisperModel, run_main

    vcodec = require_encoder("libx264", "mpeg4")
    src = write_video_file(tmp_path / "silent.mp4", vcodec, "aac", audio_freqs=())
    patch_engine(segments=[], decode_audio_fn=engine.decode_audio)

    constructed = []
    real_init = FakeWhisperModel.__init__

    def tracking_init(self, *a, **kw):
        constructed.append(True)
        return real_init(self, *a, **kw)

    monkeypatch.setattr(FakeWhisperModel, "__init__", tracking_init)

    with pytest.raises(IndexError):
        run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(src)])

    assert "no audio track" in capsys.readouterr().out
    assert not constructed


def test_video_without_audio_probe_never_masks_the_original_error(engine, tmp_path):
    """The probe helper answers False (not an exception) for anything it
    can't open, so a corrupt file keeps taking the generic path."""
    bogus = tmp_path / "not_media.mp4"
    bogus.write_text("plain text pretending to be a video\n" * 20)

    assert engine._is_video_without_audio_track(str(bogus)) is False
    assert engine._is_video_without_audio_track(str(tmp_path / "missing.mp4")) is False


# ------------------------------------------------------ multiple audio tracks


@pytest.mark.parametrize("ext", [".mp4", ".mkv"])
@pytest.mark.parametrize("freqs", [(440.0, 1000.0), (1000.0, 440.0)])
def test_multi_audio_track_video_decodes_the_first_audio_stream(engine, tmp_path, ext, freqs):
    """DOCUMENTED BEHAVIOUR, not a feature: faster_whisper's decode_audio
    calls `container.decode(audio=0)`, i.e. the FIRST audio stream in the
    container's stream order -- not the loudest, not the one flagged
    "default", not a user choice. Both orders are tested so the assertion
    can't pass by accident (e.g. by always picking the lower frequency).
    There is deliberately no track-selection option (roadmap C5)."""
    path = _write_case(tmp_path, ext, ("libx264", "mpeg4"), "aac", audio_freqs=freqs)

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert abs(dominant_frequency(waveform, SR) - freqs[0]) < 10.0


def test_default_disposition_flag_does_not_change_the_chosen_audio_track(engine, tmp_path):
    """Second track flagged "default" (what a player would play) -- decode_audio
    still takes the first stream in container order."""
    path = _write_case(tmp_path, ".mkv", ("libx264", "mpeg4"), "aac",
                       audio_freqs=(440.0, 1000.0), default_audio_track=1)

    waveform = engine.decode_audio_or_explain(str(path), SR)

    assert abs(dominant_frequency(waveform, SR) - 440.0) < 10.0
