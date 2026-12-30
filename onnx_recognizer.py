"""GigaAM and Parakeet speech recognition through onnx-asr.

Returns the same segments with words as faster-whisper, so diarization and
export don't care which engine ran. No printing and no downloads here: the
caller passes a folder with the model files. Heavy imports stay inside the
functions, the GUI's tests read ONNX_MODELS without them.
"""
import contextlib
import dataclasses
import io
import logging
import re

_logger = logging.getLogger("scribby.onnx")

SAMPLE_RATE = 16000
MIN_SENTENCE_CHARS = 40


@dataclasses.dataclass(frozen=True)
class OnnxModelSpec:
    key: str  # the --model value
    label: str
    asr_id: str  # onnx-asr's own name
    repo_id: str
    revision: str
    files_gpu: tuple[str, ...]
    files_cpu: tuple[str, ...]
    quantization_gpu: str | None
    quantization_cpu: str | None
    languages: frozenset[str]  # from the model card
    start_shift_s: float  # how much later than large-v3 the model starts a word
    speech_pad_ms: int  # measured per model: 800 makes Parakeet worse on meetings
    download_gb_gpu: float
    download_gb_cpu: float

    def files(self, device):
        return self.files_gpu if device == "cuda" else self.files_cpu

    def quantization(self, device):
        return self.quantization_gpu if device == "cuda" else self.quantization_cpu

    def download_gb(self, device):
        return self.download_gb_gpu if device == "cuda" else self.download_gb_cpu


_PARAKEET_FILES = ("config.json", "vocab.txt", "encoder-model.fp16.onnx", "decoder_joint-model.fp16.onnx")

# File names and sizes were checked against the pinned revisions through the
# Hugging Face API on 2026-12-29. Check them again before changing a revision.
ONNX_MODELS = {spec.key: spec for spec in (
    OnnxModelSpec(
        key="gigaam-v4",
        label="GigaAM",
        asr_id="gigaam-v4-e2e-rnnt",
        repo_id="istupakov/gigaam-v4-onnx",
        revision="8dc5855a691fb7f77081a46bf74c33980647c137",
        files_gpu=("config.json", "v4_rnnt_e2e_vocab.txt", "v4_rnnt_encoder.onnx",
                   "v4_rnnt_e2e_decoder.onnx", "v4_rnnt_e2e_joint.onnx"),
        files_cpu=("config.json", "v4_rnnt_e2e_vocab.txt", "v4_rnnt_encoder.int8.onnx",
                   "v4_rnnt_e2e_decoder.int8.onnx", "v4_rnnt_e2e_joint.int8.onnx"),
        quantization_gpu=None,
        quantization_cpu="int8",
        languages=frozenset({"ru", "en"}),
        start_shift_s=0.3,
        speech_pad_ms=800,
        download_gb_gpu=0.95,
        download_gb_cpu=0.25,
    ),
    OnnxModelSpec(
        key="parakeet-v3",
        label="Parakeet",
        asr_id="nemo-parakeet-tdt-0.6b-v3",
        repo_id="istupakov/parakeet-tdt-0.6b-v3-onnx",
        revision="14bad591109f9512ad41f964d38c55b3c5d4a67e",
        files_gpu=_PARAKEET_FILES,
        files_cpu=_PARAKEET_FILES,
        quantization_gpu="fp16",
        quantization_cpu="fp16",
        languages=frozenset({
            "bg", "cs", "da", "de", "el", "en", "es", "et", "fi", "fr", "hr", "hu", "it",
            "lt", "lv", "mt", "nl", "pl", "pt", "ro", "ru", "sk", "sl", "sv", "uk"}),
        start_shift_s=0.15,
        speech_pad_ms=200,
        download_gb_gpu=1.47,
        download_gb_cpu=1.47,
    ),
)}


@dataclasses.dataclass(frozen=True)
class Word:
    start: float
    end: float
    word: str
    probability: float | None = None  # these models report none


@dataclasses.dataclass(frozen=True)
class Segment:
    start: float
    end: float
    text: str
    words: list[Word]


def words_from_tokens(tokens, starts, ends):
    """A leading space opens a word, as in faster-whisper's words."""
    words = []
    for token, start, end in zip(tokens, starts, ends):
        if token.startswith(" ") or not words:
            words.append(Word(start, end, token))
            continue
        last = words[-1]
        # Punctuation is emitted late and must not stretch the word.
        end = end if re.search(r"\w", token) else last.end
        words[-1] = dataclasses.replace(last, end=end, word=last.word + token)
    return [word for word in words if word.word.strip()]


def shift_starts(words, shift_s, floor_s):
    """Moves word starts earlier, but not before ``floor_s``. The ends are late
    too, so a word also ends where the next one now starts."""
    starts = [max(floor_s, word.start - shift_s) for word in words]
    limits = [*starts[1:], float("inf")]
    return [dataclasses.replace(word, start=start, end=max(start, min(word.end, limit)))
            for word, start, limit in zip(words, starts, limits)]


def split_sentences(words):
    """Cuts a speech piece into subtitle-sized segments: a pause of 0.5 s can
    be up to 30 s away, and one line would then hold 500 characters."""
    parts = [[]]
    for word in words:
        text = "".join(w.word for w in parts[-1])
        # The minimum length keeps "Mr. Smith" and "5. 12" on one line.
        if len(text) >= MIN_SENTENCE_CHARS and text.endswith((".", "?", "!", "\u2026")):
            parts.append([])
        parts[-1].append(word)
    return [Segment(part[0].start, part[-1].end, "".join(w.word for w in part), part)
            for part in parts if part]


def _sessions(owner, session_type):
    """Every onnxruntime session inside an onnx-asr object: the encoder and
    decoder, and the ones nested in its preprocessor and resampler."""
    for value in vars(owner).values():
        for item in value.values() if isinstance(value, dict) else (value,):
            if isinstance(item, session_type):
                yield item
            elif type(item).__module__.startswith("onnx_asr"):
                yield from _sessions(item, session_type)


def load_model(spec, model_dir, device):
    """Returns the model and the device it really runs on, "cuda" or "cpu":
    onnxruntime falls back to the CPU without raising. Only while loading:
    a GPU failure in recognize() raises. Too little GPU memory always raises."""
    # Before onnxruntime: it uses the CUDA libraries that torch loads.
    import torch  # noqa: F401
    import onnx_asr
    import onnxruntime

    # Its messages go to stderr as UTF-16, unreadable in the run log; errors
    # still come as exceptions.
    onnxruntime.set_default_logger_severity(4)
    # By default idle onnxruntime threads spin instead of sleeping: that made
    # GigaAM 2.7 and Parakeet 4.3 times slower on a 24-core CPU.
    options = onnxruntime.SessionOptions()
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    providers = ["CUDAExecutionProvider"] if device == "cuda" else []
    # On a fallback onnxruntime prints a block per session, with the computer's name.
    with contextlib.redirect_stdout(io.StringIO()) as notes:
        model = onnx_asr.load_model(
            spec.asr_id, model_dir, quantization=spec.quantization(device),
            providers=[*providers, "CPUExecutionProvider"], sess_options=options,
        ).with_timestamps()
    if notes.getvalue():
        _logger.debug("onnxruntime while loading: %s", notes.getvalue())
    if is_out_of_memory(notes.getvalue()):
        raise RuntimeError(notes.getvalue().strip())
    for session in _sessions(model, onnxruntime.InferenceSession):
        session.disable_fallback()  # run() would silently go on on the CPU
    sessions = [value for value in vars(model.asr).values()
                if isinstance(value, onnxruntime.InferenceSession)]
    on_gpu = sessions and all(s.get_providers()[0] == "CUDAExecutionProvider" for s in sessions)
    return model, "cuda" if on_gpu else "cpu"


def recognize(model, spec, waveform, *, on_progress=None):
    """Recognizes a 16 kHz float32 waveform; [] when it has no speech.
    ``on_progress`` gets 0-100."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    # Memory grows with the piece length: 323 s in one piece took 10 GB.
    speech = get_speech_timestamps(waveform, VadOptions(
        min_silence_duration_ms=500, speech_pad_ms=spec.speech_pad_ms, max_speech_duration_s=30))
    if not speech:
        return []
    spans = [(piece["start"] / SAMPLE_RATE, piece["end"] / SAMPLE_RATE) for piece in speech]
    segments = []
    for piece in model.recognize_segments(waveform, spans, batch_size=1):
        words = words_from_tokens(
            piece.tokens, [piece.start + t for t in piece.timestamps],
            [piece.start + t for t in piece.end_timestamps])
        segments += split_sentences(shift_starts(words, spec.start_shift_s, piece.start))
        if on_progress is not None:
            on_progress(piece.end * SAMPLE_RATE / len(waveform) * 100)
    return segments


def is_gpu_failure(exc):
    """True for onnxruntime's own exception about a failed CUDA provider."""
    from onnxruntime.capi.onnxruntime_pybind11_state import EPFail

    return isinstance(exc, EPFail)


def is_out_of_memory(exc):
    """True for onnxruntime's ways of saying that GPU memory ran out."""
    text = str(exc).lower()
    return any(sign in text for sign in (
        "failed to allocate memory", "out of memory", "available memory of", "alloc_failed"))
