# coding: utf-8
"""Pure live-audio capture logic (C6 Phase 1) -- no Qt. Imports soundcard
(see Task 1) only inside open_default_microphone() (the same "lazy import"
principle summarize.py/transcript_export.py already use for their own
heavy/platform-specific dependencies), so WindowSlicer/SessionRecorder/
write_wav_chunk remain testable even before soundcard is physically
installed."""
import logging
import os
import re
import shutil
import stat
import time
import wave

import numpy as np

logger = logging.getLogger(__name__)

LIVE_SAMPLE_RATE = 16000

# Names this app gives its own live-recording leftovers -- the ONLY things
# sweep_stale_live_leftovers() below will ever delete. The raw session WAV
# (task_tab.py's _start_live_recording, "live_recording_<timestamp>.wav"
# inside LIVE_RECORDINGS_TEMP_DIR) and LiveCaptureWorker's per-session chunk
# directory (tempfile.mkdtemp(prefix=LIVE_CHUNK_DIR_PREFIX), holding only
# "chunk_<index>.wav" files). Matched strictly so transcript/summary outputs
# that land next to the WAV ("live_recording_<timestamp>_transcript_
# speakers.txt", "..._summary.txt", ...) and other apps' temp files never do.
LIVE_RECORDING_PREFIX = "live_recording_"
LIVE_CHUNK_DIR_PREFIX = "scribby_live_chunks_"
# [0-9], not \d: in a str pattern \d also matches non-ASCII digits
# (Arabic-Indic, fullwidth, ...), i.e. names this app can never write.
_LIVE_RECORDING_NAME_RE = re.compile(r"live_recording_[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{2}-[0-9]{2}-[0-9]{2}\.wav")
_CHUNK_FILE_NAME_RE = re.compile(r"chunk_[0-9]+\.wav")
# Startup sweep only removes leftovers untouched for this long -- the guard
# for "belongs to a session that is still running" in ANOTHER Scribby
# instance (an active chunk dir gets a new file every LIVE_WINDOW_STRIDE_
# SECONDS; an open session WAV is additionally locked on Windows, which
# remove_live_recording() already tolerates).
LIVE_LEFTOVER_MIN_AGE_SECONDS = 15 * 60
# User decision 2026-11-07 ("option C"): a raw session WAV kept after a
# failed or cancelled run (so Start can retry it) is deleted at the FIRST of
# a successful retry, an explicit Discard, or this many hours after the
# recording was last written (its mtime). Enforced by the startup sweep and
# by TaskTab's periodic in-app check; the consent text and the status line
# quote this value, so change it only together with them.
LIVE_FAILED_RETENTION_HOURS = 24
LIVE_FAILED_RETENTION_SECONDS = LIVE_FAILED_RETENTION_HOURS * 3600
# live-transcription-plan.md section 4.2 / feature-roadmap.md's C6 mini-spike
# -- live-validated values, do not invent different ones without cause.
LIVE_WINDOW_SECONDS = 3.0
LIVE_WINDOW_STRIDE_SECONDS = 2.5


class WindowSlicer:
    """Turns a stream of incoming int16 mono PCM blocks into a sequence of
    overlapping windows (LIVE_WINDOW_SECONDS long, each next one starting
    LIVE_WINDOW_STRIDE_SECONDS of new audio later, 0.5s overlap). No I/O, no
    soundcard import -- plain numpy arrays in and out, tested against
    synthetic audio (see test_live_capture.py) without a real microphone.

    Known, accepted transient: the very first interval (window 0 -> window 1)
    is LIVE_WINDOW_SECONDS - LIVE_WINDOW_STRIDE_SECONDS shorter than the
    nominal stride (the buffer is still filling up to the full
    LIVE_WINDOW_SECONDS at the moment window 0 becomes ready) -- a one-time
    cosmetic startup quirk that doesn't affect boundary dedup (the extra
    overlap is handled by live_dedup.merge_window() the same as normal).
    From window 1 onward the interval is consistently LIVE_WINDOW_STRIDE_SECONDS."""

    def __init__(self, sample_rate=LIVE_SAMPLE_RATE,
                 window_seconds=LIVE_WINDOW_SECONDS, stride_seconds=LIVE_WINDOW_STRIDE_SECONDS):
        self.sample_rate = sample_rate
        self.window_samples = int(window_seconds * sample_rate)
        self.stride_samples = int(stride_seconds * sample_rate)
        self._buffer = np.zeros(0, dtype=np.int16)
        self._next_index = 0
        self._samples_since_last_window = 0

    def push(self, block: np.ndarray):
        """`block`: 1-D int16 numpy array of new samples. Returns a list of
        `(index, window)` for each window boundary crossed by this call
        (almost always 0 or 1; more than 1 only if `block` is unusually
        large, e.g. after a capture pause)."""
        self._buffer = np.concatenate([self._buffer, block])
        self._samples_since_last_window += len(block)
        windows = []
        while (
            self._samples_since_last_window >= self.stride_samples
            and len(self._buffer) >= self.window_samples
        ):
            window = self._buffer[-self.window_samples:].copy()
            windows.append((self._next_index, window))
            self._next_index += 1
            self._samples_since_last_window -= self.stride_samples
        # The buffer only keeps the last window_samples -- the full session
        # recording happens separately, incrementally, through
        # SessionRecorder (see below), not in this object: RAM here is
        # always bounded by one window's length (a few seconds), regardless
        # of total session duration.
        if len(self._buffer) > self.window_samples:
            self._buffer = self._buffer[-self.window_samples:]
        return windows


class SessionRecorder:
    """Incrementally records the FULL session to disk -- a deliberate choice
    to keep only the last window in RAM (WindowSlicer above), not the whole
    session: a live recording can run arbitrarily long, and RAM-buffering
    the whole session would repeat the same risk class already documented in
    CLAUDE.md for decode_audio ("whisper feature extraction ~3.35 GB/hour"),
    just without an upper bound on duration. Each write() call goes straight
    to disk."""

    def __init__(self, path, sample_rate=LIVE_SAMPLE_RATE):
        self._wav = wave.open(str(path), "wb")
        self._wav.setnchannels(1)
        self._wav.setsampwidth(2)  # int16
        self._wav.setframerate(sample_rate)
        self.path = str(path)

    def write(self, block: np.ndarray):
        self._wav.writeframes(block.astype(np.int16).tobytes())

    def close(self):
        self._wav.close()


def write_wav_chunk(path, samples: np.ndarray, sample_rate=LIVE_SAMPLE_RATE):
    """Writes ONE live window as a standalone small WAV file -- this is what
    LiveCaptureWorker (gui_pyside/workers.py) drops into a temp folder and
    hands to the engine (--live-session) via audio_path in the NDJSON
    command."""
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(samples.astype(np.int16).tobytes())


def is_live_recording_name(name):
    """True for exactly the raw-session-WAV file names this app creates."""
    return bool(_LIVE_RECORDING_NAME_RE.fullmatch(name))


class RefusedLeftoverDelete(OSError):
    """The path failed the re-check right before a delete (wrong kind, a
    link/junction, foreign content) and was left alone."""


def _lstat(path):
    """os.lstat() or None if the path is gone. Other OSErrors propagate."""
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None


def _is_link_or_reparse_point(st):
    """A symlink, a junction or any other reparse point. On Windows,
    os.lstat() reports a junction as a plain directory (S_ISDIR, not
    S_ISLNK; checked on Python 3.12.0), so the reparse attribute is what
    tells them apart."""
    return stat.S_ISLNK(st.st_mode) or bool(
        getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _is_plain_file_stat(st):
    return st is not None and stat.S_ISREG(st.st_mode) and not _is_link_or_reparse_point(st)


def _log_delete_failure(path, error):
    # Base name only: the full path contains the Windows user name.
    logger.warning("Could not delete live-recording leftover %s: %s",
                   os.path.basename(path), error.__class__.__name__)


def remove_live_recording(path):
    """Best-effort delete of ONE raw Live recording file. Returns True when
    the file is gone (deleted now, or already missing), False when it was
    left in place. Never raises: a Windows file lock (the engine or another
    program still has it open) is logged and skipped -- the retention
    enforcers get another go at it.

    Deletes by kind (B1, SECURITY-TRUST-BOUNDARY.md section 14 (b)): the
    path is re-checked right before the delete and must be a plain regular
    file -- not a directory, symlink or junction -- and the delete is
    os.remove(), which never recurses. A recording name swapped for a
    directory between a caller's check and this call is therefore refused,
    not emptied (the old shared helper picked rmtree for a directory). A
    swap in the tiny window after this re-check still can't recurse:
    os.remove() fails on a directory and only unlinks a link.

    A raw recording (exact is_live_recording_name() match, plain file) that
    is read-only -- set by the user or a sync/backup tool -- gets its
    read-only attribute cleared and one more delete attempt; without that it
    would survive every sweep and the retention limit would silently not
    hold for it. Callers only pass paths inside the live-recordings folder
    (the sweep's recordings_dir, TaskTab's _is_live_recording_path() checks,
    the capture worker's own session WAV). Nothing else is ever chmod-ed."""
    try:
        st = _lstat(path)
        if st is None:
            return True
        if not _is_plain_file_stat(st):
            raise RefusedLeftoverDelete("not a plain file")
        try:
            os.remove(path)
        except PermissionError:
            if not _is_plain_recording_file(path):
                raise
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            os.remove(path)
        return True
    except OSError as e:
        _log_delete_failure(path, e)
        return False


def remove_live_chunk_dir(path):
    """Best-effort delete of ONE LiveCaptureWorker chunk directory. Returns
    True when it is gone, False when it was left in place; never raises.

    Re-validated right before the delete (B1): a real directory -- not a
    symlink or junction -- whose entries are all regular files named
    chunk_<n>.wav (_is_own_chunk_dir()). Anything else is refused instead of
    rmtree()-d. shutil.rmtree() itself never follows a nested link."""
    try:
        st = _lstat(path)
        if st is None:
            return True
        if not stat.S_ISDIR(st.st_mode) or _is_link_or_reparse_point(st):
            raise RefusedLeftoverDelete("not a plain directory")
        if not _is_own_chunk_dir(path):
            raise RefusedLeftoverDelete("not a Live chunk directory")
        shutil.rmtree(path)
        return True
    except OSError as e:
        _log_delete_failure(path, e)
        return False


def _is_plain_recording_file(path):
    try:
        st = _lstat(path)
    except OSError:
        return False
    return is_live_recording_name(os.path.basename(path)) and _is_plain_file_stat(st)


def _is_own_chunk_dir(path):
    """Everything inside is a regular FILE named chunk_<n>.wav -- a
    sub-directory (or a link) with a chunk-like name makes the directory
    not ours, since shutil.rmtree() would delete whatever it holds."""
    try:
        with os.scandir(path) as entries:
            return all(_CHUNK_FILE_NAME_RE.fullmatch(entry.name) and entry.is_file(follow_symlinks=False)
                       for entry in entries)
    except OSError:
        return False


def sweep_stale_live_leftovers(recordings_dir, chunks_root, exclude=(),
                               min_age_seconds=LIVE_LEFTOVER_MIN_AGE_SECONDS,
                               recording_retention_seconds=LIVE_FAILED_RETENTION_SECONDS, now=None):
    """Cleanup of raw Live audio left behind (consent text: the raw
    recording is kept only to produce that session's transcript, or up to
    LIVE_FAILED_RETENTION_HOURS after a failed/cancelled run for a retry):
    raw session WAVs directly inside `recordings_dir` and LiveCaptureWorker
    chunk directories directly inside `chunks_root` (the system temp dir;
    None skips chunk dirs entirely -- TaskTab's in-app check). Only names
    matched by is_live_recording_name()/LIVE_CHUNK_DIR_PREFIX are
    considered, and a chunk directory only if everything in it is a
    chunk_<n>.wav -- nothing else in either directory is ever touched.
    Skips `exclude` (paths in use right now), recordings modified within
    `recording_retention_seconds` (never less than `min_age_seconds`) and
    chunk dirs modified within `min_age_seconds`. Best-effort throughout;
    returns the list of removed paths."""
    now = time.time() if now is None else now
    excluded = {os.path.normcase(os.path.abspath(p)) for p in exclude if p}
    recording_age = max(min_age_seconds, recording_retention_seconds)
    candidates = []
    for folder, wanted in ((recordings_dir, "recording"), (chunks_root, "chunks")):
        if folder is None:
            continue
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for name in names:
            path = os.path.join(folder, name)
            if wanted == "recording":
                ok = is_live_recording_name(name) and os.path.isfile(path)
            else:
                ok = name.startswith(LIVE_CHUNK_DIR_PREFIX) and os.path.isdir(path) and _is_own_chunk_dir(path)
            if ok and os.path.normcase(os.path.abspath(path)) not in excluded:
                if wanted == "recording":
                    candidates.append((path, recording_age, remove_live_recording))
                else:
                    candidates.append((path, min_age_seconds, remove_live_chunk_dir))
    removed = []
    # Each candidate is deleted by the kind it was listed as -- the remover
    # re-checks that kind itself (B1: the path can change in between).
    for path, min_age, remove in candidates:
        try:
            if now - os.path.getmtime(path) < min_age:
                continue
        except OSError:
            continue
        if remove(path):
            removed.append(path)
    return removed


def open_default_microphone():
    """Thin adapter over soundcard -- the only place in this module that
    imports it (see module docstring). Returns the soundcard default-
    microphone object; the caller (LiveCaptureWorker) opens
    `.recorder(samplerate=...)` itself as a context manager.

    [VERIFIED 2026-09-22 against the actually installed soundcard 0.4.6 in
    venv_gui, both venv312/venv_gui: sc.default_microphone() and the C6
    spike's sc.get_microphone(id=<same id>, include_loopback=True) both
    return the same class, soundcard.mediafoundation._Microphone, with an
    identical `.recorder(samplerate, channels=None, blocksize=None,
    exclusive_mode=False)` signature. Calling .recorder(samplerate=16000)
    returns a soundcard.mediafoundation._Recorder that is a real context
    manager (__enter__/__exit__) exposing .record() -- so this adapter's
    return value is interchangeable with the spike's get_microphone() path
    for the caller's purposes (LiveCaptureWorker only ever needs
    `.recorder(samplerate=...)` on the result)."""
    import soundcard as sc

    return sc.default_microphone()
