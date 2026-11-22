# coding: utf-8
"""Clearing the file selection (user request 2026-11-05: "after I picked a
recording or video I can't clear the selection to transcribe a different
file").

Covers:
- DropZone's clear (x) button: hidden with no file, shown once a file is
  displayed, keyboard-focusable, tooltip + accessible name, emits
  `clearRequested`, never triggers Browse.
- TaskTab._on_clear_selection(): resets the current file, the not-yet-
  started queue and the auto-filled "Save to" folder; Start is disabled
  until a new file is picked; the previous run's result stays openable.
- The button is hidden while a batch run/summary is busy or Live is
  recording, and the handler itself refuses to act then.
- A raw Live recording that still exists only in %TEMP% asks before it is
  dropped from the selection; Yes discards (deletes) it (option C,
  2026-11-07 -- see test_live_retention.py).
- Picking a file after a finished run replaces that finished file instead
  of queueing behind it (a file that is merely picked, or running, still
  queues new arrivals -- test_batch_queue.py pins that).
"""
import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

import task_tab
import theme as th
from task_tab import DropZone

FAKE_ROWS = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]


class _NullSignal:
    def connect(self, _slot):
        pass


class FakeTranscribeWorker:
    instances = []

    def __init__(self, args, parent=None, offline=False):
        self.args = args
        self.started = False
        self.line_received = _NullSignal()
        self.finished_with_code = _NullSignal()
        self.finished = _NullSignal()
        FakeTranscribeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return False

    def isFinished(self):
        return True

    def wait(self, *_a):
        return True

    def stop(self):
        pass


@pytest.fixture(autouse=True)
def fake_worker(monkeypatch):
    FakeTranscribeWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)
    monkeypatch.setattr(task_tab, "parse_srt_transcript", lambda path: FAKE_ROWS)


def _make_audio(folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / name
    p.write_bytes(b"")
    return str(p)


def _finish_run(tt, code=0):
    """Start (fake worker) and finish one run of the current file."""
    tt.settings_tab.summary_switch.setChecked(False)
    tt._start_transcription_worker()
    tt._start_time = None
    tt._on_finished(code)


# ---------------------------------------------------------------- DropZone

def test_dropzone_clear_button_hidden_until_a_file_is_shown(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    zone.set_clear_allowed(True)
    assert zone.clear_btn.isHidden()

    zone.set_file(_make_audio(tmp_path, "a.wav"))
    assert not zone.clear_btn.isHidden()

    zone.set_clear_allowed(False)
    assert zone.clear_btn.isHidden()


def test_dropzone_clear_file_restores_the_empty_state(qapp, tmp_path):
    zone = DropZone(th.tokens(False))
    zone.set_clear_allowed(True)
    zone.set_file(_make_audio(tmp_path, "interview.wav"))
    assert zone.title_lbl._full_text == "interview.wav"

    zone.clear_file()

    assert zone._file_path is None
    assert zone.title_lbl._full_text == "Drag an audio or video file here"
    assert zone.sub_lbl._full_text == "wav, mp3, m4a, flac, mp4, mkv — or choose manually"
    assert zone.clear_btn.isHidden()


def test_dropzone_clear_button_click_emits_clear_not_browse(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    zone.set_clear_allowed(True)
    zone.set_file(_make_audio(tmp_path, "a.wav"))
    cleared, browsed = [], []
    zone.clearRequested.connect(lambda: cleared.append(True))
    zone.browseRequested.connect(lambda: browsed.append(True))

    zone.clear_btn.click()

    assert cleared == [True]
    assert browsed == []


def test_dropzone_clear_button_is_keyboard_reachable_and_named(qapp):
    zone = DropZone(th.tokens(True))
    btn = zone.clear_btn
    assert btn.focusPolicy() & Qt.FocusPolicy.TabFocus
    assert btn.toolTip() == "Clear selection"
    assert btn.accessibleName() == "Clear selection"


def test_dropzone_clear_button_sits_before_browse_in_tab_order(qapp):
    zone = DropZone(th.tokens(True))
    assert zone.clear_btn.nextInFocusChain() is zone.browse_btn


# ---------------------------------------------------------------- TaskTab: visibility

def test_clear_button_hidden_on_a_fresh_tab(main_window):
    tt = main_window.task_tab
    assert tt.dropzone.clear_btn.isHidden()
    assert not tt.run_btn.isEnabled()


def test_clear_button_shown_after_a_file_is_chosen(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])
    assert not tt.dropzone.clear_btn.isHidden()
    assert tt.run_btn.isEnabled()


def test_clear_button_hidden_while_transcribing_and_back_afterwards(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])

    tt.settings_tab.summary_switch.setChecked(False)
    tt._start_transcription_worker()
    assert tt._is_busy()
    assert tt.dropzone.clear_btn.isHidden()

    tt._start_time = None
    tt._on_finished(0)
    assert not tt.dropzone.clear_btn.isHidden()


def test_clear_button_hidden_while_summarizing(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])
    tt._summarize_worker = object()
    try:
        tt._update_run_button_state()
        assert tt.dropzone.clear_btn.isHidden()
    finally:
        tt._summarize_worker = None
        tt._update_run_button_state()
    assert not tt.dropzone.clear_btn.isHidden()


def test_clear_button_hidden_while_live_is_recording(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])
    tt._live_capture_worker = object()
    try:
        tt._update_clear_selection_button()
        assert tt.dropzone.clear_btn.isHidden()
    finally:
        tt._live_capture_worker = None
    tt._update_clear_selection_button()
    assert not tt.dropzone.clear_btn.isHidden()


def test_live_threads_ending_re_shows_the_clear_button(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])
    tt._live_transcribe_worker = object()
    tt._update_clear_selection_button()
    assert tt.dropzone.clear_btn.isHidden()

    tt._live_transcribe_worker = None
    tt._maybe_finish_live_stop()  # the real "both live threads are gone" hook
    assert not tt.dropzone.clear_btn.isHidden()


def test_clear_is_a_no_op_while_busy(main_window, tmp_path):
    tt = main_window.task_tab
    f1 = _make_audio(tmp_path, "a.wav")
    tt._on_files_chosen([f1])
    tt._worker = object()
    try:
        tt._on_clear_selection()
        assert tt.audio_path == f1
        assert tt.dropzone._file_path == f1
    finally:
        tt._worker = None


def test_clear_is_a_no_op_while_live_is_recording(main_window, tmp_path):
    tt = main_window.task_tab
    f1 = _make_audio(tmp_path, "a.wav")
    tt._on_files_chosen([f1])
    tt._live_capture_worker = object()
    try:
        tt._on_clear_selection()
        assert tt.audio_path == f1
    finally:
        tt._live_capture_worker = None


# ---------------------------------------------------------------- TaskTab: clearing

def test_clicking_clear_resets_selection_and_disables_start(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])

    tt.dropzone.clear_btn.click()

    assert tt.audio_path is None
    assert tt.dropzone._file_path is None
    assert tt.dropzone.title_lbl._full_text == "Drag an audio or video file here"
    assert not tt.run_btn.isEnabled()
    assert tt.status_label._full_text == "No file selected"
    assert tt.dropzone.clear_btn.isHidden()


def test_clear_also_empties_a_pending_queue(main_window, tmp_path):
    tt = main_window.task_tab
    files = [_make_audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav")]
    tt._on_files_chosen(files)
    assert len(tt._batch_queue) == 2
    assert not tt.queue_card.isHidden()

    tt._on_clear_selection()

    assert tt._batch_queue == []
    assert tt.queue_card.isHidden()
    assert tt._batch_active is False
    assert tt._active_run_settings is None


def test_new_file_after_clear_becomes_current_not_queued(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = _make_audio(tmp_path, "a.wav"), _make_audio(tmp_path, "b.wav")
    tt._on_files_chosen([f1])
    tt._on_clear_selection()

    tt._on_files_chosen([f2])

    assert tt.audio_path == f2
    assert tt._batch_queue == []
    assert tt.dropzone._file_path == f2
    assert tt.run_btn.isEnabled()
    assert not tt.dropzone.clear_btn.isHidden()
    assert tt.status_label._full_text == "Ready to start"


def test_clear_resets_an_auto_filled_save_to_folder(main_window, tmp_path):
    tt = main_window.task_tab
    tt.output_dir_edit.setText("")
    f1 = _make_audio(tmp_path / "first", "a.wav")
    f2 = _make_audio(tmp_path / "second", "b.wav")
    tt._on_files_chosen([f1])
    assert tt.output_dir_edit.text() == str(tmp_path / "first")

    tt._on_clear_selection()
    assert tt.output_dir_edit.text() == ""

    tt._on_files_chosen([f2])
    assert tt.output_dir_edit.text() == str(tmp_path / "second")


def test_clear_keeps_a_save_to_folder_the_user_chose(main_window, tmp_path):
    tt = main_window.task_tab
    tt.output_dir_edit.setText("")
    tt._on_files_chosen([_make_audio(tmp_path / "first", "a.wav")])
    chosen = str(tmp_path / "my_outputs")
    tt.output_dir_edit.setText(chosen)

    tt._on_clear_selection()

    assert tt.output_dir_edit.text() == chosen


def test_clear_keeps_a_save_to_folder_set_before_the_file(main_window, tmp_path):
    tt = main_window.task_tab
    chosen = str(tmp_path / "my_outputs")
    tt.output_dir_edit.setText(chosen)
    tt._on_files_chosen([_make_audio(tmp_path / "first", "a.wav")])

    tt._on_clear_selection()

    assert tt.output_dir_edit.text() == chosen


def test_previous_result_stays_openable_after_clear(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])
    _finish_run(tt, 0)
    assert tt.open_result_btn.isEnabled()
    snapshot = tt._run_snapshot

    tt._on_clear_selection()

    assert tt.open_result_btn.isEnabled()
    assert tt.open_transcript_btn.isEnabled()
    assert tt._run_snapshot is snapshot, "result buttons act on the last run, not the selection"
    assert tt.status_label._full_text == "No file selected"


# ---------------------------------------------------------------- picking after a finished run

@pytest.mark.parametrize("code", [0, 1])
def test_new_file_after_a_finished_run_replaces_it(main_window, tmp_path, code):
    tt = main_window.task_tab
    f1, f2 = _make_audio(tmp_path, "a.wav"), _make_audio(tmp_path, "b.wav")
    tt._on_files_chosen([f1])
    _finish_run(tt, code)

    tt._on_files_chosen([f2])

    assert tt.audio_path == f2
    assert tt._batch_queue == []
    assert tt.queue_card.isHidden()
    assert tt.dropzone._file_path == f2
    assert tt.status_label._full_text == "Ready to start"


def test_several_files_after_a_finished_run_first_current_rest_queued(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2, f3 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav"))
    tt._on_files_chosen([f1])
    _finish_run(tt, 0)

    tt._on_files_chosen([f2, f3])

    assert tt.audio_path == f2
    assert [q.path for q in tt._batch_queue] == [f3]


def test_new_file_while_running_still_queues(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = _make_audio(tmp_path, "a.wav"), _make_audio(tmp_path, "b.wav")
    tt._on_files_chosen([f1])
    tt.settings_tab.summary_switch.setChecked(False)
    tt._start_transcription_worker()

    tt._on_files_chosen([f2])

    assert tt.audio_path == f1
    assert [q.path for q in tt._batch_queue] == [f2]
    tt._start_time = None
    tt._on_finished(0)  # advances to f2 (fake worker)
    assert tt.audio_path == f2


# ---------------------------------------------------------------- Live recordings

@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


def _kept_live_recording(tt, live_dir):
    wav = live_dir / "live_recording_2026-01-01_10-00-00.wav"
    wav.write_bytes(b"x")
    tt._on_file_chosen(str(wav))
    return wav


def test_clearing_a_kept_live_recording_asks_first_and_no_keeps_it(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    wav = _kept_live_recording(tt, live_dir)
    asked = []

    def fake_question(*args, **kwargs):
        asked.append(args)
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(task_tab.QMessageBox, "question", fake_question)
    tt._on_clear_selection()

    assert len(asked) == 1
    assert tt.audio_path == str(wav)
    assert wav.exists()


def test_clearing_a_kept_live_recording_yes_discards_it(main_window, live_dir, monkeypatch):
    # User decision 2026-11-07 (option C): clearing a kept Live WAV is the
    # explicit Discard -- it deletes the file (test_live_retention.py has
    # the rest of the retention rules).
    tt = main_window.task_tab
    wav = _kept_live_recording(tt, live_dir)
    monkeypatch.setattr(task_tab.QMessageBox, "question",
                        lambda *a, **k: QMessageBox.StandardButton.Yes)

    tt._on_clear_selection()

    assert tt.audio_path is None
    assert not wav.exists()


def test_clearing_a_live_recording_whose_wav_is_gone_does_not_ask(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    wav = live_dir / "live_recording_2026-01-01_10-00-00.wav"
    tt._on_file_chosen(str(wav))  # e.g. already transcribed and deleted
    monkeypatch.setattr(task_tab.QMessageBox, "question",
                        lambda *a, **k: pytest.fail("must not ask"))

    tt._on_clear_selection()

    assert tt.audio_path is None


def test_new_file_after_a_failed_live_run_queues_instead_of_dropping_it(main_window, live_dir, tmp_path):
    tt = main_window.task_tab
    wav = _kept_live_recording(tt, live_dir)
    _finish_run(tt, 1)  # failed: the WAV is kept so Start can retry
    assert wav.exists()

    f2 = _make_audio(tmp_path, "b.wav")
    tt._on_files_chosen([f2])

    assert tt.audio_path == str(wav)
    assert [q.path for q in tt._batch_queue] == [f2]


# ---------------------------------------------------------------- i18n plumbing

def test_retranslate_reapplies_clear_button_texts(qapp):
    zone = DropZone(th.tokens(True))
    zone.clear_btn.setToolTip("stale")
    zone.clear_btn.setAccessibleName("stale")
    zone.retranslate_ui()
    assert zone.clear_btn.toolTip() == "Clear selection"
    assert zone.clear_btn.accessibleName() == "Clear selection"
