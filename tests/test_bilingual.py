# coding: utf-8
"""Second-language mode (``--second-language``, 2026-11-05; HANDOFF.md 2.43).

Fakes only -- no model, GPU, network or real VAD. The fake waveform is
``arange(n) / 16000``, so every sample's VALUE is its own time in seconds:
the fake model can tell which unit/clip it was handed from the audio
itself, which is what lets these tests check routing end to end without
real speech. Accuracy of the routing on real speech is measured outside the
repo (no bilingual WER fixture by user decision); see HANDOFF.md 2.43.
"""
import json
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from conftest import FakeInfo, FakeSegment, FakeWhisperModel, run_main  # noqa: E402
from fixtures.audio import write_tone_wav  # noqa: E402

import transcribe_with_speakers as engine_module  # noqa: E402

SR = 16000


class FakeWord:
    def __init__(self, start, end, word, probability=0.9):
        self.start, self.end, self.word, self.probability = start, end, word, probability


def _probs(**p):
    """A full-ish probability table, as WhisperModel.detect_language returns
    it: every language, sorted by probability, highest first."""
    table = {"ru": 0.0, "en": 0.0, "de": 0.0, "fr": 0.0}
    table.update(p)
    return sorted(table.items(), key=lambda kv: -kv[1])


class FakeBilingualModel:
    """Stands in for WhisperModel on the bilingual path. ``probs`` maps a
    unit's start time (rounded to 0.01 s) to a detect_language() table."""

    def __init__(self, probs=None, segments_per_clip=1, no_speech=None):
        self.probs = probs or {}
        self.segments_per_clip = segments_per_clip
        # clip start (rounded to 0.01 s) -> that window's no_speech_prob;
        # every segment of a clip carries it, as in faster-whisper
        self.no_speech = no_speech or {}
        self.detect_calls = []
        self.transcribe_calls = []
        self.events = None  # optional shared list for call-order checks

    def detect_language(self, audio=None, **kwargs):
        assert isinstance(audio, np.ndarray), "must get the decoded array, never a path"
        assert kwargs == {}
        start = round(float(audio[0]), 2)
        self.detect_calls.append((start, round(len(audio) / SR, 2)))
        table = self.probs.get(start, _probs(ru=1.0))
        return table[0][0], table[0][1], table

    def transcribe(self, audio, **kwargs):
        assert isinstance(audio, np.ndarray), "must get the decoded array, never a path"
        self.transcribe_calls.append(kwargs)
        if self.events is not None:
            self.events.append(f"whisper:{kwargs['language']}")
        clips = kwargs["clip_timestamps"]
        segments = []
        for start, end in zip(clips[::2], clips[1::2]):
            step = (end - start) / self.segments_per_clip
            for i in range(self.segments_per_clip):
                s, e = start + i * step, start + (i + 1) * step
                text = f"{kwargs['language']} {s:g}-{e:g}"
                segment = FakeSegment(s, e, text, words=[FakeWord(s, e, text)])
                segment.no_speech_prob = self.no_speech.get(round(start, 2), 0.0)
                segments.append(segment)
        return iter(segments), FakeInfo(len(audio) / SR)


def _waveform(seconds):
    return np.arange(int(seconds * SR), dtype=np.float64) / SR


def _vad(*spans_s):
    return [{"start": int(s * SR), "end": int(e * SR)} for s, e in spans_s]


@pytest.fixture
def fake_vad(monkeypatch):
    """Replaces the engine's VAD; returns a dict whose "spans" the test
    sets and whose "options"/"calls" record what the engine passed."""
    state = {"spans": [], "options": None, "calls": 0}

    def fake_get_speech_timestamps(audio, vad_options=None, sampling_rate=16000, **kwargs):
        state["calls"] += 1
        state["options"] = vad_options
        state["sampling_rate"] = sampling_rate
        return _vad(*state["spans"])

    monkeypatch.setattr(engine_module, "get_speech_timestamps", fake_get_speech_timestamps)
    return state


def _run(model, seconds=60, primary="ru", secondary="en", progress=None, **kwargs):
    kwargs.setdefault("beam_size", 5)
    kwargs.setdefault("initial_prompt", None)
    return engine_module.transcribe_bilingual(
        model, _waveform(seconds), primary, secondary,
        on_progress=progress.append if progress is not None else None, **kwargs,
    )


# ---------------------------------------------------------------- constants

def test_thresholds_live_in_one_config_object():
    r = engine_module.BILINGUAL_ROUTING
    assert (r.vad_min_silence_ms, r.vad_speech_pad_ms) == (500, 200)
    assert r.max_unit_s == 30.0
    assert r.secondary_min_probability == 0.8
    assert r.secondary_min_duration_s == 1.5
    assert r.short_clip_max_s == 1.5
    assert r.short_clip_no_speech_threshold == 0.6


# ---------------------------------------------------------------- choose_unit_language

@pytest.mark.parametrize("p_en, duration, expected", [
    (0.95, 5.0, "en"),
    (0.80, 1.5, "en"),   # both thresholds are inclusive
    (0.79, 5.0, "ru"),   # bias toward the main language
    (0.99, 1.49, "ru"),  # too short to ever leave the main language
    (0.50, 5.0, "ru"),
])
def test_secondary_needs_probability_and_length(engine, p_en, duration, expected):
    probs = {"ru": 1.0 - p_en, "en": p_en}
    assert engine.choose_unit_language(probs, duration, "ru", "en") == expected


def test_only_the_two_languages_count(engine):
    """A third language never wins, and the two named ones are
    renormalized between themselves (de's mass is ignored)."""
    probs = {"de": 0.90, "en": 0.09, "ru": 0.01}
    assert engine.choose_unit_language(probs, 5.0, "ru", "en") == "en"   # 0.09/0.10 = 0.9
    probs = {"de": 0.90, "en": 0.05, "ru": 0.05}
    assert engine.choose_unit_language(probs, 5.0, "ru", "en") == "ru"   # 0.5
    assert engine.choose_unit_language({"de": 1.0}, 5.0, "ru", "en") == "ru"  # no mass at all


# ---------------------------------------------------------------- units

def test_units_longer_than_a_window_are_split(engine):
    units = engine.split_speech_units(_vad((0.0, 65.0), (70.0, 72.0)), SR, 30.0)
    assert units == [(0.0, 30.0), (30.0, 60.0), (60.0, 65.0), (70.0, 72.0)]


# ---------------------------------------------------------------- transcribe_bilingual

def test_vad_runs_once_with_the_routing_options(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 3.0)]
    _run(FakeBilingualModel())
    assert fake_vad["calls"] == 1
    assert fake_vad["options"].min_silence_duration_ms == 500
    assert fake_vad["options"].speech_pad_ms == 200
    assert fake_vad["sampling_rate"] == SR


def test_short_units_skip_detection_and_stay_primary(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 1.0), (5.0, 9.0)]
    model = FakeBilingualModel(probs={0.0: _probs(en=1.0), 5.0: _probs(en=0.95, ru=0.05)})
    result = _run(model)
    assert model.detect_calls == [(5.0, 4.0)]  # the 1 s unit never gets an encoder pass
    assert [(seg.start, lang) for seg, lang in result] == [(0.0, "ru"), (5.0, "en")]


def test_one_decode_per_language_with_fixed_language_and_one_clip_per_unit(engine, fake_vad):
    """Neighbouring same-language units stay separate clips: merging them
    was measured to drop whole utterances on large-v3 (HANDOFF.md 2.43)."""
    fake_vad["spans"] = [(0.0, 3.0), (3.5, 6.0), (7.0, 10.0), (10.5, 12.0), (20.0, 25.0)]
    model = FakeBilingualModel(probs={
        0.0: _probs(ru=0.9, en=0.1),
        3.5: _probs(ru=0.6, en=0.4),
        7.0: _probs(en=0.97, ru=0.03),
        # 10.5-12.0 is 1.5 s long and en-sure: routed to en
        10.5: _probs(en=0.85, ru=0.15),
        20.0: _probs(ru=0.7, en=0.3),
    })
    _run(model, beam_size=3, initial_prompt="Terms: Kotlin", task="transcribe")
    assert [c["language"] for c in model.transcribe_calls] == ["ru", "en"]
    ru_call, en_call = model.transcribe_calls
    assert ru_call["clip_timestamps"] == [0.0, 3.0, 3.5, 6.0, 20.0, 25.0]
    assert en_call["clip_timestamps"] == [7.0, 10.0, 10.5, 12.0]
    for call in model.transcribe_calls:
        assert call["vad_filter"] is False
        assert call["condition_on_previous_text"] is False
        assert call["word_timestamps"] is True
        assert call["beam_size"] == 3
        assert call["initial_prompt"] == "Terms: Kotlin"
        assert call["task"] == "transcribe"
        assert "multilingual" not in call


def test_glossary_is_initial_prompt_only_never_hotwords(engine, fake_vad):
    """The glossary reaches each language's decode as ``initial_prompt``
    (so it conditions only that call's first window) and NOT as
    ``hotwords``/a per-clip prompt. Re-sending it every window was measured
    (2026-11-06, HANDOFF.md 2.43): a few more terms in Latin script, but
    +0-8.4 WER points (about +4 on average), up to 9 % fewer words, more
    "Продолжение следует" hallucinations, on large-v3 and medium. Change
    only with a WER re-run."""
    fake_vad["spans"] = [(0.0, 3.0), (7.0, 10.0)]
    model = FakeBilingualModel(probs={0.0: _probs(ru=0.9, en=0.1), 7.0: _probs(en=0.97, ru=0.03)})
    _run(model, initial_prompt="Terms: Kotlin")
    assert len(model.transcribe_calls) == 2  # one call per language, not one per clip
    for call in model.transcribe_calls:
        assert call["initial_prompt"] == "Terms: Kotlin"
        assert "hotwords" not in call
        assert "prefix" not in call


def test_single_language_content_makes_exactly_one_decode_call(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 3.0), (5.0, 9.0)]
    model = FakeBilingualModel(probs={0.0: _probs(ru=0.9, en=0.1), 5.0: _probs(ru=0.7, en=0.3)})
    result = _run(model)
    assert [c["language"] for c in model.transcribe_calls] == ["ru"]
    assert {lang for _, lang in result} == {"ru"}


def test_segments_are_sorted_by_start_and_tagged(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 3.0), (4.0, 7.0), (8.0, 11.0), (12.0, 15.0)]
    model = FakeBilingualModel(probs={
        0.0: _probs(en=0.99, ru=0.01), 4.0: _probs(ru=0.99, en=0.01),
        8.0: _probs(en=0.99, ru=0.01), 12.0: _probs(ru=0.99, en=0.01),
    }, segments_per_clip=2)
    result = _run(model)
    starts = [seg.start for seg, _ in result]
    assert starts == sorted(starts)
    assert [lang for _, lang in result] == ["en", "en", "ru", "ru", "en", "en", "ru", "ru"]
    for seg, lang in result:
        assert seg.text.startswith(lang + " ")


def test_translate_task_goes_to_each_call_with_its_source_language(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 3.0), (5.0, 9.0)]
    model = FakeBilingualModel(probs={0.0: _probs(ru=0.9, en=0.1), 5.0: _probs(en=0.9, ru=0.1)})
    _run(model, task="translate")
    assert [(c["language"], c["task"]) for c in model.transcribe_calls] == [
        ("ru", "translate"), ("en", "translate"),
    ]


def test_long_unit_is_detected_per_window(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 65.0)]
    model = FakeBilingualModel(probs={
        0.0: _probs(ru=0.9, en=0.1), 30.0: _probs(en=0.9, ru=0.1), 60.0: _probs(ru=0.9, en=0.1),
    })
    _run(model, seconds=70)
    assert [start for start, _ in model.detect_calls] == [0.0, 30.0, 60.0]
    assert all(dur <= 30.0 for _, dur in model.detect_calls)
    ru_call, en_call = model.transcribe_calls
    assert ru_call["clip_timestamps"] == [0.0, 30.0, 60.0, 65.0]
    assert en_call["clip_timestamps"] == [30.0, 60.0]


def test_short_clip_judged_silent_by_whisper_is_dropped(engine, fake_vad):
    """A clip shorter than ``short_clip_max_s`` is one zero-padded 30 s
    window; when Whisper's own no_speech_prob for it is above
    ``short_clip_no_speech_threshold``, its text is dropped even though
    avg_logprob is high. Measured 2026-11-06 (HANDOFF.md 2.43): that is
    where large-v3 put "Продолжение следует..." into Russian recordings
    (19 -> 4, 5 -> 0, 2 -> 0 per excerpt), with WER equal or lower on every
    cell and no short genuine answer lost. Longer clips are left to
    faster-whisper's own no-speech rule."""
    fake_vad["spans"] = [
        (0.0, 1.0),    # short, no_speech 0.9          -> dropped
        (2.0, 3.0),    # short, no_speech 0.5          -> kept
        (4.0, 4.6),    # short, no_speech 0.61         -> dropped
        (5.0, 5.6),    # short, no_speech exactly 0.6  -> kept (strictly above drops)
        (7.0, 8.5),    # exactly short_clip_max_s, 0.9 -> kept (strictly shorter only)
        (10.0, 15.0),  # long, no_speech 0.95          -> kept
    ]
    model = FakeBilingualModel(
        probs={7.0: _probs(ru=0.9, en=0.1), 10.0: _probs(ru=0.9, en=0.1)},
        segments_per_clip=2,
        no_speech={0.0: 0.9, 2.0: 0.5, 4.0: 0.61, 5.0: 0.6, 7.0: 0.9, 10.0: 0.95},
    )
    result = _run(model)
    assert sorted({round(seg.start) for seg, _ in result}) == [2, 5, 7, 8, 10, 12]
    assert len(result) == 8  # two segments for each of the four kept clips
    # the decode itself is unchanged: still one clip per unit, nothing skipped up front
    assert model.transcribe_calls[0]["clip_timestamps"] == [
        0.0, 1.0, 2.0, 3.0, 4.0, 4.6, 5.0, 5.6, 7.0, 8.5, 10.0, 15.0,
    ]


def test_dropped_segment_is_matched_to_its_own_clip_despite_frame_rounding(engine, fake_vad):
    """faster-whisper starts a clip's window at a 10 ms frame, so a segment
    can start a few ms BEFORE its clip. It must still be judged by its own
    (short) clip, not by the long one before it."""
    fake_vad["spans"] = [(0.0, 4.997), (4.997, 5.8)]

    class Shifted(FakeBilingualModel):
        def transcribe(self, audio, **kwargs):
            segments, info = super().transcribe(audio, **kwargs)
            segments = list(segments)
            for segment in segments:
                if segment.start == 4.997:
                    segment.start = 4.99
            return iter(segments), info

    model = Shifted(probs={0.0: _probs(ru=0.9, en=0.1)}, no_speech={5.0: 0.9})
    result = _run(model)
    assert [seg.start for seg, _ in result] == [0.0]


def test_progress_reaches_100_when_the_last_clip_is_dropped(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 3.0), (5.0, 6.0)]
    model = FakeBilingualModel(no_speech={5.0: 0.9})
    progress = []
    result = _run(model, progress=progress)
    assert [round(seg.start) for seg, _ in result] == [0]
    assert progress == sorted(progress)
    assert progress[-1] == pytest.approx(100.0)


def test_no_speech_means_no_decode(engine, fake_vad):
    fake_vad["spans"] = []
    model = FakeBilingualModel()
    progress = []
    assert _run(model, progress=progress) == []
    assert model.transcribe_calls == [] and model.detect_calls == []


def test_progress_is_monotonic_and_covers_detection_then_decoding(engine, fake_vad):
    fake_vad["spans"] = [(0.0, 3.0), (4.0, 7.0), (8.0, 11.0), (12.0, 15.0)]
    model = FakeBilingualModel(probs={
        0.0: _probs(en=0.99, ru=0.01), 4.0: _probs(ru=0.99, en=0.01),
        8.0: _probs(en=0.99, ru=0.01), 12.0: _probs(ru=0.99, en=0.01),
    }, segments_per_clip=3)
    progress = []
    _run(model, progress=progress)
    share = engine._BILINGUAL_DETECT_PROGRESS_SHARE
    assert progress == sorted(progress)
    assert all(0.0 <= p <= 100.0 for p in progress)
    assert progress[3] == pytest.approx(share)          # end of the 4 detection steps
    assert progress[-1] == pytest.approx(100.0)
    assert len(progress) == 4 + 4 * 3


# ---------------------------------------------------------------- main(): CLI wiring

class _BilingualFactory:
    """Installed as engine.WhisperModel for main()-level tests."""
    model = None

    def __new__(cls, *args, **kwargs):
        return cls.model


@pytest.fixture
def bilingual_main(engine, monkeypatch, patch_engine, fake_vad):
    """main() with the bilingual fake model, a 20 s time-valued waveform
    and two VAD units: 0-4 s ru, 6-10 s en."""
    patch_engine(decode_audio_fn=lambda path, sampling_rate=16000: _waveform(20).astype(np.float32))
    fake_vad["spans"] = [(0.0, 4.0), (6.0, 10.0)]
    model = FakeBilingualModel(probs={0.0: _probs(ru=0.9, en=0.1), 6.0: _probs(en=0.95, ru=0.05)})
    _BilingualFactory.model = model
    monkeypatch.setattr(engine, "WhisperModel", _BilingualFactory)
    return model


def _outputs(out_dir, base="clip"):
    folder = out_dir / base
    return {
        "txt": (folder / f"{base}_transcript_speakers.txt").read_text(encoding="utf-8"),
        "srt": (folder / f"{base}_transcript_speakers.srt").read_text(encoding="utf-8"),
        "vtt": (folder / f"{base}_transcript_speakers.vtt").read_text(encoding="utf-8"),
        "json": json.loads((folder / f"{base}_result.json").read_text(encoding="utf-8")),
    }


def test_cli_single_speaker_bilingual_tags_json_only(engine, monkeypatch, bilingual_main, tmp_path, capsys):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        "--speakers", "1", "--language", "ru", "--second-language", "en",
    ])
    assert code is None
    out = _outputs(out_dir)
    assert [(e["text"], e["language"], e["speaker"]) for e in out["json"]] == [
        ("ru 0-4", "ru", ""), ("en 6-10", "en", ""),
    ]
    assert list(out["json"][0]) == ["start", "end", "speaker", "text", "words", "language"]
    # Human-readable exports are unchanged in shape: no language anywhere.
    assert out["txt"] == "ru 0-4\nen 6-10\n"
    assert "language" not in out["srt"] and "language" not in out["vtt"]
    stdout = capsys.readouterr().out
    assert "Second-language mode: ru + en" in stdout
    assert "Segments: 1 in 'ru', 1 in 'en'." in stdout


def test_cli_bilingual_with_diarization_keeps_order_and_labels(
    engine, monkeypatch, bilingual_main, patch_engine, tmp_path
):
    events = []
    bilingual_main.events = events
    patch_engine(
        decode_audio_fn=lambda path, sampling_rate=16000: _waveform(20).astype(np.float32),
        diarization_pairs=[(0.0, 5.0, "SPEAKER_00"), (5.0, 12.0, "SPEAKER_01")],
    )
    real_call = engine.Pipeline.__call__

    def spying_call(self, *args, **kwargs):
        events.append("pyannote")
        return real_call(self, *args, **kwargs)

    monkeypatch.setattr(engine.Pipeline, "__call__", spying_call)
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        "--language", "ru", "--second-language", "en",
    ])
    assert code is None
    assert events == ["whisper:ru", "whisper:en", "pyannote"]
    out = _outputs(out_dir)
    assert [(e["speaker"], e["language"]) for e in out["json"]] == [
        ("Speaker 1", "ru"), ("Speaker 2", "en"),
    ]
    assert out["txt"] == "Speaker 1: ru 0-4\nSpeaker 2: en 6-10\n"


def test_cli_bilingual_translate_keeps_en_suffix(engine, monkeypatch, bilingual_main, tmp_path):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir), "--speakers", "1",
        "--language", "ru", "--second-language", "en", "--task", "translate",
    ])
    assert code is None
    assert [(c["language"], c["task"]) for c in bilingual_main.transcribe_calls] == [
        ("ru", "translate"), ("en", "translate"),
    ]
    assert (out_dir / "clip_en" / "clip_en_result.json").is_file()


def test_cli_bilingual_progress_stays_in_the_transcribe_stage(engine, monkeypatch, bilingual_main, tmp_path, capsys):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
        "--speakers", "1", "--language", "ru", "--second-language", "en",
    ])
    lines = [l for l in capsys.readouterr().out.splitlines() if l.startswith("[PROGRESS]")]
    stages = [l[len("[PROGRESS]"):].split("|")[0] for l in lines]
    transcribe = [float(l.split("|")[1]) for l, s in zip(lines, stages) if s == "transcribe"]
    assert set(stages) == {"transcribe", "merge"}
    assert stages.index("merge") > max(i for i, s in enumerate(stages) if s == "transcribe")
    assert transcribe == sorted(transcribe) and transcribe[-1] == 100.0


# ---------------------------------------------------------------- CLI validation

class DecodeMustNotRun(Exception):
    pass


def _decode_must_not_run(path, sampling_rate=16000):
    raise DecodeMustNotRun("validation must happen before decoding")


@pytest.mark.parametrize("extra, message", [
    (["--language", "auto", "--second-language", "en"], "cannot be combined with --language auto"),
    (["--language", "ru", "--second-language", "en", "--no-vad"], "cannot be combined with --no-vad"),
    (["--language", "ru", "--second-language", "ru"], "must differ from --language (both are 'ru')"),
    (["--language", "ru", "--second-language", "xx"], "--second-language 'xx' is not a language code"),
    (["--language", "zz", "--second-language", "en"], "--language 'zz' is not a language code"),
    (["--language", "ru", "--second-language", "EN"], "--second-language 'EN' is not a language code"),
    (["--language", "ru", "--second-language", ""], "--second-language '' is not a language code"),
    (["--language", "ru", "--second-language", "en", "--live-session"], "not available in live mode"),
])
def test_invalid_second_language_combinations_exit_1_before_any_work(
    engine, monkeypatch, patch_engine, tmp_path, capsys, extra, message
):
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(decode_audio_fn=_decode_must_not_run)
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--speakers", "1", *extra,
    ])
    assert code == 1
    out = capsys.readouterr().out
    assert "ERROR: " in out and message in out


def test_second_language_error_accepts_a_valid_pair(engine):
    class Args:
        second_language, language, no_vad, live_session = "en", "ru", False, False
    assert engine.second_language_error(Args) is None
    Args.second_language = None
    Args.language = "auto"   # without the flag nothing is checked
    assert engine.second_language_error(Args) is None


# ---------------------------------------------------------------- single-language regression

def test_without_second_language_the_single_language_path_is_untouched(
    engine, monkeypatch, patch_engine, tmp_path
):
    """No --second-language: transcribe_bilingual is never reached, the
    single transcribe() call gets exactly the arguments it always got, and
    the JSON entries carry no "language" key."""
    def must_not_run(*args, **kwargs):
        raise AssertionError("bilingual path used without --second-language")

    monkeypatch.setattr(engine, "transcribe_bilingual", must_not_run)
    monkeypatch.setattr(engine, "get_speech_timestamps", must_not_run)
    calls = []

    class SpyModel(FakeWhisperModel):
        def transcribe(self, audio, **kwargs):
            calls.append((type(audio), kwargs))
            return super().transcribe(audio, **kwargs)

    patch_engine(segments=[FakeSegment(0.0, 1.0, "hello"), FakeSegment(1.0, 2.0, "world")])
    monkeypatch.setattr(engine, "WhisperModel", SpyModel)
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir), "--speakers", "1",
    ])
    assert code is None
    assert calls == [(np.ndarray, {
        "language": "ru", "beam_size": 5, "vad_filter": True, "initial_prompt": None,
        "task": "transcribe", "word_timestamps": True,
    })]
    entries = _outputs(out_dir)["json"]
    assert [list(e) for e in entries] == [["start", "end", "speaker", "text", "words"]] * 2


def test_build_result_segments_without_languages_adds_no_key(engine):
    results, _ = engine.build_result_segments([FakeSegment(0.0, 1.0, "a")], None)
    assert list(results[0]) == ["start", "end", "speaker", "text", "words"]
    results, _ = engine.build_result_segments([FakeSegment(0.0, 1.0, "a")], None, languages=["en"])
    assert results[0]["language"] == "en"
