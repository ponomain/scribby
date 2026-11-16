# coding: utf-8
"""B1 (SECURITY-TRUST-BOUNDARY.md section 14 (b), 2026-11-10): Live leftovers
are deleted by KIND, re-validated right before the delete.

The old remove_live_leftover(path) decided file vs. directory at delete time
(isdir -> rmtree), while its recording callers had checked "is a file"
earlier. A recording name swapped for a real directory in between got that
directory's contents deleted recursively. Now:
- remove_live_recording(): a plain regular file only, os.remove(), never
  recursive, never a link/junction;
- remove_live_chunk_dir(): a real directory (not a link/junction) holding
  only chunk_<n>.wav files, checked again right before rmtree().

Everything runs in tmp_path; the real %TEMP%\\Scribby is never touched and no
microphone is opened.
"""
import os
import subprocess
import sys
import time

import pytest

import live_capture
import task_tab

OLD = 3 * 24 * 3600
WINDOWS_ONLY = pytest.mark.skipif(sys.platform != "win32", reason="mklink /J is Windows-only")
STAMP = "live_recording_2026-01-01_10-00-00.wav"


def _touch(path, age=0.0, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    t = time.time() - age
    os.utime(path, (t, t))
    return path


def _swap_file_for_dir(path):
    """Replaces the recording file with a real directory holding a canary."""
    os.remove(path)
    os.mkdir(path)
    canary = os.path.join(path, "precious.txt")
    with open(canary, "w") as f:
        f.write("must survive")
    return canary


def _junction(link, target):
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
    if made.returncode != 0 or not os.path.isdir(link):
        pytest.skip("could not create a junction here")


# ---------------------------------------------------------------- direct API

def test_remove_live_recording_deletes_a_plain_file(tmp_path):
    f = _touch(tmp_path / STAMP)
    assert live_capture.remove_live_recording(str(f)) is True
    assert not f.exists()


def test_remove_live_recording_of_a_missing_file_is_done(tmp_path):
    assert live_capture.remove_live_recording(str(tmp_path / STAMP)) is True


def test_remove_live_recording_never_recurses_into_a_directory(tmp_path):
    d = tmp_path / STAMP
    canary = _touch(d / "precious.txt")
    assert live_capture.remove_live_recording(str(d)) is False
    assert canary.exists()


@WINDOWS_ONLY
def test_remove_live_recording_refuses_a_junction(tmp_path):
    target = tmp_path / "elsewhere"
    canary = _touch(target / "precious.txt")
    link = tmp_path / "rec" / STAMP
    link.parent.mkdir()
    _junction(link, target)

    assert live_capture.remove_live_recording(str(link)) is False
    assert canary.exists()


def test_remove_live_chunk_dir_deletes_its_own_dir(tmp_path):
    d = tmp_path / "scribby_live_chunks_a"
    _touch(d / "chunk_00000.wav")
    _touch(d / "chunk_00001.wav")
    assert live_capture.remove_live_chunk_dir(str(d)) is True
    assert not d.exists()


def test_remove_live_chunk_dir_of_a_missing_dir_is_done(tmp_path):
    assert live_capture.remove_live_chunk_dir(str(tmp_path / "scribby_live_chunks_gone")) is True


def test_remove_live_chunk_dir_revalidates_contents_at_delete_time(tmp_path):
    d = tmp_path / "scribby_live_chunks_a"
    _touch(d / "chunk_00000.wav")
    canary = _touch(d / "notes.docx")  # appeared after the caller's check
    assert live_capture.remove_live_chunk_dir(str(d)) is False
    assert canary.exists()


def test_remove_live_chunk_dir_refuses_a_file(tmp_path):
    f = _touch(tmp_path / "scribby_live_chunks_a")
    assert live_capture.remove_live_chunk_dir(str(f)) is False
    assert f.exists()


@WINDOWS_ONLY
def test_remove_live_chunk_dir_refuses_a_junction(tmp_path):
    target = tmp_path / "elsewhere"
    canary = _touch(target / "chunk_00001.wav")  # passes the content check through the junction
    link = tmp_path / "root" / "scribby_live_chunks_j"
    link.parent.mkdir()
    _junction(link, target)

    assert live_capture.remove_live_chunk_dir(str(link)) is False
    assert canary.exists()


def test_the_ambiguous_helper_is_gone():
    assert not hasattr(live_capture, "remove_live_leftover")


# ---------------------------------------------------------------- sweep: swap between check and delete

def test_sweep_does_not_recurse_into_a_recording_swapped_for_a_directory(tmp_path, monkeypatch):
    rec = tmp_path / "rec"
    f = _touch(rec / STAMP, OLD)
    canaries = []
    real_getmtime = os.path.getmtime

    def swap_then_getmtime(path):
        # getmtime runs between the candidate check (is a file) and the delete
        if os.path.basename(path) == STAMP and os.path.isfile(path):
            mtime = real_getmtime(path)
            canaries.append(_swap_file_for_dir(path))
            return mtime
        return real_getmtime(path)

    monkeypatch.setattr(live_capture.os.path, "getmtime", swap_then_getmtime)
    removed = live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert canaries and os.path.exists(canaries[0])
    assert os.path.isdir(f)
    assert removed == []


# ---------------------------------------------------------------- TaskTab: Discard / success

@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


def test_discard_does_not_recurse_into_a_recording_swapped_for_a_directory(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    wav = _touch(live_dir / STAMP)
    tt._on_file_chosen(str(wav))
    canaries = []

    def confirm_and_swap(count=1):
        # The user is looking at the confirmation; the file is swapped now.
        canaries.append(_swap_file_for_dir(str(wav)))
        return True

    monkeypatch.setattr(tt, "_confirm_discard_live_recording", confirm_and_swap)
    tt._on_clear_selection()

    assert canaries and os.path.exists(canaries[0])


def test_successful_run_does_not_recurse_into_a_directory_with_the_recording_name(main_window, live_dir):
    tt = main_window.task_tab
    d = live_dir / STAMP
    canary = _touch(d / "precious.txt")
    tt.audio_path = str(d)
    tt._start_time = time.time()

    tt._on_finished(0)

    assert canary.exists()
