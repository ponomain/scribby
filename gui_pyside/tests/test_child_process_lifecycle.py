# coding: utf-8
"""Child processes must not outlive the app (SYSTEM-BOUNDARY.md section 2a,
batch 4, 2026-11-05).

1. Closing the app ends every child the workers own: system scan and
   security check used to run through subprocess.run() with no handle, so
   os._exit() at the deferred-close cap left them running as orphans.
2. On Windows each child sits in its own kill-on-close Job Object, so it
   dies with the GUI process even when the GUI crashes or is killed.
3. Stopping a child ends its whole tree. Popen.terminate() on the venv
   launcher stub alone left the interpreter's own children running.

Real child processes, but only harmless `sleep` scripts under this test
run's own interpreter (sys.executable, i.e. venv_gui), never the engine.
Each test holds an OS handle to every process it starts (so a PID can't be
reused under it) and kills whatever is still alive at teardown."""
import ctypes
import os
import subprocess
import sys
import threading
import time

import pytest
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMessageBox

import security_tab
import workers

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Job Objects are Windows-only")

# A child that starts a grandchild, records every PID of its tree in the
# file named by argv[1], then sleeps. Under a venv, sys.executable is the
# launcher stub, so the tree is: stub -> interpreter -> grandchild stub ->
# grandchild interpreter.
_TREE_SCRIPT = r'''
import os, subprocess, sys, time
g = subprocess.Popen(
    [sys.executable, "-c", "import os, time; print(os.getpid(), flush=True); time.sleep(60)"],
    stdout=subprocess.PIPE, text=True)
g_interpreter = g.stdout.readline().strip()
with open(sys.argv[1] + ".tmp", "w") as f:
    f.write(f"{os.getpid()} {g.pid} {g_interpreter}")
os.replace(sys.argv[1] + ".tmp", sys.argv[1])
time.sleep(60)
'''

# Stands in for the GUI process: spawns the tree through workers._spawn_child
# (as every worker does), records its own PID, then sleeps until killed.
_FAKE_GUI_SCRIPT = r'''
import os, subprocess, sys, time
sys.path[:0] = [sys.argv[1], os.path.dirname(sys.argv[1])]
import workers
child = workers._spawn_child(
    [sys.executable, sys.argv[2], sys.argv[3]],
    creationflags=subprocess.CREATE_NO_WINDOW)
with open(sys.argv[4] + ".tmp", "w") as f:
    f.write(f"{os.getpid()} {child.pid}")
os.replace(sys.argv[4] + ".tmp", sys.argv[4])
time.sleep(60)
'''

_SYNCHRONIZE = 0x00100000
_PROCESS_TERMINATE = 0x0001
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_WAIT_TIMEOUT = 0x102


class _Watched:
    """OS handles to processes a test started: alive() checks without a PID
    lookup, kill_all() cleans up whatever is left."""

    def __init__(self):
        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k32.OpenProcess.restype = ctypes.c_void_p
        self._k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        self._k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        self._k32.WaitForSingleObject.restype = ctypes.c_uint32
        self._k32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        self._k32.CloseHandle.argtypes = [ctypes.c_void_p]
        self.handles = {}

    def add(self, *pids):
        for pid in pids:
            handle = self._k32.OpenProcess(
                _SYNCHRONIZE | _PROCESS_TERMINATE | _PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            assert handle, f"process {pid} was already gone before the test could watch it"
            self.handles[int(pid)] = handle

    def alive(self, pid):
        return self._k32.WaitForSingleObject(self.handles[pid], 0) == _WAIT_TIMEOUT

    def wait_all_dead(self, timeout):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not any(self.alive(pid) for pid in self.handles):
                return []
            time.sleep(0.1)
        return [pid for pid in self.handles if self.alive(pid)]

    def kill_all(self):
        for handle in self.handles.values():
            self._k32.TerminateProcess(handle, 1)
            self._k32.CloseHandle(handle)
        self.handles.clear()


@pytest.fixture
def watched():
    w = _Watched()
    yield w
    w.kill_all()


@pytest.fixture
def tree_script(tmp_path):
    script = tmp_path / "tree.py"
    script.write_text(_TREE_SCRIPT, encoding="utf-8")
    return str(script)


def _read_pids(path, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                return [int(x) for x in f.read().split()]
        time.sleep(0.05)
    raise AssertionError(f"{path} never appeared -- the child did not start")


# ---------------------------------------------------------------- 1. app close ends scan / security check

@windows_only
def test_app_close_ends_a_running_scan_or_check_child_tree_and_reports_no_result(qapp, tree_script, tmp_path, watched):
    pid_file = str(tmp_path / "pids.txt")
    outcome = {}
    runner = threading.Thread(
        target=lambda: outcome.setdefault("result", workers._run_json_script(
            [sys.executable, tree_script, pid_file], timeout=60)),
        daemon=True)
    runner.start()
    interpreter, g_stub, g_interpreter = _read_pids(pid_file)
    (stub,) = [p.pid for p in workers.live_child_processes()
               if p.args == [sys.executable, tree_script, pid_file]]
    watched.add(stub, interpreter, g_stub, g_interpreter)

    assert workers.terminate_child_processes() >= 1

    runner.join(10)
    assert not runner.is_alive(), "the scan/check call must return once its child is ended"
    assert outcome["result"] is None, "a run ended at app close must not produce a (saved) result"
    assert watched.wait_all_dead(5) == [], "the whole child tree must be gone"
    assert workers.live_child_processes() == []


def test_scan_and_check_workers_report_nothing_for_a_run_ended_at_close(qapp, monkeypatch):
    monkeypatch.setattr(workers, "_run_json_script", lambda args, timeout: None)
    results = []
    for worker in (workers.SystemScanWorker(), workers.SecurityCheckWorker("C:\\out")):
        worker.done.connect(results.append)
        worker.run()  # synchronously
    assert results == []


def test_a_normal_scan_run_releases_its_child(qapp):
    result = workers._run_json_script([sys.executable, "-c", "print('{\"ok\": 1}')"], timeout=30)
    assert result == {"ok": 1}
    assert workers.live_child_processes() == []


# ---------------------------------------------------------------- 3. Stop ends the whole tree

@windows_only
def test_stopping_the_engine_ends_its_whole_process_tree(qapp, tree_script, tmp_path, watched):
    pid_file = str(tmp_path / "pids.txt")
    worker = workers.TranscribeWorker([sys.executable, tree_script, pid_file])
    worker.start()
    try:
        interpreter, g_stub, g_interpreter = _read_pids(pid_file)
        watched.add(worker.process.pid, interpreter, g_stub, g_interpreter)

        worker.stop()

        assert worker.wait(10000)
        assert watched.wait_all_dead(5) == [], \
            "terminating only the launcher stub leaves the interpreter's own children running"
    finally:
        worker.stop()
        worker.wait(10000)
    assert workers.live_child_processes() == []


# ---------------------------------------------------------------- 2. kill-on-close job object

@windows_only
def test_children_die_with_a_killed_gui_process(tree_script, tmp_path, watched):
    """The crash case: the process holding the job handle is killed outright
    (no closeEvent, no cleanup code). Uses CREATE_NO_WINDOW like every real
    spawn, to show the job doesn't interfere with the existing flags."""
    fake_gui = tmp_path / "fake_gui.py"
    fake_gui.write_text(_FAKE_GUI_SCRIPT, encoding="utf-8")
    gui_dir = os.path.dirname(os.path.abspath(workers.__file__))
    child_pids = str(tmp_path / "child_pids.txt")
    gui_pids = str(tmp_path / "gui_pids.txt")
    gui = subprocess.Popen(
        [sys.executable, str(fake_gui), gui_dir, tree_script, child_pids, gui_pids],
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        gui_interpreter, child_stub = _read_pids(gui_pids, timeout=30)
        interpreter, g_stub, g_interpreter = _read_pids(child_pids)
        watched.add(gui.pid, gui_interpreter, child_stub, interpreter, g_stub, g_interpreter)
        time.sleep(0.3)
        assert all(watched.alive(p) for p in (child_stub, interpreter, g_stub, g_interpreter))

        # Kill the interpreter that holds the job handle -- a crash.
        watched._k32.TerminateProcess(watched.handles[gui_interpreter], 1)

        assert watched.wait_all_dead(10) == [], "children outlived the killed GUI process"
    finally:
        gui.kill()
        gui.wait(10)


def test_job_failure_is_fail_open(monkeypatch, caplog):
    class _BrokenKernel32:
        def CreateJobObjectW(self, *args):
            return None  # API failure

        def CloseHandle(self, handle):
            return 1

    monkeypatch.setattr(workers, "_kernel32", lambda: _BrokenKernel32())
    with caplog.at_level("WARNING", logger=workers.logger.name):
        assert workers._create_kill_on_close_job(os.getpid()) is None
    assert "kill-on-close job" in caplog.text

    process = workers._spawn_child(
        [sys.executable, "-c", "print('still runs')"], stdout=subprocess.PIPE, text=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        out, _ = process.communicate(timeout=30)
    finally:
        workers._release_child(process)
    assert out.strip() == "still runs"


def test_no_job_for_a_fake_process_or_off_windows(monkeypatch, caplog):
    with caplog.at_level("WARNING", logger=workers.logger.name):
        assert workers._create_kill_on_close_job(None) is None  # a test double's pid
        monkeypatch.setattr(sys, "platform", "linux")
        assert workers._kernel32() is None
        assert workers._create_kill_on_close_job(os.getpid()) is None
    assert caplog.text == ""


# ---------------------------------------------------------------- the pip fix is deliberately left alone

def test_app_close_does_not_end_a_pip_fix(qapp):
    """security_tab.FixWorker: killing pip mid-install can break venv312
    (see its docstring), so app close must leave it running."""
    worker = security_tab.FixWorker(
        [sys.executable, "-c", "import time; time.sleep(1.5); print('fix done')"])
    results = []
    worker.done.connect(lambda code, output: results.append((code, output)))
    worker.start()
    try:
        time.sleep(0.5)
        workers.terminate_child_processes()
        assert worker.wait(15000)
    finally:
        worker.wait(15000)
    from PySide6.QtCore import QCoreApplication
    QCoreApplication.processEvents()
    assert results and results[0][0] == 0 and "fix done" in results[0][1]


# ---------------------------------------------------------------- MainWindow close paths

def test_forced_exit_ends_children_before_exiting(main_window, monkeypatch):
    calls = []
    monkeypatch.setattr(workers, "terminate_child_processes", lambda *a, **k: calls.append("terminate"))
    monkeypatch.setattr(os, "_exit", lambda code: calls.append(("exit", code)))
    main_window._force_exit()
    assert calls == ["terminate", ("exit", 0)]


def test_forced_exit_and_close_still_proceed_if_ending_children_fails(main_window, monkeypatch):
    calls = []

    def broken(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(workers, "terminate_child_processes", broken)
    monkeypatch.setattr(os, "_exit", lambda code: calls.append(("exit", code)))
    main_window._force_exit()
    assert calls == [("exit", 0)]

    event = QCloseEvent()
    main_window.closeEvent(event)
    assert event.isAccepted()


class _FakeRunningWorker:
    def isRunning(self):
        return True

    def stop(self):
        pass


def test_normal_close_ends_children(main_window, monkeypatch):
    calls = []
    monkeypatch.setattr(workers, "terminate_child_processes", lambda *a, **k: calls.append(1))
    event = QCloseEvent()
    main_window.closeEvent(event)
    assert event.isAccepted()
    assert calls == [1]


def test_declining_the_close_prompt_ends_nothing(main_window, monkeypatch):
    calls = []
    monkeypatch.setattr(workers, "terminate_child_processes", lambda *a, **k: calls.append(1))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    main_window.task_tab._worker = _FakeRunningWorker()
    try:
        event = QCloseEvent()
        main_window.closeEvent(event)
        assert not event.isAccepted()
        assert calls == []
    finally:
        main_window.task_tab._worker = None
