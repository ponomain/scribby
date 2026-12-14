# coding: utf-8
"""Helpers shared by several GUI test files (imported by name: pytest puts this
directory on sys.path)."""
import os
import subprocess
import time

import pytest
from PySide6.QtCore import QEventLoop, QMimeData, QPointF, Qt, QTimer, QTranslator, QUrl
from PySide6.QtGui import QDropEvent


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def touch(path, age_seconds=0.0, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    mtime = time.time() - age_seconds
    os.utime(path, (mtime, mtime))
    return path


def junction(link, target):
    """mklink /J needs no privilege, unlike a symlink; skips if it fails anyway."""
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
    if made.returncode != 0 or not os.path.isdir(link):
        pytest.skip("could not create a junction here")


def finish_run(tt, path, code):
    tt.audio_path = str(path)
    tt._start_time = time.time()
    tt._on_finished(code)


def audio(tmp_path, name="clip.wav"):
    p = tmp_path / name
    p.write_bytes(b"")
    return str(p)


def drop_event(paths):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
    ev = QDropEvent(
        QPointF(10, 10), Qt.DropAction.CopyAction, mime,
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
    )
    # QDropEvent does not own its QMimeData: without this reference the mime
    # object is collected and dropEvent() crashes (seen as an access violation).
    ev._mime_data_keepalive = mime
    return ev


class FixedTranslator(QTranslator):
    """Returns `text` for every lookup in `context`."""

    def __init__(self, text, context="SummarizeErrors"):
        super().__init__()
        self.text = text
        self.context = context

    def translate(self, context, source, disambiguation=None, n=-1):
        return self.text if context == self.context else None

    def isEmpty(self):
        return False


class NullSignal:
    def connect(self, _slot):
        pass


class FakeTranscribeWorker:
    """Records construction/start of workers.TranscribeWorker. isRunning()
    follows start() because the main_window fixture's closeEvent calls it."""

    instances = []

    def __init__(self, args, parent=None, offline=False):
        self.args = args
        self.started = False
        self.stopped = False
        self.line_received = NullSignal()
        self.finished_with_code = NullSignal()
        self.finished = NullSignal()  # QThread.finished
        FakeTranscribeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started

    def stop(self):
        self.stopped = True


class FakeSummarizeWorker:
    """Records construction and start() of workers.SummarizeWorker; its
    signals are never emitted. stop() exists because the main_window
    fixture's closeEvent calls it on a fake left running."""

    instances = []

    def __init__(self, rows, model_key, output_path, system, parent=None, **kwargs):
        self.rows = rows
        self.model_key = model_key
        self.output_path = output_path
        self.system = system
        self.kwargs = kwargs
        self.started = False
        self.stopped = False
        self.progress = NullSignal()
        self.finished_ok = NullSignal()
        self.finished_error = NullSignal()
        self.cancelled = NullSignal()
        self.finished = NullSignal()  # QThread.finished
        FakeSummarizeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started

    def stop(self):
        self.stopped = True
