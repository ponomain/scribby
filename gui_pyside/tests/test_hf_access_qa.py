# coding: utf-8
"""Adversarial QA of the first-run / Hugging Face access flow (2026-11-25).

Unlike test_hf_access_gate.py (which fakes HfAccessCheckWorker), most tests
here drive the REAL HfAccessCheckWorker QThread through TaskTab, with only
the network seam hf_access._auth_check (and the file-writing seam
hf_access._hub_login) replaced -- so thread ownership, signal delivery,
cancellation and leaks are exercised for real. TranscribeWorker is faked
(no engine child process). HfAccessDialog.exec() is patched per test (a
real modal blocks forever offscreen); HF_TOKEN is a fake; the token file
lives in tmp_path; conftest's _no_real_hf_token_paths guard fails a test
that touches the real token files.

Covers design first-run-token-flow-design.md §10 item 8 (nothing about a
check written to disk) and the robustness probes of the QA brief. The i18n
and a11y gaps are in test_hf_access_i18n_qa.py and
test_a11y_names_all_windows.py."""
import builtins
import gc
import os
import socket
import threading
import time

import httpx
import pytest
from huggingface_hub import errors as hf_errors
from PySide6.QtCore import QCoreApplication, QEvent, QThread, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

import hf_access
import hf_token
import task_tab
from conftest import FAKE_HF_TOKEN
from hf_access import AccessResult, AccessState
from hf_access_dialog import HfAccessDialog
from task_tab import QueuedFile
from test_hf_access_gate import FakeTranscribeWorker, _audio, _ready
from workers import HfAccessCheckWorker

URL = "https://huggingface.co/api/models/" + hf_access.DIARIZATION_REPO_ID + "/auth-check"
FILE_TOKEN = "hf_FileTokenQaCanary000000000000000"
ENV_TOKEN = "hf_EnvTokenQaCanary0000000000000000"


# ------------------------------------------------------------------ fixtures / helpers

@pytest.fixture(autouse=True)
def _no_sockets(monkeypatch):
    opened = []

    def refuse(*a, **k):
        opened.append(a)
        raise OSError("socket opened in a test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    yield
    assert opened == [], "a test opened a network connection"


@pytest.fixture(autouse=True)
def _fake_engine(monkeypatch):
    FakeTranscribeWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)


@pytest.fixture
def uncached(monkeypatch):
    monkeypatch.setattr(hf_access, "pipeline_cached", lambda: False)


@pytest.fixture
def token_file(monkeypatch, tmp_path):
    """Points hf_token at a tmp token file (not created yet); returns its path."""
    path = tmp_path / "hf_home" / "token"
    path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(hf_token, "token_file_path", lambda: str(path))
    return path


def _response(status):
    return httpx.Response(status, request=httpx.Request("GET", URL))


def _http(cls, status):
    return cls(f"{status} Client Error for {URL}", response=_response(status))


def _raiser(exc):
    def fake(token):
        raise exc
    return fake


# Every outcome the worker can emit, as an _auth_check fake.
OUTCOMES = {
    AccessState.VERIFIED: lambda token: None,
    AccessState.INVALID_TOKEN: _raiser(_http(hf_errors.HfHubHTTPError, 401)),
    AccessState.NEEDS_ACCEPT: _raiser(_http(hf_errors.GatedRepoError, 403)),
    AccessState.UNREACHABLE: _raiser(httpx.ConnectError("no route")),
    AccessState.OTHER_HTTP: _raiser(_http(hf_errors.HfHubHTTPError, 503)),
    AccessState.FORBIDDEN: _raiser(_http(hf_errors.HfHubHTTPError, 403)),
}


def _settle(qapp, tt, timeout=10.0):
    """Process events until no access-check QThread is owned or running."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        qapp.processEvents()
        tt._reap_finished_threads()
        if tt._access_check_worker is None and not tt._finishing_threads:
            qapp.processEvents()
            return
        time.sleep(0.005)
    raise AssertionError("the access check never settled")


def _wait_dialog_idle(qapp, dlg, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        qapp.processEvents()
        if dlg.state() is not AccessState.CHECKING:
            return
        time.sleep(0.005)
    raise AssertionError("the dialog's check never finished")


class DialogScript:
    """Patched HfAccessDialog.exec(): runs `steps` (callables taking the
    dialog) while the 'modal' is open, then returns dlg.result() if a step
    closed it, else `answer`."""

    def __init__(self, monkeypatch):
        self.opened = []
        self.steps = []
        self.answer = int(QDialog.DialogCode.Rejected)
        script = self

        def fake_exec(dlg):
            script.opened.append(dlg)
            dlg.show()
            for step in script.steps:
                step(dlg)
            if dlg._finished:
                return dlg.result()
            dlg.done(script.answer)
            return script.answer

        monkeypatch.setattr(HfAccessDialog, "exec", fake_exec)


@pytest.fixture
def script(monkeypatch):
    return DialogScript(monkeypatch)


def _tree(root):
    out = {}
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            p = os.path.join(dirpath, f)
            try:
                st = os.stat(p)
                out[p] = (st.st_mtime_ns, st.st_size)
            except OSError:
                pass
    return out


class WriteSpy:
    """Records every builtins.open() in a writing mode and every
    os.replace/rename/mkdir/makedirs/remove while active (any thread)."""

    def __init__(self, monkeypatch):
        self.calls = []
        real_open = builtins.open

        def spy_open(file, mode="r", *a, **k):
            if any(c in mode for c in "wax+"):
                self.calls.append(("open", str(file), mode))
            return real_open(file, mode, *a, **k)

        monkeypatch.setattr(builtins, "open", spy_open)
        for name in ("replace", "rename", "mkdir", "makedirs", "remove", "unlink"):
            real = getattr(os, name)

            def make(real=real, name=name):
                def spy(*a, **k):
                    self.calls.append((name, str(a[0]) if a else ""))
                    return real(*a, **k)
                return spy

            monkeypatch.setattr(os, name, make())


# ------------------------------------------------------------------ the guard itself

def test_conftest_guard_redirects_huggingface_hubs_token_paths(tmp_path):
    import huggingface_hub.constants as c
    assert c.HF_TOKEN_PATH.startswith(str(tmp_path))
    assert c.HF_STORED_TOKENS_PATH.startswith(str(tmp_path))


# ------------------------------------------------------------------ Start: where the token comes from

@pytest.mark.parametrize("case", ["none", "empty_file", "whitespace_file", "garbage_file", "nonascii_file",
                                  "file_is_a_directory", "oversized_file", "blank_env_no_file"])
def test_start_without_a_usable_token_opens_the_dialog_and_never_networks(
        main_window, tmp_path, monkeypatch, token_file, script, uncached, _hf_access_never_networks, case):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    if case == "empty_file":
        token_file.write_bytes(b"")
    elif case == "whitespace_file":
        token_file.write_bytes(b"  \r\n\t \n")
    elif case == "garbage_file":
        token_file.write_bytes(b"hf_has a space\n")
    elif case == "nonascii_file":
        token_file.write_bytes("hf_\u202eabcdef\u200b".encode("utf-8"))
    elif case == "file_is_a_directory":
        token_file.mkdir()
    elif case == "oversized_file":
        token_file.write_bytes(b"hf_" + b"a" * 200_000)
    elif case == "blank_env_no_file":
        monkeypatch.setenv("HF_TOKEN", "   ")
    tt._revalidate()
    tt._on_run_clicked()
    assert tt._access_check_worker is None and not tt._finishing_threads
    assert FakeTranscribeWorker.instances == []
    (dlg,) = script.opened
    assert dlg.access_result().state is AccessState.NO_TOKEN
    assert _hf_access_never_networks["auth_check"] == 0
    assert not tt._is_busy()


@pytest.mark.parametrize("env,file,expected", [
    (ENV_TOKEN, None, ENV_TOKEN),
    (None, FILE_TOKEN, FILE_TOKEN),
    (ENV_TOKEN, FILE_TOKEN, ENV_TOKEN),       # HF_TOKEN wins, like huggingface_hub
    ("  ", FILE_TOKEN, FILE_TOKEN),           # blank env counts as unset
    ("hf_bad value", FILE_TOKEN, FILE_TOKEN),  # implausible env falls through
])
def test_start_checks_exactly_the_token_a_run_would_use(main_window, tmp_path, monkeypatch, token_file,
                                                        uncached, env, file, expected, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    if env is not None:
        monkeypatch.setenv("HF_TOKEN", env)
    if file is not None:
        token_file.write_text(file + "\n", encoding="utf-8")
    sent = []
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: sent.append(token))
    tt._on_run_clicked()
    _settle(qapp, tt)
    assert sent == [expected], "one request, with the token the engine will resolve"
    assert len(FakeTranscribeWorker.instances) == 1
    assert tt._hf_verified_fp == hf_access.token_fingerprint(expected)
    # Session memory: the next Start sends nothing.
    tt._worker = None
    tt._on_run_clicked()
    assert sent == [expected] and len(FakeTranscribeWorker.instances) == 2


# ------------------------------------------------------------------ outcome x entry point (real worker)

@pytest.mark.parametrize("state", list(OUTCOMES))
def test_start_entry_every_outcome(main_window, tmp_path, monkeypatch, uncached, script, state, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[state])
    tt._on_run_clicked()
    assert tt.status_label.text() == "Checking access to the speaker model…"
    assert tt.run_btn.text() == "❚❚  Stop"
    _settle(qapp, tt)
    assert tt.status_label.text() != "Checking access to the speaker model…"
    if state is AccessState.VERIFIED:
        assert len(FakeTranscribeWorker.instances) == 1 and script.opened == []
        return
    assert FakeTranscribeWorker.instances == []
    (dlg,) = script.opened
    assert dlg.access_result().state is state
    assert dlg.access_result().source == hf_token.SOURCE_ENV
    assert dlg.primary_btn.isEnabled() and dlg.primary_btn.text() == "Check my setup"
    assert dlg.close_btn.isEnabled() and dlg.no_speakers_btn.isVisibleTo(dlg)
    # The run was handed to the dialog and the dialog closed: idle again,
    # and the status line says the run did not start (not «Ready to start»).
    assert not tt._is_busy() and tt.run_btn.text() == "▶  Start"
    assert tt.status_label.text() == "Not started: speaker identification isn't ready."


@pytest.mark.parametrize("state", list(OUTCOMES) + [AccessState.NO_TOKEN])
def test_setup_entry_every_outcome(main_window, monkeypatch, script, state, qapp):
    """Banner action (setup mode): «Check my setup» runs the real worker
    through TaskTab; the dialog ends in the right state, buttons usable,
    focus on the status block, nothing started."""
    tt = main_window.task_tab
    if state is AccessState.NO_TOKEN:
        monkeypatch.delenv("HF_TOKEN", raising=False)
    else:
        monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[state])
    seen = {}

    def press_check(dlg):
        dlg.primary_btn.click()
        _wait_dialog_idle(qapp, dlg)
        _settle(qapp, tt)
        qapp.processEvents()
        seen.update(state=dlg.state(), primary=dlg.primary_btn.text(), enabled=dlg.primary_btn.isEnabled(),
                    edit=dlg.token_edit.isEnabled(), focus=QApplication.focusWidget() is dlg.status_view,
                    progress=dlg.progress.isVisibleTo(dlg))

    script.steps = [press_check]
    tt._open_hf_access_dialog()
    expected = AccessState.NO_TOKEN if state is AccessState.NO_TOKEN else state
    assert seen["state"] is expected
    assert seen["primary"] == ("Done" if state is AccessState.VERIFIED else "Check my setup")
    assert seen["enabled"] and seen["edit"] and not seen["progress"]
    assert seen["focus"], "focus returns to the status block after a check"
    assert FakeTranscribeWorker.instances == [] and not tt._is_busy()


@pytest.mark.parametrize("state", list(OUTCOMES))
def test_live_entry_check_inside_the_dialog(main_window, tmp_path, monkeypatch, script, state, qapp):
    """Live finalisation without a token opens the dialog; the user then
    sets HF_TOKEN-equivalent (here: env) and checks inside it. Only a
    VERIFIED + «Start transcription» starts a run, exactly once; anything
    else keeps the WAV and starts nothing."""
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path))
    wav = tmp_path / "live_recording_2026-11-25_10-00-00.wav"
    wav.write_bytes(b"RIFF")
    tt.speakers_control.set_state("auto", 2)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt._revalidate()
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[state])

    def token_appears_then_check(dlg):
        monkeypatch.setenv("HF_TOKEN", ENV_TOKEN)
        dlg.primary_btn.click()
        _wait_dialog_idle(qapp, dlg)
        _settle(qapp, tt)
        if dlg.ready():
            dlg.primary_btn.click()   # «Start transcription»
            dlg.primary_btn.click()   # a second click on a closed dialog does nothing

    script.steps = [token_appears_then_check]
    tt._on_live_session_finished(str(wav))
    assert wav.exists()
    if state is AccessState.VERIFIED:
        (run,) = FakeTranscribeWorker.instances
        assert run.args[-1] == str(wav)
    else:
        assert FakeTranscribeWorker.instances == []
        assert "Your live recording is kept" in tt.status_label.text()


# ------------------------------------------------------------------ §10 item 8: nothing written to disk

@pytest.mark.parametrize("state", list(OUTCOMES))
@pytest.mark.parametrize("entry", ["start", "dialog"])
def test_no_check_result_is_written_to_disk(main_window, tmp_path, monkeypatch, no_live_workers, uncached,
                                            script, state, entry, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[state])
    # What a started RUN writes (output folder, its own settings save) is not
    # about the check: stop at the hand-over.
    handed_over = []
    monkeypatch.setattr(task_tab.TaskTab, "_continue_run_after_gate",
                        lambda self, single_speaker_once=False: handed_over.append(single_speaker_once))
    tt._persist()
    settings_before = dict(no_live_workers)
    tree_before = _tree(tmp_path)
    if entry == "dialog":
        script.steps = [lambda dlg: (dlg.primary_btn.click(), _wait_dialog_idle(qapp, dlg), _settle(qapp, tt))]
    spy = WriteSpy(monkeypatch)
    if entry == "start":
        tt._on_run_clicked()
    else:
        tt._open_hf_access_dialog()
    _settle(qapp, tt)
    writes = list(spy.calls)
    tt._persist()
    assert writes == [], f"file-system writes during a check: {writes}"
    assert dict(no_live_workers) == settings_before, "no settings key about the check"
    assert _tree(tmp_path) == tree_before, "no stamp file, no token file"
    assert not any(k for k in no_live_workers if "verif" in k.lower() or "access" in k.lower())
    if entry == "start":
        assert handed_over == ([False] if state is AccessState.VERIFIED else [])


# ------------------------------------------------------------------ offline mode

def test_offline_mode_constructs_no_network_object_and_loops_no_dialog(main_window, tmp_path, monkeypatch,
                                                                       script, uncached, qapp,
                                                                       _hf_access_never_networks):
    import huggingface_hub
    tt = main_window.task_tab
    monkeypatch.setattr(huggingface_hub, "HfApi", lambda *a, **k: pytest.fail("HfApi constructed offline"))
    monkeypatch.setattr(hf_token, "get_hf_token_for_request", lambda: pytest.fail("token refresh offline"))
    monkeypatch.setattr(tt.settings_tab, "offline_mode", lambda: True)
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    assert script.opened == [] and len(FakeTranscribeWorker.instances) == 1

    def hammer(dlg):
        for _ in range(5):
            dlg.primary_btn.click()
            QTest.keyClick(dlg, Qt.Key.Key_Return)
            dlg._on_save_clicked()
        assert not dlg.primary_btn.isEnabled() and not dlg.save_btn.isEnabled()

    monkeypatch.delenv("HF_TOKEN", raising=False)
    script.steps = [hammer]
    tt._open_hf_access_dialog()
    assert len(script.opened) == 1, "exactly one dialog, no re-open loop"
    assert tt._access_check_worker is None and not tt._finishing_threads
    assert _hf_access_never_networks == {"auth_check": 0, "login": 0}


# ------------------------------------------------------------------ Stop / cancel / close / double Start

class Blocker:
    """An _auth_check that blocks until released (a request in flight)."""

    def __init__(self, outcome=AccessState.VERIFIED):
        self.entered = threading.Event()
        self.release = threading.Event()
        self.calls = 0
        self._outcome = OUTCOMES[outcome]

    def __call__(self, token):
        self.calls += 1
        self.entered.set()
        self.release.wait(10)
        return self._outcome(token)


def test_stop_during_a_real_in_flight_check_discards_the_late_result(main_window, tmp_path, monkeypatch,
                                                                      uncached, script, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    tt._on_run_clicked()
    assert blocker.entered.wait(5)
    worker = tt._access_check_worker
    assert isinstance(worker, QThread) and worker.isRunning()
    tt._on_run_clicked()   # Stop
    assert tt._access_check_worker is None and worker in tt._finishing_threads, "kept until finished"
    assert tt.status_label.text() == "Check cancelled. Nothing was started."
    blocker.release.set()
    _settle(qapp, tt)
    assert FakeTranscribeWorker.instances == [] and script.opened == []
    assert not worker.isRunning()


def test_pressing_start_twice_quickly_is_start_then_stop(main_window, tmp_path, monkeypatch, uncached, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    tt.run_btn.click()
    tt.run_btn.click()
    blocker.release.set()
    _settle(qapp, tt)
    assert FakeTranscribeWorker.instances == [], "the second click is Stop, never a second Start"
    assert blocker.calls <= 1
    assert tt.status_label.text() == "Check cancelled. Nothing was started."


def test_banner_dialog_cannot_open_while_a_start_check_is_in_flight(main_window, tmp_path, monkeypatch,
                                                                    uncached, script, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    tt._on_run_clicked()
    assert blocker.entered.wait(5)
    tt._open_hf_access_dialog()
    assert script.opened == []
    blocker.release.set()
    _settle(qapp, tt)
    assert len(FakeTranscribeWorker.instances) == 1


def test_recheck_in_the_dialog_while_in_flight_starts_no_second_request(main_window, monkeypatch, script, qapp):
    tt = main_window.task_tab
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    workers_seen = []

    def spam(dlg):
        dlg.primary_btn.click()
        assert blocker.entered.wait(5)
        workers_seen.append(tt._access_check_worker)
        for _ in range(5):
            dlg.primary_btn.click()
            QTest.keyClick(dlg, Qt.Key.Key_Return)
            dlg._run_check() if not dlg._checking else None
        workers_seen.append(tt._access_check_worker)
        blocker.release.set()
        _wait_dialog_idle(qapp, dlg)

    script.steps = [spam]
    tt._open_hf_access_dialog()
    _settle(qapp, tt)
    assert blocker.calls == 1
    assert workers_seen[0] is workers_seen[1]


def test_closing_the_main_window_during_a_check_defers_until_the_thread_ends(qapp, no_live_workers, tmp_path,
                                                                             monkeypatch, uncached, script):
    from main import MainWindow
    quits = []
    monkeypatch.setattr(MainWindow, "_quit_application", lambda self: quits.append("quit"))
    monkeypatch.setattr(MainWindow, "_force_exit", lambda self: quits.append("force"))
    win = MainWindow()
    try:
        tt = win.task_tab
        _ready(tt, tmp_path, monkeypatch)
        blocker = Blocker()
        monkeypatch.setattr(hf_access, "_auth_check", blocker)
        tt._on_run_clicked()
        assert blocker.entered.wait(5)
        worker = tt._access_check_worker
        win.close()
        assert tt.app_closing and tt._access_check_worker is None
        assert worker in win._running_background_threads(), "still owned while running"
        assert quits == [], "no exit while the check thread runs"
        blocker.release.set()
        assert worker.wait(5000)
        end = time.monotonic() + 5
        while not quits and time.monotonic() < end:
            qapp.processEvents()
            time.sleep(0.005)
        assert quits == ["quit"]
        assert FakeTranscribeWorker.instances == [] and script.opened == []
    finally:
        win.deleteLater()


def test_closing_the_main_window_while_the_dialog_checks(qapp, no_live_workers, monkeypatch, script):
    """Close while the dialog's own check is in flight (e.g. via the taskbar):
    the check is cancelled, its thread waited for, nothing starts after."""
    from main import MainWindow
    quits = []
    monkeypatch.setattr(MainWindow, "_quit_application", lambda self: quits.append("quit"))
    monkeypatch.setattr(MainWindow, "_force_exit", lambda self: quits.append("force"))
    win = MainWindow()
    try:
        tt = win.task_tab
        blocker = Blocker()
        monkeypatch.setattr(hf_access, "_auth_check", blocker)
        state = {}

        def close_mid_check(dlg):
            dlg.primary_btn.click()
            assert blocker.entered.wait(5)
            state["worker"] = tt._access_check_worker
            win.close()
            state["owned"] = state["worker"] in win._running_background_threads()
            blocker.release.set()
            state["worker"].wait(5000)
            qapp.processEvents()

        script.steps = [close_mid_check]
        tt._open_hf_access_dialog()
        assert state["owned"]
        end = time.monotonic() + 5
        while not quits and time.monotonic() < end:
            qapp.processEvents()
            time.sleep(0.005)
        assert quits == ["quit"] and FakeTranscribeWorker.instances == []
    finally:
        win.deleteLater()


def test_check_result_is_delivered_on_the_gui_thread(main_window, tmp_path, monkeypatch, uncached, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.VERIFIED])
    threads = []
    original = task_tab.TaskTab._on_access_check_result

    def record(self, worker, result, on_result):
        threads.append(threading.current_thread() is threading.main_thread())
        return original(self, worker, result, on_result)

    monkeypatch.setattr(task_tab.TaskTab, "_on_access_check_result", record)
    tt._on_run_clicked()
    _settle(qapp, tt)
    assert threads == [True], "UI state must never be touched from the worker thread"


# ------------------------------------------------------------------ Stop during a check in a batch (characterisation)

def _batch(tt, tmp_path, monkeypatch, names=("a.wav", "b.wav", "c.wav")):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    sc = dict(tt.settings_tab.collect())
    paths = [_audio(tmp_path, n) for n in names]
    tt._batch_queue = [QueuedFile(p, dict(sc)) for p in paths]
    tt._batch_active = True
    return paths


def test_characterise_stop_during_the_start_check_keeps_the_batch_queue(main_window, tmp_path, monkeypatch,
                                                                        uncached, qapp):
    """Open policy question (tech-lead): Stop during a RUN drops the rest of
    the queue (_clear_batch_queue); Stop during the Start-time CHECK keeps
    it. This pins what happens today so a policy change is deliberate:
    - the current file stays selected, nothing starts, the staged snapshot
      is dropped (no leak into the next manual Start);
    - the queue is kept and `_batch_active` stays True, but nothing
      auto-advances (the batch is effectively paused, not stopped);
    - the next manual Start runs the current file with LIVE Settings and,
      when it finishes, the batch resumes on its own with the kept files."""
    tt = main_window.task_tab
    a, b, c = _batch(tt, tmp_path, monkeypatch)
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    tt._maybe_advance_queue()
    assert blocker.entered.wait(5)
    assert tt.audio_path == a and tt._active_run_settings is not None
    tt._on_run_clicked()   # Stop during the check
    blocker.release.set()
    _settle(qapp, tt)
    assert FakeTranscribeWorker.instances == []
    assert tt._active_run_settings is None
    assert [q.path for q in tt._batch_queue] == [b, c], "unlike Stop during a run, the queue is KEPT"
    assert tt._batch_active is True
    assert tt.status_label.text() == "Check cancelled. Nothing was started."

    # Next manual Start: a new check (nothing was verified), then the run.
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.VERIFIED])
    tt._on_run_clicked()
    _settle(qapp, tt)
    (run,) = FakeTranscribeWorker.instances
    assert run.args[-1] == a
    # When it finishes, the kept queue auto-advances (session-verified: no request).
    tt._worker = None
    tt._maybe_advance_queue()
    assert [w.args[-1] for w in FakeTranscribeWorker.instances] == [a, b]


def test_contrast_stop_during_a_run_drops_the_queue(main_window, tmp_path, monkeypatch, qapp):
    """The other half of the comparison above (no check: pipeline cached)."""
    tt = main_window.task_tab
    a, b, c = _batch(tt, tmp_path, monkeypatch)
    tt._maybe_advance_queue()
    assert len(FakeTranscribeWorker.instances) == 1
    tt._on_run_clicked()   # Stop during the run
    assert tt._batch_queue == [] and tt._batch_active is False


def test_live_session_finishing_during_a_start_check_is_queued_not_started(main_window, tmp_path, monkeypatch,
                                                                           uncached, qapp):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path))
    _ready(tt, tmp_path, monkeypatch)
    first = tt.audio_path
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    tt._on_run_clicked()
    assert blocker.entered.wait(5)
    wav = tmp_path / "live_recording_2026-11-25_11-00-00.wav"
    wav.write_bytes(b"RIFF")
    tt._on_live_session_finished(str(wav))
    assert FakeTranscribeWorker.instances == [], "no second engine run next to the check"
    assert tt.audio_path == first and [q.path for q in tt._batch_queue] == [str(wav)]
    blocker.release.set()
    _settle(qapp, tt)
    (run,) = FakeTranscribeWorker.instances
    assert run.args[-1] == first


def test_file_deleted_during_the_start_check_is_not_handed_to_the_engine(main_window, tmp_path, monkeypatch,
                                                                         uncached, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    blocker = Blocker()
    monkeypatch.setattr(hf_access, "_auth_check", blocker)
    tt._on_run_clicked()
    assert blocker.entered.wait(5)
    os.remove(tt.audio_path)
    blocker.release.set()
    _settle(qapp, tt)
    assert FakeTranscribeWorker.instances == []
    assert tt.status_label.text() == "Choose an existing audio or video file"


def test_file_deleted_while_the_gate_dialog_is_open_is_not_handed_to_the_engine(main_window, tmp_path,
                                                                                 monkeypatch, script, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.setattr(hf_access, "local_state",
                        lambda *a, **k: AccessResult(AccessState.NO_TOKEN))
    script.steps = [lambda d: os.remove(tt.audio_path)]
    script.answer = HfAccessDialog.RESULT_NO_SPEAKERS
    tt._on_run_clicked()
    assert len(script.opened) == 1
    assert FakeTranscribeWorker.instances == []
    assert tt.status_label.text() == "Choose an existing audio or video file"


# ------------------------------------------------------------------ the paste field (dialog level)

class Checks:
    def __init__(self):
        self.calls = []
        self.cancelled = 0

    def start(self, on_result, token=None, save=False):
        self.calls.append({"cb": on_result, "token": token, "save": save})

    def cancel(self):
        self.cancelled += 1


@pytest.fixture
def checks():
    return Checks()


@pytest.fixture
def make(qapp, checks):
    made = []

    def build(state=AccessState.NO_TOKEN, gate=True, **kw):
        dlg = HfAccessDialog(True, gate=gate, initial=AccessResult(state), start_check=checks.start,
                             cancel_check=checks.cancel, login_command="", **kw)
        made.append(dlg)
        return dlg

    yield build
    for d in made:
        d.close()
        d.deleteLater()


@pytest.mark.parametrize("text", [
    "", "   ", "\n", "\r\n", "\t",
    "hf_abc def",                          # inner space
    "hf_\u202eabcdef", "hf_\u2067abc\u2069", "hf_\u200babcdef", "hf_\ufeffabc",
    "hf_ａｂｃ",                            # fullwidth look-alikes
    "hf_тест1234",                         # Cyrillic
    "x" * (1024 * 1024),                   # 1 MB
], ids=["empty", "spaces", "lf", "crlf", "tab", "inner_space", "rlo", "rli_pdi", "zwsp", "bom",
        "fullwidth", "cyrillic", "one_megabyte"])
def test_implausible_paste_is_rejected_locally(make, checks, text):
    dlg = make()
    dlg.token_edit.setText(text)
    dlg.save_btn.click()
    assert checks.calls == [], "nothing sent"
    assert dlg.token_edit.text() == "" and dlg.state() is AccessState.NO_TOKEN
    assert "not saved" in dlg.status_view.toPlainText().lower() or dlg._paste_rejected


@pytest.mark.parametrize("text,sent", [
    ("hf_abcdef12345\n", "hf_abcdef12345"),
    ("  hf_abcdef12345  ", "hf_abcdef12345"),
    ("hf_abc\r\ndef", "hf_abcdef"),        # huggingface_hub's own cleaning: CR/LF dropped anywhere
    ("hf_", "hf_"),                        # plausible by hf_token's rule; Hugging Face decides
    ("hf_a\"b'c$(x)`", "hf_a\"b'c$(x)`"),   # quotes are printable ASCII: sent as is, never via a shell
], ids=["trailing_lf", "outer_spaces", "inner_crlf", "prefix_only", "quotes"])
def test_plausible_paste_is_cleaned_sent_once_and_the_field_emptied(make, checks, text, sent):
    dlg = make()
    dlg.token_edit.setText(text)
    dlg.save_btn.click()
    dlg.save_btn.click()                           # disabled while checking
    QTest.keyClick(dlg.token_edit, Qt.Key.Key_Return)
    assert [(c["token"], c["save"]) for c in checks.calls] == [(sent, True)]
    assert dlg.token_edit.text() == ""
    assert sent not in repr(dlg)


def test_paste_then_close_without_saving_writes_nothing(make, checks, tmp_path, _hf_access_never_networks):
    before = _tree(tmp_path)
    dlg = make()
    dlg.token_edit.setText("hf_neverSavedQa1234567890")
    dlg.reject()
    assert dlg.token_edit.text() == ""
    assert checks.calls == [] and _hf_access_never_networks == {"auth_check": 0, "login": 0}
    assert _tree(tmp_path) == before


def test_existing_token_file_overwrite_path_sends_once(make, checks, token_file):
    token_file.write_text(FILE_TOKEN, encoding="utf-8")
    dlg = make()
    dlg.token_edit.setText("hf_replacementQa1234567890")
    dlg.save_btn.click()
    assert checks.calls == [] and dlg.confirm_frame.isVisibleTo(dlg)
    dlg.save_btn.click()                           # asking again doesn't send either
    assert checks.calls == []
    dlg.replace_btn.click()
    dlg.replace_btn.click()                        # disabled while checking
    assert [(c["token"], c["save"]) for c in checks.calls] == [("hf_replacementQa1234567890", True)]
    assert token_file.read_text(encoding="utf-8") == FILE_TOKEN, "the dialog itself never writes"


def _hub_login_writing_to(path_fn):
    def fake_login(token):
        with open(path_fn(), "w", encoding="utf-8") as f:
            f.write(token)
    return fake_login


@pytest.mark.parametrize("how", ["read_only_file", "missing_dir"])
def test_save_failure_is_reported_and_leaves_no_token_behind(main_window, monkeypatch, tmp_path, script, how, qapp):
    """Real worker + real save_token(); only login()'s write is replaced by
    one that writes to the (guarded, tmp) HF_TOKEN_PATH and fails."""
    import stat as stat_mod
    import huggingface_hub.constants as c
    tt = main_window.task_tab
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.VERIFIED])
    monkeypatch.setattr(hf_access, "restrict_to_current_user", lambda p: True)
    target = tmp_path / ("ro" if how == "read_only_file" else "missing") / "token"
    if how == "read_only_file":
        target.parent.mkdir()
        target.write_text("", encoding="utf-8")
        os.chmod(target, stat_mod.S_IREAD)
    monkeypatch.setattr(c, "HF_TOKEN_PATH", str(target))
    monkeypatch.setattr(hf_access, "_hub_login", _hub_login_writing_to(lambda: c.HF_TOKEN_PATH))
    seen = {}

    def paste_and_save(dlg):
        dlg.token_edit.setText("hf_pastedQaSaveFails12345")
        dlg.save_btn.click()
        _wait_dialog_idle(qapp, dlg)
        _settle(qapp, tt)
        seen.update(result=dlg.access_result(), ready=dlg.ready(), step4=dlg._steps[3],
                    text=dlg.status_view.toPlainText(), primary=dlg.primary_btn.text())

    script.steps = [paste_and_save]
    try:
        tt._open_hf_access_dialog()
    finally:
        if target.exists():
            os.chmod(target, stat_mod.S_IREAD | stat_mod.S_IWRITE)
    assert seen["result"].save_failed and not seen["result"].saved
    assert not seen["ready"] and seen["step4"] == "todo" and seen["primary"] == "Check my setup"
    assert "couldn't save it" in seen["text"]
    if how == "missing_dir":
        assert not target.parent.exists()
    else:
        assert target.read_text(encoding="utf-8") == ""
    assert "hf_pastedQaSaveFails12345" not in seen["text"]


def test_closing_the_dialog_during_the_save_writes_no_token(main_window, monkeypatch, script, qapp):
    import huggingface_hub.constants as c
    tt = main_window.task_tab
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.VERIFIED])
    monkeypatch.setattr(hf_access, "restrict_to_current_user", lambda p: True)
    entered, release = threading.Event(), threading.Event()

    def slow_login(token):   # login()'s own whoami request, then the write
        entered.set()
        release.wait(10)
        os.makedirs(os.path.dirname(c.HF_TOKEN_PATH), exist_ok=True)
        with open(c.HF_TOKEN_PATH, "w", encoding="utf-8") as f:
            f.write(token)

    monkeypatch.setattr(hf_access, "_hub_login", slow_login)
    state = {}

    def paste_save_then_close(dlg):
        dlg.token_edit.setText("hf_pastedThenCancelled12345")
        dlg.save_btn.click()
        assert entered.wait(5)
        state["worker"] = tt._access_check_worker
        dlg.reject()              # the user gives up while «Checking…»
        release.set()
        assert state["worker"].wait(5000)
        _settle(qapp, tt)

    script.steps = [paste_save_then_close]
    tt._open_hf_access_dialog()
    assert not os.path.exists(c.HF_TOKEN_PATH), "a cancelled save must not leave the token on disk"


ROLLBACK_NOTICE = "Check cancelled, but the pasted token stayed in the Hugging Face token file."


def _cancel_save_after_close(tt, monkeypatch, script, qapp, token, undo_ok):
    """Paste + save, close the dialog while login() writes, and let the
    worker finish only AFTER the dialog is gone (as in the real app).
    `undo_ok=False` makes hf_access.undo_token_save() report a failure.
    Returns the list of texts set on the status line after the close."""
    import huggingface_hub.constants as c
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.VERIFIED])
    monkeypatch.setattr(hf_access, "restrict_to_current_user", lambda p: True)
    if not undo_ok:
        monkeypatch.setattr(hf_access, "undo_token_save", lambda snapshot, token=None: False)
    entered, release = threading.Event(), threading.Event()

    def slow_login(tok):
        entered.set()
        release.wait(10)
        os.makedirs(os.path.dirname(c.HF_TOKEN_PATH), exist_ok=True)
        with open(c.HF_TOKEN_PATH, "w", encoding="utf-8") as f:
            f.write(tok)

    monkeypatch.setattr(hf_access, "_hub_login", slow_login)
    state = {}

    def paste_save_then_close(dlg):
        dlg.token_edit.setText(token)
        dlg.save_btn.click()
        assert entered.wait(5)
        state["worker"] = tt._access_check_worker
        dlg.reject()

    script.steps = [paste_save_then_close]
    tt._open_hf_access_dialog()
    texts = []
    original = tt.status_label.setText
    monkeypatch.setattr(tt.status_label, "setText", lambda t: texts.append(t) or original(t))
    release.set()
    assert state["worker"].wait(5000)
    _settle(qapp, tt)
    assert tt._finishing_threads == [], "the retired worker is released on finished"
    return texts


def test_failed_rollback_of_a_cancelled_save_is_shown_once_in_the_status_line(main_window, monkeypatch,
                                                                              script, qapp):
    tt = main_window.task_tab
    token = "hf_pastedRollbackFails12345"
    texts = _cancel_save_after_close(tt, monkeypatch, script, qapp, token, undo_ok=False)
    assert texts.count(ROLLBACK_NOTICE) == 1
    label = tt.status_label
    assert label.text() == ROLLBACK_NOTICE
    assert label.toolTip() == ROLLBACK_NOTICE and label.accessibleName() == ROLLBACK_NOTICE
    assert all(token not in t for t in texts) and token not in label.toolTip()


def test_successful_rollback_of_a_cancelled_save_shows_no_notice(main_window, monkeypatch, script, qapp):
    import huggingface_hub.constants as c
    tt = main_window.task_tab
    texts = _cancel_save_after_close(tt, monkeypatch, script, qapp, "hf_pastedRollbackOk12345", undo_ok=True)
    assert ROLLBACK_NOTICE not in texts and tt.status_label.text() != ROLLBACK_NOTICE
    assert tt._token_rollback_notice is None
    assert not os.path.exists(c.HF_TOKEN_PATH)


def test_next_start_clears_the_rollback_notice(main_window, monkeypatch, script, qapp, tmp_path):
    tt = main_window.task_tab
    _cancel_save_after_close(tt, monkeypatch, script, qapp, "hf_pastedRollbackClear12345", undo_ok=False)
    assert tt.status_label.text() == ROLLBACK_NOTICE
    _ready(tt, tmp_path, monkeypatch)
    tt.status_label.setText(ROLLBACK_NOTICE)       # _on_file_chosen set its own line; put it back
    tt._token_rollback_notice = ROLLBACK_NOTICE
    monkeypatch.setattr(tt, "_passes_hf_access_gate", lambda: False)   # a Start that sets no line itself
    tt._on_run_clicked()
    assert tt.status_label.text() == "Ready to start"
    assert tt._token_rollback_notice is None
    assert tt.status_label.toolTip() != ROLLBACK_NOTICE


# ------------------------------------------------------------------ resource / leak

def _dialogs_alive():
    return [w for w in QApplication.allWidgets() if isinstance(w, HfAccessDialog)]


def test_open_and_close_the_dialog_20_times_leaks_nothing(main_window, monkeypatch, script, qapp, tmp_path):
    tt = main_window.task_tab
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tree_before = _tree(tmp_path)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    base = len(_dialogs_alive())
    closers = [lambda d: d.reject(), lambda d: QTest.keyClick(d, Qt.Key.Key_Escape), lambda d: d.close()]
    for i in range(20):
        script.steps = [closers[i % 3]]
        tt._open_hf_access_dialog()
    for d in script.opened:
        d.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()
    gc.collect()
    assert len(script.opened) == 20 and all(d._finished for d in script.opened)
    assert len(_dialogs_alive()) <= base, "dialogs parented to TaskTab must not pile up"
    assert _tree(tmp_path) == tree_before
    assert not tt._is_busy()


def test_dialog_is_released_after_it_closes(main_window, monkeypatch, script, qapp):
    tt = main_window.task_tab
    monkeypatch.delenv("HF_TOKEN", raising=False)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    base = len(_dialogs_alive())
    for _ in range(5):
        script.steps = [lambda d: d.reject()]
        tt._open_hf_access_dialog()
    script.opened.clear()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()
    gc.collect()
    assert len(_dialogs_alive()) == base


def test_twenty_real_checks_leave_no_thread_worker_or_file(main_window, monkeypatch, qapp, tmp_path):
    tt = main_window.task_tab
    import huggingface_hub.constants as c
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.VERIFIED])
    tree_before = _tree(tmp_path)
    def live_threads():
        return {t.ident for t in threading.enumerate() if not isinstance(t, threading._DummyThread)}

    threads_before = live_threads()
    results = []
    for i in range(20):
        state = list(OUTCOMES)[i % len(OUTCOMES)]
        monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[state])
        tt._start_access_check(results.append)
        if i % 4 == 3:
            tt._cancel_access_check()   # some cancelled mid-way
        _settle(qapp, tt)
    end = time.monotonic() + 5
    while time.monotonic() < end and live_threads() - threads_before:
        time.sleep(0.01)
    assert live_threads() - threads_before == set(), "leaked python threads"
    assert tt._access_check_worker is None and tt._finishing_threads == []
    assert not [w for w in main_window._running_background_threads()]
    assert len(results) <= 20 and all(isinstance(r, AccessResult) for r in results)
    assert _tree(tmp_path) == tree_before
    assert not os.path.exists(c.HF_TOKEN_PATH) and not os.path.exists(c.HF_STORED_TOKENS_PATH)


# ------------------------------------------------------------------ «Transcribe without speaker labels» / «Try anyway»

def test_no_speakers_is_one_run_only_and_leaves_the_queue_snapshot_alone(main_window, tmp_path, monkeypatch,
                                                                         script):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch, mode=("range", 2))
    queued = _audio(tmp_path, "queued.wav")
    snap = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(queued, snap)]
    snap_copy = dict(snap)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt._revalidate()
    script.steps = [lambda d: d.no_speakers_btn.click()]
    tt._on_run_clicked()
    (run,) = FakeTranscribeWorker.instances
    pairs = list(zip(run.args, run.args[1:]))
    assert ("--speakers", "1") in pairs and "--min-speakers" not in run.args
    assert tt._batch_queue[0].settings == snap_copy, "the queue snapshot is unchanged"
    assert tt._single_speaker_once is False and tt.speakers_control.mode() == "range"

    # Next Start in the same session: back to normal (and gated again).
    tt._worker = None
    script.steps = [lambda d: d.done(int(QDialog.DialogCode.Accepted))]
    tt._on_run_clicked()
    nxt = FakeTranscribeWorker.instances[-1]
    assert ("--speakers", "1") not in list(zip(nxt.args, nxt.args[1:]))
    assert "--min-speakers" in nxt.args
    assert len(script.opened) == 2


def test_try_anyway_needs_a_local_token_and_starts_exactly_one_run(main_window, tmp_path, monkeypatch, uncached,
                                                                   script, qapp):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.setattr(hf_access, "pipeline_cached", lambda: False)
    monkeypatch.setattr(hf_access, "_auth_check", OUTCOMES[AccessState.UNREACHABLE])
    visible = []

    def double_click_try_anyway(dlg):
        visible.append(dlg.try_anyway_btn.isVisibleTo(dlg))
        if visible[-1]:   # a user can only click what is shown
            dlg.try_anyway_btn.click()
            dlg.try_anyway_btn.click()

    script.steps = [double_click_try_anyway]
    tt._on_run_clicked()
    _settle(qapp, tt)
    # Not cached: «Try anyway» is hidden (the engine would need a download).
    assert visible == [False]

    # Cached in the dialog's eyes (pipeline_cached is read when it opens) but
    # the Start-time check is still made because the gate sees it uncached.
    calls = {"n": 0}

    def cached_for_dialog_only():
        calls["n"] += 1
        return calls["n"] > 1

    monkeypatch.setattr(hf_access, "pipeline_cached", cached_for_dialog_only)
    visible.clear()
    tt._on_run_clicked()
    _settle(qapp, tt)
    assert visible == [True]
    assert len(FakeTranscribeWorker.instances) == 1, "two clicks, one run"


def test_try_anyway_never_offered_without_a_local_token(make, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    for state in (AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN):
        dlg = make(state=state, cached=True)
        assert not dlg.try_anyway_btn.isVisibleTo(dlg)


# ------------------------------------------------------------------ dismissing with Esc / window close

@pytest.mark.parametrize("dismiss", ["escape", "close"])
def test_setup_and_live_paths_survive_esc_and_window_close(main_window, tmp_path, monkeypatch, script, dismiss,
                                                           qapp):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path))
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt._revalidate()

    def dismiss_it(dlg):
        dlg.token_edit.setText("hf_typedButDismissed12345")
        if dismiss == "escape":
            QTest.keyClick(dlg, Qt.Key.Key_Escape)
        else:
            dlg.close()

    script.steps = [dismiss_it]
    tt._open_hf_access_dialog()
    assert script.opened[-1].result() == int(QDialog.DialogCode.Rejected)
    assert script.opened[-1].token_edit.text() == ""

    wav = tmp_path / "live_recording_2026-11-25_12-00-00.wav"
    wav.write_bytes(b"RIFF")
    tt.speakers_control.set_state("auto", 2)
    tt._on_live_session_finished(str(wav))
    assert FakeTranscribeWorker.instances == [] and wav.exists()
    assert "Your live recording is kept" in tt.status_label.text()

    # Both paths still work afterwards: a token appears, Start runs.
    monkeypatch.setenv("HF_TOKEN", FAKE_HF_TOKEN)
    tt._revalidate()
    tt._on_run_clicked()
    assert len(FakeTranscribeWorker.instances) == 1 and len(script.opened) == 2
    assert not tt._is_busy() or tt._worker is not None


# ------------------------------------------------------------------ gap (a): the copied command at UI level

def _ps_parse(cmd):
    """Parse (never run) `cmd` with PowerShell's own parser; returns the
    first command's invocation operator, element kinds and the literal value."""
    import base64
    import json
    import shutil
    import subprocess
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        pytest.skip("PowerShell not available")
    script = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$cmd = $env:SCRIBBY_QA_PS_CMD
$t = $null; $e = $null
$ast = [System.Management.Automation.Language.Parser]::ParseInput($cmd, [ref]$t, [ref]$e)
$c = $ast.EndBlock.Statements[0].PipelineElements[0]
$first = $c.CommandElements[0]
[pscustomobject]@{
  errors = $e.Count
  statements = $ast.EndBlock.Statements.Count
  op = $c.InvocationOperator.ToString()
  firstType = $first.GetType().Name
  quote = [string]$first.StringConstantType
  value = [string]$first.Value
  rest = @($c.CommandElements | Select-Object -Skip 1 | ForEach-Object { $_.Extent.Text })
  subexpr = @($ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.SubExpressionAst] -or
                                       $n -is [System.Management.Automation.Language.VariableExpressionAst] }, $true)).Count
} | ConvertTo-Json -Compress
"""
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    env = dict(os.environ, SCRIBBY_QA_PS_CMD=cmd)
    out = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", enc],
                         capture_output=True, env=env, timeout=60)
    assert out.returncode == 0, out.stderr.decode("utf-8", "replace")
    return json.loads(out.stdout.decode("utf-8-sig").strip())


@pytest.mark.parametrize("folder", ["Scribby$(Get-Date)", "Scrib`by", "Scr'ibby", "Scribby $HOME x",
                                    "O'Brien's $(calc) `n"])
def test_dialog_copies_a_single_quoted_command_for_a_hostile_project_folder(qapp, monkeypatch, tmp_path, folder):
    """Security fix F4 at UI level: the dialog builds the command itself
    (no login_command passed), shows it, and the copy button puts exactly
    that on the clipboard; PowerShell's parser sees ONE single-quoted
    literal equal to the real hf.exe path, no subexpression, no variable."""
    import hf_access_dialog
    root = tmp_path / folder
    exe = root / "venv312" / "Scripts" / "hf.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    monkeypatch.setattr(hf_access_dialog, "BASE_DIR", str(root))
    dlg = HfAccessDialog(True, gate=False, initial=AccessResult(AccessState.NO_TOKEN))
    try:
        shown = dlg.command_view.toPlainText()
        dlg.copy_btn.click()
        clip = QGuiApplication.clipboard().text()
        assert clip == shown == "& '" + str(exe).replace("'", "''") + "' auth login"
        assert FAKE_HF_TOKEN not in clip and "--token" not in clip
        parsed = _ps_parse(clip)
        assert parsed["errors"] == 0 and parsed["statements"] == 1
        assert parsed["op"] == "Ampersand" and parsed["firstType"] == "StringConstantExpressionAst"
        assert parsed["quote"] == "SingleQuoted" and parsed["value"] == str(exe)
        assert parsed["rest"] == ["auth", "login"] and parsed["subexpr"] == 0
    finally:
        dlg.deleteLater()


def test_dialog_command_with_a_double_quote_in_the_path_stays_literal(qapp, monkeypatch):
    """`"` can't be in a real Windows folder name; the builder is still
    checked with a synthetic path (isfile patched) so a future change to
    double quotes is caught at the UI level too."""
    import hf_access_dialog
    fake_root = 'C:\\Q"A $(Stop-Computer) `x\' "y"'
    monkeypatch.setattr(hf_access_dialog, "BASE_DIR", fake_root)
    monkeypatch.setattr(hf_access_dialog.os.path, "isfile", lambda p: True)
    dlg = HfAccessDialog(True, gate=False, initial=AccessResult(AccessState.NO_TOKEN))
    try:
        dlg.copy_btn.click()
        clip = QGuiApplication.clipboard().text()
        exe = os.path.join(fake_root, "venv312", "Scripts", "hf.exe")
        assert clip == dlg.command_view.toPlainText()
        parsed = _ps_parse(clip)
        assert parsed["errors"] == 0 and parsed["quote"] == "SingleQuoted"
        assert parsed["value"] == exe and parsed["subexpr"] == 0
    finally:
        dlg.deleteLater()
