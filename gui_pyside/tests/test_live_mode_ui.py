# coding: utf-8
"""Live mode in TaskTab (C6 Phase 1) -- File/Live switching, the consent
gate, finalization through the already-existing batch path. Same
main_window/no_live_workers fixtures as the rest of this GUI test package
(gui_pyside/tests/conftest.py)."""
import os
import sys

import store
from workers import LiveCaptureWorker, LiveTranscribeWorker


def test_live_consent_defaults_to_not_acknowledged():
    assert store.DEFAULT_SETTINGS["live_consent_acknowledged"] is False


def test_start_transcription_worker_is_reachable_directly_without_run_button_guards(main_window, monkeypatch):
    """_start_transcription_worker() is what live finalization (Step 16
    below) calls directly, BYPASSING _on_run_clicked()'s file-selection/
    warning guards (those guards don't apply to an already-recorded live
    buffer). First just confirm the method exists and starts a worker --
    before finalization starts using it."""
    tt = main_window.task_tab
    # A harmless child instead of the real venv312 engine
    # (transcribe_with_speakers.py), which this test used to launch for real
    # (QA, 2026-11-29).
    monkeypatch.setattr(tt, "_build_args", lambda: [sys.executable, "-c", "import time; time.sleep(30)"])
    tt.audio_path = r"C:\fake\interview.wav"
    tt._start_transcription_worker()
    assert tt._worker is not None
    tt._worker.stop()
    tt._worker.wait(5000)


def test_switching_to_live_mode_shows_consent_dialog_on_first_use(main_window, monkeypatch):
    tt = main_window.task_tab
    shown = []
    monkeypatch.setattr(tt, "_show_live_consent_dialog", lambda: shown.append(1) or True)
    # Without this the consent path went on to start the REAL microphone
    # capture and the real venv312 live engine, and wrote a raw WAV into the
    # developer's real %TEMP%\Scribby\live_recordings -- the recording
    # start itself is covered with fake workers in test_live_lifecycle.py.
    monkeypatch.setattr(tt, "_start_live_recording", lambda: None)
    # Opening the live window is the C6 Phase 2 equivalent of the old
    # tt.mode_seg.setCurrent("live", emit=True) -- _start_live_recording()
    # (called once consent is granted below) now drives self._live_window
    # instead of a LivePanel constructed directly under TaskTab, so the
    # window has to exist first.
    tt._on_open_live_window()
    tt._on_start_live_clicked()
    assert shown == [1]


def test_live_consent_dialog_not_shown_again_once_acknowledged(main_window, monkeypatch):
    tt = main_window.task_tab
    tt.settings_tab.collect()  # no-op, just matches other tests' shape
    store_settings = store.load_settings()
    store_settings["live_consent_acknowledged"] = True
    monkeypatch.setattr(store, "load_settings", lambda: store_settings)
    tt2_dialog_calls = []
    monkeypatch.setattr(tt, "_show_live_consent_dialog", lambda: tt2_dialog_calls.append(1) or True)
    monkeypatch.setattr(tt, "_start_live_recording", lambda: None)
    tt._live_consent_already_acknowledged = lambda: True  # direct override, simplest for this test
    tt._on_start_live_clicked()
    assert tt2_dialog_calls == []


def test_stopping_live_recording_sets_audio_path_and_starts_batch_finalization(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    fake_wav = str(tmp_path / "live_recording_test.wav")
    open(fake_wav, "wb").close()

    started = []
    monkeypatch.setattr(tt, "_start_transcription_worker", lambda: started.append(tt.audio_path))

    tt._on_live_session_finished(fake_wav)

    assert tt.audio_path == fake_wav
    assert started == [fake_wav]
