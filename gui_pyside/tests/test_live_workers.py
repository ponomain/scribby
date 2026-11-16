# gui_pyside/tests/test_live_workers.py
import json
import os
import sys
import time

# NOTE (deviation from the plan's literal Step 1 code block, discovered
# while running Step 14): the plan only imports numpy locally inside
# test_live_capture_worker_emits_window_ready_and_session_finished (see
# Step 11's code block below), but _FakeRecorder.record()'s fallback
# branch -- a module-level class, reached once the pre-supplied `blocks`
# list is exhausted -- also references `np`. A local import inside one
# test function does not become a module-level name, so that fallback
# raised NameError: name 'np' is not defined the first time it actually
# ran (LiveCaptureWorker.run() keeps polling record() in a loop; the fake
# only supplies 4 one-second blocks regardless of the numframes it's
# asked for, so the fallback is reached before stop() takes effect). This
# NameError propagated out of QThread.run(), which aborted before
# session_finished could fire -- a real bug in the plan's own test code
# (distinct from the dtype/scale note further down), not an ambiguity.
# Smallest fix: import numpy at module scope here too; the local import
# inside the test function is left as-is (harmless redundancy) rather
# than deleting plan-literal code. See the dispatching agent's final
# report for the full trace.
import numpy as np
from PySide6.QtCore import QEventLoop, QTimer

from workers import LIVE_MODEL, PYTHON_EXE, SCRIPT_PATH, LiveCaptureWorker, LiveTranscribeWorker, build_live_session_args


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def test_build_live_session_args_uses_the_small_model_and_live_session_flag():
    args = build_live_session_args("en", "cuda", "int8_float16")
    assert args[:2] == [PYTHON_EXE, SCRIPT_PATH]
    assert "--live-session" in args
    assert args[args.index("--model") + 1] == LIVE_MODEL == "small"
    assert args[args.index("--language") + 1] == "en"
    assert args[args.index("--device") + 1] == "cuda"
    assert args[args.index("--compute-type") + 1] == "int8_float16"


_FAKE_LIVE_ENGINE = r"""
import json
import sys

print("Live session ready.", flush=True)
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    cmd = json.loads(line)
    if cmd.get("cmd") != "window":
        continue
    payload = {"index": cmd["index"], "text": f"window-{cmd['index']}-{cmd.get('prompt','')}", "words": []}
    print(f"[LIVE]{json.dumps(payload)}", flush=True)
"""


def test_live_transcribe_worker_emits_partial_result_with_merged_text(qapp, tmp_path):
    script_path = tmp_path / "fake_live_engine.py"
    script_path.write_text(_FAKE_LIVE_ENGINE, encoding="utf-8")

    worker = LiveTranscribeWorker([sys.executable, str(script_path)])
    results = []
    worker.partial_result.connect(lambda text: results.append(text))
    worker.start()

    deadline = time.time() + 5
    while worker.process is None and time.time() < deadline:
        pump(0.1)
    assert worker.process is not None

    worker.submit_window(0, "unused0.wav")
    deadline = time.time() + 5
    while not results and time.time() < deadline:
        pump(0.1)
    assert results == ["window-0-"]

    worker.submit_window(1, "unused1.wav")
    deadline = time.time() + 5
    while len(results) < 2 and time.time() < deadline:
        pump(0.1)
    # merge_window("window-0-", "window-1-...") -- no word-level overlap
    # between these two synthetic strings, so both windows' text just
    # concatenates; this asserts partial_result carries the CUMULATIVE
    # merged text, not just the newest window's raw text.
    assert results[1].startswith("window-0-")
    assert "window-1-" in results[1]

    worker.stop()
    worker.wait(5000)


def test_live_transcribe_worker_stop_terminates_the_subprocess(qapp, tmp_path):
    script_path = tmp_path / "fake_live_engine_hang.py"
    script_path.write_text("import time\nprint('Live session ready.', flush=True)\ntime.sleep(120)\n", encoding="utf-8")

    worker = LiveTranscribeWorker([sys.executable, str(script_path)])
    results = []
    worker.finished_with_code.connect(lambda code: results.append(code))
    worker.start()

    deadline = time.time() + 5
    while worker.process is None and time.time() < deadline:
        pump(0.1)
    assert worker.process is not None

    worker.stop()

    deadline = time.time() + 10
    while not results and time.time() < deadline:
        pump(0.2)
    assert results
    assert results[0] != 0
    worker.wait(5000)


def test_live_transcribe_worker_stop_before_the_process_exists_still_ends_the_thread(qapp, tmp_path):
    """Start then an immediate Stop: stop() runs while Popen hasn't
    returned yet, so there's no process to terminate at that moment. The
    engine must still be terminated as soon as it exists -- otherwise it
    runs on (blocked on stdin) and the QThread never finishes, which leaves
    TaskTab stuck in "stopping" (it only releases the worker on finished)."""
    script_path = tmp_path / "fake_live_engine_hang2.py"
    script_path.write_text("import time\ntime.sleep(120)\n", encoding="utf-8")
    worker = LiveTranscribeWorker([sys.executable, str(script_path)])
    codes = []
    worker.finished_with_code.connect(lambda code: codes.append(code))

    worker.stop()
    worker.start()

    assert worker.wait(15000), "thread still running -- the early stop() was lost"
    pump(0.05)
    assert codes and codes[0] != 0


def test_live_transcribe_worker_submit_window_before_process_starts_is_a_noop(qapp):
    worker = LiveTranscribeWorker([sys.executable, "-c", "print('done')"])
    worker.submit_window(0, "x.wav")  # process is still None -- must not raise


class _FakeRecorder:
    """Stands in for the soundcard recorder -- a context manager with
    .record(numframes) -> np.ndarray of shape (numframes, 1)."""

    def __init__(self, blocks):
        self._blocks = list(blocks)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def record(self, numframes):
        if self._blocks:
            block = self._blocks.pop(0)
        else:
            block = np.zeros((numframes, 1), dtype=np.int16)
        return block


class _FakeMicrophone:
    def __init__(self, blocks):
        self._blocks = blocks

    def recorder(self, samplerate=16000, channels=1):
        return _FakeRecorder(self._blocks)


def test_live_capture_worker_emits_window_ready_and_session_finished(qapp, tmp_path):
    import numpy as np

    session_wav = tmp_path / "session.wav"
    # 4 blocks of 1s each of silence -- enough to cross one window boundary
    # (LIVE_WINDOW_SECONDS=3.0s) using the real WindowSlicer underneath.
    blocks = [np.zeros((16000, 1), dtype=np.int16) for _ in range(4)]
    fake_mic = _FakeMicrophone(blocks)

    worker = LiveCaptureWorker(str(session_wav), microphone_factory=lambda: fake_mic)
    window_events = []
    finished_events = []
    worker.window_ready.connect(lambda idx, path: window_events.append((idx, path)))
    worker.session_finished.connect(lambda path: finished_events.append(path))
    worker.start()

    deadline = time.time() + 5
    while not window_events and time.time() < deadline:
        pump(0.1)
    assert window_events, "no window_ready fired -- WindowSlicer never crossed a boundary"
    assert os.path.isfile(window_events[0][1])

    worker.stop()
    deadline = time.time() + 5
    while not finished_events and time.time() < deadline:
        pump(0.1)
    assert finished_events == [str(session_wav)]
    assert os.path.isfile(session_wav)
    worker.wait(5000)


# ---------------------------------------------------------------- capture failure / cleanup

class _FailingRecorder(_FakeRecorder):
    """Hands out `blocks`, then raises -- what soundcard does when the
    device is unplugged/disabled mid-recording."""

    def record(self, numframes):
        if self._blocks:
            return self._blocks.pop(0)
        raise RuntimeError("device unplugged")


class _FailingMicrophone(_FakeMicrophone):
    def recorder(self, samplerate=16000, channels=1):
        return _FailingRecorder(self._blocks)


def _run_capture_to_completion(worker, timeout=5):
    errors, finished = [], []
    worker.capture_error.connect(lambda message: errors.append(message))
    worker.session_finished.connect(lambda path: finished.append(path))
    worker.start()
    deadline = time.time() + timeout
    while worker.isRunning() and time.time() < deadline:
        pump(0.05)
    worker.wait(5000)
    pump(0.05)  # deliver the queued signals
    return errors, finished


def _wav_frames(path):
    import wave
    with wave.open(str(path), "rb") as wav_file:
        return np.frombuffer(wav_file.readframes(wav_file.getnframes()), dtype=np.int16)


def test_capture_worker_mid_recording_failure_reports_error_and_keeps_what_was_recorded(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    session_wav = tmp_path / "session.wav"
    blocks = [np.full((4000, 1), 0.25, dtype=np.float32) for _ in range(2)]
    worker = LiveCaptureWorker(str(session_wav), microphone_factory=lambda: _FailingMicrophone(blocks))

    errors, finished = _run_capture_to_completion(worker)

    assert errors == ["device unplugged"]
    assert finished == [str(session_wav)]
    assert worker.frames_captured == 8000
    assert len(_wav_frames(session_wav)) == 8000


def test_capture_worker_failure_before_any_audio_reports_error_and_no_session(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    session_wav = tmp_path / "session.wav"
    worker = LiveCaptureWorker(str(session_wav), microphone_factory=lambda: _FailingMicrophone([]))

    errors, finished = _run_capture_to_completion(worker)

    assert errors == ["device unplugged"]
    assert finished == []
    assert worker.frames_captured == 0
    # Nothing worth keeping -- the empty WAV shell is not left behind either.
    assert not os.path.exists(session_wav)


def test_capture_worker_clips_out_of_range_samples_instead_of_wrapping(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    session_wav = tmp_path / "session.wav"
    block = np.array([[1.5], [-1.5], [0.5], [-2.0]], dtype=np.float32)
    worker = LiveCaptureWorker(str(session_wav), microphone_factory=lambda: _FailingMicrophone([block]))

    _run_capture_to_completion(worker)

    assert list(_wav_frames(session_wav)) == [32767, -32767, 16383, -32767]


def test_capture_worker_deletes_its_chunk_dir_once_the_session_wav_is_assembled(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    session_wav = tmp_path / "session.wav"
    blocks = [np.zeros((16000, 1), dtype=np.float32) for _ in range(4)]
    worker = LiveCaptureWorker(str(session_wav), microphone_factory=lambda: _FakeMicrophone(blocks))
    windows = []
    worker.window_ready.connect(lambda idx, path: windows.append(path))
    worker.start()
    deadline = time.time() + 5
    while not windows and time.time() < deadline:
        pump(0.05)
    assert windows and os.path.isfile(windows[0])
    chunk_dir = worker._chunk_dir
    assert os.path.basename(chunk_dir).startswith("scribby_live_chunks_")

    worker.stop()
    worker.wait(5000)

    assert not os.path.exists(chunk_dir)
    assert os.path.isfile(session_wav)


def test_capture_worker_deletes_its_chunk_dir_on_capture_failure(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    session_wav = tmp_path / "session.wav"
    worker = LiveCaptureWorker(
        str(session_wav), microphone_factory=lambda: _FailingMicrophone([np.zeros((16000, 1), dtype=np.float32)]))

    _run_capture_to_completion(worker)

    assert worker._chunk_dir is not None
    assert not os.path.exists(worker._chunk_dir)


# ---------------------------------------------------------------- defect D: GUI-thread backpressure

_NOT_READING_ENGINE = "import time\nprint('Live session ready.', flush=True)\ntime.sleep(120)\n"


def test_submit_window_never_blocks_the_caller_when_the_engine_stops_reading(qapp, tmp_path):
    """Regression (defect D): submit_window() wrote to the engine's stdin on
    the GUI thread, so an engine that lagged behind filled the pipe and froze
    the GUI (24.5 s in a reviewer's run). Hundreds of KB of commands must
    return immediately even though the engine never reads one."""
    import threading

    script_path = tmp_path / "not_reading_engine.py"
    script_path.write_text(_NOT_READING_ENGINE, encoding="utf-8")
    worker = LiveTranscribeWorker([sys.executable, str(script_path)])
    worker.start()
    deadline = time.time() + 5
    while worker.process is None and time.time() < deadline:
        pump(0.1)
    assert worker.process is not None

    long_path = str(tmp_path / ("x" * 400 + ".wav"))

    def submit_many():
        for i in range(2000):  # ~900 KB of commands -- far past any pipe buffer
            worker.submit_window(i, long_path)

    submitter = threading.Thread(target=submit_many, daemon=True)
    started = time.time()
    submitter.start()
    submitter.join(5)
    try:
        assert not submitter.is_alive(), "submit_window() blocked on a full engine stdin pipe"
        assert time.time() - started < 2
    finally:
        worker.stop()
        assert worker.wait(10000)


_SLOW_START_ENGINE = r"""
import json
import sys
import time

print("Live session ready.", flush=True)
time.sleep(1.5)  # busy with something else -- windows pile up meanwhile
for line in sys.stdin:
    cmd = json.loads(line)
    print("[LIVE]" + json.dumps({"index": cmd["index"], "text": f"w{cmd['index']}", "words": []}), flush=True)
"""


def test_backlog_drops_the_oldest_pending_windows_and_logs_it(qapp, tmp_path, caplog):
    import logging

    import workers

    script_path = tmp_path / "slow_start_engine.py"
    script_path.write_text(_SLOW_START_ENGINE, encoding="utf-8")
    worker = LiveTranscribeWorker([sys.executable, str(script_path)])
    processed = []
    worker.partial_result.connect(lambda text: processed.append(text.split()[-1]))
    worker.start()
    deadline = time.time() + 5
    while worker.process is None and time.time() < deadline:
        pump(0.1)

    with caplog.at_level(logging.WARNING, logger="workers"):
        for i in range(10):
            worker.submit_window(i, f"chunk_{i}.wav")
        deadline = time.time() + 10
        while (not processed or processed[-1] != "w9") and time.time() < deadline:
            pump(0.1)
    worker.stop()
    assert worker.wait(10000)

    indices = [int(w[1:]) for w in processed]
    assert indices and indices[-1] == 9, "the newest window must always survive"
    assert indices == sorted(indices)
    assert len(indices) <= workers.LIVE_MAX_IN_FLIGHT_WINDOWS + workers.LIVE_MAX_PENDING_WINDOWS
    dropped_logs = [r for r in caplog.records if "dropped" in r.getMessage()]
    assert dropped_logs, "the drop policy must be visible in a log line"
    assert worker.dropped_windows == 10 - len(indices)


# ---------------------------------------------------------------- defect G: batch stop() race

def test_transcribe_worker_stop_before_the_process_exists_still_ends_the_thread(qapp, tmp_path):
    """Regression (defect G): same race as the live worker's -- stop() before
    Popen returned found no process and did nothing, so the engine ran on to
    the end of the file."""
    from workers import TranscribeWorker

    script_path = tmp_path / "fake_batch_engine_hang.py"
    script_path.write_text("import time\ntime.sleep(120)\n", encoding="utf-8")
    worker = TranscribeWorker([sys.executable, str(script_path)])
    codes = []
    worker.finished_with_code.connect(lambda code: codes.append(code))

    worker.stop()
    worker.start()

    assert worker.wait(15000), "thread still running -- the early stop() was lost"
    pump(0.05)
    assert codes and codes[0] != 0


# ---------------------------------------------------------------- defect I: nothing captured

def test_capture_worker_stopped_before_any_audio_emits_no_session_and_removes_the_wav(qapp, tmp_path):
    """Regression (defect I): Stop right after Start (0 frames captured)
    still emitted session_finished with an empty WAV, which launched a batch
    transcription of nothing."""
    session_wav = tmp_path / "live_recording_2026-01-01_10-00-00.wav"
    worker = LiveCaptureWorker(str(session_wav), microphone_factory=lambda: _FakeMicrophone([]))
    sessions = []
    worker.session_finished.connect(lambda path: sessions.append(path))

    worker.stop()  # stop before the capture loop records a single block
    worker.start()
    assert worker.wait(10000)
    pump(0.05)

    assert worker.frames_captured == 0
    assert sessions == []
    assert not session_wav.exists()
