# coding: utf-8
"""First-run model download in the GUI (installer spec 6.7, plan task 4).

The engine announces a download with `[DOWNLOAD]` lines (protocol of plan
task 3, `emit_download` in transcribe_with_speakers.py). The Task window and
the Live window parse them, show a busy (indeterminate) bar plus a status
while a model downloads, and say why a download failed: a network failure
(`failed|<kind>|network`) gets the network message, any other `failed` the
neutral "didn't finish" one. The bar always comes back, also when the engine
exits without a `done` line.

No real engine, microphone or network: lines are fed to the handlers
directly, the live workers are the fakes from test_live_lifecycle.py (one
test runs the real LiveTranscribeWorker on a fake engine script under this
venv's Python), and every message box is patched."""
import sys

import pytest

import task_tab
import workers
from test_live_lifecycle import (
    FakeLiveCaptureWorker,
    FakeLiveTranscribeWorker,
    _click_start_stop,
    live_tt,  # noqa: F401 -- fixture
    pump,
)
from workers import parse_download_line

SPEECH_STATUS = "Downloading the speech recognition model (~3.1 GB). This happens only once."
SPEAKER_STATUS = "Downloading the speaker identification model. This happens only once."
NETWORK_MSG = "Couldn't reach the model download server. Check your internet connection and run again."
NEUTRAL_MSG = "The model download didn't finish. See the details below."
BAR_NAME = "Downloading a model…"
CHECK_NAME = "Checking access to the speaker model…"


@pytest.fixture
def tt(main_window):
    tab = main_window.task_tab
    # A clean "a run is going" slate: no timing, no live recording behind it.
    tab._start_time = None
    tab._run_snapshot = None
    tab.audio_path = None
    tab._append_log_line("Loading model...")
    yield tab
    tab._set_download_busy(None)
    tab._download_failure = None
    tab._status_before_download = None


@pytest.fixture
def dialogs(monkeypatch):
    shown = []
    monkeypatch.setattr(task_tab.QMessageBox, "warning", lambda *a, **k: shown.append(a))
    return shown


def _busy(tab):
    return tab.check_busy_bar.isVisibleTo(tab) and tab.check_busy_bar.isStarted() \
        and not tab.progress_bar.isVisibleTo(tab)


def _restored(tab):
    return tab.progress_bar.isVisibleTo(tab) and not tab.check_busy_bar.isStarted() \
        and not tab.check_busy_bar.isVisibleTo(tab)


# ---------------------------------------------------------------- parser

@pytest.mark.parametrize("line", [
    "[DOWNLOAD]", "[DOWNLOAD]start", "[DOWNLOAD]start|music|5", "[DOWNLOAD]start|speech|abc",
    "[DOWNLOAD]x|speech", "[DOWNLOAD]" + "|" * 200, "[PROGRESS]transcribe|5.0", "",
    "[DOWNLOAD]start|speech|-5", "[DOWNLOAD]done|speech|7", "[DOWNLOAD]start|speech|3174|x",
])
def test_parse_download_line_rejects_malformed(line):
    assert parse_download_line(line) is None


def test_parse_download_line_ok():
    assert parse_download_line("[DOWNLOAD]start|speech|3174") == ("start", "speech", 3174)
    assert parse_download_line("[DOWNLOAD]start|speech|3174\n") == ("start", "speech", 3174)
    assert parse_download_line("[DOWNLOAD]start|speaker") == ("start", "speaker", None)
    assert parse_download_line("[DOWNLOAD]done|speaker") == ("done", "speaker", None)
    assert parse_download_line("[DOWNLOAD]failed|speech|network") == ("failed_network", "speech", None)
    assert parse_download_line("[DOWNLOAD]failed|speaker") == ("failed", "speaker", None)
    assert parse_download_line("[DOWNLOAD]failed|speech|weird") == ("failed", "speech", None)
    # Absurd size (would overflow the Qt int signal): shown as unknown.
    assert parse_download_line("[DOWNLOAD]start|speech|99999999999999") == ("start", "speech", None)


# ---------------------------------------------------------------- Task window

def test_start_shows_busy_bar_and_status(tt):
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    assert _busy(tt)
    assert tt.status_label.text() == SPEECH_STATUS
    assert "3.1" in tt.status_label.text()
    assert tt.check_busy_bar.accessibleName() == BAR_NAME
    assert "[DOWNLOAD]" not in tt.log_text.toPlainText()


def test_done_restores_progress_bar(tt):
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt._handle_line("[DOWNLOAD]done|speech\n")
    assert _restored(tt)
    assert tt.check_busy_bar.accessibleName() == CHECK_NAME


@pytest.mark.parametrize("line, message, other", [
    ("[DOWNLOAD]failed|speech\n", NEUTRAL_MSG, "internet"),
    ("[DOWNLOAD]failed|speech|network\n", NETWORK_MSG, NEUTRAL_MSG),
])
def test_failed_shows_its_message(tt, line, message, other):
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt._handle_line(line)
    assert _restored(tt)
    assert tt.status_label.text() == message
    assert other not in tt.status_label.text()


@pytest.mark.parametrize("line, message", [
    ("[DOWNLOAD]failed|speech|network\n", NETWORK_MSG),
    ("[DOWNLOAD]failed|speaker\n", NEUTRAL_MSG),
])
def test_failure_message_survives_the_engine_exit(tt, line, message):
    """The engine exits 1 right after a `failed` line: one message, not the
    generic "Stopped with an error (code 1)" on top of it."""
    tt._handle_line("[DOWNLOAD]start|speaker\n")
    tt._handle_line(line)
    tt._on_finished(1)
    assert tt.status_label.text() == message
    assert "code 1" not in tt.status_label.text()
    assert _restored(tt)
    # Consumed: the next failed run without a download says the usual thing.
    tt._on_finished(1)
    assert "code 1" in tt.status_label.text()


OOM_STATUS = "Stopped: the GPU ran out of memory."
UNUSABLE_STATUS = "Stopped: the GPU (CUDA) isn't working on this computer."


@pytest.mark.parametrize("lines, status", [
    (["torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 20.00 MiB"], OOM_STATUS),
    (["RuntimeError: CUDA failed with error out of memory"], OOM_STATUS),
    # Out of memory wins over a later generic CUDA error of the same run.
    (["RuntimeError: CUDA failed with error out of memory",
      "RuntimeError: CUDA failed with error unspecified launch failure"], OOM_STATUS),
    (["RuntimeError: CUDA failed with error no CUDA-capable device is detected"], UNUSABLE_STATUS),
    (["RuntimeError: Library cublas64_12.dll is not found or cannot be loaded"], UNUSABLE_STATUS),
    (["Could not locate cudnn_ops64_9.dll. Please make sure it is in your library path!"], UNUSABLE_STATUS),
    # The engine also prints a plain `failed` when CUDA breaks right after a download.
    (["[DOWNLOAD]start|speech|3174", "[DOWNLOAD]failed|speech",
      "RuntimeError: CUDA failed with error no CUDA-capable device is detected"], UNUSABLE_STATUS),
    (["ValueError: could not decode the audio file"], "Stopped with an error (code 1)"),
])
def test_gpu_failure_gets_an_actionable_status_and_keeps_the_log(tt, lines, status):
    for line in lines:
        tt._handle_line(line + "\n")
    tt._on_finished(1)
    assert tt.status_label.text().startswith(status)
    log = tt.log_text.toPlainText()
    assert all(line in log for line in lines if not line.startswith("[DOWNLOAD]"))


def test_kept_live_recording_failure_keeps_retention_status_and_logs_why(tt, tmp_path, monkeypatch):
    """A kept Live recording's batch run failing in a download: the
    retention status still wins the status line, the reason goes to the log."""
    tt.audio_path = str(tmp_path / "live_recordings" / "live_2026.wav")
    monkeypatch.setattr(tt, "_is_kept_live_recording", lambda path: True)
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt._handle_line("[DOWNLOAD]failed|speech|network\n")
    tt._on_finished(1)
    assert tt.status_label.text().startswith("Stopped (code 1). Your live recording is kept in")
    assert NETWORK_MSG in tt.log_text.toPlainText()
    assert _restored(tt)


@pytest.mark.parametrize("before", ["Starting (loading the model may take a while)…",
                                    "Speech recognition: 40%"])
def test_done_restores_the_status_from_before_the_download(tt, before):
    tt.status_label.setText(before)
    tt._handle_line("[DOWNLOAD]start|speaker\n")
    assert tt.status_label.text() == SPEAKER_STATUS
    tt._handle_line("[DOWNLOAD]done|speaker\n")
    assert tt.status_label.text() == before


def test_done_keeps_a_newer_status(tt):
    """Only the download text is put back: a later status stays."""
    tt.status_label.setText("Starting (loading the model may take a while)…")
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt._handle_line("[PROGRESS]transcribe|5.0\n")
    newer = tt.status_label.text()
    assert newer != SPEECH_STATUS
    tt._handle_line("[DOWNLOAD]done|speech\n")
    assert tt.status_label.text() == newer


def test_back_to_back_downloads_restore_the_original_status(tt):
    tt.status_label.setText("Starting (loading the model may take a while)…")
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt._handle_line("[DOWNLOAD]start|speaker\n")
    tt._handle_line("[DOWNLOAD]done|speaker\n")
    assert tt.status_label.text() == "Starting (loading the model may take a while)…"


def test_bar_restored_when_engine_exits_without_done(tt):
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt._on_finished(1)
    assert _restored(tt)
    assert tt.status_label.text() != NETWORK_MSG and tt.status_label.text() != NEUTRAL_MSG
    assert "code 1" in tt.status_label.text()


def test_retranslate_keeps_download_name(tt):
    tt._handle_line("[DOWNLOAD]start|speech|3174\n")
    tt.retranslate_ui()
    assert tt.check_busy_bar.accessibleName() == BAR_NAME
    tt._handle_line("[DOWNLOAD]done|speech\n")
    tt.retranslate_ui()
    assert tt.check_busy_bar.accessibleName() == CHECK_NAME


def test_summary_download_stage_shows_busy_bar(tt):
    tt._summary_download_gb = 4.7
    tt._on_summary_progress("download", 0)
    assert _busy(tt)
    assert "one-time download of ~4.7 GB" in tt.status_label.text()
    assert tt.check_busy_bar.accessibleName() == BAR_NAME
    tt._on_summary_progress("download", 100)
    assert _restored(tt)


def test_summary_error_restores_bar(tt):
    tt._summary_download_gb = 4.7
    tt._on_summary_progress("download", 0)
    tt._on_summary_finished_error("boom")
    assert _restored(tt)


def test_unknown_size_status_has_no_number(tt):
    tt._handle_line("[DOWNLOAD]start|speaker|48\n")
    assert tt.status_label.text() == SPEAKER_STATUS
    assert "{" not in tt.status_label.text() and "48" not in tt.status_label.text()


def test_speech_start_without_size_shows_the_bar_name(tt):
    tt._handle_line("[DOWNLOAD]start|speech\n")
    assert _busy(tt)
    assert tt.status_label.text() == BAR_NAME


def test_start_check_and_download_share_the_bar(tt):
    """The Start-time access check ending must not hide the bar of a
    download that is still running (one widget, two owners)."""
    tt._set_start_check_busy(True)
    tt._handle_line("[DOWNLOAD]start|speaker\n")
    tt._set_start_check_busy(False)
    assert _busy(tt)
    tt._handle_line("[DOWNLOAD]done|speaker\n")
    assert _restored(tt)


# ---------------------------------------------------------------- Live window

def _live_download(tt, *event):
    FakeLiveTranscribeWorker.instances[0].download_event.emit(*event)


def _failable(tw, message="ERROR: engine's own last line"):
    """The bits TaskTab reads on a non-zero exit (as test_live_engine_failure)."""
    tw.last_engine_message = lambda: message
    tw.failed_to_start = False
    tw.stop_requested = lambda: tw.stop_calls > 0
    return tw


def test_live_start_shows_its_own_bar_and_line(live_tt):  # noqa: F811
    tab, _started = live_tt
    _click_start_stop(tab)
    win = tab._live_window
    _live_download(tab, "start", "speech", 3174)
    assert win.download_bar.isVisibleTo(win) and win.download_bar.isStarted()
    assert win.download_label.isVisibleTo(win) and win.download_label.text() == SPEECH_STATUS
    assert win.download_label.wordWrap()
    assert win.download_bar.accessibleName() == BAR_NAME
    _live_download(tab, "done", "speech", -1)
    assert not win.download_bar.isVisibleTo(win) and not win.download_bar.isStarted()
    assert not win.download_label.isVisibleTo(win)


def test_live_bar_restored_on_engine_exit(live_tt, dialogs):  # noqa: F811
    tab, _started = live_tt
    _click_start_stop(tab)
    win = tab._live_window
    _live_download(tab, "start", "speech", 3174)
    _failable(FakeLiveTranscribeWorker.instances[0]).finished_with_code.emit(1)
    assert not win.download_bar.isStarted() and not win.download_bar.isVisibleTo(win)
    assert not win.download_label.isVisibleTo(win)
    # A crash with no `failed` line: the usual dialog, no download message.
    assert len(dialogs) == 1
    assert "stopped unexpectedly" in dialogs[0][2]
    assert NETWORK_MSG not in dialogs[0][2] and NEUTRAL_MSG not in dialogs[0][2]


@pytest.mark.parametrize("event, message", [("failed_network", NETWORK_MSG), ("failed", NEUTRAL_MSG)])
def test_live_download_failure_dialog_explains_it(live_tt, dialogs, event, message):  # noqa: F811
    tab, started = live_tt
    _click_start_stop(tab)
    tw = _failable(FakeLiveTranscribeWorker.instances[0])
    cw = FakeLiveCaptureWorker.instances[0]
    _live_download(tab, "start", "speech", 3174)
    _live_download(tab, event, "speech", -1)
    win = tab._live_window
    assert not win.download_bar.isVisibleTo(win) and not win.download_bar.isStarted()
    tw.finished_with_code.emit(1)
    assert len(dialogs) == 1
    _parent, title, text = dialogs[0]
    assert title == "Live transcription stopped"
    assert message in text
    assert text.endswith("\n\nERROR: engine's own last line")  # still only the last line
    if event == "failed_network":
        assert win.download_label.isVisibleTo(win) and win.download_label.text() == message
    else:
        # "See the details below": nothing is below it in the Live window,
        # so only the dialog says it.
        assert not win.download_label.isVisibleTo(win)
        assert NEUTRAL_MSG not in win.download_label.text()
    # Still the Stop path: the recording goes to the batch pass.
    assert cw.stop_calls == 1
    tw.finish()
    cw.finish(emit_session=True)
    assert started == [cw.session_wav_path]


def test_live_user_stop_restores_bar_without_message(live_tt, dialogs):  # noqa: F811
    tab, _started = live_tt
    _click_start_stop(tab)
    win = tab._live_window
    _live_download(tab, "start", "speech", 3174)
    _click_start_stop(tab)  # Stop
    _failable(FakeLiveTranscribeWorker.instances[0]).finished_with_code.emit(1)
    assert not win.download_bar.isStarted() and not win.download_label.isVisibleTo(win)
    assert dialogs == []


_DOWNLOAD_FAILING_ENGINE = r'''
import sys
print("[DOWNLOAD]start|speech|3174", flush=True)
print("[DOWNLOAD]failed|speech|network", flush=True)
print("ERROR: x", flush=True)
sys.exit(1)
'''


def test_real_live_worker_emits_download_events_and_keeps_them_out_of_the_tail(qapp, tmp_path):
    engine = tmp_path / "download_failing_engine.py"
    engine.write_text(_DOWNLOAD_FAILING_ENGINE, encoding="utf-8")
    worker = workers.LiveTranscribeWorker([sys.executable, str(engine)])
    events, codes = [], []
    worker.download_event.connect(lambda *e: events.append(e))
    worker.finished_with_code.connect(codes.append)
    worker.start()
    assert worker.wait(15000)
    pump(0.05)

    assert codes == [1]
    assert events == [("start", "speech", 3174), ("failed_network", "speech", -1)]
    assert all(not line.startswith("[DOWNLOAD") for line in worker._output_tail)
    assert worker.last_engine_message() == "ERROR: x"


def test_live_retranslate_keeps_download_texts(live_tt):  # noqa: F811
    tab, _started = live_tt
    _click_start_stop(tab)
    win = tab._live_window
    _live_download(tab, "start", "speaker", 48)
    win.retranslate_ui()
    assert win.download_label.text() == SPEAKER_STATUS
    assert win.download_bar.accessibleName() == BAR_NAME
