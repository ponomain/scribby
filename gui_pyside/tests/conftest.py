# coding: utf-8
"""Shared fixtures for gui_pyside's test suite.

Two things every test in this directory relies on:

1. Headless Qt. QT_QPA_PLATFORM must be set to "offscreen" *before* the
   first QApplication is constructed (the platform plugin is picked at
   construction time). We set it here, at conftest import time, which
   pytest guarantees happens before any test module in this directory is
   imported -- so no test file needs to touch the env var itself.

2. No live subprocess calls at import/construction time. Constructing
   SettingsTab (directly, or indirectly via MainWindow) kicks off a real
   QThread that shells out to venv312's python to run system_scan.py (see
   gui_pyside/settings_tab.py __init__ and gui_pyside/workers.py) whenever
   the persisted settings look "stale" (no system info yet). Constructing
   SecurityTab kicks off a similar QThread for security_check.py whenever
   the last security check was >24h ago / never (gui_pyside/security_tab.py
   __init__). The `no_live_workers` fixture below sidesteps both by
   monkeypatching store.load_settings()/store.save_settings() so
   construction always sees already-fresh settings (skipping all three
   live checks) and never writes to the real %APPDATA%/Scribby/
   settings.json. Tests that specifically want to exercise the real
   subprocess round trip use `@pytest.mark.slow` instead (see
   test_live_subprocess_checks.py) and construct things without this
   fixture.
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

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
        "slow: does a real subprocess call out to system_scan.py/security_check.py "
        "under venv312; excluded from the default run (see pytest.ini)",
    )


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
    (system already known, security checked recently) so construction never
    schedules a live scan. Import store lazily -- conftest runs before
    sys.path is guaranteed usable by a bare top-level import."""
    import store

    settings = dict(store.DEFAULT_SETTINGS)
    settings.update({
        "first_run_done": True,
        "system": dict(FAKE_SYSTEM),
        "security_last_check": time.time(),
        "security_result": {"findings": [], "outdated_count": 0},
    })
    settings.update(overrides)
    return settings


@pytest.fixture
def no_live_workers(monkeypatch, tmp_path):
    """Patches store.load_settings/save_settings so any SettingsTab/TaskTab/
    MainWindow constructed during the test sees fresh settings (no live
    system-scan or security-check QThread gets started) and never touches
    the real settings.json. Also points glossaries.GLOSSARIES_DIR at a
    tmp_path location -- TaskTab._build_args()/SettingsTab's preset combo
    both call into gui_pyside/glossaries.py now, and without this a test
    run would seed real preset files into the developer's actual
    %APPDATA%/Scribby/glossaries/ the first time it runs. Returns the dict
    save_settings() was last called with, updated in place, so a test can
    inspect what would have persisted.
    """
    import glossaries
    import pii_patterns
    import speaker_profiles
    import store

    monkeypatch.setattr(glossaries, "GLOSSARIES_DIR", str(tmp_path / "glossaries"))
    # feature-roadmap.md B2 -- same reasoning as GLOSSARIES_DIR above: a
    # test that confirms a voice-profile save must never write a real
    # biometric-shaped JSON file into the developer's actual
    # %APPDATA%/Scribby/speaker_profiles/.
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(tmp_path / "speaker_profiles"))
    # feature-roadmap.md C2 -- same reasoning again: a test that adds a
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
def main_window(qapp, no_live_workers):
    """A fully constructed MainWindow (TaskTab + SettingsTab + SecurityTab +
    the modal SettingsDialog/SecurityDialog), never shown, with settings
    persistence stubbed out and no live subprocess workers running. Closed
    and scheduled for deletion after the test so QThreads/widgets don't pile
    up across the session."""
    from main import MainWindow

    win = MainWindow()
    yield win
    win.close()
    win.deleteLater()
