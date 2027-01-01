"""The counting behind benchmarks/results.json."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks"))

import scoring  # noqa: E402


@pytest.mark.parametrize("language, reference, hypothesis", [
    ("en", "Twelve people - came, in 2010!", "12 people came in twenty ten."),
    ("ru", "Ещё пять домов", "еще 5 домов"),
    ("ar", "\u0623\u064e\u062d\u0645\u062f", "\u0627\u062d\u0645\u062f"),
    ("zh", "他们有2010年的书。", "他們有二零一零年的書"),
    ("ja", "バスは2010年に、来た。", "\uff8a\uff9e\uff7dは二〇一〇年に来た"),
    ("id", "Ada 12 orang.", "ada dua belas orang"),
    ("bn", "দুটি পাওয়\u09be 2টি র\u200d্যাব।", "পাও\u09af\u09bc\u09be র্যাব"),
    ("ur", "یہ 11ویں کتاب کے لئے ہے۔", "\u064aہ گیارہویں \u0643تاب کے لیے ہے"),
])
def test_writing_style_is_not_an_error(language, reference, hypothesis):
    assert scoring.tokens(language, reference) == scoring.tokens(language, hypothesis) != []


@pytest.mark.parametrize("language, word, other", [
    ("bn", "কি", "কী"), ("bn", "কল", "কলা"), ("hi", "कि", "की"), ("ja", "か", "が"), ("ur", "دور", "دیر"),
])
def test_a_different_vowel_or_letter_is_an_error(language, word, other):
    assert scoring.tokens(language, word) != scoring.tokens(language, other)


def test_errors_are_counted_in_the_clip_they_belong_to():
    clips = [["a", "b", "c"], ["d", "e"], ["f"]]
    assert scoring.errors_per_clip(clips, ["a", "x", "c", "y", "f"]) == [(1, 0, 0), (1, 1, 0), (0, 0, 0)]
    assert scoring.errors_per_clip([["a"]], []) == [(0, 1, 0)]
    assert scoring.errors_per_clip([["a"]], ["b", "a"]) == [(0, 0, 1)]


def _words(*items):
    return scoring.result_words([
        {"speaker": speaker, "words": [{"word": f" {word}", "start": at, "end": at + 0.2}]}
        for speaker, word, at in items])


def test_speaker_labels_are_mapped_to_people_and_unknown_is_wrong():
    reference = _words(("A", "yes", 0), ("A", "we", 1), ("A", "can", 2), ("B", "yes", 10), ("B", "right", 11))
    hypothesis = _words(("Speaker 2", "Yes,", 0.1), ("Speaker 2", "we", 1.1), ("Unknown", "can", 2.1),
                        ("Speaker 1", "yes", 10.1), ("Speaker 2", "right.", 11.1), ("Speaker 1", "extra", 12))
    counts = scoring.wrong_speakers(hypothesis, reference)
    assert (counts["compared_words"], counts["wrong_words"]) == (5, 2)
    assert (counts["speakers_found"], counts["speakers_real"]) == (2, 2)
