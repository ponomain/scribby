# coding: utf-8
"""Words and segments built from GigaAM and Parakeet tokens, and the model load."""
import sys
import types

import numpy as np
import pytest

from onnx_recognizer import (
    ONNX_MODELS, Word, load_model, recognize, shift_starts, split_sentences, words_from_tokens,
)


@pytest.mark.parametrize("tokens, ends, expected", [
    ([" при", "вет", " мир"], [1, 2, 3], [(" привет", 0, 2), (" мир", 2, 3)]),
    # The full stop comes 5 s later and must not stretch the word.
    (["да", "."], [1, 6], [("да.", 0, 1)]),
    ([" ", " да"], [1, 2], [(" да", 1, 2)]),
])
def test_words_from_tokens(tokens, ends, expected):
    words = words_from_tokens(tokens, range(len(tokens)), ends)
    assert [(w.word, w.start, w.end) for w in words] == expected


def test_shift_never_precedes_segment_start():
    words = shift_starts([Word(10.1, 10.6, " a"), Word(10.6, 11.2, " b")], 0.3, 10.0)
    assert [(w.start, w.end) for w in words] == [(10.0, pytest.approx(10.3)), (pytest.approx(10.3), 11.2)]


def test_long_piece_is_cut_after_sentences():
    texts = [" Mr.", " Smith", " told", " everybody", " to", " come", " back", " tomorrow.", " Nobody", " did."]
    segments = split_sentences([Word(i, i + 1, text) for i, text in enumerate(texts)])
    assert [(s.start, s.end, s.text) for s in segments] == [
        (0, 8, " Mr. Smith told everybody to come back tomorrow."), (8, 10, " Nobody did.")]


def test_no_speech_returns_empty():
    # model=None: any call to it would fail.
    assert recognize(None, ONNX_MODELS["gigaam-v4"], np.zeros(16000, dtype="float32")) == []


class _Session:
    fallback = True

    def get_providers(self):
        return ["CUDAExecutionProvider"]

    def disable_fallback(self):
        self.fallback = False


def _load(monkeypatch, model=None, printed=""):
    """load_model() with onnx_asr and the session class faked."""
    def fake_load(*args, **kwargs):
        print(printed)
        return types.SimpleNamespace(with_timestamps=lambda: model)

    monkeypatch.setattr("onnxruntime.InferenceSession", _Session)
    monkeypatch.setitem(sys.modules, "onnx_asr", types.SimpleNamespace(load_model=fake_load))
    return load_model(ONNX_MODELS["gigaam-v4"], "folder", "cuda")


def test_no_session_may_fall_back_to_the_cpu_during_a_run(monkeypatch):
    part = type("Part", (types.SimpleNamespace,), {"__module__": "onnx_asr.fake"})
    encoder, features, resampler = _Session(), _Session(), _Session()
    model = part(asr=part(_encoder=encoder, _preprocessor=part(_preprocessor=features)),
                 resampler=part(_preprocessors={8000: resampler}))
    assert _load(monkeypatch, model) == (model, "cuda")
    assert [s.fallback for s in (encoder, features, resampler)] == [False] * 3


def test_gpu_memory_running_out_while_loading_is_not_a_cpu_fallback(monkeypatch):
    with pytest.raises(RuntimeError, match="Failed to allocate memory"):
        _load(monkeypatch, printed="EP Error Failed to allocate memory for requested buffer")
