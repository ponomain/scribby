# coding: utf-8
"""Closing the main window during an active Live recording
(a suspected, then verified, gap in child-process cleanup, 2026-11-05).

closeEvent() stops LiveCaptureWorker and waits for it. The capture thread
then closes the WAV and emits session_finished, which reaches the GUI
thread as a QUEUED call -- i.e. only after closeEvent() has already decided
to close. TaskTab._on_live_session_finished() then started a fresh batch
transcription (a new QThread plus an engine child process) in an app that
was in the middle of shutting down.

Real QThreads end to end, like test_live_lifecycle.py's real-thread test:
the real LiveCaptureWorker with a fake microphone (never a real device), a
fake engine script instead of transcribe_with_speakers.py, and
_start_transcription_worker() recorded instead of spawning anything."""
import sys
import time

import numpy as np
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QCloseEvent

import task_tab
import workers

_FAKE_LIVE_ENGINE = r"""
import json
import sys

print("Live session ready.", flush=True)
for line in sys.stdin:
    cmd = json.loads(line)
    print("[LIVE]" + json.dumps({"index": cmd["index"], "text": "hello", "words": []}), flush=True)
"""


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


class _FakeRecorder:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def record(self, numframes):
        time.sleep(0.05)
        return np.full((numframes, 1), 0.1, dtype=np.float32)


class _FakeMic:
    def recorder(self, samplerate=16000, channels=1):
        return _FakeRecorder()


def test_closing_during_a_live_recording_does_not_start_a_batch_run_afterwards(main_window, monkeypatch, tmp_path):
    engine = tmp_path / "fake_live_engine.py"
    engine.write_text(_FAKE_LIVE_ENGINE, encoding="utf-8")
    monkeypatch.setattr(task_tab, "build_live_session_args", lambda *a: [sys.executable, str(engine)])
    real_capture = workers.LiveCaptureWorker
    monkeypatch.setattr(task_tab, "LiveCaptureWorker",
                        lambda path, **kw: real_capture(path, microphone_factory=_FakeMic))
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    win = main_window
    tt = win.task_tab
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    started = []
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: started.append(tt.audio_path))
    win._quit_application = lambda: None
    tt._on_open_live_window()
    tt._live_window.live_panel.start_stop_btn.click()  # Start recording
    pump(1.0)
    capture = tt._live_capture_worker
    live_engine = tt._live_transcribe_worker
    assert capture is not None and capture.isRunning()

    event = QCloseEvent()
    win.closeEvent(event)
    assert event.isAccepted(), "nothing uninterruptible is running, the close must go through"
    assert capture.frames_captured > 0, "the fake microphone must have produced audio"

    # Deliver whatever the stopped threads queued for the GUI thread.
    deadline = time.time() + 5
    while (tt._live_transcribe_worker is not None or tt._live_capture_worker is not None) \
            and time.time() < deadline:
        pump(0.1)
    pump(0.3)

    assert started == [], "a batch transcription was started after the window close was accepted"
    assert not capture.isRunning() and not live_engine.isRunning()


def test_a_session_finished_already_queued_before_the_close_starts_nothing(main_window, monkeypatch, tmp_path):
    """The corner disconnect() can't cover: Stop was clicked (or the
    microphone failed) a moment before the close, so session_finished was
    already POSTED to the GUI thread when closeEvent() ran -- PySide6 still
    delivers a queued call after disconnect(). TaskTab must know the app is
    closing and neither start nor queue a batch run."""
    engine = tmp_path / "fake_live_engine.py"
    engine.write_text(_FAKE_LIVE_ENGINE, encoding="utf-8")
    monkeypatch.setattr(task_tab, "build_live_session_args", lambda *a: [sys.executable, str(engine)])
    real_capture = workers.LiveCaptureWorker
    monkeypatch.setattr(task_tab, "LiveCaptureWorker",
                        lambda path, **kw: real_capture(path, microphone_factory=_FakeMic))
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    win = main_window
    tt = win.task_tab
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    started = []
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: started.append(tt.audio_path))
    win._quit_application = lambda: None
    tt._on_open_live_window()
    tt._live_window.live_panel.start_stop_btn.click()  # Start recording
    pump(1.0)
    capture = tt._live_capture_worker
    live_engine = tt._live_transcribe_worker
    assert capture is not None and capture.isRunning()

    tt._on_stop_live_clicked()
    # The capture thread finishes and posts session_finished, but the GUI
    # thread hasn't processed it yet (no event pumping here).
    assert capture.wait(5000)
    assert capture.frames_captured > 0

    event = QCloseEvent()
    win.closeEvent(event)
    assert event.isAccepted()

    deadline = time.time() + 5
    while (tt._live_transcribe_worker is not None or tt._live_capture_worker is not None) \
            and time.time() < deadline:
        pump(0.1)
    pump(0.3)

    assert started == [], "the already-queued session_finished started a batch run after the close"
    assert [q.path for q in tt._batch_queue] == [], "nor may it queue one"
    assert not live_engine.isRunning()


def test_declining_the_close_does_not_mark_the_task_tab_as_closing(main_window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    class _Running:
        def isRunning(self):
            return True

        def stop(self):
            pass

    tt = main_window.task_tab
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    tt._worker = _Running()
    try:
        event = QCloseEvent()
        main_window.closeEvent(event)
        assert not event.isAccepted()
        assert tt.app_closing is False
    finally:
        tt._worker = None
