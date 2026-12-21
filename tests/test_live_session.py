# tests/test_live_session.py
"""run_live_session()/_read_stdin_commands() -- transport-independent
logic of the live ASR loop (transcribe_with_speakers.py, C6 Phase 1). Via
patch_engine/FakeWhisperModel (tests/conftest.py) -- no real model or GPU,
see FakeWhisperModel.transcribe()'s signature in conftest.py for exactly
which kwargs this function must pass."""
import types
import json

import pytest

from conftest import FakeSegment


def test_run_live_session_emits_live_result_for_each_window(engine, patch_engine, capsys):
    patch_engine(segments=[FakeSegment(0.0, 1.2, "hello there",
                                        words=[types.SimpleNamespace(start=0.0, end=0.5, word="hello", probability=0.9)])])
    whisper_model = engine.WhisperModel("small", device="cpu", compute_type="int8")

    commands = [
        {"cmd": "window", "index": 0, "audio_path": "unused.wav", "prompt": ""},
    ]
    engine.run_live_session(whisper_model, language="en", beam_size=5, commands=commands)

    out = capsys.readouterr().out
    live_lines = [line for line in out.splitlines() if line.startswith("[LIVE]")]
    assert len(live_lines) == 1
    payload = json.loads(live_lines[0][len("[LIVE]"):])
    assert payload["index"] == 0
    assert payload["text"] == "hello there"
    assert payload["words"] == [{"start": 0.0, "end": 0.5, "word": "hello", "probability": 0.9}]


def test_run_live_session_reports_live_error_and_keeps_processing_next_window(engine, patch_engine, capsys):
    patch_engine(whisper_transcribe_raises=RuntimeError("bad chunk"))
    whisper_model = engine.WhisperModel("small", device="cpu", compute_type="int8")

    commands = [{"cmd": "window", "index": 3, "audio_path": "broken.wav", "prompt": ""}]
    engine.run_live_session(whisper_model, language="en", beam_size=5, commands=commands)

    out = capsys.readouterr().out
    error_lines = [line for line in out.splitlines() if line.startswith("[LIVE-ERROR]")]
    assert len(error_lines) == 1
    payload = json.loads(error_lines[0][len("[LIVE-ERROR]"):])
    assert payload == {"index": 3, "message": "bad chunk"}


def test_run_live_session_ignores_commands_that_are_not_window_commands(engine, patch_engine, capsys):
    patch_engine(segments=[FakeSegment(0.0, 1.0, "text")])
    whisper_model = engine.WhisperModel("small", device="cpu", compute_type="int8")

    commands = [{"cmd": "unknown"}, {}, {"cmd": "window", "index": 1, "audio_path": "x.wav", "prompt": ""}]
    engine.run_live_session(whisper_model, language="en", beam_size=5, commands=commands)

    out = capsys.readouterr().out
    live_lines = [line for line in out.splitlines() if line.startswith("[LIVE]")]
    assert len(live_lines) == 1  # only the real window command produced a result


@pytest.mark.parametrize("scores, kept", [
    ({}, True),
    ({"no_speech_prob": 0.7}, False),
    ({"avg_logprob": -1.2}, False),
    ({"compression_ratio": 2.6}, False),
])
def test_run_live_session_drops_junk_segments_with_their_words(engine, patch_engine, capsys, scores, kept):
    word = types.SimpleNamespace(start=0.0, end=0.5, word="Thank", probability=0.9)
    patch_engine(segments=[FakeSegment(0.0, 1.0, "Thank you for watching.", words=[word], **scores)])
    whisper_model = engine.WhisperModel("small", device="cpu", compute_type="int8")

    engine.run_live_session(whisper_model, language="en", beam_size=5,
                            commands=[{"cmd": "window", "index": 0, "audio_path": "x.wav", "prompt": ""}])

    live_lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("[LIVE]")]
    payload = json.loads(live_lines[0][len("[LIVE]"):])
    assert (payload["text"], len(payload["words"])) == (("Thank you for watching.", 1) if kept else ("", 0))


def test_live_session_skips_malformed_stdin_lines(engine, monkeypatch, patch_engine, capsys):
    import io
    from conftest import run_main

    patch_engine(segments=[FakeSegment(0.0, 1.0, "text")])
    monkeypatch.setattr("sys.stdin", io.StringIO('not json\n{"cmd": "window", "index": 0, "audio_path": "a.wav", "prompt": ""}\n'))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--live-session", "--model", "small",
        "--device", "cpu", "--compute-type", "int8",
    ])
    captured = capsys.readouterr()
    assert code is None
    assert [p["index"] for p in _live_lines(captured.out, "[LIVE]")] == [0]
    assert "WARNING" in captured.err


# ---------------------------------------------------------------------------
# Decoder hardening on the live path (same rules as batch input hardening):
# each window's decode must go through _restricted_faster_whisper_av(), the
# same fail-closed demuxer/protocol allowlist + length cap the batch path's
# decode_audio_or_explain() uses.
# ---------------------------------------------------------------------------

class _DecodingWhisperModel:
    """Mirrors what the real faster_whisper.WhisperModel.transcribe() does
    with a str input (installed faster-whisper 1.2.1, transcribe.py: `if not
    isinstance(audio, np.ndarray): audio = decode_audio(audio, ...)`), so a
    window path really goes through faster_whisper.audio's module-level
    `av` -- without loading any model. Records which `av` it saw."""

    def __init__(self):
        self.seen_av = []
        self.decoded_lengths = []

    def transcribe(self, audio, **kwargs):
        import faster_whisper.audio as fw_audio

        self.seen_av.append(fw_audio.av)
        waveform = fw_audio.decode_audio(audio, sampling_rate=16000)
        self.decoded_lengths.append(len(waveform))
        return iter([]), None


def _live_lines(out, prefix):
    return [json.loads(line[len(prefix):]) for line in out.splitlines() if line.startswith(prefix)]


def test_run_live_session_decodes_each_window_through_the_restricted_av(engine, tmp_path, capsys):
    import faster_whisper.audio as fw_audio
    from fixtures.audio import write_tone_wav

    real_av = fw_audio.av
    wav = write_tone_wav(tmp_path / "chunk_0.wav", duration_s=0.5)
    model = _DecodingWhisperModel()

    engine.run_live_session(model, language="en", beam_size=5, commands=[
        {"cmd": "window", "index": 0, "audio_path": str(wav), "prompt": ""},
    ])

    assert len(model.seen_av) == 1
    assert isinstance(model.seen_av[0], engine._RestrictedAv), (
        "the live window was decoded with the unrestricted libav (no demuxer/protocol allowlist)"
    )
    assert fw_audio.av is real_av, "the restriction must be undone after the window"
    # Positive control: a real app-written PCM WAV still decodes with the
    # allowlist on, and yields a [LIVE] result, not an error.
    assert model.decoded_lengths and model.decoded_lengths[0] > 0
    out = capsys.readouterr().out
    assert [p["index"] for p in _live_lines(out, "[LIVE]")] == [0]
    assert _live_lines(out, "[LIVE-ERROR]") == []


def test_run_live_session_refuses_an_ffconcat_window_and_keeps_going(engine, tmp_path, capsys):
    """The concrete input-hardening reproduction, on the live path: a text file whose
    content is an ffconcat script must NOT be demuxed (it would make libav
    read a sibling file nobody chose). It becomes a [LIVE-ERROR] for that
    window only; the next window is still processed and the av swap undone."""
    import faster_whisper.audio as fw_audio
    from fixtures.audio import write_tone_wav

    real_av = fw_audio.av
    write_tone_wav(tmp_path / "victim.wav", duration_s=1.0)
    script = tmp_path / "chunk_0.wav"
    script.write_text("ffconcat version 1.0\nfile 'victim.wav'\n", encoding="utf-8")
    good = write_tone_wav(tmp_path / "chunk_1.wav", duration_s=0.5)
    model = _DecodingWhisperModel()

    engine.run_live_session(model, language="en", beam_size=5, commands=[
        {"cmd": "window", "index": 0, "audio_path": str(script), "prompt": ""},
        {"cmd": "window", "index": 1, "audio_path": str(good), "prompt": ""},
    ])

    out = capsys.readouterr().out
    assert [p["index"] for p in _live_lines(out, "[LIVE-ERROR]")] == [0]
    assert [p["index"] for p in _live_lines(out, "[LIVE]")] == [1]
    assert len(model.decoded_lengths) == 1, "the ffconcat script must not decode to any audio"
    assert fw_audio.av is real_av


def test_run_live_session_fails_closed_when_faster_whisper_has_no_module_level_av(
    engine, monkeypatch, capsys
):
    """If a future faster-whisper stops routing through a module-level `av`,
    the live window must NOT be decoded unrestricted: it becomes a
    [LIVE-ERROR] and transcribe() is never reached."""
    import faster_whisper.audio as fw_audio

    monkeypatch.setattr(fw_audio, "av", None)
    model = _DecodingWhisperModel()

    engine.run_live_session(model, language="en", beam_size=5, commands=[
        {"cmd": "window", "index": 7, "audio_path": "chunk_7.wav", "prompt": ""},
    ])

    out = capsys.readouterr().out
    errors = _live_lines(out, "[LIVE-ERROR]")
    assert [p["index"] for p in errors] == [7]
    assert "module-level `av`" in errors[0]["message"]
    assert model.seen_av == []
    assert _live_lines(out, "[LIVE]") == []
