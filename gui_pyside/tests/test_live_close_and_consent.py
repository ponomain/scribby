# coding: utf-8
"""2026-11-07 fixes from a legal review of the Live consent flow:

- D8: closing the Live window while recording, or the main window, asks
  "Stop recording?" first (default No) instead of silently keeping /
  silently stopping the recording;
- D4: the consent acknowledgement is versioned (LIVE_CONSENT_VERSION);
- D2: the title no longer says "in progress" before anything records;
- the Discard confirmation counts what it deletes.

Fakes only: no microphone, no engine, no real %TEMP%/%APPDATA%.
"""
import json
import os

import pytest
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QDialog, QMessageBox

import consent_dialog
import store
import task_tab


class _FakeCapture:
    """Stands in for a running LiveCaptureWorker."""

    def __init__(self):
        self.stopped = False

    def isRunning(self):
        return not self.stopped

    def stop(self):
        self.stopped = True

    def wait(self, *a):
        return True


@pytest.fixture
def asked(monkeypatch):
    """Records every QMessageBox.question and answers with `answer[0]`."""

    class _Calls(list):
        pass

    calls = _Calls()
    answer = [QMessageBox.StandardButton.No]

    def question(*a, **k):
        calls.append(a)
        return answer[0]

    monkeypatch.setattr(QMessageBox, "question", question)
    calls.answer = answer
    return calls


@pytest.fixture
def recording(main_window):
    """A TaskTab whose Live window is open and 'recording' (fake capture)."""
    tt = main_window.task_tab
    tt._on_open_live_window()
    capture = _FakeCapture()
    tt._live_capture_worker = capture
    tt._live_window.set_recording(True)
    yield tt, capture
    tt._live_capture_worker = None
    tt._live_stopping = False
    tt.app_closing = False


# ---------------------------------------------------------------- D8: Live window

def test_closing_the_live_window_while_recording_asks_and_no_keeps_recording(recording, asked):
    tt, capture = recording
    win = tt._live_window

    event = QCloseEvent()
    win.closeEvent(event)

    assert len(asked) == 1
    title, buttons, default = asked[0][1], asked[0][3], asked[0][4]
    assert title == "Stop recording?"
    assert buttons == QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    assert default == QMessageBox.StandardButton.No, "an accidental close must not stop the recording"
    assert not event.isAccepted()
    assert not capture.stopped and tt._live_stopping is False


def test_closing_the_live_window_while_recording_yes_stops_like_the_stop_button(recording, asked):
    tt, capture = recording
    asked.answer[0] = QMessageBox.StandardButton.Yes

    event = QCloseEvent()
    tt._live_window.closeEvent(event)

    assert event.isAccepted()
    assert capture.stopped and tt._live_stopping is True


@pytest.mark.parametrize("state", ["idle", "stopping", "app_closing"])
def test_closing_the_live_window_when_nothing_records_just_closes(recording, asked, state):
    tt, capture = recording
    if state == "idle":
        tt._live_capture_worker = None
    elif state == "stopping":
        tt._live_stopping = True
    else:
        tt.app_closing = True

    event = QCloseEvent()
    tt._live_window.closeEvent(event)

    assert asked == []
    assert event.isAccepted()


# ---------------------------------------------------------------- D8: main window

def test_closing_the_main_window_while_recording_asks_and_no_changes_nothing(main_window, recording, asked):
    tt, capture = recording
    batch = _FakeCapture()  # a transcription is running too
    tt._worker = batch
    try:
        event = QCloseEvent()
        main_window.closeEvent(event)

        assert not event.isAccepted()
        assert len(asked) == 1, "No on the recording question must end the close right there"
        assert asked[0][1] == "Stop recording?"
        assert asked[0][4] == QMessageBox.StandardButton.No
        assert not capture.stopped and not batch.stopped
        assert tt.app_closing is False
    finally:
        tt._worker = None


def test_closing_the_main_window_while_recording_yes_stops_it_and_closes(main_window, recording, asked):
    tt, capture = recording
    asked.answer[0] = QMessageBox.StandardButton.Yes
    main_window._quit_application = lambda: None

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert event.isAccepted()
    assert capture.stopped
    assert tt.app_closing is True
    text = asked[0][2]
    assert "not transcribed" in text and "24 hour" in text and "%n" not in text


def test_closing_the_main_window_after_stop_was_clicked_does_not_ask(main_window, recording, asked):
    tt, capture = recording
    tt._live_stopping = True
    main_window._quit_application = lambda: None

    event = QCloseEvent()
    main_window.closeEvent(event)

    assert asked == []
    assert event.isAccepted()


# ---------------------------------------------------------------- D2 / D4: consent

def test_consent_title_describes_the_moment_it_is_shown(main_window):
    assert main_window.task_tab._live_consent_title() == "Before you record"


def test_store_has_a_versioned_consent_default():
    assert store.DEFAULT_SETTINGS["live_consent_version"] == 0
    assert store.DEFAULT_SETTINGS["live_consent_acknowledged"] is False
    assert task_tab.LIVE_CONSENT_VERSION >= 2


@pytest.mark.parametrize("raw,expected", [
    (2, 2), (5, 5), ("2", 0), (2.0, 0), (True, 0), (None, 0), ([2], 0),
])
def test_store_coerces_the_consent_version(monkeypatch, tmp_path, raw, expected):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"live_consent_acknowledged": True, "live_consent_version": raw}), encoding="utf-8")
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    assert _real_load()["live_consent_version"] == expected


_REAL_LOAD = store.load_settings
_REAL_SAVE = store.save_settings


def _real_load():
    return _REAL_LOAD()


@pytest.mark.parametrize("saved,acknowledged", [
    ({}, False),
    ({"live_consent_acknowledged": True}, False),  # pre-2026-11-07 boolean only: ask once more
    ({"live_consent_acknowledged": True, "live_consent_version": 1}, False),
    ({"live_consent_acknowledged": True, "live_consent_version": "4"}, False),
    ({"live_consent_acknowledged": True, "live_consent_version": True}, False),
    ({"live_consent_acknowledged": False, "live_consent_version": 4}, False),
    # 2 = the wording before the security check's removal (2026-11-22): ask once more
    ({"live_consent_acknowledged": True, "live_consent_version": 2}, False),
    # 3 = the wording before the update check was named (2026-12-13): ask once more
    ({"live_consent_acknowledged": True, "live_consent_version": 3}, False),
    ({"live_consent_acknowledged": True, "live_consent_version": 4}, True),
    ({"live_consent_acknowledged": True, "live_consent_version": 99}, True),
])
def test_only_the_current_wording_counts_as_acknowledged(main_window, saved, acknowledged):
    tt = main_window.task_tab
    s = tt.settings_tab.settings
    s.pop("live_consent_acknowledged", None)
    s.pop("live_consent_version", None)
    s.update(saved)
    assert tt._live_consent_already_acknowledged() is acknowledged


def test_ok_persists_the_version_and_the_dialog_is_not_shown_again(main_window, monkeypatch, tmp_path):
    settings_dir = tmp_path / "appdata"
    settings_dir.mkdir()
    path = settings_dir / "settings.json"
    path.write_text(json.dumps({"live_consent_acknowledged": True, "theme": "light"}), encoding="utf-8")
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    monkeypatch.setattr(store, "load_settings", lambda: _REAL_LOAD())
    monkeypatch.setattr(store, "save_settings", lambda s: _REAL_SAVE(s))
    tt = main_window.task_tab
    tt.settings_tab.settings.update(store.load_settings())
    assert tt._live_consent_already_acknowledged() is False  # old boolean-only acknowledgement

    shown = []
    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec",
                        lambda self: shown.append(self) or QDialog.DialogCode.Accepted)
    assert tt._show_live_consent_dialog() is True

    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk["live_consent_version"] == task_tab.LIVE_CONSENT_VERSION
    assert on_disk["live_consent_acknowledged"] is True
    assert on_disk["theme"] == "light"  # another component's key survives
    assert tt._live_consent_already_acknowledged() is True


def test_cancel_persists_nothing(main_window, monkeypatch):
    tt = main_window.task_tab
    tt.settings_tab.settings.pop("live_consent_version", None)
    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec", lambda self: QDialog.DialogCode.Rejected)
    assert tt._show_live_consent_dialog() is False
    assert "live_consent_version" not in tt.settings_tab.settings


def test_start_with_an_old_acknowledgement_shows_the_dialog_once(main_window, monkeypatch):
    tt = main_window.task_tab
    tt.settings_tab.settings.update({"live_consent_acknowledged": True, "live_consent_version": 1})
    shown, started = [], []
    monkeypatch.setattr(consent_dialog.ConsentDialog, "exec",
                        lambda self: shown.append(self) or QDialog.DialogCode.Accepted)
    monkeypatch.setattr(tt, "_start_live_recording", lambda: started.append(1))

    tt._on_start_live_clicked()
    tt._on_start_live_clicked()

    assert len(shown) == 1 and started == [1, 1]
    assert shown[0].windowTitle() == "Before you record"


# ---------------------------------------------------------------- Discard counts what it deletes

@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


def _wav(folder, n):
    p = folder / f"live_recording_2026-01-01_10-00-{n:02d}.wav"
    p.write_bytes(b"x")
    return p


def test_clear_button_confirmation_names_how_many_recordings_it_deletes(main_window, live_dir, asked):
    tt = main_window.task_tab
    a, b, c = _wav(live_dir, 0), _wav(live_dir, 1), _wav(live_dir, 2)
    tt._on_file_chosen(str(a))
    tt._batch_queue.extend(task_tab.QueuedFile(str(p), {}) for p in (b, c))

    tt._on_clear_selection()  # answered No

    title, text = asked[0][1], asked[0][2]
    assert "3" in title and "3" in text and "%n" not in title + text
    assert a.exists() and b.exists() and c.exists()


def test_a_queued_rows_discard_counts_one(main_window, live_dir, asked):
    tt = main_window.task_tab
    a, b = _wav(live_dir, 0), _wav(live_dir, 1)
    tt._on_file_chosen(str(a))
    tt._batch_queue.append(task_tab.QueuedFile(str(b), {}))

    tt._remove_from_queue(str(b))

    title = asked[0][1]
    assert "1" in title or "recording?" in title  # "Discard live recording?" once en.ts has the forms
    assert "2" not in title


# ---------------------------------------------------------------- read-only only for exact names

def test_read_only_is_cleared_only_for_an_exact_recording_name(tmp_path):
    import stat
    import time

    import live_capture

    rec = tmp_path / "rec"
    rec.mkdir()
    old = time.time() - 3 * 24 * 3600
    near_miss = rec / "live_recording_2026-01-01_10-00-00.wav.bak"
    near_miss.write_bytes(b"x")
    os.utime(near_miss, (old, old))
    os.chmod(near_miss, stat.S_IREAD)
    try:
        assert live_capture.remove_live_recording(str(near_miss)) is (os.name != "nt")
        if os.name == "nt":
            assert near_miss.exists()
            assert not os.access(near_miss, os.W_OK), "a non-recording file's attribute must not be touched"
    finally:
        if near_miss.exists():
            os.chmod(near_miss, stat.S_IWRITE)
