# coding: utf-8
"""Tests for feature-roadmap.md Phase A #3 (word-level timestamps).

Scope, per the roadmap: populate ``entry["words"]`` in the JSON result --
no karaoke-style UI/exporter consumes it yet. So this file checks:
- ``word_timestamps=True`` is passed to WhisperModel.transcribe() unconditionally.
- ``build_result_segments()`` turns each segment's `.words` into the
  documented `{start, end, word, probability}` dict shape.
- A segment with no recognized words gets ``[]``, not an error.
- TXT/SRT/VTT output is unaffected by word data being present or absent.

Same hermetic-by-default shape as the rest of the suite -- no real
Whisper/pyannote model, see conftest.py's patch_engine.
"""
import json

from fixtures.audio import write_tone_wav


def _word(start, end, word, probability=0.9):
    """Stands in for a faster_whisper.transcribe.Word(start, end, word,
    probability) namedtuple -- a plain object with those four attributes
    is all build_result_segments() actually relies on."""
    class _W:
        pass
    w = _W()
    w.start, w.end, w.word, w.probability = start, end, word, probability
    return w


# ---------------------------------------------------------------- word_timestamps wiring

def test_word_timestamps_passed_unconditionally(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main, FakeWhisperModel, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(segments=[FakeSegment(0.0, 1.0, "hello")])
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])
    assert code is None
    assert FakeWhisperModel._last_word_timestamps is True


# ---------------------------------------------------------------- build_result_segments (unit)

def test_build_result_segments_populates_words_shape(engine):
    from conftest import FakeSegment

    segment = FakeSegment(0.0, 1.0, "hello world", words=[
        _word(0.0, 0.4, "hello", 0.95),
        _word(0.4, 1.0, "world", 0.88),
    ])
    results, _ = engine.build_result_segments([segment], [])
    assert len(results) == 1
    words = results[0]["words"]
    assert words == [
        {"start": 0.0, "end": 0.4, "word": "hello", "probability": 0.95},
        {"start": 0.4, "end": 1.0, "word": "world", "probability": 0.88},
    ]


def test_build_result_segments_no_words_gives_empty_list_not_error(engine):
    """A segment with no recognized words (silence/noise that still got
    yielded) must produce `words: []`, never raise."""
    from conftest import FakeSegment

    segment = FakeSegment(0.0, 0.3, "", words=[])
    results, _ = engine.build_result_segments([segment], [])
    assert results[0]["words"] == []


def test_build_result_segments_handles_none_words_defensively(engine):
    """Real faster-whisper types `.words` as Optional[List[Word]] -- guard
    against `None` (word_timestamps=False path) even though this project
    always passes word_timestamps=True, so a mock/fake that leaves it unset
    can't silently crash the merge loop."""
    from conftest import FakeSegment

    segment = FakeSegment(0.0, 0.3, "")
    segment.words = None
    results, _ = engine.build_result_segments([segment], [])
    assert results[0]["words"] == []


# ---------------------------------------------------------------- end-to-end JSON shape

def test_live_run_json_contains_word_level_data(engine, monkeypatch, patch_engine, tmp_path):
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=[
        FakeSegment(0.0, 1.0, "hello world", words=[
            _word(0.0, 0.4, "hello", 0.95),
            _word(0.4, 1.0, "world", 0.88),
        ]),
    ])
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code is None

    json_path = out_dir / "clip" / "clip_result.json"
    results = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(results) == 1
    assert results[0]["words"] == [
        {"start": 0.0, "end": 0.4, "word": "hello", "probability": 0.95},
        {"start": 0.4, "end": 1.0, "word": "world", "probability": 0.88},
    ]


# ---------------------------------------------------------------- TXT/SRT/VTT unaffected

def test_txt_srt_vtt_byte_identical_with_and_without_words(engine, tmp_path):
    """Word data existing on an entry must not change TXT/SRT/VTT output at
    all -- those exporters only ever read start/end/speaker/text."""
    base_entry = {"start": 0.0, "end": 1.5, "speaker": "Speaker 1", "text": "hello world"}
    results_without_words = [dict(base_entry, words=[])]
    results_with_words = [dict(base_entry, words=[
        {"start": 0.0, "end": 0.6, "word": "hello", "probability": 0.9},
        {"start": 0.6, "end": 1.5, "word": "world", "probability": 0.8},
    ])]

    for export_name, filename in [
        ("export_txt", "out.txt"), ("export_srt", "out.srt"), ("export_vtt", "out.vtt"),
    ]:
        export_fn = getattr(engine, export_name)
        path_a = tmp_path / f"a_{filename}"
        path_b = tmp_path / f"b_{filename}"
        export_fn(results_without_words, str(path_a))
        export_fn(results_with_words, str(path_b))
        assert path_a.read_bytes() == path_b.read_bytes(), (
            f"{export_name} output changed based on words data alone"
        )


def test_live_run_txt_unaffected_by_word_data(engine, monkeypatch, patch_engine, tmp_path):
    """Same check as above, but through the real main() pipeline end-to-end
    rather than calling the exporter directly."""
    from conftest import run_main, FakeSegment

    def _run(words, out_dir):
        wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
        patch_engine(segments=[FakeSegment(0.0, 1.0, "hello world", words=words)])
        code = run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        ])
        assert code is None
        return out_dir / "clip" / "clip_transcript_speakers.txt"

    txt_no_words = _run([], tmp_path / "out_no_words")
    txt_with_words = _run(
        [_word(0.0, 0.5, "hello", 0.9), _word(0.5, 1.0, "world", 0.8)],
        tmp_path / "out_with_words",
    )
    assert txt_no_words.read_bytes() == txt_with_words.read_bytes()
