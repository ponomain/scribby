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

import pytest

import live_capture
import task_tab

# Past the 24 h retention limit for raw recordings (and the 15 min one for
# chunk dirs) -- exactly 24 h would sit on the boundary.
OLD = time.time() - 48 * 3600


def _touch(path, mtime=OLD, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.utime(path, (mtime, mtime))
    return path


def _age_dir(path, mtime=OLD):
    os.utime(path, (mtime, mtime))


@pytest.fixture
def temp_root(tmp_path):
    recordings = tmp_path / "Scribby" / "live_recordings"
    recordings.mkdir(parents=True)
    return tmp_path, recordings


# ---------------------------------------------------------------- startup sweep

def test_sweep_removes_stale_raw_recordings_and_chunk_dirs(temp_root):
    root, recordings = temp_root
    wav = _touch(recordings / "live_recording_2026-01-01_10-00-00.wav")
    chunks = root / "scribby_live_chunks_ab12cd34"
    _touch(chunks / "chunk_00000.wav")
    _touch(chunks / "chunk_00001.wav")
    _age_dir(chunks)

    live_capture.sweep_stale_live_leftovers(str(recordings), str(root))

    assert not wav.exists()
    assert not chunks.exists()


def test_sweep_never_touches_anything_that_is_not_scribby_live_leftovers(temp_root):
    root, recordings = temp_root
    keep = [
        # transcript/summary outputs written next to the WAV when no
        # output folder is set -- user data, not a raw recording
        _touch(recordings / "live_recording_2026-01-01_10-00-00_transcript_speakers.txt"),
        _touch(recordings / "live_recording_2026-01-01_10-00-00_result.json"),
        _touch(recordings / "live_recording_2026-01-01_10-00-00_summary.txt"),
        _touch(recordings / "interview.wav"),
        _touch(root / "live_recording_2026-01-01_10-00-00.wav"),  # not inside the live dir
        _touch(root / "scribby-live-redos-a_gkap8q" / "chunk_00000.wav"),  # other prefix
        _touch(root / "scribby_c3_live_807nlwuj" / "x.wav"),
        _touch(root / "someapp_tmp" / "chunk_00000.wav"),
        # right prefix, but holds something Scribby never writes there
        _touch(root / "scribby_live_chunks_foreign" / "notes.txt"),
    ]
    for p in keep:
        _age_dir(p.parent)
    _touch(root / "scribby_live_chunks_file_not_dir")

    live_capture.sweep_stale_live_leftovers(str(recordings), str(root))

    for p in keep:
        assert p.exists(), p
    assert (root / "scribby_live_chunks_file_not_dir").exists()


def test_sweep_skips_excluded_and_recently_modified_entries(temp_root):
    root, recordings = temp_root
    current = _touch(recordings / "live_recording_2026-01-01_10-00-00.wav")
    fresh = _touch(recordings / "live_recording_2026-01-01_11-00-00.wav", mtime=time.time())
    fresh_chunks = root / "scribby_live_chunks_fresh"
    _touch(fresh_chunks / "chunk_00000.wav", mtime=time.time())

    live_capture.sweep_stale_live_leftovers(str(recordings), str(root), exclude=[str(current)])

    assert current.exists()
    assert fresh.exists()
    assert fresh_chunks.exists()


def test_sweep_is_best_effort_on_locked_files_and_missing_dirs(temp_root, monkeypatch):
    root, recordings = temp_root
    locked = _touch(recordings / "live_recording_2026-01-01_10-00-00.wav")
    other = _touch(recordings / "live_recording_2026-01-01_12-00-00.wav")
    real_remove = os.remove

    def remove(path):
        if os.path.basename(path) == locked.name:
            raise PermissionError(32, "The process cannot access the file")
        real_remove(path)

    monkeypatch.setattr(live_capture.os, "remove", remove)

    live_capture.sweep_stale_live_leftovers(str(recordings), str(root))
    live_capture.sweep_stale_live_leftovers(str(root / "missing"), str(root / "missing_too"))

    assert locked.exists()
    assert not other.exists()


# ---------------------------------------------------------------- per-run deletion

@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


def _finish_run(tt, path, code):
    tt.audio_path = str(path)
    tt._start_time = time.time()
    tt._on_finished(code)


def test_successful_run_of_a_live_recording_deletes_the_raw_wav(main_window, live_dir):
    wav = _touch(live_dir / "live_recording_2026-01-01_10-00-00.wav", mtime=time.time())
    _finish_run(main_window.task_tab, wav, 0)
    assert not wav.exists()


@pytest.mark.parametrize("code", [1, -1, 15])
def test_failed_or_cancelled_run_keeps_the_raw_wav_for_a_retry(main_window, live_dir, code):
    wav = _touch(live_dir / "live_recording_2026-01-01_10-00-00.wav", mtime=time.time())
    _finish_run(main_window.task_tab, wav, code)
    assert wav.exists()


def test_successful_run_never_deletes_a_user_picked_file(main_window, live_dir, tmp_path):
    user_file = _touch(tmp_path / "interview.wav", mtime=time.time())
    lookalike = _touch(tmp_path / "live_recording_2026-01-01_10-00-00.wav", mtime=time.time())
    in_live_dir_other_name = _touch(live_dir / "my_notes.wav", mtime=time.time())
    tt = main_window.task_tab
    for p in (user_file, lookalike, in_live_dir_other_name):
        _finish_run(tt, p, 0)
        assert p.exists(), p


def test_successful_run_tolerates_a_locked_raw_wav(main_window, live_dir, monkeypatch):
    wav = _touch(live_dir / "live_recording_2026-01-01_10-00-00.wav", mtime=time.time())

    def locked(path):
        raise PermissionError(32, "The process cannot access the file")

    monkeypatch.setattr(live_capture.os, "remove", locked)
    _finish_run(main_window.task_tab, wav, 0)  # must not raise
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
