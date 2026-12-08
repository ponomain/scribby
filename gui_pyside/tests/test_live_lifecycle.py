# coding: utf-8
"""Live mode thread/worker lifecycle in TaskTab -- regression tests for the
"QThread: Destroyed while thread is still running" crash on Stop (the
reference to a still-running LiveTranscribeWorker was dropped right after
.stop(), so Python destroyed the QThread under it), plus the related
symptoms of the same ownership bug: a second Stop click starting a fresh,
unstoppable capture; a finished live session starting a batch run on top of
one already in flight; a second "Generate summary" click starting a second
LLM; and a microphone error mid-recording (both the TaskTab side, here, and
LiveCaptureWorker's own side, in test_live_workers.py).

Most tests use fake workers (plain Python objects with recorded signal
slots, no real thread) so "the reference is still held" can be asserted
directly instead of observed as a process crash; one test drives the real
QThreads end-to-end with a fake engine script and a fake microphone. Same
main_window/no_live_workers fixtures as the rest of this package
(conftest.py)."""
import os
import sys
import time

import numpy as np
import pytest
from PySide6.QtCore import QEventLoop, QTimer

import task_tab
import workers


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


class _Sig:
    def __init__(self):
        self.slots = []

    def connect(self, slot):
        self.slots.append(slot)

    def emit(self, *args):
        for slot in list(self.slots):
            slot(*args)


class FakeLiveTranscribeWorker:
    instances = []

    def __init__(self, args, parent=None, offline=False):
        self.args = args
        self.partial_result = _Sig()
        self.download_event = _Sig()  # (event, kind, size_mb), see workers.parse_download_line
        self.finished_with_code = _Sig()
        self.finished = _Sig()
        self.running = False
        self.stop_calls = 0
        self.submitted = []
        FakeLiveTranscribeWorker.instances.append(self)

    def start(self):
        self.running = True

    def stop(self):
        self.stop_calls += 1

    def isRunning(self):
        return self.running

    def wait(self, *args):
        return True

    def submit_window(self, index, wav_path):
        self.submitted.append((index, wav_path))

    def finish(self):
        """What the real QThread does once run() returns: finished fires."""
        self.running = False
        self.finished.emit()


class FakeLiveCaptureWorker:
    instances = []

    def __init__(self, session_wav_path, microphone_factory=None, parent=None):
        self.session_wav_path = session_wav_path
        self.window_ready = _Sig()
        self.session_finished = _Sig()
        self.capture_error = _Sig()
        self.finished = _Sig()
        self.frames_captured = 0
        self.running = False
        self.stop_calls = 0
        FakeLiveCaptureWorker.instances.append(self)

    def start(self):
        self.running = True

    def stop(self):
        self.stop_calls += 1

    def isRunning(self):
        return self.running

    def wait(self, *args):
        return True

    def finish(self, emit_session=True):
        """Mirrors LiveCaptureWorker.run()'s tail: session_finished (only if
        a WAV was assembled), then the QThread's own finished."""
        self.running = False
        if emit_session:
            self.session_finished.emit(self.session_wav_path)
        self.finished.emit()


@pytest.fixture
def live_tt(main_window, monkeypatch, tmp_path):
    """TaskTab with fake live workers, consent already given, recordings in
    a tmp dir, and batch finalization recorded instead of spawning the
    engine. Returns (tt, started) -- `started` lists the audio_path of
    every _start_transcription_worker() call."""
    FakeLiveTranscribeWorker.instances = []
    FakeLiveCaptureWorker.instances = []
    monkeypatch.setattr(task_tab, "LiveTranscribeWorker", FakeLiveTranscribeWorker)
    monkeypatch.setattr(task_tab, "LiveCaptureWorker", FakeLiveCaptureWorker)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    tt = main_window.task_tab
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    started = []
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: started.append(tt.audio_path))
    tt._on_open_live_window()
    yield tt, started
    # Leave nothing "running" behind for the main_window fixture's closeEvent.
    for w in FakeLiveTranscribeWorker.instances + FakeLiveCaptureWorker.instances:
        w.running = False


def _click_start_stop(tt):
    tt._live_window.live_panel.start_stop_btn.click()


# ---------------------------------------------------------------- reference ownership

def test_stop_keeps_live_worker_references_until_their_threads_finish(live_tt):
    tt, _started = live_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]

    _click_start_stop(tt)  # Stop

    assert tw.stop_calls == 1 and cw.stop_calls == 1
    # Dropping either reference here is exactly what destroyed the real
    # QThread while it was still running.
    assert tt._live_transcribe_worker is tw
    assert tt._live_capture_worker is cw

    tw.finish()
    assert tt._live_transcribe_worker is None
    cw.finish()
    assert tt._live_capture_worker is None


def test_session_finished_does_not_release_capture_worker_before_its_thread_finishes(live_tt):
    tt, started = live_tt
    _click_start_stop(tt)
    cw = FakeLiveCaptureWorker.instances[0]
    _click_start_stop(tt)

    cw.session_finished.emit(cw.session_wav_path)

    assert started == [cw.session_wav_path]
    assert tt._live_capture_worker is cw
    cw.finished.emit()
    assert tt._live_capture_worker is None


# ---------------------------------------------------------------- double Stop

def test_second_stop_click_while_stopping_does_not_start_a_new_recording(live_tt):
    tt, _started = live_tt
    btn = tt._live_window.live_panel.start_stop_btn
    _click_start_stop(tt)
    _click_start_stop(tt)  # Stop
    assert btn.isEnabled() is False

    _click_start_stop(tt)  # the "double click" -- must be a no-op

    assert len(FakeLiveCaptureWorker.instances) == 1
    assert len(FakeLiveTranscribeWorker.instances) == 1

    FakeLiveTranscribeWorker.instances[0].finish()
    FakeLiveCaptureWorker.instances[0].finish()
    assert btn.isEnabled() is True
    assert tt._live_window.live_panel._recording is False


def test_stop_handler_is_idempotent_and_finalizes_once(live_tt):
    tt, started = live_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]

    tt._on_stop_live_clicked()
    tt._on_stop_live_clicked()

    assert tw.stop_calls == 1
    assert cw.stop_calls == 1
    tw.finish()
    cw.finish()
    assert started == [cw.session_wav_path]


def test_start_is_ignored_while_previous_session_threads_are_still_alive(live_tt):
    tt, _started = live_tt
    _click_start_stop(tt)
    tt._on_stop_live_clicked()

    tt._on_start_live_clicked()

    assert len(FakeLiveCaptureWorker.instances) == 1


# ---------------------------------------------------------------- busy batch worker

class _BusyWorker:
    def isRunning(self):
        return True

    def stop(self):
        pass


def test_live_session_finished_while_batch_is_running_queues_instead_of_starting(live_tt, tmp_path):
    tt, started = live_tt
    wav = str(tmp_path / "live_recording_2026-01-01_10-00-00.wav")
    open(wav, "wb").close()
    tt.audio_path = r"C:\fake\other.wav"
    tt._worker = _BusyWorker()
    try:
        tt._on_live_session_finished(wav)

        assert started == []
        assert tt.audio_path == r"C:\fake\other.wav"
        assert [q.path for q in tt._batch_queue] == [wav]
        assert tt.queue_card.isVisibleTo(tt) is True
    finally:
        tt._worker = None


def test_live_session_finished_while_summary_is_running_queues_too(live_tt, tmp_path):
    tt, started = live_tt
    wav = str(tmp_path / "live_recording_2026-01-01_10-00-00.wav")
    open(wav, "wb").close()
    tt.audio_path = r"C:\fake\other.wav"
    tt._summarize_worker = _BusyWorker()
    try:
        tt._on_live_session_finished(wav)
        assert started == []
        assert [q.path for q in tt._batch_queue] == [wav]
    finally:
        tt._summarize_worker = None


def test_queued_live_recording_starts_once_the_current_run_ends(live_tt, monkeypatch, tmp_path):
    tt, _started = live_tt
    wav = str(tmp_path / "live_recording_2026-01-01_10-00-00.wav")
    open(wav, "wb").close()
    tt.audio_path = r"C:\fake\other.wav"
    tt._worker = _BusyWorker()
    tt._on_live_session_finished(wav)
    runs = []
    monkeypatch.setattr(tt, "_on_run_clicked", lambda: runs.append(tt.audio_path))

    tt._worker = None
    tt._maybe_advance_queue()

    assert runs == [wav]


# ---------------------------------------------------------------- live summary re-entry

class FakeSummarizeWorker:
    instances = []

    def __init__(self, rows, model_key, output_path, system, parent=None, **kwargs):
        self.rows = rows
        self.progress = _Sig()
        self.finished_ok = _Sig()
        self.finished_error = _Sig()
        self.cancelled = _Sig()
        self.finished = _Sig()
        self.running = False
        FakeSummarizeWorker.instances.append(self)

    def start(self):
        self.running = True

    def isRunning(self):
        return self.running

    def stop(self):
        pass

    def wait(self, *args):
        return True


def test_generate_summary_twice_while_running_starts_only_one_llm(live_tt, monkeypatch):
    tt, _started = live_tt
    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    tt._live_window.set_live_text("Some transcribed words.")

    tt._live_window.summaryRequested.emit()
    tt._live_window.summaryRequested.emit()

    assert len(FakeSummarizeWorker.instances) == 1
    FakeSummarizeWorker.instances[0].running = False


def test_summary_button_disabled_while_live_summary_runs(live_tt, monkeypatch):
    tt, _started = live_tt
    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    win = tt._live_window
    win.set_live_text("Some transcribed words.")

    win.summary_btn.click()
    assert win.summary_btn.isEnabled() is False
    # More live text arriving mid-summary must not re-enable it.
    win.set_live_text("Some transcribed words. And more.")
    assert win.summary_btn.isEnabled() is False

    worker = FakeSummarizeWorker.instances[0]
    worker.finished_ok.emit("A summary.")
    assert win.summary_btn.isEnabled() is True
    worker.running = False


def test_live_summary_worker_reference_held_until_thread_finished(live_tt, monkeypatch):
    tt, _started = live_tt
    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    tt._live_window.set_live_text("Some transcribed words.")
    tt._on_live_summary_requested()
    worker = FakeSummarizeWorker.instances[0]

    worker.finished_ok.emit("A summary.")
    assert tt._live_summarize_worker is worker
    worker.running = False
    worker.finished.emit()
    assert tt._live_summarize_worker is None


# ---------------------------------------------------------------- microphone error (TaskTab side)

def test_microphone_error_with_audio_stops_cleanly_and_transcribes_what_was_recorded(live_tt, monkeypatch):
    tt, started = live_tt
    shown = []
    monkeypatch.setattr(task_tab.QMessageBox, "warning", lambda *a, **k: shown.append(a))
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]
    cw.frames_captured = 16000

    cw.capture_error.emit("other", "device unplugged", "RuntimeError")

    assert tw.stop_calls == 1
    assert tt._live_transcribe_worker is tw
    assert tt._live_capture_worker is cw
    assert len(shown) == 1
    assert "device unplugged" in shown[0][2]
    assert "will be transcribed" in shown[0][2]
    assert "device unplugged" in tt.status_label.text()

    cw.finish(emit_session=True)
    tw.finish()
    assert started == [cw.session_wav_path]
    assert tt._live_capture_worker is None and tt._live_transcribe_worker is None
    assert tt._live_window.live_panel.start_stop_btn.isEnabled() is True


def test_microphone_error_with_nothing_recorded_resets_to_idle(live_tt, monkeypatch):
    tt, started = live_tt
    shown = []
    monkeypatch.setattr(task_tab.QMessageBox, "warning", lambda *a, **k: shown.append(a))
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]

    cw.capture_error.emit("other", "no microphone", "RuntimeError")
    cw.finish(emit_session=False)
    tw.finish()

    assert started == []
    assert "No audio was recorded" in shown[0][2]
    assert tt._live_window.live_panel._recording is False
    assert tt._live_window.live_panel.start_stop_btn.isEnabled() is True


# ---------------------------------------------------------------- real QThreads end to end

_FAKE_LIVE_ENGINE = r"""
import json
import sys

print("Live session ready.", flush=True)
for line in sys.stdin:
    cmd = json.loads(line)
    print("[LIVE]" + json.dumps({"index": cmd["index"], "text": "hello", "words": []}), flush=True)
"""


class _SlowRecorder:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def record(self, numframes):
        time.sleep(0.05)
        return np.full((numframes, 1), 0.1, dtype=np.float32)


class _SlowMic:
    def recorder(self, samplerate=16000, channels=1):
        return _SlowRecorder()


def test_live_stop_with_real_threads_releases_workers_without_crashing(main_window, monkeypatch, tmp_path):
    """Before the fix this took the whole process down ("QThread: Destroyed
    while thread is still running", exit code 127) rather than failing an
    assertion."""
    engine = tmp_path / "fake_live_engine.py"
    engine.write_text(_FAKE_LIVE_ENGINE, encoding="utf-8")
    monkeypatch.setattr(task_tab, "build_live_session_args", lambda *a: [sys.executable, str(engine)])
    real_capture = workers.LiveCaptureWorker
    monkeypatch.setattr(task_tab, "LiveCaptureWorker",
                        lambda path, **kw: real_capture(path, microphone_factory=_SlowMic))
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    tt = main_window.task_tab
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    started = []
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: started.append(tt.audio_path))
    tt._on_open_live_window()

    _click_start_stop(tt)
    pump(1.0)
    _click_start_stop(tt)
    _click_start_stop(tt)  # double click while stopping

    deadline = time.time() + 15
    while (tt._live_transcribe_worker is not None or tt._live_capture_worker is not None) \
            and time.time() < deadline:
        pump(0.1)

    assert tt._live_transcribe_worker is None
    assert tt._live_capture_worker is None
    assert len(started) == 1
    assert os.path.isfile(started[0])


# ---------------------------------------------------------------- defect H: Stop vs a queued live recording

def test_stopping_the_batch_keeps_a_queued_live_recording_and_makes_it_current(live_tt, tmp_path):
    """Regression (defect H): Stop cleared the whole queue, including a Live
    recording queued by _on_live_session_finished while the batch was busy
    -- the one-off recording was then lost to the next startup sweep.
    Chosen behavior: user-picked queued files are still dropped (they're
    still on disk), the live recording is kept and becomes the current file
    once the stopped run has ended -- not started automatically, Stop means
    stop -- with a status line saying so."""
    tt, started = live_tt
    live_dir = tmp_path / "live_recordings"
    live_dir.mkdir(exist_ok=True)
    wav = str(live_dir / "live_recording_2026-01-01_10-00-00.wav")
    open(wav, "wb").close()
    user_file = str(tmp_path / "other_queued.wav")
    open(user_file, "wb").close()
    tt.audio_path = str(tmp_path / "running.wav")
    tt._worker = _BusyWorker()
    tt._batch_queue.append(task_tab.QueuedFile(user_file, dict(tt.settings_tab.collect())))
    tt._on_live_session_finished(wav)

    tt._on_run_clicked()  # Stop

    assert [q.path for q in tt._batch_queue] == [wav]
    tt._start_time = None
    tt._on_finished(1)  # the terminated run reports back

    assert started == [], "Stop must not auto-start the kept recording"
    assert tt.audio_path == wav
    assert os.path.isfile(wav)
    assert tt._batch_queue == []
    assert "live recording" in tt.status_label.text().lower()


# ---------------------------------------------------------------- defect I: Stop right after Start

def test_nothing_captured_starts_no_transcription_and_returns_to_idle(live_tt):
    tt, started = live_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]
    _click_start_stop(tt)  # Stop before a single block was captured

    cw.frames_captured = 0
    cw.finish(emit_session=False)  # what the fixed LiveCaptureWorker does
    tw.finish()

    assert started == []
    assert tt._live_window.live_panel._recording is False
    assert tt._live_window.live_panel.start_stop_btn.isEnabled() is True
    assert "nothing was recorded" in tt.status_label.text().lower()
