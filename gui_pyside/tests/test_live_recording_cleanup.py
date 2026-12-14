# coding: utf-8
"""Live recordings must not pile up in %TEMP% -- the consent text promises
the raw recording is kept only to produce this session's transcript (or up
to LIVE_FAILED_RETENTION_HOURS after a failed/cancelled run). Covers: the
startup sweep (live_capture.sweep_stale_live_leftovers -- only Scribby's
own raw-recording/chunk-dir names, never anything else in the temp root),
deleting the raw session WAV once its batch transcription succeeded (kept
after a failure/cancel so the user can retry -- the retention rules
themselves are in test_live_retention.py), and main() actually running the
sweep and starting the in-app retention check.

Every path here is a tmp_path stand-in for the real temp root -- nothing
under the developer's real %TEMP% is touched."""
import os
import time

import live_capture
import task_tab
from gui_test_helpers import finish_run, touch

# Past the 24 h retention limit for raw recordings (and the 15 min one for
# chunk dirs) -- exactly 24 h would sit on the boundary.
OLD = 48 * 3600


# ---------------------------------------------------------------- startup sweep

def test_sweep_never_touches_live_named_entries_outside_their_own_places(tmp_path):
    """Name and prefix near misses are in test_live_retention_adversarial; these
    are right names in the wrong place or of the wrong kind."""
    root, recordings = tmp_path, tmp_path / "Scribby" / "live_recordings"
    recordings.mkdir(parents=True)
    keep = [
        touch(root / "live_recording_2026-01-01_10-00-00.wav", OLD),  # not inside the live dir
        touch(root / "scribby_live_chunks_foreign" / "notes.txt", OLD),  # holds nothing Scribby writes
        touch(root / "scribby_live_chunks_file_not_dir", OLD),
    ]
    os.utime(keep[1].parent, (time.time() - OLD,) * 2)

    live_capture.sweep_stale_live_leftovers(str(recordings), str(root))

    for p in keep:
        assert p.exists(), p


def test_sweep_skips_excluded_and_recently_modified_entries(tmp_path):
    root, recordings = tmp_path, tmp_path / "Scribby" / "live_recordings"
    current = touch(recordings / "live_recording_2026-01-01_10-00-00.wav", OLD)
    fresh = touch(recordings / "live_recording_2026-01-01_11-00-00.wav")
    fresh_chunks = root / "scribby_live_chunks_fresh"
    touch(fresh_chunks / "chunk_00000.wav")

    live_capture.sweep_stale_live_leftovers(str(recordings), str(root), exclude=[str(current)])

    assert current.exists()
    assert fresh.exists()
    assert fresh_chunks.exists()


# ---------------------------------------------------------------- per-run deletion

def test_successful_run_of_a_live_recording_deletes_the_raw_wav(main_window, live_dir):
    wav = touch(live_dir / "live_recording_2026-01-01_10-00-00.wav")
    finish_run(main_window.task_tab, wav, 0)
    assert not wav.exists()


def test_successful_run_never_deletes_a_user_picked_file(main_window, live_dir, tmp_path):
    user_file = touch(tmp_path / "interview.wav")
    lookalike = touch(tmp_path / "live_recording_2026-01-01_10-00-00.wav")
    in_live_dir_other_name = touch(live_dir / "my_notes.wav")
    tt = main_window.task_tab
    for p in (user_file, lookalike, in_live_dir_other_name):
        finish_run(tt, p, 0)
        assert p.exists(), p


def test_successful_run_tolerates_a_locked_raw_wav(main_window, live_dir, monkeypatch):
    wav = touch(live_dir / "live_recording_2026-01-01_10-00-00.wav")

    def locked(path):
        raise PermissionError(32, "The process cannot access the file")

    monkeypatch.setattr(live_capture.os, "remove", locked)
    finish_run(main_window.task_tab, wav, 0)  # must not raise
    assert wav.exists()
    assert main_window.task_tab.status_label.text() == "Done"


# ---------------------------------------------------------------- main() wiring

def test_main_runs_the_startup_sweep_against_scribby_temp_locations(monkeypatch):
    import main as main_module

    calls = []
    monkeypatch.setattr(main_module.live_capture, "sweep_stale_live_leftovers",
                        lambda *a, **k: calls.append((a, k)))

    class FakeApp:
        def __init__(self, argv):
            pass

        def exec(self):
            return 0

    retention_checks = []

    class FakeTaskTab:
        def start_live_retention_checks(self):
            retention_checks.append(True)

    class FakeSettingsTab:
        def start_update_check(self, auto=False):
            return False  # main() also starts the weekly update check

    class FakeWindow:
        task_tab = FakeTaskTab()
        settings_tab = FakeSettingsTab()

        def resize(self, *a):
            pass

        def show(self):
            pass

    monkeypatch.setattr(main_module, "QApplication", FakeApp)
    monkeypatch.setattr(main_module, "MainWindow", FakeWindow)
    # Initial window geometry has its own tests (test_layout_followups.py);
    # it needs a real window's screen/frame, which FakeWindow doesn't have.
    monkeypatch.setattr(main_module, "place_on_screen", lambda win: None)
    monkeypatch.setattr(main_module.sys, "exit", lambda code=0: None)
    if main_module.sys.platform == "win32":
        import ctypes
        monkeypatch.setattr(ctypes.windll.shell32, "SetCurrentProcessExplicitAppUserModelID", lambda *_: 0)

    main_module.main()

    assert len(calls) == 1
    args, _kwargs = calls[0]
    assert args[0] == task_tab.LIVE_RECORDINGS_TEMP_DIR
    assert retention_checks == [True]
