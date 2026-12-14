# coding: utf-8
"""Shared fixtures for gui_pyside's test suite.

Three things every test in this directory relies on:

1. Headless Qt. QT_QPA_PLATFORM must be set to "offscreen" *before* the
   first QApplication is constructed (the platform plugin is picked at
   construction time). We set it here, at conftest import time, which
   pytest guarantees happens before any test module in this directory is
   imported -- so no test file needs to touch the env var itself.

2. No live subprocess calls at import/construction time. Constructing
   SettingsTab (directly, or indirectly via MainWindow) kicks off a real
   QThread that shells out to venv312's python to run system_scan.py (see
   gui_pyside/settings_tab.py __init__ and gui_pyside/workers.py) whenever
   the persisted settings look "stale" (no system info yet). The
   `no_live_workers` fixture below sidesteps that by monkeypatching
   store.load_settings()/store.save_settings() so construction always sees
   already-fresh settings (skipping the live scan) and never writes to the real %APPDATA%/Scribby/
   settings.json. Tests that specifically want to exercise the real
   subprocess round trip use `@pytest.mark.slow` instead (see
   test_live_subprocess_checks.py) and construct things without this
   fixture.

3. No writes into the developer's real Scribby app data (see the
   "App-data isolation" block below).
"""
import os
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


# --------------------------------------------------------------------------
# App-data isolation (same pattern as the engine suite's tests/conftest.py).
# gui_pyside modules compute their %APPDATA%\Scribby paths at IMPORT time
# (store.SETTINGS_DIR, glossaries.GLOSSARIES_DIR, speaker_profiles.
# SPEAKER_PROFILES_DIR, pii_patterns.PII_PATTERNS_DIR, summarize.
# USER_TEMPLATES_DIR / SUMMARY_HASH_STAMPS_PATH), and child processes (fake
# engines, venv312 children via workers.venv312_child_env) inherit the
# environment, not monkeypatches. So APPDATA points at a session scratch
# folder from here on -- this conftest is the first thing pytest imports from
# this directory, before any app module (pytest.ini loads no plugins and there
# is no rootdir conftest) -- and a test that forgets to isolate a writer lands
# there, never in the developer's real folder. REAL_APPDATA keeps the real
# value for the guard below.
# --------------------------------------------------------------------------
REAL_APPDATA = os.environ.get("APPDATA")
_SCRATCH_PREFIX = "scribby_gui_tests_appdata_"
_SCRATCH_APPDATA = tempfile.mkdtemp(prefix=_SCRATCH_PREFIX)
os.environ["APPDATA"] = _SCRATCH_APPDATA

# Second layer, in this process: any write under the real Scribby folders (or
# the ~\Scribby fallback the modules use when APPDATA is unset) is refused
# BEFORE it happens and fails the test. Not an OSError on purpose: store.
# save_settings() and the other best-effort writers swallow OSError/Exception,
# which would hide the bug again -- the autouse fixture below fails the test
# from the recorded list even then. Writes done by Qt's C++ file APIs or by a
# child process are not seen here; nothing in gui_pyside uses Qt file APIs
# for app data, and children only get the scratch APPDATA above.
_GUARDED_ROOTS = [os.path.normcase(os.path.join(base, "Scribby")) for base in
                  (REAL_APPDATA, os.environ.get("LOCALAPPDATA"), os.path.expanduser("~")) if base]
_BLOCKED_WRITES = []
_PATH_WRITE_EVENTS = frozenset((
    "os.mkdir", "os.rename", "os.replace", "os.remove", "os.rmdir", "os.truncate",
    "os.link", "os.symlink", "os.chmod", "os.utime", "shutil.rmtree", "shutil.copyfile",
    "shutil.move"))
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

GUI_PYSIDE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GUI_PYSIDE_DIR not in sys.path:
    sys.path.insert(0, GUI_PYSIDE_DIR)

# summarize.py lives at the project root (BASE_DIR), one level above
# gui_pyside/ -- not part of the gui_pyside package -- the same path
# workers.py itself adds at import time (see its module docstring). Adding
# it here too means `import summarize` works from any test module in this
# directory regardless of whether something else already imported workers.py
# first in this test session (import order between test files is not a
# contract this suite should depend on).
BASE_DIR = os.path.dirname(GUI_PYSIDE_DIR)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import pytest


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "slow: does a real subprocess call out to system_scan.py under venv312; "
        "excluded from the default run (see pytest.ini)",
    )


def pytest_unconfigure(config):
    """Removes this session's scratch APPDATA, and leftovers of earlier GUI
    sessions (a killed run) once they are an hour old."""
    import glob
    import shutil

    shutil.rmtree(_SCRATCH_APPDATA, ignore_errors=True)
    for old in glob.glob(os.path.join(os.path.dirname(_SCRATCH_APPDATA), _SCRATCH_PREFIX + "*")):
        try:
            if old != _SCRATCH_APPDATA and time.time() - os.path.getmtime(old) > 3600:
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass


@pytest.fixture(autouse=True)
def _no_real_appdata_writes():
    """Fails the test if the guard above refused a write, even if the code
    under test caught the exception. Requested first (autouse, conftest), so
    its teardown runs last and also covers other fixtures' teardowns (e.g.
    main_window closing the window)."""
    _BLOCKED_WRITES.clear()
    yield
    blocked, _BLOCKED_WRITES[:] = list(_BLOCKED_WRITES), []
    if blocked:
        pytest.fail(f"write(s) into the real Scribby app data were blocked: {blocked}")


@pytest.fixture(scope="session")
def qapp():
    """One QApplication for the whole test session -- Qt does not support
    creating more than one in the same process, and every widget test in
    this directory needs *a* QApplication instance to exist, offscreen."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(["scribby-tests"])
    yield app


# A "fresh" fake system-scan result: no CUDA, 16 GB RAM. Chosen so
# `_revalidate()` in task_tab.py takes the CPU branch without any of the
# hardware-warning banner's edge cases firing by default (individual tests
# override system/settings fields where they want to exercise a warning).
FAKE_SYSTEM = {
    "cuda_available": False,
    "vram_gb": None,
    "ram_gb": 16.0,
    "cpu": "Fake CPU (test double)",
    "gpu": None,
}


def make_fake_settings(**overrides):
    """A DEFAULT_SETTINGS-shaped dict that looks "fresh" to SettingsTab.__init__
    (system already known) so construction never
    schedules a live scan. Import store lazily -- conftest runs before
    sys.path is guaranteed usable by a bare top-level import."""
    import store

    settings = dict(store.DEFAULT_SETTINGS)
    settings.update({
        "first_run_done": True,
        "system": dict(FAKE_SYSTEM),
    })
    settings.update(overrides)
    return settings


@pytest.fixture
def no_live_workers(monkeypatch, tmp_path):
    """Patches store.load_settings/save_settings so any SettingsTab/TaskTab/
    MainWindow constructed during the test sees fresh settings (no live
    system-scan QThread gets started) and never touches
    the real settings.json. Also points glossaries.GLOSSARIES_DIR at a
    tmp_path location -- TaskTab._build_args()/SettingsTab's preset combo
    both call into gui_pyside/glossaries.py, and without this a test
    run would read or write real preset files in the developer's actual
    %APPDATA%/Scribby/glossaries/. Returns the dict
    save_settings() was last called with, updated in place, so a test can
    inspect what would have persisted.
    """
    import glossaries
    import pii_patterns
    import speaker_profiles
    import store

    monkeypatch.setattr(glossaries, "GLOSSARIES_DIR", str(tmp_path / "glossaries"))
    # Voice profiles -- same reasoning as GLOSSARIES_DIR above: a
    # test that confirms a voice-profile save must never write a real
    # biometric-shaped JSON file into the developer's actual
    # %APPDATA%/Scribby/speaker_profiles/.
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(tmp_path / "speaker_profiles"))
    # PII masking -- same reasoning again: a test that adds a
    # custom PII pattern must never write into the developer's actual
    # %APPDATA%/Scribby/pii_patterns/.
    monkeypatch.setattr(pii_patterns, "PII_PATTERNS_DIR", str(tmp_path / "pii_patterns"))

    persisted = {}

    def fake_load():
        return make_fake_settings()

    def fake_save(settings):
        persisted.clear()
        persisted.update(settings)

    monkeypatch.setattr(store, "load_settings", fake_load)
    monkeypatch.setattr(store, "save_settings", fake_save)
    return persisted


@pytest.fixture(autouse=True)
def _default_question_answers_yes(monkeypatch):
    """Suite-wide safety net against an indefinite process hang, not just
    test hygiene: MainWindow.closeEvent() (main.py) pops a real, modal
    QMessageBox.question() whenever task_tab._worker or
    task_tab._summarize_worker still reports isRunning() == True --
    including from the `main_window` fixture's own teardown below
    (`win.close()`), which dispatches a real closeEvent() using whatever
    object a test happened to leave in `_worker`/`_summarize_worker` when it
    returned. Under the offscreen QPA platform there is no user to click a
    button, and an un-mocked QMessageBox.question() blocks forever -- this
    silently hangs the whole pytest process with no F/E mark and no
    indication of which test caused it (discovered via
    test_summarize_pipeline_gating.py: several of its tests legitimately
    leave a "still running" FakeSummarizeWorker behind to assert gating
    behavior, and that file never mocked QMessageBox.question itself).

    Defaults every unmocked QMessageBox.question() call in this suite to
    "Yes" (proceed/close) so a test that doesn't care about the confirmation
    dialog can't take down the whole process by omission. Any test that
    actually exercises the dialog's Yes/No branching (see
    test_close_confirmation.py, test_summarize_worker.py) still calls its
    own `monkeypatch.setattr(QMessageBox, "question", ...)`, which simply
    shadows this default for the remainder of that test -- both patches
    share the same function-scoped `monkeypatch` fixture instance, so the
    test's own patch wins until it's undone at teardown."""
    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)


@pytest.fixture(autouse=True)
def _consent_dialog_never_blocks(monkeypatch):
    """Same hang protection as _default_question_answers_yes, for the Live
    consent dialog: TaskTab._show_live_consent_dialog() runs a real modal
    ConsentDialog.exec(), which blocks forever offscreen. Default it to
    "Cancel" (Rejected) -- the safe answer, nothing is persisted and no
    recording starts -- so a test that reaches the consent path by omission
    cannot hang the whole pytest process. Tests that exercise the consent
    choice patch ConsentDialog.exec themselves (see
    test_live_close_and_consent.py); tests/test_consent_dialog.py drives the
    real dialog without exec()."""
    import consent_dialog
    from PySide6.QtWidgets import QDialog

    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec", lambda self: QDialog.DialogCode.Rejected)


@pytest.fixture(autouse=True)
def _no_real_hf_token_file(monkeypatch, tmp_path):
    """hf_token (the HF_TOKEN warning banner) also reads the token file
    `hf auth login` writes. Point it at a path that doesn't exist, so a
    developer who logged in never changes a test's result."""
    import hf_token

    missing = str(tmp_path / "no_hf_token_file")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: missing)


_REAL_HF_TOKEN_FILES = None


def _hf_file_stamp(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


@pytest.fixture(autouse=True)
def _no_real_hf_token_paths(monkeypatch, tmp_path):
    """Guard (QA, 2026-11-25): huggingface_hub's own token-file locations
    (HF_TOKEN_PATH, the one hf_access.save_token()/login() writes and
    huggingface_hub.get_token() -- called by the access-check worker for a
    file token -- reads; HF_STORED_TOKENS_PATH) point into tmp_path for
    every test, and the test FAILS if the developer's real files changed
    anyway (stat stamp only; their content is never read). Without this,
    _no_real_hf_token_file above hides the real file from hf_token only,
    not from huggingface_hub itself."""
    global _REAL_HF_TOKEN_FILES
    try:
        import huggingface_hub.constants as hf_constants
    except Exception:  # noqa: BLE001 -- no hub, nothing to guard
        yield
        return
    if _REAL_HF_TOKEN_FILES is None:
        _REAL_HF_TOKEN_FILES = tuple(p for p in (getattr(hf_constants, "HF_TOKEN_PATH", None),
                                                 getattr(hf_constants, "HF_STORED_TOKENS_PATH", None)) if p)
    before = {p: _hf_file_stamp(p) for p in _REAL_HF_TOKEN_FILES}
    fake_home = tmp_path / "hf_home_guard"
    monkeypatch.setattr(hf_constants, "HF_TOKEN_PATH", str(fake_home / "token"), raising=False)
    monkeypatch.setattr(hf_constants, "HF_STORED_TOKENS_PATH", str(fake_home / "stored_tokens"), raising=False)
    yield
    after = {p: _hf_file_stamp(p) for p in _REAL_HF_TOKEN_FILES}
    assert after == before, "a test created, changed or deleted the real Hugging Face token file"


FAKE_HF_TOKEN = "hf_suiteFakeTokenNeverSent0000000000"


@pytest.fixture(autouse=True)
def _hf_access_never_networks(monkeypatch):
    """The first-run token flow (hf_access, HfAccessDialog) must never reach
    Hugging Face or write the real token file from a test, and the suite must
    not depend on whether the developer has HF_TOKEN set:

    - HF_TOKEN is a fixed fake (a test that wants "no token" delenv()s it;
      the token file is already hidden by _no_real_hf_token_file);
    - the speaker pipeline counts as cached, so Start on a diarizing run
      takes the no-request path exactly as before the Start-time check
      existed (tests of that check patch pipeline_cached back to False);
    - hf_access._auth_check / _hub_login (the only network/file-writing
      seams) record and raise instead;
    - HfAccessDialog.exec() returns Rejected (a real modal blocks forever
      offscreen), like ConsentDialog.exec above."""
    import hf_access
    import hf_access_dialog
    from PySide6.QtWidgets import QDialog

    monkeypatch.setenv("HF_TOKEN", FAKE_HF_TOKEN)
    monkeypatch.setattr(hf_access, "pipeline_cached", lambda: True)
    calls = {"auth_check": 0, "login": 0}

    def no_auth_check(token):
        calls["auth_check"] += 1
        raise RuntimeError("network access in a test")

    def no_login(token):
        calls["login"] += 1
        raise RuntimeError("token file write in a test")

    monkeypatch.setattr(hf_access, "_auth_check", no_auth_check)
    monkeypatch.setattr(hf_access, "_hub_login", no_login)
    monkeypatch.setattr(hf_access_dialog.HfAccessDialog, "exec", lambda self: int(QDialog.DialogCode.Rejected))
    return calls


@pytest.fixture(autouse=True)
def _update_check_never_networks(monkeypatch):
    """The update check (update_check.py) must never reach GitHub from a
    test: its only network seam, update_check._fetch, records the URL and
    raises OSError instead, so check_latest() answers FAILED at once. Returns
    the list of recorded URLs (a test asserting "no request" checks it stays
    empty). Tests that need a reply patch _fetch or check_latest themselves."""
    import update_check

    calls = []

    def no_fetch(url):
        calls.append(url)
        raise OSError("network access in a test")

    monkeypatch.setattr(update_check, "_fetch", no_fetch)
    return calls


@pytest.fixture(autouse=True)
def _no_real_summary_hash_stamps(monkeypatch, tmp_path):
    """summarize.download_model() records verified GGUF parts in
    %APPDATA%\\Scribby\\verified_summary_models.json. Point it at tmp_path so
    no test reads or writes the developer's real stamp file."""
    import summarize

    monkeypatch.setattr(summarize, "SUMMARY_HASH_STAMPS_PATH",
                        str(tmp_path / "Scribby" / "verified_summary_models.json"))


@pytest.fixture(autouse=True)
def _summary_cuda_runtime_already_checked(monkeypatch):
    """summarize.ensure_llama_runtime() probes/preloads the real CUDA 13
    cuBLAS DLLs. Mark it done so no test depends on what this machine has
    installed; test_summary_cuda_runtime.py resets the flag to test it."""
    import summarize

    monkeypatch.setattr(summarize, "_llama_runtime_ready", True)


@pytest.fixture
def isolated_settings_path(tmp_path, monkeypatch):
    """The real store.load_settings()/save_settings(), pointed at a tmp_path settings.json."""
    import store

    settings_dir = tmp_path / "Scribby"
    settings_path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_path))
    return settings_path


@pytest.fixture
def install_translator(qapp):
    """Installs QTranslators on the app; all of them are removed at teardown."""
    installed = []

    def _install(translator):
        qapp.installTranslator(translator)
        installed.append(translator)

    yield _install
    for t in installed:
        qapp.removeTranslator(t)


@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    """A tmp stand-in for %TEMP%\\Scribby\\live_recordings, wired into task_tab."""
    import task_tab

    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


@pytest.fixture
def main_window(qapp, no_live_workers):
    """A fully constructed MainWindow (TaskTab + SettingsTab + the modal
    SettingsDialog), never shown, with settings
    persistence stubbed out and no live subprocess workers running. Closed
    and scheduled for deletion after the test so QThreads/widgets don't pile
    up across the session."""
    from main import MainWindow

    win = MainWindow()
    yield win
    win.close()
    win.deleteLater()
