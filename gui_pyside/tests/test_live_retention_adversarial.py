# coding: utf-8
"""Adversarial QA of the raw Live WAV retention (user decision 2026-11-07,
"option C"), beyond test_live_retention.py / test_live_recording_cleanup.py.

Two layers:
- the pure sweep (live_capture.sweep_stale_live_leftovers): boundary at
  exactly 24 h, clock going backwards, hostile directory contents, locked and
  read-only files, junctions;
- TaskTab behaviour around a kept WAV: expiry racing a running retry, Discard
  while the file is locked, Discard of a queued WAV in the middle of a batch,
  two kept WAVs at once, an app restart, a failed retry.

Everything runs in tmp_path stand-ins for %TEMP% (the real
%TEMP%\\Scribby is never touched) and no microphone is opened.

Tests marked xfail(strict=True) pin a REAL defect found on 2026-11-07 that
this QA pass was not allowed to fix (product code is out of scope for it):
they document the expected behaviour and turn into XPASS -> failure the moment
the defect is fixed, which is the signal to drop the marker.
"""
import os
import subprocess
import sys
import time
import types

import pytest
from PySide6.QtWidgets import QMessageBox

import live_capture
import task_tab

HOUR = 3600
DAY = 24 * HOUR
WINDOWS_ONLY = pytest.mark.skipif(sys.platform != "win32", reason="Windows file-locking semantics")


def _touch(path, age_seconds=0.0, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    mtime = time.time() - age_seconds
    os.utime(path, (mtime, mtime))
    return path


def _stamp(n):
    return f"live_recording_2026-01-01_10-00-{n:02d}.wav"


@pytest.fixture
def live_dir(monkeypatch, tmp_path):
    d = tmp_path / "Scribby" / "live_recordings"
    d.mkdir(parents=True)
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(d))
    return d


def _wav(live_dir, n=0, age_seconds=0.0):
    return _touch(live_dir / _stamp(n), age_seconds)


def _finish_run(tt, path, code):
    tt.audio_path = str(path)
    tt._start_time = time.time()
    tt._on_finished(code)


class _FakeWorker:
    """Stands in for a running TranscribeWorker/SummarizeWorker."""

    def isRunning(self):
        return True

    def stop(self):
        pass


@pytest.fixture
def busy(main_window):
    """Context for 'a batch run is in flight' that always unwinds, so the
    window's closeEvent never waits on the fake."""
    tt = main_window.task_tab

    def start(summary=False):
        if summary:
            tt._summarize_worker = _FakeWorker()
        else:
            tt._worker = _FakeWorker()
        return tt

    yield start
    tt._worker = None
    tt._summarize_worker = None


@pytest.fixture
def say(monkeypatch):
    """Answers the Discard confirmation, recording every question asked."""
    asked = []

    def set_answer(yes):
        reply = QMessageBox.StandardButton.Yes if yes else QMessageBox.StandardButton.No
        monkeypatch.setattr(task_tab.QMessageBox, "question",
                            lambda *a, **k: asked.append(a) or reply)
        return asked

    return set_answer


# ======================================================================
# Sweep: the 24 h boundary and the clock
# ======================================================================

T0 = 1_700_000_000.0  # fixed epoch seconds: no wall clock, no timezone, no DST in play


def _fixed_mtime(path, mtime):
    os.utime(path, (mtime, mtime))
    return path


def test_boundary_exactly_24h_is_expired_and_one_second_less_is_kept(tmp_path):
    rec = tmp_path / "rec"
    exact = _fixed_mtime(_touch(rec / _stamp(0)), T0)
    just_under = _fixed_mtime(_touch(rec / _stamp(1)), T0 + 1)

    removed = live_capture.sweep_stale_live_leftovers(str(rec), None, now=T0 + DAY)

    # "kept for up to 24 hours": at exactly 24 h it is expired, 24 h minus 1 s survives.
    assert not exact.exists()
    assert just_under.exists()
    assert removed == [str(exact)]


@pytest.mark.parametrize("age", [DAY - 1, DAY - 0.001, DAY - 3600, 0, 1])
def test_boundary_younger_than_24h_is_kept(tmp_path, age):
    rec = tmp_path / "rec"
    f = _fixed_mtime(_touch(rec / _stamp(0)), T0)
    assert live_capture.sweep_stale_live_leftovers(str(rec), None, now=T0 + age) == []
    assert f.exists()


def test_boundary_in_app_check_uses_the_same_limit(main_window, live_dir, monkeypatch):
    tt = main_window.task_tab
    fake_clock = types.SimpleNamespace(time=lambda: T0 + DAY)
    monkeypatch.setattr(live_capture, "time", fake_clock)
    expired = _fixed_mtime(_wav(live_dir, 0), T0)
    kept = _fixed_mtime(_wav(live_dir, 1), T0 + 1)

    tt._expire_retained_live_recordings()

    assert not expired.exists()
    assert kept.exists()


def test_boundary_is_pure_epoch_arithmetic_not_local_time(tmp_path):
    """No datetime/localtime in the comparison: shifting 'now' by whole hours
    in either direction moves the verdict exactly by that many hours, which is
    what makes a DST jump (+-1 h of wall-clock) or a timezone change a non-event."""
    rec = tmp_path / "rec"
    f = _fixed_mtime(_touch(rec / _stamp(0)), T0)
    assert live_capture.sweep_stale_live_leftovers(str(rec), None, now=T0 + DAY - HOUR) == []
    assert f.exists()
    assert live_capture.sweep_stale_live_leftovers(str(rec), None, now=T0 + DAY + HOUR) == [str(f)]


@pytest.mark.parametrize("ahead", [1, 3600, 10 * DAY, 10 * 365 * DAY])
def test_clock_going_backwards_never_deletes_and_never_crashes(tmp_path, ahead):
    """mtime in the FUTURE (the clock was set back, or a file copied from a
    machine running ahead): now - mtime is negative, so it is 'young' -- kept,
    for recordings and for chunk dirs alike."""
    rec = tmp_path / "rec"
    root = tmp_path / "root"
    wav = _fixed_mtime(_touch(rec / _stamp(0)), T0 + ahead)
    chunks = root / "scribby_live_chunks_future"
    _touch(chunks / "chunk_00000.wav")
    _fixed_mtime(chunks, T0 + ahead)

    removed = live_capture.sweep_stale_live_leftovers(str(rec), str(root), now=T0)

    assert removed == []
    assert wav.exists() and chunks.exists()


def test_clock_going_backwards_in_app_check_keeps_the_selection(main_window, live_dir):
    tt = main_window.task_tab
    wav = _wav(live_dir, 0, age_seconds=-3 * HOUR)  # modified 3 h in the future
    tt._on_file_chosen(str(wav))

    tt._expire_retained_live_recordings()

    assert wav.exists()
    assert tt.audio_path == str(wav)


def test_retention_never_drops_below_the_15_minute_active_session_guard(tmp_path):
    rec = tmp_path / "rec"
    f = _fixed_mtime(_touch(rec / _stamp(0)), T0)
    # A caller asking for a 60 s retention still gets the 15 min floor.
    assert live_capture.sweep_stale_live_leftovers(
        str(rec), None, recording_retention_seconds=60, now=T0 + 14 * 60) == []
    assert f.exists()
    assert live_capture.sweep_stale_live_leftovers(
        str(rec), None, recording_retention_seconds=60, now=T0 + 15 * 60) == [str(f)]


# ======================================================================
# Sweep: what must and must not be deleted
# ======================================================================

OLD = 3 * DAY


def test_a_zero_byte_recording_follows_the_same_age_rule(tmp_path):
    rec = tmp_path / "rec"
    old = _touch(rec / _stamp(0), OLD, data=b"")
    young = _touch(rec / _stamp(1), HOUR, data=b"")

    live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert not old.exists()
    assert young.exists()


def test_a_directory_named_like_a_recording_is_never_touched(tmp_path):
    rec = tmp_path / "rec"
    folder = rec / _stamp(0)
    _touch(folder / "precious.txt", OLD)
    os.utime(folder, (time.time() - OLD, time.time() - OLD))

    removed = live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert removed == []
    assert (folder / "precious.txt").exists()


NEAR_MISSES = [
    "live_recording_2026-01-01_10-00-00.wav.bak",
    "live_recording_2026-01-01_10-00-00.wav.tmp",
    "live_recording_2026-01-01_10-00-00.WAV",          # exact-name regex is case-sensitive
    "live_recording_2026-01-01_10-00-00.wave",
    "live_recording_2026-01-01_10-00-00.wav.wav",
    "live_recording_2026-01-01_10-00-00",
    "live_recording_2026-1-1_10-00-00.wav",             # un-padded fields
    "live_recording_2026-01-01_10-00.wav",
    "live_recording_2026-01-01 10-00-00.wav",
    "live_recording_20260101_100000.wav",
    "live_recording_2026-01-01_10-00-00_transcript_speakers.txt",
    "live_recording_2026-01-01_10-00-00_result.json",
    "live_recording_2026-01-01_10-00-00_summary.txt",
    "live_summary_2026-01-01_10-00-00.txt",
    "xlive_recording_2026-01-01_10-00-00.wav",
    " live_recording_2026-01-01_10-00-00.wav",
    "live_recording_2026-01-01_10-00-00.wav​",     # zero-width space
    "Live_Recording_2026-01-01_10-00-00.wav",
    "live_recording_2026-01-01_10-00-00-1.wav",
    "recording.wav",
    "interview.wav",
]


@pytest.mark.parametrize("name", NEAR_MISSES)
def test_near_miss_names_are_never_deleted(tmp_path, name):
    rec = tmp_path / "rec"
    f = _touch(rec / name, OLD)

    removed = live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert removed == []
    assert f.exists()


@pytest.mark.parametrize("name", [
    "live_recording_2026-01-01_10-00-00.wav",
    "live_recording_1999-12-31_23-59-59.wav",
    "live_recording_2099-12-31_00-00-00.wav",
])
def test_exact_names_the_app_creates_are_matched(name):
    assert live_capture.is_live_recording_name(name)


def test_the_recording_pattern_matches_only_what_time_strftime_can_write():
    """What _start_live_recording writes: time.strftime("%Y-%m-%d_%H-%M-%S")."""
    written = f"{live_capture.LIVE_RECORDING_PREFIX}{time.strftime('%Y-%m-%d_%H-%M-%S')}.wav"
    assert live_capture.is_live_recording_name(written)


@pytest.mark.parametrize("digits", ["٠١", "０１"])
def test_non_ascii_digits_are_not_a_recording_name(tmp_path, digits):
    """Was a P4 defect (fixed 2026-11-07): \\d also matched non-ASCII digits."""
    rec = tmp_path / "rec"
    name = f"live_recording_20{digits}-01-01_10-00-00.wav"
    f = _touch(rec / name, OLD)

    live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert f.exists()


# ---------------------------------------------------------------- chunk directories

def _chunk_dir(root, name, files=("chunk_00000.wav",), age=OLD):
    d = root / name
    for f in files:
        _touch(d / f, age)
    os.utime(d, (time.time() - age, time.time() - age))
    return d


def test_chunk_dir_with_an_extra_file_survives_whole(tmp_path):
    root = tmp_path / "root"
    d = _chunk_dir(root, "scribby_live_chunks_extra", ("chunk_00000.wav", "chunk_00001.wav", "notes.txt"))

    live_capture.sweep_stale_live_leftovers(None, str(root))

    assert (d / "notes.txt").exists()
    assert (d / "chunk_00000.wav").exists() and (d / "chunk_00001.wav").exists()


@pytest.mark.parametrize("extra", ["chunk_00000.wav.bak", "chunk_.wav", "Chunk_0.wav", "chunk_a.wav", "chunk_0.mp3"])
def test_chunk_dir_with_a_near_miss_file_survives(tmp_path, extra):
    root = tmp_path / "root"
    d = _chunk_dir(root, "scribby_live_chunks_x", ("chunk_00000.wav", extra))
    live_capture.sweep_stale_live_leftovers(None, str(root))
    assert d.exists()


@pytest.mark.parametrize("name", [
    "Scribby_live_chunks_x", "scribby_live_chunk_x", "xscribby_live_chunks_x", "scribby-live-chunks-x",
])
def test_chunk_dir_with_a_near_miss_prefix_survives(tmp_path, name):
    root = tmp_path / "root"
    d = _chunk_dir(root, name)
    live_capture.sweep_stale_live_leftovers(None, str(root))
    # Windows paths are case-insensitive but the prefix test is str.startswith.
    assert d.exists()


def test_a_recent_chunk_dir_with_only_old_files_is_kept_by_its_own_mtime(tmp_path):
    """The directory's mtime (a new chunk was just added) is what counts, not
    the age of the files inside it."""
    root = tmp_path / "root"
    d = _chunk_dir(root, "scribby_live_chunks_active", ("chunk_00000.wav",), age=OLD)
    os.utime(d, (time.time() - 60, time.time() - 60))
    live_capture.sweep_stale_live_leftovers(None, str(root))
    assert d.exists()


def test_chunk_dir_holding_a_sub_directory_named_like_a_chunk_is_not_swept(tmp_path):
    """Was a P4 defect (fixed 2026-11-07): only entry NAMES were checked."""
    root = tmp_path / "root"
    d = root / "scribby_live_chunks_nested"
    precious = _touch(d / "chunk_0.wav" / "precious.txt", OLD)
    os.utime(d, (time.time() - OLD, time.time() - OLD))

    live_capture.sweep_stale_live_leftovers(None, str(root))

    assert precious.exists()


@WINDOWS_ONLY
def test_a_junction_named_like_a_chunk_dir_never_deletes_its_target(tmp_path):
    """mklink /J needs no privilege. The target holds only chunk_N.wav names, so
    it passes the 'own chunk dir' test through the junction: the sweep must
    not delete what the junction points at."""
    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "somewhere_else"
    precious = _touch(target / "chunk_1.wav", OLD)
    os.utime(target, (time.time() - OLD, time.time() - OLD))
    junction = root / "scribby_live_chunks_junction"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(target)], capture_output=True)
    if made.returncode != 0 or not junction.exists():
        pytest.skip("could not create a junction here")

    live_capture.sweep_stale_live_leftovers(None, str(root))

    assert precious.exists()
    assert target.exists()


def test_a_symlinked_recording_never_deletes_its_target(tmp_path):
    rec = tmp_path / "rec"
    rec.mkdir()
    target = _touch(tmp_path / "elsewhere" / "user_audio.wav", OLD)
    link = rec / _stamp(0)
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks need a privilege this account lacks")

    live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert target.exists()


def test_a_symlinked_chunk_dir_never_deletes_its_target(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "elsewhere"
    precious = _touch(target / "chunk_0.wav", OLD)
    os.utime(target, (time.time() - OLD, time.time() - OLD))
    try:
        os.symlink(target, root / "scribby_live_chunks_link", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks need a privilege this account lacks")

    live_capture.sweep_stale_live_leftovers(None, str(root))

    assert precious.exists()


# ---------------------------------------------------------------- locked / read-only / missing

@WINDOWS_ONLY
def test_a_really_locked_expired_recording_survives_and_the_rest_is_still_swept(tmp_path):
    rec = tmp_path / "rec"
    locked = _touch(rec / _stamp(0), OLD)
    other = _touch(rec / _stamp(1), OLD)

    with open(locked, "rb"):  # a real handle: Windows refuses the delete
        removed = live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert locked.exists()
    assert not other.exists()
    assert removed == [str(other)]
    # Handle released: the next sweep (next tick / next start) gets it.
    assert live_capture.sweep_stale_live_leftovers(str(rec), None) == [str(locked)]


def test_sweep_survives_missing_unreadable_and_file_as_directory(tmp_path):
    a_file = _touch(tmp_path / "not_a_dir", OLD)
    assert live_capture.sweep_stale_live_leftovers(str(tmp_path / "missing"), str(tmp_path / "nope")) == []
    assert live_capture.sweep_stale_live_leftovers(str(a_file), str(a_file)) == []
    assert live_capture.sweep_stale_live_leftovers(None, None) == []


def test_a_file_that_vanishes_between_listing_and_stat_is_skipped(tmp_path, monkeypatch):
    rec = tmp_path / "rec"
    gone = _touch(rec / _stamp(0), OLD)
    other = _touch(rec / _stamp(1), OLD)
    real_getmtime = os.path.getmtime

    def vanish(path):
        if os.path.basename(path) == gone.name:
            os.remove(path)
        return real_getmtime(path)

    monkeypatch.setattr(live_capture.os.path, "getmtime", vanish)
    removed = live_capture.sweep_stale_live_leftovers(str(rec), None)

    assert not other.exists()
    assert removed == [str(other)]


@WINDOWS_ONLY
def test_a_read_only_expired_recording_is_still_deleted(tmp_path):
    """Was a P4 defect (fixed 2026-11-07): the read-only attribute blocked
    every sweep."""
    import stat

    rec = tmp_path / "rec"
    f = _touch(rec / _stamp(0), OLD)
    os.chmod(f, stat.S_IREAD)
    try:
        live_capture.sweep_stale_live_leftovers(str(rec), None)
        assert not f.exists()
    finally:
        if f.exists():
            os.chmod(f, stat.S_IWRITE)


# ======================================================================
# TaskTab: expiry racing a run
# ======================================================================

def test_expiry_leaves_the_file_of_a_running_retry_alone_and_the_queue_intact(main_window, live_dir, busy, tmp_path):
    tt = busy()
    running = _wav(live_dir, 0, age_seconds=2 * DAY)
    tt.audio_path = str(running)
    tt._run_snapshot = tt._current_inputs_snapshot()
    queued_old = _wav(live_dir, 1, age_seconds=2 * DAY)
    queued_user = _touch(tmp_path / "b.wav")
    tt._batch_queue.extend([task_tab.QueuedFile(str(queued_old), {}), task_tab.QueuedFile(str(queued_user), {})])

    tt._expire_retained_live_recordings()

    assert running.exists(), "the file a run is reading must survive its expiry"
    assert tt.audio_path == str(running)
    assert not queued_old.exists()
    assert [q.path for q in tt._batch_queue] == [str(queued_user)]
    # the run itself was not disturbed
    assert tt._worker is not None


def test_expiry_also_protects_the_file_while_its_summary_is_running(main_window, live_dir, busy):
    tt = busy(summary=True)
    wav = _wav(live_dir, 0, age_seconds=2 * DAY)
    tt.audio_path = str(wav)
    tt._run_snapshot = tt._current_inputs_snapshot()

    tt._expire_retained_live_recordings()

    assert wav.exists()


def test_expiry_does_not_touch_the_wav_of_a_live_session_being_recorded(main_window, live_dir):
    tt = main_window.task_tab
    session = _wav(live_dir, 0, age_seconds=2 * DAY)  # artificially old
    tt._live_session_wav_path = str(session)
    tt._live_capture_worker = _FakeWorker()
    try:
        tt._expire_retained_live_recordings()
    finally:
        tt._live_capture_worker = None
        tt._live_session_wav_path = None
    assert session.exists()


def test_expiry_of_the_current_kept_wav_while_a_live_session_records_is_clean(main_window, live_dir):
    tt = main_window.task_tab
    kept = _wav(live_dir, 0, age_seconds=2 * DAY)
    tt._on_file_chosen(str(kept))
    session = _wav(live_dir, 1, age_seconds=0)
    tt._live_session_wav_path = str(session)
    tt._live_capture_worker = _FakeWorker()
    try:
        tt._expire_retained_live_recordings()
    finally:
        tt._live_capture_worker = None
        tt._live_session_wav_path = None

    assert not kept.exists()
    assert session.exists()
    assert tt.audio_path is None


@WINDOWS_ONLY
def test_expiry_with_a_really_locked_file_keeps_it_and_the_selection_then_deletes_it_next_tick(main_window, live_dir):
    """Nothing is running from the app's point of view, but another process
    (a second Scribby instance mid-retry, an antivirus scan) holds the file."""
    tt = main_window.task_tab
    wav = _wav(live_dir, 0, age_seconds=2 * DAY)
    tt._on_file_chosen(str(wav))
    status_before = tt.status_label.text()

    with open(wav, "rb"):
        tt._expire_retained_live_recordings()
        assert wav.exists()
        assert tt.audio_path == str(wav)
        assert tt.status_label.text() == status_before  # no false "was deleted" message

    tt._expire_retained_live_recordings()
    assert not wav.exists()
    assert tt.audio_path is None
    assert "24 hour" in tt.status_label.text()


def test_expiry_never_touches_outputs_or_other_files_in_the_live_folder(main_window, live_dir):
    tt = main_window.task_tab
    stem = "live_recording_2026-01-01_10-00-00"
    keep = [
        _touch(live_dir / f"{stem}_transcript_speakers.txt", 5 * DAY),
        _touch(live_dir / f"{stem}_result.json", 5 * DAY),
        _touch(live_dir / "live_summary_2026-01-01_10-00-00.txt", 5 * DAY),
        _touch(live_dir / "interview.wav", 5 * DAY),
    ]
    chunks = live_dir.parent / "scribby_live_chunks_x"
    _touch(chunks / "chunk_0.wav", 5 * DAY)
    os.utime(chunks, (time.time() - 5 * DAY,) * 2)

    tt._expire_retained_live_recordings()

    assert all(p.exists() for p in keep)
    assert chunks.exists()  # the in-app check never looks at chunk dirs


def test_a_queued_recording_that_expired_is_not_started_by_the_batch(main_window, live_dir, tmp_path, busy):
    tt = busy()
    running = tmp_path / "a.wav"
    _touch(running)
    tt.audio_path = str(running)
    old = _wav(live_dir, 0, age_seconds=2 * DAY)
    tt._batch_queue.append(task_tab.QueuedFile(str(old), {}))
    tt._expire_retained_live_recordings()
    tt._worker = None  # the run ends

    started = []
    tt._on_run_clicked = lambda: started.append(tt.audio_path)
    tt._maybe_advance_queue()

    assert started == []
    assert not old.exists()


# ======================================================================
# TaskTab: Discard
# ======================================================================

@WINDOWS_ONLY
def test_discard_while_the_file_is_really_locked_keeps_everything_then_works_once_released(main_window, live_dir, say):
    tt = main_window.task_tab
    wav = _wav(live_dir, 0)
    tt._on_file_chosen(str(wav))
    say(True)

    with open(wav, "rb"):
        tt._on_clear_selection()
        assert wav.exists()
        assert tt.audio_path == str(wav)
        assert "couldn't delete" in tt.status_label.text().lower()
        assert tt.dropzone.clear_btn.toolTip() == "Discard live recording"

    tt._on_clear_selection()
    assert not wav.exists()
    assert tt.audio_path is None
    assert tt.status_label.text() == "Live recording discarded"


def test_discard_of_a_queued_wav_mid_batch_leaves_the_running_file_and_the_rest_of_the_queue(
        main_window, live_dir, tmp_path, busy, say):
    tt = busy()
    running = _touch(tmp_path / "running.wav")
    tt.audio_path = str(running)
    tt._run_snapshot = tt._current_inputs_snapshot()
    before = _touch(tmp_path / "before.wav")
    live = _wav(live_dir, 0)
    after = _touch(tmp_path / "after.wav")
    tt._batch_queue.extend(task_tab.QueuedFile(str(p), {}) for p in (before, live, after))
    tt._batch_active = True
    tt._update_queue_ui()
    asked = say(True)

    tt._remove_from_queue(str(live))

    assert len(asked) == 1
    assert not live.exists()
    assert [q.path for q in tt._batch_queue] == [str(before), str(after)]
    assert tt.audio_path == str(running)
    assert tt._worker is not None, "Discard must not stop the in-flight run"
    assert tt._batch_active is True
    assert before.exists() and after.exists() and running.exists()


def test_declined_discard_mid_batch_changes_nothing(main_window, live_dir, tmp_path, busy, say):
    tt = busy()
    tt.audio_path = str(_touch(tmp_path / "running.wav"))
    live = _wav(live_dir, 0)
    tt._batch_queue.append(task_tab.QueuedFile(str(live), {}))
    tt._update_queue_ui()
    say(False)

    tt._remove_from_queue(str(live))

    assert live.exists()
    assert [q.path for q in tt._batch_queue] == [str(live)]


def test_discard_of_a_queued_wav_that_is_already_gone_just_unqueues_it(main_window, live_dir, tmp_path, busy, say):
    tt = busy()
    tt.audio_path = str(_touch(tmp_path / "running.wav"))
    live = _wav(live_dir, 0)
    tt._batch_queue.append(task_tab.QueuedFile(str(live), {}))
    live.unlink()  # expired / removed by the user between render and click
    asked = say(True)

    tt._remove_from_queue(str(live))

    assert asked == [], "no question for a file that no longer exists"
    assert tt._batch_queue == []


def test_the_queued_discard_does_not_stop_a_batch_whose_current_file_is_a_kept_wav(main_window, live_dir, say):
    """Idle, current file = kept WAV A, queued kept WAV B: B's own x discards
    only B (one question), A stays selected and still reads 'Discard'."""
    tt = main_window.task_tab
    a, b = _wav(live_dir, 0), _wav(live_dir, 1)
    tt._on_file_chosen(str(a))
    tt._batch_queue.append(task_tab.QueuedFile(str(b), {}))
    tt._update_queue_ui()
    asked = say(True)

    tt._remove_from_queue(str(b))

    assert len(asked) == 1
    assert a.exists() and not b.exists()
    assert tt.audio_path == str(a)
    assert tt.dropzone.clear_btn.toolTip() == "Discard live recording"


def test_clear_button_with_two_kept_wavs_discards_both_after_one_confirmation(main_window, live_dir, say):
    tt = main_window.task_tab
    a, b = _wav(live_dir, 0), _wav(live_dir, 1)
    tt._on_file_chosen(str(a))
    tt._batch_queue.append(task_tab.QueuedFile(str(b), {}))
    asked = say(True)

    tt._on_clear_selection()

    assert len(asked) == 1
    assert not a.exists() and not b.exists()
    assert tt.audio_path is None and tt._batch_queue == []


@WINDOWS_ONLY
def test_partial_discard_failure_does_not_leave_the_selection_on_a_deleted_file(main_window, live_dir, say):
    """Was a P3 defect (fixed 2026-11-07): a partial Discard failure left the
    selection on the WAV that WAS deleted."""
    tt = main_window.task_tab
    current, queued = _wav(live_dir, 0), _wav(live_dir, 1)
    tt._on_file_chosen(str(current))
    tt._batch_queue.append(task_tab.QueuedFile(str(queued), {}))
    say(True)

    with open(queued, "rb"):  # the queued one is locked, the current one is not
        tt._on_clear_selection()

        assert tt.audio_path is None or os.path.isfile(tt.audio_path), (
            f"selection still points at a deleted recording: {tt.audio_path}")
        # the locked one stays reachable and discardable, and the user is told
        assert tt.audio_path == str(queued) and tt._batch_queue == []
        assert tt.dropzone.clear_btn.toolTip() == "Discard live recording"
        assert "couldn't delete" in tt.status_label.text().lower()

    tt._on_clear_selection()  # released: the retry works
    assert not queued.exists() and tt.audio_path is None


# ======================================================================
# TaskTab: two kept WAVs / a new Live session while one is kept
# ======================================================================

def test_new_live_session_does_not_orphan_a_kept_wav_that_is_selected(main_window, live_dir):
    """Was a P3 defect (fixed 2026-11-07): the idle branch replaced the kept
    WAV. Now the new session runs and the kept one is queued right behind it."""
    tt = main_window.task_tab
    a, b = _wav(live_dir, 0), _wav(live_dir, 1)
    tt._on_file_chosen(str(a))
    started = []
    tt._start_transcription_worker = lambda: started.append(tt.audio_path)  # no real engine

    tt._on_live_session_finished(str(b))

    reachable = {tt.audio_path} | {q.path for q in tt._batch_queue}
    assert str(a) in reachable, "kept recording A is no longer reachable from the UI"
    assert str(b) in reachable
    assert started == [str(b)]
    assert [q.path for q in tt._batch_queue] == [str(a)]


def test_new_live_session_with_a_queued_kept_wav_puts_the_current_one_first(main_window, live_dir):
    tt = main_window.task_tab
    a, b, c = _wav(live_dir, 0), _wav(live_dir, 1), _wav(live_dir, 2)
    tt._on_file_chosen(str(a))
    tt._batch_queue.append(task_tab.QueuedFile(str(b), {}))
    tt._start_transcription_worker = lambda: None

    tt._on_live_session_finished(str(c))

    assert tt.audio_path == str(c)
    assert [q.path for q in tt._batch_queue] == [str(a), str(b)]


def test_new_live_session_replaces_an_ordinary_picked_file_as_before(main_window, live_dir, tmp_path):
    """Only a KEPT raw WAV is protected; a user's own file exists elsewhere."""
    tt = main_window.task_tab
    user_file = _touch(tmp_path / "interview.wav")
    b = _wav(live_dir, 1)
    tt._on_file_chosen(str(user_file))
    tt._start_transcription_worker = lambda: None

    tt._on_live_session_finished(str(b))

    assert tt.audio_path == str(b)
    assert tt._batch_queue == []


def test_new_live_session_while_busy_queues_behind_and_keeps_the_kept_wav(main_window, live_dir, busy):
    tt = busy()
    a, b = _wav(live_dir, 0), _wav(live_dir, 1)
    tt.audio_path = str(a)

    tt._on_live_session_finished(str(b))

    assert tt.audio_path == str(a)
    assert [q.path for q in tt._batch_queue] == [str(b)]
    assert a.exists() and b.exists()


def test_two_kept_wavs_each_survive_a_failed_run_of_the_other(main_window, live_dir):
    tt = main_window.task_tab
    a, b = _wav(live_dir, 0), _wav(live_dir, 1)
    _finish_run(tt, a, 1)
    _finish_run(tt, b, -1)
    assert a.exists() and b.exists()
    assert str(live_dir) in tt.status_label.text()


# ======================================================================
# TaskTab: failed retry does not extend the retention; restart behaviour
# ======================================================================

def test_a_failed_retry_neither_touches_the_file_nor_extends_its_retention(main_window, live_dir):
    tt = main_window.task_tab
    wav = _wav(live_dir, 0, age_seconds=23 * HOUR)
    mtime_before = os.path.getmtime(wav)

    _finish_run(tt, wav, 1)   # the retry fails
    _finish_run(tt, wav, -1)  # and is cancelled the next time

    assert os.path.getmtime(wav) == mtime_before, "a failed run must not rewrite/touch the kept WAV"
    # 2 h later the original 24 h clock (not a restarted one) has run out.
    removed = live_capture.sweep_stale_live_leftovers(str(live_dir), None, now=time.time() + 2 * HOUR)
    assert removed == [str(wav)]


def test_a_failed_retry_after_expiry_started_reports_cleanly(main_window, live_dir):
    """The file expired and was deleted while the retry was in flight on
    another path (a second instance): the failure handler must not crash."""
    tt = main_window.task_tab
    wav = _wav(live_dir, 0)
    wav.unlink()
    _finish_run(tt, wav, 1)
    assert "Stopped" in tt.status_label.text()


def _second_window():
    from main import MainWindow

    return MainWindow()


def test_restart_keeps_a_young_kept_wav_and_it_can_be_picked_retried_and_discarded(main_window, live_dir, say):
    young = _wav(live_dir, 0, age_seconds=10 * HOUR)
    old = _wav(live_dir, 1, age_seconds=30 * HOUR)

    # "app start": exactly what main() does, against the stand-in folder.
    live_capture.sweep_stale_live_leftovers(str(live_dir), str(live_dir.parent / "chunks_root"))
    assert young.exists() and not old.exists()

    win = _second_window()  # the "restarted" app
    try:
        tt = win.task_tab
        assert tt.audio_path is None  # nothing is auto-selected after a restart
        # The user finds the folder (the status line named it) and drops/browses the file:
        tt._on_files_chosen([str(young)])
        assert tt.audio_path == str(young)
        assert tt.dropzone.clear_btn.toolTip() == "Discard live recording"

        # A successful retry deletes it, as before.
        _finish_run(tt, young, 0)
        assert not young.exists()
    finally:
        win.close()
        win.deleteLater()


def test_restart_then_discard_of_the_kept_wav(main_window, live_dir, say):
    young = _wav(live_dir, 0, age_seconds=10 * HOUR)
    win = _second_window()
    try:
        tt = win.task_tab
        tt._on_files_chosen([str(young)])
        say(True)
        tt._on_clear_selection()
        assert not young.exists()
        assert tt.audio_path is None
    finally:
        win.close()
        win.deleteLater()


def test_a_kept_wav_older_than_24h_at_restart_is_gone_before_the_window_exists(main_window, live_dir):
    old = _wav(live_dir, 0, age_seconds=25 * HOUR)
    live_capture.sweep_stale_live_leftovers(str(live_dir), None)
    win = _second_window()
    try:
        assert not old.exists()
        assert win.task_tab.audio_path is None
    finally:
        win.close()
        win.deleteLater()


def test_a_user_file_with_a_recording_like_name_elsewhere_is_never_treated_as_kept(main_window, live_dir, tmp_path, say):
    """Right name, wrong folder: not a raw Live WAV, so no Discard semantics
    and no deletion on the clear button or after a successful run."""
    tt = main_window.task_tab
    lookalike = _touch(tmp_path / "Downloads" / _stamp(0), 5 * DAY)
    tt._on_file_chosen(str(lookalike))
    asked = say(True)
    assert tt.dropzone.clear_btn.toolTip() == "Clear selection"

    tt._on_clear_selection()
    assert asked == []
    assert lookalike.exists()

    _finish_run(tt, lookalike, 0)
    assert lookalike.exists()
    tt._expire_retained_live_recordings()
    assert lookalike.exists()


# ======================================================================
# Retention status lines in every UI locale (runtime strings, not the consent text)
# ======================================================================

ALL_UI_LOCALES = ["ru", "zh_CN", "hi", "es", "fr", "ar", "pt_BR", "de"]


@pytest.mark.parametrize("locale", ALL_UI_LOCALES)
def test_retention_status_lines_render_fully_in_every_locale(main_window, live_dir, locale):
    """The three failed/cancelled-run status lines and the expiry line carry
    {code}/{folder} and a %n plural: in each locale they must be translated,
    with every placeholder resolved and the real folder and hour count in."""
    tt = main_window.task_tab
    st = main_window.settings_tab
    try:
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData(locale))

        wav = _wav(live_dir, 0)
        _finish_run(tt, wav, 1)
        failed = tt.status_label.text()

        tt._batch_queue.append(task_tab.QueuedFile(str(wav), {}))
        tt._hold_queue_after_stop = True
        tt._maybe_advance_queue()
        stopped = tt.status_label.text()

        expired_wav = _wav(live_dir, 1, age_seconds=2 * DAY)
        tt._reset_file_selection()
        tt._on_file_chosen(str(expired_wav))
        tt._expire_retained_live_recordings()
        expired = tt.status_label.text()

        for line in (failed, stopped, expired):
            assert "%n" not in line and "{" not in line and "}" not in line, line
            assert "hour" not in line.lower(), line  # no English fallback left
            assert "24" in line, line
        assert str(live_dir) in failed and str(live_dir) in stopped
        assert "1" in failed  # the exit code
    finally:
        tt._batch_queue = []
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))
