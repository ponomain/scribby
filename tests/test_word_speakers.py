"""Speaker labels are assigned word by word (build_result_segments)."""
import json
from types import SimpleNamespace

import pytest

from conftest import FakeDiarizationResult, FakePipeline, FakeSegment, _FakeAnnotation, run_main
from fixtures.audio import write_tone_wav


def _segment(tokens, start=0):
    """Token i is spoken from start+i+0.1 to start+i+0.9."""
    words = [SimpleNamespace(start=start + i + 0.1, end=start + i + 0.9, word=token, probability=0.9)
             for i, token in enumerate(tokens)]
    return FakeSegment(start, start + len(tokens), "".join(tokens), words=words)


def _spoken(text, start=0):
    return _segment([f" {word}" for word in text.split()], start)


def _turns(*turns):
    return [(SimpleNamespace(start=start, end=end), speaker) for start, end, speaker in turns]


def _lines(results):
    return [(entry["speaker"], entry["text"]) for entry in results]


def test_segment_splits_where_the_speaker_changes(engine):
    seen = []
    results, _ = engine.build_result_segments(
        [_spoken("how are you fine thank you")], _turns((0, 3, "A"), (3, 6, "B")),
        on_entry=lambda index, entry: seen.append((index, entry["text"])))
    assert _lines(results) == [("Speaker 1", "how are you"), ("Speaker 2", "fine thank you")]
    assert [(entry["start"], entry["end"]) for entry in results] == [(0, 2.9), (3.1, 6)]
    assert [len(entry["words"]) for entry in results] == [3, 3]
    assert seen == [(1, "how are you"), (2, "fine thank you")]


@pytest.mark.parametrize("run_end", [4, 5])
def test_short_run_joins_its_neighbour(engine, run_end):
    results, _ = engine.build_result_segments(
        [_spoken("one two three four five six seven eight"), _spoken("another voice here", start=8)],
        _turns((0, 3, "A"), (3, run_end, "B"), (run_end, 8, "A"), (8, 11, "B")))
    assert _lines(results) == [("Speaker 1", "one two three four five six seven eight"),
                               ("Speaker 2", "another voice here")]


def test_word_in_a_gap_takes_the_nearest_turn(engine):
    results, _ = engine.build_result_segments(
        [_spoken("one two three four five six seven eight")], _turns((0, 3, "A"), (5, 8, "B")))
    assert _lines(results) == [("Speaker 1", "one two three four"), ("Speaker 2", "five six seven eight")]


def test_one_speaker_after_smoothing_gives_no_labels(engine):
    results, _ = engine.build_result_segments(
        [_spoken("one two three four five six seven")], _turns((0, 3, "A"), (3, 4, "B"), (4, 7, "A")))
    assert _lines(results) == [("", "one two three four five six seven")]


def test_no_cut_between_two_words_with_digits(engine):
    results, _ = engine.build_result_segments(
        [_spoken("call me at 555 0199 now please ok")], _turns((0, 4, "A"), (4, 8, "B")))
    assert _lines(results) == [("Speaker 1", "call me at 555 0199"), ("Speaker 2", "now please ok")]


@pytest.mark.parametrize("tokens, first, second", [
    ([" write", " to", " me", " ivan", "@mail", ".ru", " then", " please", " ok"],
     "write to me ivan@mail.ru", "then please ok"),
    (["写", "信", "给", "ivan", "@mail", ".ru", "谢", "谢", "你"], "写信给ivan@mail.ru", "谢谢你"),
])
def test_no_cut_inside_an_email(engine, tokens, first, second):
    results, _ = engine.build_result_segments([_segment(tokens)], _turns((0, 4, "A"), (4, 9, "B")))
    assert _lines(results) == [("Speaker 1", first), ("Speaker 2", second)]


def test_translated_segment_stays_whole(engine, monkeypatch, patch_engine, tmp_path):
    patch_engine(
        segments=[_spoken("one two three four five six seven"), _spoken("another voice here", start=7)],
        diarization_pairs=[(0, 3, "A"), (3, 7, "B"), (7, 10, "A")])
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    argv = ["x", str(wav), "--task", "translate", "--output-dir", str(tmp_path / "out")]
    assert run_main(engine, monkeypatch, argv) is None
    [result_json] = (tmp_path / "out").rglob("*_result.json")
    assert _lines(json.loads(result_json.read_text(encoding="utf-8"))) == [
        ("Speaker 1", "one two three four five six seven"), ("Speaker 2", "another voice here")]


def test_pieces_keep_language_and_unspaced_text(engine):
    turns = [(turn, "track", speaker) for turn, speaker in _turns((0, 3, "A"), (3, 6, "B"))]
    results, _ = engine.build_result_segments([_segment("你好吗我很好")], turns, languages=["zh"])
    assert _lines(results) == [("Speaker 1", "你好吗"), ("Speaker 2", "我很好")]
    assert [entry["language"] for entry in results] == ["zh", "zh"]


def test_run_uses_exclusive_turns(engine, monkeypatch, patch_engine, tmp_path):
    def diarize(self, audio, hook=None, **kwargs):
        result = FakeDiarizationResult(_FakeAnnotation(_turns((0, 9, "A"), (3, 6, "B"))))
        result.exclusive_speaker_diarization = _turns((0, 3, "A"), (3, 6, "B"), (6, 9, "A"))
        return result

    patch_engine(segments=[_spoken("how are you fine thank you"), _spoken("good to hear", start=6)])
    monkeypatch.setattr(FakePipeline, "__call__", diarize)
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    assert run_main(engine, monkeypatch, ["x", str(wav), "--output-dir", str(tmp_path / "out")]) is None

    results = json.loads((tmp_path / "out" / "clip" / "clip_result.json").read_text(encoding="utf-8"))
    assert _lines(results) == [
        ("Speaker 1", "how are you"), ("Speaker 2", "fine thank you"), ("Speaker 1", "good to hear")]
    srt = (tmp_path / "out" / "clip" / "clip_transcript_speakers.srt").read_text(encoding="utf-8")
    assert [block.split("\n")[0] for block in srt.strip().split("\n\n")] == ["1", "2", "3"]
