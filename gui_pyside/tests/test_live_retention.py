# coding: utf-8
"""Raw Live WAV retention after a failed or cancelled run (user decision
2026-11-07, "option C"): the WAV is kept until the FIRST of
- a successful retry (deleted as before -- test_live_recording_cleanup.py),
- an explicit Discard by the user (drop zone clear button / queue row),
- LIVE_FAILED_RETENTION_HOURS (24 h) after the recording was last written:
  at app start (startup sweep) and while the app keeps running (the
  periodic in-app check TaskTab.start_live_retention_checks()).
The status line tells the user where the file is and that it is kept for a
retry; the consent text says the same.

Every path is a tmp_path stand-in: nothing under the real %TEMP% is
touched, no microphone is opened."""
import os
import time

import pytest
from PySide6.QtWidgets import QDialog, QMessageBox, QPushButton

import consent_dialog
import live_capture
import task_tab

HOUR = 3600


def _touch(path, age_seconds=0.0, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    mtime = time.time() - age_seconds
    os.utime(path, (mtime, mtime))
    return path


@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


def _wav(live_dir, stamp="2026-01-01_10-00-00", age_seconds=0.0):
    return _touch(live_dir / f"live_recording_{stamp}.wav", age_seconds)


def _finish_run(tt, path, code):
    tt.audio_path = str(path)
    tt._start_time = time.time()
    tt._on_finished(code)


# ---------------------------------------------------------------- constant + startup sweep

def test_retention_limit_is_a_named_24_hour_constant():
    assert live_capture.LIVE_FAILED_RETENTION_HOURS == 24


def test_startup_sweep_keeps_a_recording_inside_the_retention_window(tmp_path):
    recordings = tmp_path / "rec"
    young = _touch(recordings / "live_recording_2026-01-01_10-00-00.wav", 23 * HOUR)
    old = _touch(recordings / "live_recording_2026-01-01_11-00-00.wav", 25 * HOUR)

    removed = live_capture.sweep_stale_live_leftovers(str(recordings), str(tmp_path / "none"))

    assert young.exists(), "a recording younger than the retention limit must survive startup"
    assert not old.exists()
    assert removed == [str(old)]


def test_startup_sweep_keeps_the_15_minute_rule_for_chunk_dirs(tmp_path):
    stale = tmp_path / "scribby_live_chunks_stale"
    _touch(stale / "chunk_00000.wav", 20 * 60)
    os.utime(stale, (time.time() - 20 * 60,) * 2)
    fresh = tmp_path / "scribby_live_chunks_fresh"
    _touch(fresh / "chunk_00000.wav", 5 * 60)
    os.utime(fresh, (time.time() - 5 * 60,) * 2)

    live_capture.sweep_stale_live_leftovers(str(tmp_path / "rec"), str(tmp_path))

    assert not stale.exists()
    assert fresh.exists()


def test_sweep_without_a_chunks_root_only_looks_at_recordings(tmp_path):
    recordings = tmp_path / "rec"
    old = _touch(recordings / "live_recording_2026-01-01_10-00-00.wav", 25 * HOUR)
    chunks = tmp_path / "scribby_live_chunks_x"
    _touch(chunks / "chunk_00000.wav", 25 * HOUR)
    os.utime(chunks, (time.time() - 25 * HOUR,) * 2)

    live_capture.sweep_stale_live_leftovers(str(recordings), None)

    assert not old.exists()
    assert chunks.exists()


# ---------------------------------------------------------------- status line after a failed/cancelled run

@pytest.mark.parametrize("code", [1, -1])
def test_failed_live_run_says_where_the_kept_recording_is_and_for_how_long(main_window, live_dir, code):
    tt = main_window.task_tab
    wav = _wav(live_dir)
    _finish_run(tt, wav, code)

    assert wav.exists()
    status = tt.status_label.text()
    assert str(live_dir) in status
    assert "24 hour" in status
    assert "retry" in status.lower()


def test_failed_run_of_a_user_file_keeps_the_old_status(main_window, live_dir, tmp_path):
    tt = main_window.task_tab
    user_file = _touch(tmp_path / "interview.wav")
    _finish_run(tt, user_file, 1)
    assert tt.status_label.text() == "Stopped with an error (code 1) — see the log below"


# ---------------------------------------------------------------- Discard: drop zone clear button

def test_clear_button_reads_discard_for_a_kept_live_recording(main_window, live_dir, tmp_path):
    tt = main_window.task_tab
    wav = _wav(live_dir)
    tt._on_file_chosen(str(wav))
    assert tt.dropzone.clear_btn.toolTip() == "Discard live recording"
    assert tt.dropzone.clear_btn.accessibleName() == "Discard live recording"

    tt._reset_file_selection()
    tt._on_file_chosen(str(_touch(tmp_path / "interview.wav")))
    assert tt.dropzone.clear_btn.toolTip() == "Clear selection"


def test_discard_via_clear_button_deletes_the_wav_after_confirmation(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    wav = _wav(live_dir)
    tt._on_file_chosen(str(wav))
    asked = []
    monkeypatch.setattr(task_tab.QMessageBox, "question",
                        lambda *a, **k: asked.append(a) or QMessageBox.StandardButton.Yes)

    tt.dropzone.clear_btn.click()

    assert len(asked) == 1
    # Count-aware since 2026-11-07 ("%n live recording(s)"); the exact
    # English singular comes from scribby_en.ts's numerus forms.
    assert asked[0][1].startswith("Discard") and "recording" in asked[0][1]
    assert "%n" not in asked[0][1] + asked[0][2]
    assert not wav.exists()
    assert tt.audio_path is None
    assert tt.status_label.text() == "Live recording discarded"


def test_discard_declined_keeps_everything(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    wav = _wav(live_dir)
    tt._on_file_chosen(str(wav))
    monkeypatch.setattr(task_tab.QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)

    tt._on_clear_selection()

    assert wav.exists()
    assert tt.audio_path == str(wav)


def test_discard_that_cannot_delete_keeps_the_selection_and_says_so(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    wav = _wav(live_dir)
    tt._on_file_chosen(str(wav))

    def locked(path):
        raise PermissionError(32, "The process cannot access the file")

    monkeypatch.setattr(live_capture.os, "remove", locked)
    tt._on_clear_selection()

    assert wav.exists()
    assert tt.audio_path == str(wav)
    assert "couldn't delete" in tt.status_label.text().lower()


# ---------------------------------------------------------------- Discard: queue row

def _queue_buttons(tt):
    buttons = []
    for i in range(tt.queue_list_lay.count()):
        row = tt.queue_list_lay.itemAt(i).widget()
        buttons.extend(row.findChildren(QPushButton))
    return buttons


def test_queued_live_recording_row_discards_instead_of_just_removing(main_window, live_dir, tmp_path, monkeypatch):
    tt = main_window.task_tab
    user_file = str(_touch(tmp_path / "interview.wav"))
    wav = _wav(live_dir)
    tt._on_file_chosen(user_file)
    tt._batch_queue.append(task_tab.QueuedFile(str(wav), dict(tt.settings_tab.collect())))
    tt._update_queue_ui()

    (btn,) = _queue_buttons(tt)
    assert btn.toolTip() == "Discard live recording"
    assert btn.accessibleName() == "Discard live recording"

    monkeypatch.setattr(task_tab.QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    btn.click()
    assert wav.exists()
    assert [q.path for q in tt._batch_queue] == [str(wav)]

    monkeypatch.setattr(task_tab.QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt._remove_from_queue(str(wav))
    assert not wav.exists()
    assert tt._batch_queue == []
    assert tt.audio_path == user_file


def test_queued_user_file_row_is_still_a_plain_remove(main_window, live_dir, tmp_path, monkeypatch):
    tt = main_window.task_tab
    tt._on_file_chosen(str(_touch(tmp_path / "a.wav")))
    queued = _touch(tmp_path / "b.wav")
    tt._batch_queue.append(task_tab.QueuedFile(str(queued), {}))
    tt._update_queue_ui()
    monkeypatch.setattr(task_tab.QMessageBox, "question", lambda *a, **k: pytest.fail("must not ask"))

    (btn,) = _queue_buttons(tt)
    assert btn.toolTip() == "Remove from queue"
    btn.click()

    assert tt._batch_queue == []
    assert queued.exists()


# ---------------------------------------------------------------- 24 h limit while the app runs

def test_in_app_check_deletes_an_expired_current_recording(main_window, live_dir):
    tt = main_window.task_tab
    wav = _wav(live_dir, age_seconds=25 * HOUR)
    tt._on_file_chosen(str(wav))

    tt._expire_retained_live_recordings()

    assert not wav.exists()
    assert tt.audio_path is None
    assert "24 hour" in tt.status_label.text()


def test_in_app_check_promotes_the_next_queued_file_when_the_current_one_expires(main_window, live_dir, tmp_path):
    tt = main_window.task_tab
    wav = _wav(live_dir, age_seconds=25 * HOUR)
    tt._on_file_chosen(str(wav))
    other = str(_touch(tmp_path / "b.wav"))
    tt._on_files_chosen([other])  # queues behind the kept live recording
    assert [q.path for q in tt._batch_queue] == [other]

    tt._expire_retained_live_recordings()

    assert not wav.exists()
    assert tt.audio_path == other
    assert tt._batch_queue == []


def test_in_app_check_removes_an_expired_queued_recording_and_keeps_young_ones(main_window, live_dir, tmp_path):
    tt = main_window.task_tab
    tt._on_file_chosen(str(_touch(tmp_path / "a.wav")))
    old = _wav(live_dir, "2026-01-01_10-00-00", age_seconds=25 * HOUR)
    young = _wav(live_dir, "2026-01-02_10-00-00", age_seconds=2 * HOUR)
    for p in (old, young):
        tt._batch_queue.append(task_tab.QueuedFile(str(p), {}))

    tt._expire_retained_live_recordings()

    assert not old.exists()
    assert young.exists()
    assert [q.path for q in tt._batch_queue] == [str(young)]


def test_in_app_check_never_deletes_the_recording_that_is_running(main_window, live_dir):
    tt = main_window.task_tab
    wav = _wav(live_dir, age_seconds=25 * HOUR)
    tt._on_file_chosen(str(wav))
    tt._run_snapshot = tt._current_inputs_snapshot()

    class _Busy:
        def isRunning(self):
            return True

        def stop(self):
            pass

    tt._worker = _Busy()
    try:
        tt._expire_retained_live_recordings()
        assert wav.exists()
    finally:
        tt._worker = None


def test_retention_checks_run_on_a_timer_only_once_started(main_window):
    tt = main_window.task_tab
    assert tt._live_retention_timer is None  # constructing a window never sweeps
    tt.start_live_retention_checks()
    timer = tt._live_retention_timer
    assert timer.isActive()
    assert 0 < timer.interval() <= live_capture.LIVE_LEFTOVER_MIN_AGE_SECONDS * 1000
    timer.stop()


# ---------------------------------------------------------------- hold after Stop

def test_kept_queued_live_recording_after_stop_names_folder_and_limit(main_window, live_dir, tmp_path):
    tt = main_window.task_tab
    wav = _wav(live_dir)
    tt._batch_queue.append(task_tab.QueuedFile(str(wav), {}))
    tt._hold_queue_after_stop = True

    tt._maybe_advance_queue()

    assert tt.audio_path == str(wav)
    status = tt.status_label.text()
    assert str(live_dir) in status and "24 hour" in status


# ---------------------------------------------------------------- consent text

def test_consent_text_matches_the_real_retention(main_window, monkeypatch):
    tt = main_window.task_tab
    shown = []
    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec",
                        lambda self: shown.append(self) or QDialog.DialogCode.Rejected)
    tt._show_live_consent_dialog()

    text = shown[0].text_view.toPlainText()
    assert "deleting the output files removes it" not in text
    # 2026-11-07 rewrite (legal brief D1/D3/D5-D7): what the code really does.
    assert "deleted once it is transcribed" in text
    assert "24 hour" in text  # "24 hours" once scribby_en.ts has the numerus forms
    assert "only while Scribby is open" in text
    assert f"every {task_tab.TaskTab.LIVE_RETENTION_CHECK_INTERVAL_MS // 60000} minutes" in text
    assert task_tab.LIVE_RECORDINGS_TEMP_DIR in text
    assert "discard" in text.lower()
    assert "never deletes transcripts or summaries automatically" in text
    assert "preview clips" in text.lower() and "huggingface.co" in text
    assert "Recognize speakers across recordings" in text and "off by default" in text
    assert "{" not in text and "%n" not in text
