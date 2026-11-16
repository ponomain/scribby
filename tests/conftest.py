"""Shared fixtures for the Scribby test suite.

Design notes (see HANDOFF.md / whisper-cuda-troubleshooting SKILL.md for why
this project is shaped the way it is):

- `transcribe_with_speakers.py` imports torch/faster_whisper/pyannote.audio
  at MODULE level, so simply importing it costs several seconds (torch +
  pyannote init) even though no GPU work happens. We pay that cost once per
  test session via the `engine` fixture instead of once per test.
- We never load a real Whisper/pyannote model in the default (non-hardware)
  test run — WhisperModel and Pipeline are monkeypatched with fakes so the
  *engine's own logic* (arg validation, file handling, output writing,
  progress emission, error propagation) is what's under test, not the ML
  weights. Tests that need the real GPU stack are marked
  `@pytest.mark.hardware` and skipped by default.
"""
import os
import sys
import time
import types

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))  # for fixtures/audio.py


def pytest_configure(config):
    config.addinivalue_line("markers", "hardware: needs a real GPU (skipped by default)")
    config.addinivalue_line("markers", "slow: pays the ~10s heavy-import or subprocess cost")


@pytest.fixture(autouse=True)
def _no_real_hf_token_file(monkeypatch, tmp_path):
    """hf_token also reads the token file `hf auth login` writes. Point it at
    a path that doesn't exist, so a developer who logged in never changes a
    test's result (or sends a real token). Tests that need a file pass their
    own token_path or re-patch this."""
    import hf_token

    missing = str(tmp_path / "no_hf_token_file")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: missing)


@pytest.fixture(scope="session")
def engine():
    """Imports the real transcribe_with_speakers module once per session."""
    t0 = time.time()
    import transcribe_with_speakers as engine_module
    print(f"\n[conftest] transcribe_with_speakers import took {time.time() - t0:.1f}s")
    return engine_module


# --------------------------------------------------------------------------
# Fakes standing in for faster-whisper / pyannote so tests never touch a
# real model or the GPU unless explicitly marked `hardware`.
# --------------------------------------------------------------------------

class FakeSegment:
    """Stands in for a faster-whisper Segment. `end`/`text` can each be given
    as a zero-arg callable instead of a plain value to inject artificial
    latency (used by the kill/resilience tests to widen a race window).
    `words` stands in for the real Segment's `.words` (a list of
    faster_whisper.transcribe.Word(start, end, word, probability)
    namedtuples when word_timestamps=True) -- defaults to `[]`, matching
    what a real segment with no recognized words looks like, not `None`."""

    def __init__(self, start, end, text, words=None):
        self.start = start
        self._end = end
        self._text = text
        self.words = words if words is not None else []

    @property
    def end(self):
        return self._end() if callable(self._end) else self._end

    @property
    def text(self):
        return self._text() if callable(self._text) else self._text


class FakeInfo:
    def __init__(self, duration):
        self.duration = duration


class FakeWhisperModel:
    """Drop-in for faster_whisper.WhisperModel. Constructed with a canned
    list of FakeSegments (or an exception to raise on .transcribe())."""

    _next_segments = None
    _next_duration = None
    _raise_on_transcribe = None
    _raise_on_construct = None
    _last_task = None
    _last_word_timestamps = None
    _last_revision = None
    _last_use_auth_token = None

    def __init__(self, model_name, device="cuda", compute_type="int8_float16", revision=None,
                 use_auth_token=None):
        if FakeWhisperModel._raise_on_construct is not None:
            raise FakeWhisperModel._raise_on_construct
        FakeWhisperModel._last_revision = revision
        FakeWhisperModel._last_use_auth_token = use_auth_token
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type

    def transcribe(self, audio_path, language=None, beam_size=5, vad_filter=True,
                    initial_prompt=None, task="transcribe", word_timestamps=False):
        if FakeWhisperModel._raise_on_transcribe is not None:
            raise FakeWhisperModel._raise_on_transcribe
        # Recorded on the class (not just as a local) so a test can assert
        # on it after the fact without needing a handle to this particular
        # instance -- main() constructs WhisperModel itself, the test never
        # sees the object.
        FakeWhisperModel._last_task = task
        FakeWhisperModel._last_word_timestamps = word_timestamps
        segments = FakeWhisperModel._next_segments or []
        duration = FakeWhisperModel._next_duration
        if duration is None:
            duration = max((s.start for s in segments), default=0) + 1
        return iter(segments), FakeInfo(duration)


class _FakeAnnotation(list):
    """Stands in for pyannote's Annotation object (what real
    community-1 exposes as .speaker_diarization): a list of (turn, label)
    pairs -- so `list(diarization_result.speaker_diarization)` keeps
    working exactly as before -- PLUS a `.labels()` method returning the
    sorted, deduplicated speaker labels, matching real
    pyannote.core.Annotation.labels(). Needed for
    extract_speaker_embeddings() (feature-roadmap.md B2), which relies on
    row i of `speaker_embeddings` corresponding to `labels()[i]`."""

    def labels(self):
        return sorted({speaker for _turn, speaker in self})


class FakeDiarizationResult:
    def __init__(self, diarization, speaker_embeddings=None):
        self.speaker_diarization = diarization
        # None by default, same as the real legacy/no-speakers case --
        # extract_speaker_embeddings() must treat that as "nothing to
        # extract", not an error.
        self.speaker_embeddings = speaker_embeddings


class _FakeTurn:
    def __init__(self, start, end):
        self.start = start
        self.end = end


class FakePipeline:
    """Drop-in for pyannote.audio.Pipeline."""

    _next_pairs = None
    _next_speaker_embeddings = None
    _raise_on_from_pretrained = None
    _raise_on_call = None

    def __init__(self):
        self.device = None

    @classmethod
    def from_pretrained(cls, model_name, token=None, revision=None):
        if FakePipeline._raise_on_from_pretrained is not None:
            raise FakePipeline._raise_on_from_pretrained
        return cls()

    def to(self, device):
        self.device = device
        return self

    def __call__(self, audio_input, hook=None, **kwargs):
        if FakePipeline._raise_on_call is not None:
            raise FakePipeline._raise_on_call
        pairs = FakePipeline._next_pairs or []
        # Exercise the progress hook the same way pyannote does, so the
        # DiarizationProgress callback in the real module gets covered too.
        if hook is not None and pairs:
            for i in range(1, len(pairs) + 1):
                hook("diarization", None, total=len(pairs), completed=i)
        return FakeDiarizationResult(
            _FakeAnnotation((_FakeTurn(s, e), speaker) for (s, e, speaker) in pairs),
            speaker_embeddings=FakePipeline._next_speaker_embeddings,
        )


@pytest.fixture(autouse=False)
def reset_fakes():
    """Ensures fake class state doesn't leak between tests."""
    yield
    FakeWhisperModel._next_segments = None
    FakeWhisperModel._next_duration = None
    FakeWhisperModel._raise_on_transcribe = None
    FakeWhisperModel._raise_on_construct = None
    FakeWhisperModel._last_task = None
    FakeWhisperModel._last_word_timestamps = None
    FakeWhisperModel._last_revision = None
    FakeWhisperModel._last_use_auth_token = None
    FakePipeline._next_pairs = None
    FakePipeline._next_speaker_embeddings = None
    FakePipeline._raise_on_from_pretrained = None
    FakePipeline._raise_on_call = None


@pytest.fixture
def patch_engine(engine, monkeypatch, reset_fakes):
    """Returns a configure(**kwargs) function that wires FakeWhisperModel /
    FakePipeline into the real `transcribe_with_speakers` module and sets a
    dummy HF_TOKEN, without touching any real model/network/GPU."""

    monkeypatch.setenv("HF_TOKEN", "hf_dummy_token_for_tests")
    monkeypatch.setattr(engine, "WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(engine, "Pipeline", FakePipeline)
    # preflight_check_disk_space() hits the real Hugging Face cache index
    # (huggingface_hub.scan_cache_dir()) and the real filesystem
    # (shutil.disk_usage()) -- no-op it by default so the rest of this
    # suite stays hermetic. test_disk_space_check.py restores/replaces it
    # explicitly to test the real behavior.
    monkeypatch.setattr(engine, "preflight_check_disk_space", lambda model_choice, diarize=True: None)
    # verify_download_hash_or_explain() runs after every model load (cached
    # or not -- see its docstring) and reaches the real Hugging Face API,
    # cache and %APPDATA% stamp file -- no-op it by default so the rest of
    # this suite stays hermetic. test_hash_verification.py tests the real
    # function directly and replaces this stub explicitly for wiring checks.
    monkeypatch.setattr(engine, "verify_download_hash_or_explain", lambda *a, **kw: None)

    def configure(
        segments=None,
        duration=None,
        diarization_pairs=None,
        speaker_embeddings=None,
        whisper_construct_raises=None,
        whisper_transcribe_raises=None,
        pipeline_from_pretrained_raises=None,
        pipeline_call_raises=None,
        decode_audio_fn=None,
    ):
        FakeWhisperModel._next_segments = segments
        FakeWhisperModel._next_duration = duration
        FakeWhisperModel._raise_on_construct = whisper_construct_raises
        FakeWhisperModel._raise_on_transcribe = whisper_transcribe_raises
        FakePipeline._next_pairs = diarization_pairs
        FakePipeline._next_speaker_embeddings = speaker_embeddings
        FakePipeline._raise_on_from_pretrained = pipeline_from_pretrained_raises
        FakePipeline._raise_on_call = pipeline_call_raises
        if decode_audio_fn is not None:
            monkeypatch.setattr(engine, "decode_audio", decode_audio_fn)
        else:
            # Default: don't actually touch the audio file at all — most
            # tests care about output-writing/error-handling logic, not
            # real audio decoding (that's covered separately in
            # test_input_validation.py against the *real* decode_audio).
            monkeypatch.setattr(
                engine, "decode_audio",
                lambda path, sampling_rate=16000: __import__("numpy").zeros(16000, dtype="float32"),
            )

    return configure


def run_main(engine, monkeypatch, argv):
    """Runs engine.main() with the given argv (argv[0] is the program name,
    matching sys.argv conventions). Returns the SystemExit code, or None if
    main() returned normally."""
    monkeypatch.setattr(sys, "argv", argv)
    try:
        engine.main()
    except SystemExit as e:
        return e.code
    return None
