# coding: utf-8
"""Batch/scan/security workers keep their QThread referenced until the
thread's own QThread.finished -- not just until their result signal.

Same race class as the Live Stop fix (TaskTab._release_finished_thread):
a worker emits its result (finished_with_code / finished_ok / done ...)
from inside run(), so run() is still on the stack when the GUI thread
handles that signal. Dropping the last Python reference there destroys the
QThread under the still-running thread ("QThread: Destroyed while thread is
still running", the whole process aborts). The result handlers still
update the UI immediately and stop counting as busy; only the reference
lives on until QThread.finished.

Real QThread subclasses below (no subprocess, no engine): each emits its
result, then blocks on a gate -- holding exactly that window open so the
test can look at it. The test keeps its own strong reference while the
gate is closed, so an unfixed TaskTab fails an assertion instead of
aborting the whole pytest process."""
import gc
import threading
import time
import weakref

from PySide6.QtCore import QCoreApplication, QThread, Signal

import security_tab
import settings_tab
import task_tab


def _wait_until(condition, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        QCoreApplication.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return condition()


class _Gated(QThread):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.gate = threading.Event()

    def run(self):
        self.emit_result()
        self.gate.wait(10)

    def emit_result(self):
        raise NotImplementedError

    def stop(self):
        pass


class GatedTranscribeWorker(_Gated):
    line_received = Signal(str)
    finished_with_code = Signal(int)
    instances = []

    def __init__(self, args, parent=None):
        super().__init__(parent)
        GatedTranscribeWorker.instances.append(self)

    def emit_result(self):
        self.finished_with_code.emit(0)


class GatedSummarizeWorker(_Gated):
    progress = Signal(str, float)
    finished_ok = Signal(str)
    finished_error = Signal(str)
    cancelled = Signal()

    def __init__(self, rows, model_key, output_path, system, parent=None, **kwargs):
        super().__init__(parent)

    def emit_result(self):
        self.finished_ok.emit("a summary")


class GatedRedactionWorker(_Gated):
    finished_ok = Signal(str)
    finished_timeout = Signal()
    finished_error = Signal(str)

    def __init__(self, results, custom_patterns, output_path, parent=None, **kwargs):
        super().__init__(parent)
        self.output_path = output_path

    def emit_result(self):
        self.finished_ok.emit(self.output_path)


class GatedScanWorker(_Gated):
    done = Signal(dict)
    RESULT = {"cuda_available": False, "vram_gb": None, "ram_gb": 16.0, "cpu_count": 8}

    def emit_result(self):
        self.done.emit(dict(self.RESULT))


class GatedSecurityCheckWorker(_Gated):
    done = Signal(dict)

    def __init__(self, output_dir, offline=False, parent=None):
        super().__init__(parent)
        self.offline = bool(offline)

    def emit_result(self):
        self.done.emit({"findings": [], "outdated_count": 0, "offline": self.offline})


class GatedFixWorker(_Gated):
    done = Signal(int, str)

    def __init__(self, fix_command, parent=None):
        super().__init__(parent)

    def emit_result(self):
        self.done.emit(0, "ok")


def _open_gate_and_expect_release(ref):
    """Opens the gate, lets QThread.finished be delivered, then checks the
    owner dropped its reference -- the caller has already deleted its own,
    so the weakref dies only once nothing else keeps the thread alive."""
    worker = ref()
    worker.gate.set()
    assert worker.wait(5000)
    del worker

    def released():
        gc.collect()
        return ref() is None

    assert _wait_until(released), "reference must be released on QThread.finished, and only then"


def _audio(tmp_path, name="clip.wav"):
    p = tmp_path / name
    p.write_bytes(b"")
    return str(p)


# ---------------------------------------------------------------- TaskTab batch workers

def test_transcribe_worker_survives_its_result_signal_until_the_thread_ends(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "TranscribeWorker", GatedTranscribeWorker)
    tt.settings_tab.summary_switch.setChecked(False)
    tt._on_file_chosen(_audio(tmp_path))
    tt._start_transcription_worker()
    worker = tt._worker
    try:
        assert _wait_until(lambda: tt._worker is None), "finished_with_code was never handled"
        # The result arrived: the UI is no longer busy...
        assert not tt._is_busy()
        assert tt.run_btn.text() == tt.tr("▶  Start")
        # ...but the thread is still inside run() and must stay owned --
        # including by the deferred-close bookkeeping in main.py.
        assert worker.isRunning()
        assert worker in main_window._running_background_threads()
    finally:
        worker.gate.set()
    GatedTranscribeWorker.instances.clear()
    ref = weakref.ref(worker)
    del worker
    _open_gate_and_expect_release(ref)


def test_summarize_worker_survives_its_result_signal_until_the_thread_ends(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "SummarizeWorker", GatedSummarizeWorker)
    tt._on_file_chosen(_audio(tmp_path))
    tt._transcript_rows = [{"time": "", "speaker_idx": 0, "text": "hi"}]
    tt._start_summarization("vikhr1_5b")
    worker = tt._summarize_worker
    try:
        assert _wait_until(lambda: tt._summarize_worker is None), "finished_ok was never handled"
        assert tt._summary_state == "ready"
        assert not tt._is_busy()
        assert worker.isRunning()
        assert worker in main_window._running_background_threads()
    finally:
        worker.gate.set()
    ref = weakref.ref(worker)
    del worker
    _open_gate_and_expect_release(ref)


def test_redaction_worker_survives_its_result_signal_until_the_thread_ends(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "RedactionWorker", GatedRedactionWorker)
    monkeypatch.setattr(task_tab.transcript_export, "load_result_json",
                        lambda path: [{"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "hi"}])
    tt._on_file_chosen(_audio(tmp_path))
    tt._export_redacted()
    worker = tt._redaction_worker
    try:
        assert _wait_until(lambda: tt._redaction_worker is None), "finished_ok was never handled"
        assert tt.export_redacted_btn.isEnabled()
        assert worker.isRunning()
        assert worker in main_window._running_background_threads()
    finally:
        worker.gate.set()
    ref = weakref.ref(worker)
    del worker
    _open_gate_and_expect_release(ref)


def test_next_queued_file_can_start_while_the_previous_thread_is_still_finishing(main_window, monkeypatch, tmp_path):
    """Auto-advance starts the next TranscribeWorker from inside the
    previous one's result handler -- overwriting TaskTab._worker must not be
    what drops the previous, still-running thread."""
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "TranscribeWorker", GatedTranscribeWorker)
    tt.settings_tab.summary_switch.setChecked(False)
    tt._on_files_chosen([_audio(tmp_path, "a.wav"), _audio(tmp_path, "b.wav")])
    GatedTranscribeWorker.instances = []
    tt._start_transcription_worker()
    try:
        assert _wait_until(lambda: len(GatedTranscribeWorker.instances) == 2), "the queued file never started"
        first = GatedTranscribeWorker.instances[0]
        assert first.isRunning()
        assert first in main_window._running_background_threads()
    finally:
        for w in GatedTranscribeWorker.instances:
            w.gate.set()
    for w in GatedTranscribeWorker.instances:
        assert w.wait(5000)
    refs = [weakref.ref(w) for w in GatedTranscribeWorker.instances]
    del first, w
    GatedTranscribeWorker.instances = []

    def released():
        gc.collect()
        return all(r() is None for r in refs)

    assert _wait_until(released), "both threads must be released once each has finished"


# ---------------------------------------------------------------- settings / security tab workers

def test_system_scan_worker_survives_its_done_signal_until_the_thread_ends(main_window, monkeypatch):
    st = main_window.settings_tab
    monkeypatch.setattr(settings_tab, "SystemScanWorker", GatedScanWorker)
    st.start_system_scan()
    worker = st._workers[-1]
    try:
        assert _wait_until(lambda: st.hdr_system.link.isEnabled()), "done was never handled"
        assert st.system.get("cpu_count") == 8
        assert worker.isRunning()
        assert worker in st._workers
        assert worker in main_window._running_background_threads()
    finally:
        worker.gate.set()
    ref = weakref.ref(worker)
    del worker
    _open_gate_and_expect_release(ref)


def test_security_check_worker_survives_its_done_signal_until_the_thread_ends(main_window, monkeypatch):
    sec = main_window.security_tab
    monkeypatch.setattr(security_tab, "SecurityCheckWorker", GatedSecurityCheckWorker)
    sec.start_security_check()
    worker = sec._workers[-1]
    try:
        assert _wait_until(lambda: sec.hdr_security.link.isEnabled()), "done was never handled"
        assert worker.isRunning()
        assert worker in sec._workers
        assert worker in main_window._running_background_threads()
    finally:
        worker.gate.set()
    ref = weakref.ref(worker)
    del worker
    _open_gate_and_expect_release(ref)


def test_fix_worker_survives_its_done_signal_until_the_thread_ends(main_window, monkeypatch):
    sec = main_window.security_tab
    monkeypatch.setattr(security_tab, "FixWorker", GatedFixWorker)
    rechecks = []
    monkeypatch.setattr(sec, "start_security_check", lambda: rechecks.append(True))
    sec.confirm_and_fix({"fix_command": ["pip", "install", "x"], "explanation": ""})
    worker = sec._workers[-1]
    try:
        assert _wait_until(lambda: rechecks), "done was never handled"
        assert worker.isRunning()
        assert worker in sec._workers
    finally:
        worker.gate.set()
    ref = weakref.ref(worker)
    del worker
    _open_gate_and_expect_release(ref)
