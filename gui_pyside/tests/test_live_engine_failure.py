# coding: utf-8
"""The live engine ending on its own while recording (a crash, OOM, a model
missing in Offline mode, a failed download, or no engine process at all)
used to fail SILENTLY: the microphone kept recording, Stop stayed red and
nothing was shown. Now TaskTab ends the session through the Stop path and
says why ("Live transcription stopped"); a Stop, the app closing, or exit 0
change nothing. Offline mode with the live model not downloaded never starts
a recording at all.

No real microphone, no real model, no network: fake engine scripts run under
this venv's own Python, and the capture side is either the fake worker from
test_live_lifecycle.py or the real LiveCaptureWorker with a fake microphone."""
import os
import sys
import time

import pytest

import task_tab
import workers
from test_live_lifecycle import (
    FakeLiveCaptureWorker,
    FakeLiveTranscribeWorker,
    _click_start_stop,
    _SlowMic,
    live_tt,  # noqa: F401 -- fixture
    pump,
)

OFFLINE_ERROR = (
    "ERROR: Offline mode is on, and the 'small' speech-recognition model "
    "(Systran/faster-whisper-small) is not downloaded yet, so it can't be loaded."
)

# What the real engine prints in --live-session mode when Offline mode is on
# and the live model isn't cached (offline_missing_model_message), then exit 1.
# The short sleep lets the fake microphone capture some audio first, so the
# session has a WAV to hand to the batch pass.
_OFFLINE_FAILING_ENGINE = r'''
import sys, time
time.sleep(0.6)
print("Loading speech recognition model (GPU)...", flush=True)
print(%r, flush=True)
print("Turn off Offline mode (in Scribby: Settings -> General -> Offline mode; on the command line: "
      "remove the HF_HUB_OFFLINE environment variable) and run once to download it. "
      "You can turn Offline mode back on afterwards.", flush=True)
sys.exit(1)
''' % OFFLINE_ERROR


class _FailableFakeLiveWorker(FakeLiveTranscribeWorker):
    """The lifecycle fake plus the bits TaskTab reads on a non-zero exit."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.failed_to_start = False
        self.message = ""

    def stop_requested(self):
        return self.stop_calls > 0

    def last_engine_message(self):
        return self.message


@pytest.fixture
def dialogs(monkeypatch):
    shown = []
    monkeypatch.setattr(task_tab.QMessageBox, "warning", lambda *a, **k: shown.append(a))
    return shown


@pytest.fixture
def failable_tt(live_tt, monkeypatch):  # noqa: F811 -- pytest fixture by name
    monkeypatch.setattr(task_tab, "LiveTranscribeWorker", _FailableFakeLiveWorker)
    return live_tt


def _idle(tt):
    panel = tt._live_window.live_panel
    return (tt._live_transcribe_worker is None and tt._live_capture_worker is None
            and panel._recording is False and panel.start_stop_btn.isEnabled())


# ---------------------------------------------------------------- end to end, real threads

def test_engine_exit_1_while_recording_stops_capture_and_says_why(main_window, monkeypatch, tmp_path, dialogs):
    engine = tmp_path / "fake_offline_engine.py"
    engine.write_text(_OFFLINE_FAILING_ENGINE, encoding="utf-8")
    monkeypatch.setattr(task_tab, "build_live_session_args", lambda *a: [sys.executable, str(engine)])
    captures = []
    real_capture = workers.LiveCaptureWorker

    def make_capture(path, **kw):
        worker = real_capture(path, microphone_factory=_SlowMic)
        captures.append(worker)
        return worker

    monkeypatch.setattr(task_tab, "LiveCaptureWorker", make_capture)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path / "live_recordings"))
    tt = main_window.task_tab
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: True)
    started = []
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: started.append(tt.audio_path))
    tt._on_open_live_window()

    _click_start_stop(tt)
    deadline = time.time() + 20
    while not _idle(tt) and time.time() < deadline:
        pump(0.1)

    # (a) capture ended exactly like a Stop: microphone released, buttons
    # back to idle, the WAV handed to the batch pass, chunk dir gone.
    assert _idle(tt)
    assert captures and captures[0].isFinished()
    assert captures[0].frames_captured > 0
    assert len(started) == 1 and os.path.isfile(started[0])
    assert not os.path.exists(captures[0]._chunk_dir)
    # (b) one dialog, quoting the engine's ERROR line (not its advice line).
    assert len(dialogs) == 1
    _parent, title, text = dialogs[0]
    assert title == "Live transcription stopped"
    assert "stopped unexpectedly" in text
    assert OFFLINE_ERROR in text
    assert "HF_HUB_OFFLINE" not in text
    assert tt.status_label.text() == "Live transcription stopped"


def test_engine_spawn_failure_stops_capture_and_says_it_could_not_start(live_tt, monkeypatch, tmp_path, dialogs):  # noqa: F811
    tt, started = live_tt
    monkeypatch.setattr(task_tab, "LiveTranscribeWorker", workers.LiveTranscribeWorker)
    monkeypatch.setattr(task_tab, "build_live_session_args",
                        lambda *a: [str(tmp_path / "no_such_engine" / "python.exe")])

    _click_start_stop(tt)
    tw = tt._live_transcribe_worker
    cw = FakeLiveCaptureWorker.instances[0]
    cw.frames_captured = 16000
    assert tw.wait(10000)
    deadline = time.time() + 5
    while not dialogs and time.time() < deadline:
        pump(0.05)

    assert tw.failed_to_start is True
    assert cw.stop_calls == 1
    assert len(dialogs) == 1
    assert dialogs[0][1] == "Live transcription stopped"
    assert "could not be started" in dialogs[0][2]
    cw.finish(emit_session=True)
    pump(0.1)
    assert started == [cw.session_wav_path]
    assert _idle(tt)


# ---------------------------------------------------------------- when it must NOT fire

def test_engine_failure_with_fake_workers_goes_through_the_stop_path(failable_tt, dialogs):
    tt, started = failable_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]
    tw.message = "RuntimeError: CUDA failed with error out of memory"

    tw.finished_with_code.emit(1)

    assert tw.stop_calls == 1 and cw.stop_calls == 1
    assert len(dialogs) == 1
    assert dialogs[0][2].endswith("\n\nRuntimeError: CUDA failed with error out of memory")
    tw.finish()
    cw.finish(emit_session=True)
    assert started == [cw.session_wav_path]
    assert _idle(tt)


def test_exit_0_changes_nothing(failable_tt, dialogs):
    tt, _started = failable_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]

    tw.finished_with_code.emit(0)

    assert dialogs == []
    assert cw.stop_calls == 0
    assert tt._live_window.live_panel._recording is True


def test_exit_code_after_user_stop_shows_no_dialog(failable_tt, dialogs):
    tt, started = failable_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]

    _click_start_stop(tt)  # Stop -> terminate -> non-zero exit
    tw.finished_with_code.emit(1)
    tw.finish()
    cw.finish(emit_session=True)

    assert dialogs == []
    assert tw.stop_calls == 1 and cw.stop_calls == 1
    assert started == [cw.session_wav_path]
    assert _idle(tt)


def test_exit_code_after_a_microphone_error_shows_only_the_microphone_dialog(failable_tt, dialogs):
    tt, _started = failable_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    cw = FakeLiveCaptureWorker.instances[0]

    cw.capture_error.emit("other", "device unplugged", "RuntimeError")
    tw.finished_with_code.emit(1)

    assert [d[1] for d in dialogs] == ["Microphone error"]


def test_exit_code_while_the_app_closes_shows_no_dialog(failable_tt, dialogs):
    tt, _started = failable_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    tt.app_closing = True
    try:
        tw.finished_with_code.emit(1)
    finally:
        tt.app_closing = False
    assert dialogs == []


def test_exit_code_of_a_worker_stopped_directly_shows_no_dialog(failable_tt, dialogs):
    """MainWindow.closeEvent stops the live worker itself, without the Stop
    path -- the worker's own stop flag must suppress the dialog too."""
    tt, _started = failable_tt
    _click_start_stop(tt)
    tw = FakeLiveTranscribeWorker.instances[0]
    tw.stop()
    tw.finished_with_code.emit(1)
    assert dialogs == []


# ---------------------------------------------------------------- Offline pre-check

@pytest.fixture
def offline_live(failable_tt, monkeypatch):
    tt, started = failable_tt
    tt.settings_tab.offline_switch.setChecked(True, emit=True)
    consent = []
    monkeypatch.setattr(tt, "_live_consent_already_acknowledged", lambda: False)
    monkeypatch.setattr(tt, "_show_live_consent_dialog", lambda: consent.append(1) or True)
    return tt, consent


def test_offline_with_live_model_missing_blocks_start(offline_live, monkeypatch, dialogs):
    tt, consent = offline_live
    asked = []
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: asked.append(model) or False)

    _click_start_stop(tt)

    assert asked == [workers.LIVE_MODEL]
    assert FakeLiveTranscribeWorker.instances == [] and FakeLiveCaptureWorker.instances == []
    assert consent == []
    assert tt._live_window.live_panel._recording is False
    assert len(dialogs) == 1
    text = dialogs[0][2]
    assert dialogs[0][1] == "Can't start live transcription"
    assert "(small)" in text and "Offline mode is on" in text
    assert "Settings → General" in text
    assert f"~{task_tab.params.MODEL_DOWNLOAD_MB['small']} MB" in text


def test_offline_with_live_model_cached_starts(offline_live, monkeypatch, dialogs):
    tt, consent = offline_live
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: True)
    _click_start_stop(tt)
    assert dialogs == [] and consent == [1]
    assert len(FakeLiveCaptureWorker.instances) == 1


def test_online_with_live_model_missing_starts_and_downloads(failable_tt, monkeypatch, dialogs):
    tt, _started = failable_tt
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: False)
    _click_start_stop(tt)
    assert dialogs == []
    assert len(FakeLiveCaptureWorker.instances) == 1


# ---------------------------------------------------------------- the quoted line

def test_sanitize_engine_line_strips_bidi_and_control_characters():
    raw = "ERROR:\u202e evil\u202c \x1b[31mred\x1b[0m\ttab\x00nul\u2066iso\u2069\r\n"
    clean = workers.sanitize_engine_line(raw)
    for bad in ("\u202e", "\u202c", "\u2066", "\u2069", "\x1b", "\x00", "\t", "\r", "\n"):
        assert bad not in clean
    assert clean == "ERROR: evil [31mred [0m tab nuliso"


def test_sanitize_engine_line_caps_the_length():
    clean = workers.sanitize_engine_line("x" * 5000)
    assert len(clean) == workers.LIVE_ENGINE_MESSAGE_MAX_CHARS
    assert clean.endswith("…")
    assert workers.sanitize_engine_line(None) == ""


def _worker_with_tail(lines):
    worker = workers.LiveTranscribeWorker(["unused"])
    worker._output_tail.extend(lines)
    return worker


def test_last_engine_message_prefers_the_engines_error_line(qapp):
    worker = _worker_with_tail(["Loading model...", "ERROR: model missing", "Turn it off and retry."])
    assert worker.last_engine_message() == "ERROR: model missing"


def test_last_engine_message_quotes_only_the_end_of_a_traceback(qapp):
    worker = _worker_with_tail([
        "Traceback (most recent call last):",
        'File "C:\\x\\transcribe_with_speakers.py", line 1, in <module>',
        "torch.OutOfMemoryError: CUDA out of memory.",
    ])
    assert worker.last_engine_message() == "torch.OutOfMemoryError: CUDA out of memory."
    assert _worker_with_tail([]).last_engine_message() == ""


_NOISY_FAILING_ENGINE = r'''
import json, sys
print("Live session ready.", flush=True)
print("[LIVE]" + json.dumps({"index": 0, "text": "hi", "words": []}), flush=True)
print("[LIVE-ERROR]" + json.dumps({"index": 1, "error": "bad window"}), flush=True)
print("Boom:\u202e reversed\x1b[0m " + "y" * 1000, flush=True)
sys.exit(3)
'''


def test_worker_keeps_a_sanitized_tail_of_plain_lines_only(qapp, tmp_path):
    engine = tmp_path / "noisy_engine.py"
    engine.write_text(_NOISY_FAILING_ENGINE, encoding="utf-8")
    worker = workers.LiveTranscribeWorker([sys.executable, str(engine)])
    codes = []
    worker.finished_with_code.connect(codes.append)
    worker.start()
    assert worker.wait(15000)
    pump(0.05)

    assert codes == [3]
    assert worker.failed_to_start is False and worker.stop_requested() is False
    assert all(not line.startswith("[LIVE") for line in worker._output_tail)
    message = worker.last_engine_message()
    assert message.startswith("Boom: reversed [0m yyy")
    assert "\u202e" not in message and "\x1b" not in message
    assert len(message) == workers.LIVE_ENGINE_MESSAGE_MAX_CHARS


def test_worker_spawn_failure_reports_minus_1_and_a_message(qapp, tmp_path):
    worker = workers.LiveTranscribeWorker([str(tmp_path / "missing" / "python.exe")])
    codes = []
    worker.finished_with_code.connect(codes.append)
    worker.start()
    assert worker.wait(10000)
    pump(0.05)
    assert codes == [-1]
    assert worker.failed_to_start is True
    assert worker.last_engine_message()
