"""Adversarial input matrix, part 2: hostile audio files.

main() runs the REAL decode_audio (faster_whisper/PyAV) on these files; only
WhisperModel/Pipeline are faked, so file I/O and audio decoding are real.
"""
import os

import av
import pytest

from conftest import run_main
from fixtures.audio import (
    write_zero_byte_file,
    write_text_as_wav,
    write_truncated_wav,
    write_silence_wav,
    write_tone_wav,
    write_multichannel_wav,
    write_wav_with_raw_framerate,
    write_polyglot_png_prefixed_wav,
)


def _happy_segments(engine):
    from conftest import FakeSegment
    return [FakeSegment(0.0, 1.0, "hello"), FakeSegment(1.0, 2.0, "world")]


def _zero_byte(tmp_path):
    return write_zero_byte_file(tmp_path / "empty.wav")


def _text_as_wav(tmp_path):
    return write_text_as_wav(tmp_path / "notaudio.wav")


def _folder(tmp_path):
    folder = tmp_path / "a_folder.wav"
    folder.mkdir()
    return folder


def _vanishing(tmp_path):
    return write_tone_wav(tmp_path / "vanishing.wav", duration_s=0.5)


@pytest.mark.parametrize("make_input, error, explanation", [
    (_zero_byte, av.error.InvalidDataError, "The file is empty (0 bytes)."),
    (_text_as_wav, av.error.InvalidDataError, "The file may be corrupted, or not a supported"),
    (_folder, OSError, "This path is a folder, not an audio file."),
    (_vanishing, Exception, "The file no longer exists"),
])
def test_unreadable_input_is_explained_before_the_original_error_propagates(
    engine, monkeypatch, patch_engine, tmp_path, capsys, make_input, error, explanation
):
    path = make_input(tmp_path)
    real_decode_audio = engine.decode_audio

    def decode(p, sampling_rate=16000):
        if make_input is _vanishing:
            os.remove(p)  # deleted after main()'s existence check, before the decoder reads it
        return real_decode_audio(p, sampling_rate=sampling_rate)

    patch_engine(segments=_happy_segments(engine), decode_audio_fn=decode)

    with pytest.raises(error):
        run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(path)])
    out = capsys.readouterr().out
    assert "couldn't read" in out
    assert explanation in out


def test_truncated_wav_runs_with_a_truncation_warning(engine, monkeypatch, patch_engine, tmp_path, capsys):
    """The header declares 5 s but only 0.2 s is on disk: the run goes on
    with what is there and says so."""
    wav = write_truncated_wav(tmp_path / "cut_short.wav", declared_duration_s=5.0, actual_duration_s=0.2)
    patch_engine(segments=_happy_segments(engine), decode_audio_fn=engine.decode_audio)

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])
    out = capsys.readouterr().out
    assert code is None, out
    assert "WARNING: '" in out
    assert "declares ~5.0s" in out
    assert "truncated or corrupted" in out


def test_extremely_short_silence_produces_zero_segments_without_crash(engine, monkeypatch, patch_engine, tmp_path):
    """Sub-1-second silence is a legitimate edge case (accidental empty
    recording) and must not divide-by-zero or crash: `total_segments =
    len(whisper_segments) or 1` in main() exists exactly to guard this."""
    from conftest import run_main

    wav = write_silence_wav(tmp_path / "silence.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=[], diarization_pairs=[])  # VAD would strip everything

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    txt_files = list(out_dir.rglob("*_transcript_speakers.txt"))
    assert len(txt_files) == 1
    assert txt_files[0].read_text(encoding="utf-8") == ""  # empty, not corrupt


def test_cyrillic_and_spaces_in_path_round_trip_correctly(engine, monkeypatch, patch_engine, tmp_path):
    """Path with Cyrillic characters and spaces end to end, including
    non-ASCII transcript text -- must not mangle encoding anywhere."""
    from conftest import run_main, FakeSegment

    src_dir = tmp_path / "Запись переговоров"
    src_dir.mkdir()
    wav = write_tone_wav(src_dir / "интервью с пробелами.wav", duration_s=0.5)
    out_dir = tmp_path / "выход"

    # Two speakers: a one-speaker transcript is written without labels
    # (2026-11-05), and this test also pins that labels survive the path.
    patch_engine(
        segments=[FakeSegment(0.0, 1.0, "привет, мир"), FakeSegment(1.0, 2.0, "и тебе")],
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00"), (1.0, 2.0, "SPEAKER_01")],
    )

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    txt_files = list(out_dir.rglob("*_transcript_speakers.txt"))
    assert len(txt_files) == 1
    content = txt_files[0].read_text(encoding="utf-8")
    assert "привет, мир" in content
    assert "Speaker 1" in content


def test_wav_header_with_zero_framerate_does_not_crash_duration_check(engine, tmp_path):
    """BUG (fixed): a structurally-valid-but-malformed WAV header can
    declare a framerate of 0 (garbage/corrupted metadata; the stdlib
    `wave` module trusts the field unconditionally and never validates
    it's positive). warn_if_wav_duration_mismatch() used to compute
    `declared_seconds = wf.getnframes() / float(wf.getframerate())`
    unguarded, so this crashed with a raw ZeroDivisionError instead of
    the graceful "can't tell, skip the check" behavior its except clause
    already provides for other malformed headers (e.g. wave.Error)."""
    wav = write_wav_with_raw_framerate(tmp_path / "zero_framerate.wav", framerate=0)
    engine.warn_if_wav_duration_mismatch(str(wav), actual_seconds=1.0)  # must not raise


def test_many_channel_wav_decodes_to_mono_at_full_length(engine, tmp_path):
    """8 channels (a multi-mic field recorder, a loopback capture) must get
    through the restricted decode path like any other WAV."""
    wav = write_multichannel_wav(tmp_path / "multi8.wav", channels=8, duration_s=0.3)
    waveform = engine.decode_audio_or_explain(str(wav), 16000)
    assert waveform.ndim == 1
    assert len(waveform) == pytest.approx(0.3 * 16000, abs=160)


def test_extreme_channel_count_wav_fails_with_explained_error_before_model_load(
    engine, monkeypatch, patch_engine, tmp_path, capsys
):
    """BUG (fixed, PHASE 2 adversarial audit): a structurally-valid WAV
    whose channel count exceeds what libav's default channel-layout
    mapping supports (empirically: fine up to 24 channels, raises a bare
    av.error.ArgumentError('Invalid argument returned 22') at 32+ --
    plausible from a multi-mic field recorder or an audio-interface
    loopback capture) used to crash *inside* faster-whisper's own
    WhisperModel.transcribe() during Step 1, completely unexplained --
    decode_audio_or_explain()'s diagnostic only ever wrapped Step 2
    (diarization), so this exact same underlying decode failure surfaced
    with zero explanation the moment it happened one step earlier, after
    already loading the (potentially large) Whisper model.

    Fixed by decoding the audio once, up front (before either step, before
    the Whisper model is even constructed), through
    decode_audio_or_explain() and reusing that waveform for both steps.
    This test locks in: (1) the explained diagnostic now fires, and
    (2) it fires before WhisperModel is even constructed -- i.e. genuinely
    fails fast instead of wasting a model load first."""
    from conftest import run_main, FakeWhisperModel

    wav = write_multichannel_wav(tmp_path / "ch32.wav", channels=32, duration_s=0.2)
    real_decode_audio = engine.decode_audio
    patch_engine(segments=_happy_segments(engine), decode_audio_fn=real_decode_audio)

    constructed = []
    real_init = FakeWhisperModel.__init__

    def tracking_init(self, *a, **kw):
        constructed.append(True)
        return real_init(self, *a, **kw)

    monkeypatch.setattr(FakeWhisperModel, "__init__", tracking_init)

    import av
    with pytest.raises(av.error.ArgumentError):
        run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])

    out = capsys.readouterr().out
    assert "couldn't read" in out
    assert "corrupted" in out or "not a supported audio/video format" in out
    assert not constructed, "WhisperModel was constructed before the decode failure -- not failing fast"


def test_polyglot_png_prefixed_wav_fails_with_explained_error_not_a_raw_indexerror(
    engine, monkeypatch, patch_engine, tmp_path, capsys
):
    """A file crafted to confuse format probing (a PNG signature immediately
    followed by an otherwise-valid RIFF/WAVE payload) makes the underlying
    av/ffmpeg decoder raise a bare `IndexError: tuple index out of range` --
    a different, more surprising exception type than the InvalidDataError
    other malformed-file tests see, and not obviously an "audio" error at
    first glance. decode_audio_or_explain()'s `except Exception` is broad
    enough to already catch this (verified empirically, not assumed) and
    the Step 0 fix above (test_extreme_channel_count_wav_...) means this is
    now caught before WhisperModel is even constructed, the same as any
    other unreadable file.

    2026-09-20 (input-file hardening): the exception type
    changed from IndexError to av.error.ArgumentError. Input opening now
    carries a format whitelist of real audio/video containers, so libav's
    probe result for this file (an image "format", png_pipe) is refused
    before a stream is ever selected -- the old IndexError was a side effect
    of decoding the PNG as a video-only stream. The contract this test pins
    is unchanged: an explained, fail-fast error, never a silent success."""
    import av
    from conftest import run_main

    wav = write_polyglot_png_prefixed_wav(tmp_path / "polyglot.wav", duration_s=0.2)
    real_decode_audio = engine.decode_audio
    patch_engine(segments=_happy_segments(engine), decode_audio_fn=real_decode_audio)

    with pytest.raises(av.error.ArgumentError):
        run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])

    out = capsys.readouterr().out
    assert "couldn't read" in out
    assert "corrupted" in out or "not a supported audio/video format" in out


def test_extremely_low_sample_rate_triggers_mismatch_warning_not_crash(
    engine, monkeypatch, capsys, tmp_path
):
    """A degenerate-but-legal declared sample rate (1 Hz) makes
    decode_audio's internal resampling collapse the file to ~0 actual
    samples. This must not crash anywhere, and the existing duration-
    mismatch check should still correctly flag the resulting mismatch
    between the header's declared duration and what was actually
    decoded."""
    wav = write_wav_with_raw_framerate(tmp_path / "lowsr.wav", framerate=1, n_samples=5)
    waveform = engine.decode_audio(str(wav), sampling_rate=16000)
    engine.warn_if_wav_duration_mismatch(str(wav), len(waveform) / 16000)
    out = capsys.readouterr().out
    assert "WARNING" in out
    assert "truncated or corrupted" in out


def test_nonexistent_nested_output_dir_is_created_automatically(
    engine, monkeypatch, patch_engine, tmp_path
):
    """--output-dir pointing at a path with none of its parent
    directories existing yet must be created automatically (main() uses
    os.makedirs(..., exist_ok=True), which also creates intermediates),
    not fail with "directory not found"."""
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "does" / "not" / "exist" / "yet"
    assert not out_dir.exists()
    patch_engine(segments=[FakeSegment(0.0, 1.0, "hello")])

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None
    txt_files = list(out_dir.rglob("*_transcript_speakers.txt"))
    assert len(txt_files) == 1


def _output_dir_is_a_file(tmp_path):
    out = tmp_path / "not_a_directory.txt"
    out.write_text("I am a file, not a folder")
    return out


def _recording_subfolder_is_a_file(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "clip").write_text("I am a file, not a directory")  # main() wants out/clip as a folder
    return out


@pytest.mark.parametrize("make_output_dir", [_output_dir_is_a_file, _recording_subfolder_is_a_file])
def test_file_in_the_way_of_the_output_folder_fails_with_clear_message(
    engine, monkeypatch, capsys, patch_engine, tmp_path, make_output_dir
):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = make_output_dir(tmp_path)
    patch_engine(segments=_happy_segments(engine))

    with pytest.raises(OSError):
        run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        ])
    out = capsys.readouterr().out
    assert "couldn't create output folder" in out
    assert "file (not a folder)" in out
