# coding: utf-8
"""Helpers shared by several GUI test files (imported by name: pytest puts this
directory on sys.path)."""
import os
import subprocess
import time

import pytest
from PySide6.QtCore import QEventLoop, QMimeData, QPointF, Qt, QTimer, QTranslator, QUrl
from PySide6.QtGui import QDropEvent, QTextDocument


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


def rendered_summary(label):
    """The document a summary QLabel shows."""
    doc = QTextDocument()
    if label.textFormat() == Qt.TextFormat.RichText:
        doc.setHtml(label.text())
    else:
        doc.setPlainText(label.text())
    return doc


def iter_blocks(doc):
    block = doc.begin()
    while block.isValid():
        yield block
        block = block.next()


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


def clickable_frame(tok):
    """A ClickableFrame styled like the Live/Settings header buttons."""
    from PySide6.QtWidgets import QHBoxLayout, QLabel
    from widgets import ClickableFrame

    f = ClickableFrame()
    lay = QHBoxLayout(f)
    lay.setContentsMargins(13, 6, 13, 6)
    lay.addWidget(QLabel("Settings"))
    f.setStyleSheet(f"ClickableFrame {{ background: {tok['card2']}; border: 1px solid {tok['line2']}; border-radius: 6px; }}")
    f.set_focus_colors(tok["fg"], tok["card2"])
    f.setAccessibleName("Settings")
    return f


def show_done_card(tt, details=False):
    """The page as a successful run leaves it, without running one."""
    tt._append_log_line("Loading model...")
    tt._log_done = True
    tt._refresh_result_panel()
    tt.done_card.set_details_shown(details)


def assert_focus_cue(off, on, fg, underline=False, tol=12):
    """In the 4 px edge band, >= 1/3 of the pixels `on` changes over `off` must be `fg` (the rest:
    anti-aliasing, gap line), reaching all four edges (a ring) or exactly the bottom 2 rows (an underline)."""
    from PySide6.QtGui import QColor, QImage

    off = off.convertToFormat(QImage.Format.Format_ARGB32)
    on = on.convertToFormat(QImage.Format.Format_ARGB32)
    e = QColor(fg)
    want = (e.red(), e.green(), e.blue())
    w, h = on.width() - 1, on.height() - 1
    xs, ys, changed = [], [], 0
    for y in range(h + 1):
        for x in range(w + 1):
            p = on.pixel(x, y)
            if min(x, y, w - x, h - y) > 3 or p == off.pixel(x, y):
                continue
            changed += 1
            if all(abs(((p >> s) & 255) - c) <= tol for s, c in zip((16, 8, 0), want)):
                xs.append(x)
                ys.append(y)
    box = (min(xs), min(ys), max(xs), max(ys)) if xs else None
    assert 3 * len(xs) >= changed > 0, f"focus cue is not drawn in fg {fg}: {len(xs)} of {changed} px"
    if underline:
        assert box == (0, h - 1, w, h), f"no fg underline along the bottom edge: {box}"
    else:
        assert box[0] <= 1 and box[1] <= 1 and box[2] >= w - 1 and box[3] >= h - 1, (
            f"no fg ring around the {w + 1}x{h + 1} control: {box}")
