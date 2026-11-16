# coding: utf-8
"""TranscribeWorker.run() (workers.py) has no read/wait timeout of its own --
it blocks on `for line in self.process.stdout` and then `self.process.wait()`
for as long as the child process is alive. Explicitly called out for QA: "a
subprocess that hangs forever -- does the GUI have any timeout, or would it
hang the whole app?"

Answer verified here with a *real* child process and a *real* QThread (not
mocked): the child hanging does NOT hang the GUI -- TranscribeWorker runs on
its own QThread, so the Qt event loop (and everything else in the app) stays
responsive while it's blocked. The concrete, already-wired recovery path is
the Stop button -> TranscribeWorker.stop() -> process.terminate(); on Windows
that's TerminateProcess(), a forceful kill (there's no graceful SIGTERM
concept there), so it reliably breaks the blocked stdout read and lets run()
finish -- covered below.

What's *not* covered, and is intentionally left as a backlog note rather than
a fix here (see HANDOFF.md): there's no automatic timeout if the user never
clicks Stop on a genuinely stuck job -- that would need a real design
decision (how long is "too long" for a multi-hour transcription job?) rather
than a small, obviously-correct fix, so it's out of scope for this pass.
"""
import sys
import time

from PySide6.QtCore import QEventLoop, QTimer

from workers import TranscribeWorker


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def test_stop_terminates_a_hung_subprocess_and_worker_finishes(qapp):
    # A child that never writes to stdout and never exits on its own --
    # stands in for a genuinely hung transcription engine process.
    worker = TranscribeWorker([sys.executable, "-c", "import time; time.sleep(120)"])
    results = []
    worker.finished_with_code.connect(lambda code: results.append(code))
    worker.start()

    # give it a moment to actually spawn the child process
    deadline = time.time() + 5
    while worker.process is None and time.time() < deadline:
        pump(0.1)
    assert worker.process is not None, "child process did not start in time"
    assert worker.process.poll() is None, "child should still be running (it sleeps 120s)"

    worker.stop()  # the Stop button's actual code path

    deadline = time.time() + 10
    while not results and time.time() < deadline:
        pump(0.2)

    assert results, "finished_with_code never fired -- stop() failed to unblock the worker thread"
    assert results[0] != 0, "a terminated process should not report a clean exit code"
    assert worker.process.poll() is not None, "child process must actually be gone after stop()"

    worker.wait(5000)


def test_stop_before_process_starts_does_not_raise(qapp):
    """Calling stop() on a worker whose run() hasn't reached Popen() yet
    (self.process is still None) -- a plausible race if the user mashes Stop
    immediately after Start, before the QThread has actually spun up."""
    worker = TranscribeWorker([sys.executable, "-c", "print('done')"])
    worker.stop()  # process is None -- must not raise
    worker.start()
    worker.wait(5000)


def test_double_stop_is_safe(qapp):
    """Clicking Stop twice in a row (or any rapid double-invocation) --
    process.terminate() on an already-terminated/terminating process must
    not raise (Popen.terminate() itself can raise on some platforms once the
    process is gone; workers.py wraps it in try/except for exactly this)."""
    worker = TranscribeWorker([sys.executable, "-c", "import time; time.sleep(30)"])
    results = []
    worker.finished_with_code.connect(lambda code: results.append(code))
    worker.start()

    deadline = time.time() + 5
    while worker.process is None and time.time() < deadline:
        pump(0.1)
    assert worker.process is not None

    worker.stop()
    worker.stop()  # must not raise even though the process is already being torn down
    worker.stop()

    deadline = time.time() + 10
    while not results and time.time() < deadline:
        pump(0.2)
    assert results
    worker.wait(5000)
