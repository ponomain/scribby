"""Shared fixtures for the Scribby test suite.

Design notes (why this suite is shaped the way it is):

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


# --------------------------------------------------------------------------
# App-data isolation. Engine modules compute their %APPDATA%\Scribby paths at
# IMPORT time (transcribe_with_speakers.MODEL_HASH_STAMPS_PATH, summarize's
# stamp file and USER_TEMPLATES_DIR), and child processes (kill_harness.py,
# subprocess tests) inherit the environment, not monkeypatches. So APPDATA
# points at a session scratch folder from here on, before anything imports the
# engine -- a test that forgets to stub a writer lands there, never in the
# developer's real folder. REAL_APPDATA keeps the real value for the guards.
# --------------------------------------------------------------------------
import tempfile  # noqa: E402

REAL_APPDATA = os.environ.get("APPDATA")
_SCRATCH_APPDATA = tempfile.mkdtemp(prefix="scribby_tests_appdata_")
os.environ["APPDATA"] = _SCRATCH_APPDATA

# Second layer, in this process: any write under the real Scribby folders (or
# the engine's ~\Scribby fallback when APPDATA is unset) is refused BEFORE it
# happens and fails the test. Not an OSError on purpose: the engine's
# best-effort writers swallow OSError, which would hide the bug again.
_GUARDED_ROOTS = [os.path.normcase(os.path.join(base, "Scribby")) for base in
                  (REAL_APPDATA, os.environ.get("LOCALAPPDATA"), os.path.expanduser("~")) if base]
_BLOCKED_WRITES = []
_PATH_WRITE_EVENTS = frozenset((
    "os.mkdir", "os.rename", "os.replace", "os.remove", "os.rmdir", "os.truncate",
    "os.link", "os.symlink", "os.chmod", "shutil.rmtree", "shutil.copyfile", "shutil.move"))
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC


class RealAppDataWriteBlocked(Exception):
    """A test tried to write into the developer's real Scribby app data."""


def _guarded(path):
    if not isinstance(path, (str, bytes, os.PathLike)):
        return False
    try:
        p = os.path.normcase(os.path.abspath(os.fsdecode(path)))
    except (TypeError, ValueError):
        return False
    return any(p == root or p.startswith(root + os.sep) for root in _GUARDED_ROOTS)


def _real_appdata_write_guard(event, args):
    if event == "open":
        path, mode, flags = args
        if mode is not None:
            if not any(c in mode for c in "wax+"):
                return
        elif not (isinstance(flags, int) and flags & _WRITE_FLAGS):
            return
        paths = (path,)
    elif event in _PATH_WRITE_EVENTS:
        paths = args[:2]
    else:
        return
    for path in paths:
        if _guarded(path):
            _BLOCKED_WRITES.append(f"{event} {os.fsdecode(path)}")
            raise RealAppDataWriteBlocked(
                f"test tried to write into the real Scribby app data ({event} {os.fsdecode(path)}); "
                "stub the writer or point its path at tmp_path")


sys.addaudithook(_real_appdata_write_guard)


def pytest_unconfigure(config):
    """The CUDA runtime keeps NVIDIA\\ComputeCache\\.gclock (under APPDATA)
    open until this process exits, so this folder may survive; the next
    session removes such leftovers once they are an hour old."""
    import glob
    import shutil
    shutil.rmtree(_SCRATCH_APPDATA, ignore_errors=True)
    for old in glob.glob(os.path.join(os.path.dirname(_SCRATCH_APPDATA), "scribby_tests_appdata_*")):
        try:
            if old != _SCRATCH_APPDATA and time.time() - os.path.getmtime(old) > 3600:
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass


@pytest.fixture(autouse=True)
def _no_real_appdata_writes():
    """Fails the test if the guard above refused a write, even if the code
    under test caught the exception."""
    _BLOCKED_WRITES.clear()
    yield
    blocked, _BLOCKED_WRITES[:] = list(_BLOCKED_WRITES), []
    if blocked:
        pytest.fail(f"write(s) into the real Scribby app data were blocked: {blocked}")


def pytest_configure(config):
    config.addinivalue_line("markers", "hardware: needs a real GPU (skipped by default)")
    config.addinivalue_line("markers", "slow: pays the ~10s heavy-import or subprocess cost")
    config.addinivalue_line("markers", "release: pre-release gate, runs only with -m release")


def pytest_collection_modifyitems(config, items):
    # A release gate fails on purpose until release work is finished, so it is
    # deselected unless the -m expression names it.
    if "release" in (config.option.markexpr or ""):
        return
    keep = [item for item in items if item.get_closest_marker("release") is None]
    if len(keep) != len(items):
        config.hook.pytest_deselected(items=[i for i in items if i not in keep])
        items[:] = keep


@pytest.fixture(autouse=True)
def _no_real_hf_token_file(monkeypatch, tmp_path):
    """hf_token also reads the token file `hf auth login` writes. Point it at
    a path that doesn't exist, so a developer who logged in never changes a
    test's result (or sends a real token). Tests that need a file pass their
    own token_path or re-patch this."""
    import hf_token

    missing = str(tmp_path / "no_hf_token_file")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: missing)


def _real_hub_cache():
    """The real Hugging Face hub cache, computed in a child interpreter so
    this session never imports huggingface_hub early (the engine sets env
    vars before its own import) and tests that patch the constant do not
    change it."""
    import subprocess
    try:
        out = subprocess.run(
            [sys.executable, "-I", "-c",
             "import huggingface_hub.constants as c; print(c.HF_HUB_CACHE)"],
            capture_output=True, text=True, timeout=60, check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return out or None


def _known_folder(csidl):
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) != 0:
        return None
    return buf.value


def _taskbar_folder(appdata):
    """Where Windows keeps the shortcuts pinned to the taskbar."""
    if not appdata:
        return None
    return os.path.join(appdata, "Microsoft", "Internet Explorer", "Quick Launch", "User Pinned", "TaskBar")


@pytest.fixture(scope="session")
def _real_uninstall_targets():
    """Real places the uninstall script would act on, fixed at session start."""
    if not sys.platform.startswith("win"):
        return None
    appdata, temp = REAL_APPDATA, os.environ.get("TEMP")  # not the scratch APPDATA set above
    return {
        "appdata": os.path.join(appdata, "Scribby") if appdata else None,
        # LOCALAPPDATA\Scribby and the ~\Scribby fallback, so a child process
        # that writes there is caught after the fact too.
        "other_appdata": [r for r in _GUARDED_ROOTS
                          if not appdata or r != os.path.normcase(os.path.join(appdata, "Scribby"))],
        "temp": temp,
        "hub": _real_hub_cache(),
        "shortcut_dirs": [d for d in (_known_folder(0x02), _known_folder(0x10), _taskbar_folder(appdata)) if d],
    }


# The guard keeps its own references: tests monkeypatch os.path.isdir and
# friends, and pytest undoes those patches only after this guard's check.
_REAL_LSTAT, _REAL_STAT, _REAL_SCANDIR, _REAL_LISTDIR, _REAL_JOIN = (
    os.lstat, os.stat, os.scandir, os.listdir, os.path.join)


def _stat_key(path):
    try:
        st = _REAL_LSTAT(path)
    except OSError:
        return None
    return (st.st_mode, st.st_size, st.st_mtime_ns)


def _is_dir(path):
    import stat
    try:
        return stat.S_ISDIR(_REAL_STAT(path).st_mode)
    except OSError:
        return False


def _tree_state(folder, depth):
    """Names and stat of `folder` down to `depth` levels (no content read)."""
    state = {}
    if not folder or not _is_dir(folder):
        return state
    try:
        with _REAL_SCANDIR(folder) as it:
            entries = list(it)
    except OSError:
        return state
    for entry in entries:
        is_dir = entry.is_dir(follow_symlinks=False)
        # A folder's own timestamp drifts lazily on NTFS; its children count.
        state[entry.path] = "dir" if is_dir else _stat_key(entry.path)
        if is_dir and depth > 1:
            state.update(_tree_state(entry.path, depth - 1))
    return state


def _uninstall_target_state(targets):
    state = {}
    state.update(_tree_state(targets["appdata"], 2))
    for folder in targets.get("other_appdata", ()):
        state[folder] = _is_dir(folder)
        state.update(_tree_state(folder, 2))
    temp = targets["temp"]
    if temp:
        state.update(_tree_state(_REAL_JOIN(temp, "Scribby"), 2))
        try:
            state["chunk dirs"] = sorted(n for n in _REAL_LISTDIR(temp)
                                         if n.lower().startswith("scribby_live_chunks_"))
        except OSError:
            pass
    hub = targets["hub"]
    if hub and _is_dir(hub):
        state["hub models"] = sorted(n for n in _REAL_LISTDIR(hub) if n.startswith("models--"))
    for folder in targets["shortcut_dirs"]:
        lnk = _REAL_JOIN(folder, "Scribby.lnk")
        state[lnk] = _stat_key(lnk)
    for name in ("uninstall.ps1", "setup.ps1", "Uninstall Scribby.lnk"):
        path = _REAL_JOIN(PROJECT_ROOT, name)
        state[path] = _stat_key(path)
    git = _REAL_JOIN(PROJECT_ROOT, ".git")
    state[git] = (_is_dir(git),
                  tuple(_stat_key(_REAL_JOIN(git, n)) is not None
                        for n in ("HEAD", "config", "objects", "refs")))
    return state


@pytest.fixture(autouse=True)
def _no_real_uninstall_targets(_real_uninstall_targets):
    """Third safety layer for the uninstall tests: fail any test after which
    the real Scribby data folders, the real Hugging Face models, the real
    Scribby shortcuts, or this checkout's uninstall.ps1 / setup.ps1 / .git
    look different. Only names and stat are compared, never content.
    A real Scribby GUI running at the same time (writing settings or Live
    files) can trip this falsely: close it before running the suite."""
    if _real_uninstall_targets is None:
        yield
        return
    before = _uninstall_target_state(_real_uninstall_targets)
    yield
    after = _uninstall_target_state(_real_uninstall_targets)
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    if changed:
        pytest.fail(f"a real uninstall target changed during this test: {changed}")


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

    def __init__(self, start, end, text, words=None, no_speech_prob=0.0, avg_logprob=-0.2,
                 compression_ratio=1.2):
        self.start = start
        self._end = end
        self._text = text
        self.words = words if words is not None else []
        self.no_speech_prob = no_speech_prob
        self.avg_logprob = avg_logprob
        self.compression_ratio = compression_ratio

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
    _last_condition_on_previous_text = None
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
                    initial_prompt=None, task="transcribe", word_timestamps=False,
                    condition_on_previous_text=True):
        if FakeWhisperModel._raise_on_transcribe is not None:
            raise FakeWhisperModel._raise_on_transcribe
        # Recorded on the class (not just as a local) so a test can assert
        # on it after the fact without needing a handle to this particular
        # instance -- main() constructs WhisperModel itself, the test never
        # sees the object.
        FakeWhisperModel._last_task = task
        FakeWhisperModel._last_word_timestamps = word_timestamps
        FakeWhisperModel._last_condition_on_previous_text = condition_on_previous_text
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
    extract_speaker_embeddings() (voice profiles), which relies on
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
    FakeWhisperModel._last_condition_on_previous_text = None
    FakeWhisperModel._last_revision = None
    FakeWhisperModel._last_use_auth_token = None
    FakePipeline._next_pairs = None
    FakePipeline._next_speaker_embeddings = None
    FakePipeline._raise_on_from_pretrained = None
    FakePipeline._raise_on_call = None


@pytest.fixture
def whisper_constructions(monkeypatch):
    """List that gets one entry per FakeWhisperModel built: empty after a run
    means the input was refused before any model was loaded."""
    constructed = []
    real_init = FakeWhisperModel.__init__

    def tracking_init(self, *a, **kw):
        constructed.append(True)
        return real_init(self, *a, **kw)

    monkeypatch.setattr(FakeWhisperModel, "__init__", tracking_init)
    return constructed


@pytest.fixture
def patch_engine(engine, monkeypatch, reset_fakes, tmp_path):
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
    monkeypatch.setattr(engine, "preflight_check_disk_space", lambda model_choice, diarize=True, device="cuda": None)
    # verify_download_hash_or_explain() runs after every model load (cached
    # or not -- see its docstring) and reaches the real Hugging Face API,
    # cache and %APPDATA% stamp file -- no-op it by default so the rest of
    # this suite stays hermetic. test_hash_verification.py tests the real
    # function directly and replaces this stub explicitly for wiring checks.
    monkeypatch.setattr(engine, "verify_download_hash_or_explain", lambda *a, **kw: None)
    # The engine's cache lookup (_file_in_cache: offline pre-flight and the
    # [DOWNLOAD] lines) must not read this machine's real Hugging Face cache:
    # default to "every file is cached". Stubbed one level down
    # (try_to_load_from_cache), so tests that patch it again -- or patch
    # engine._file_in_cache -- still decide for themselves.
    cached_probe = tmp_path / "cached_probe.bin"
    cached_probe.write_bytes(b"x")
    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache",
                        lambda *a, **k: str(cached_probe))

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
