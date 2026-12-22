# coding: utf-8
"""
Subprocess workers for system_scan.py and the transcription engine.

Same invocation contract as the retired CustomTkinter GUI's
_run_scan: run the script under venv312's python (the
CUDA/torch environment — kept separate from whatever venv runs the GUI
itself), parse the last stdout line as JSON. Ported from a threading.Thread +
queue + root.after() poll loop to a QThread that emits a Qt signal on
completion — same subprocess contract, Qt-native delivery instead of polling.
"""
import collections
import copy
import ctypes
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
from PySide6.QtCore import QCoreApplication, QThread, Signal

from live_capture import (
    LIVE_CHUNK_DIR_PREFIX,
    LIVE_SAMPLE_RATE,
    SessionRecorder,
    WindowSlicer,
    open_default_microphone,
    remove_live_chunk_dir,
    remove_live_recording,
    write_wav_chunk,
)
from live_dedup import merge_window
from transcript_export import strip_bidi_controls, summary_plain_text

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUI_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON_EXE = os.path.join(BASE_DIR, "venv312", "Scripts", "python.exe")
SCAN_SCRIPT = os.path.join(BASE_DIR, "system_scan.py")
SCRIPT_PATH = os.path.join(BASE_DIR, "transcribe_with_speakers.py")
PII_REDACTION_SCRIPT = os.path.join(GUI_DIR, "pii_redaction.py")

# Live transcription -- model for the
# live ASR loop: not large-v3 (the batch model used for post-Stop
# finalization), chosen for predictable cold-start and tail latency, not
# raw speed (measured in a Live mini-spike).
LIVE_MODEL = "small"

# Backlog policy for live windows (LiveTranscribeWorker): at most this many
# windows are written to the engine and not yet answered, and at most
# LIVE_MAX_PENDING_WINDOWS more wait in the GUI process; when the engine
# falls further behind, the OLDEST pending window is dropped (logged). Live
# text is a disposable preview -- the authoritative transcript is the batch
# pass over the full recording after Stop -- so a fresher preview beats a
# complete-but-ever-later one. With a 4.5 s window stride this bounds the
# preview's lag to roughly 4 windows (~18 s of audio).
LIVE_MAX_IN_FLIGHT_WINDOWS = 2
LIVE_MAX_PENDING_WINDOWS = 2

# When the live engine exits on its own with an error, TaskTab quotes ONE line
# of its output in the "Live transcription stopped" dialog. The worker keeps
# only the last few plain (non-[LIVE...]) lines, and the quoted line is
# sanitized and capped (sanitize_engine_line) -- never a traceback dump.
LIVE_ENGINE_TAIL_LINES = 20
LIVE_ENGINE_MESSAGE_MAX_CHARS = 300

# C0/C1 control characters (newlines, tabs, ESC sequences, NUL, ...).
_CONTROL_CHARS_RE = re.compile("[\x00-\x1f\x7f-\x9f]")


def sanitize_engine_line(text, max_chars=LIVE_ENGINE_MESSAGE_MAX_CHARS):
    """One line of engine output made safe to show in a dialog: bidi
    override/isolate controls removed (transcript_export.strip_bidi_controls,
    the app's single chokepoint for them), control characters turned into
    spaces, whitespace collapsed, and at most `max_chars` characters (an
    ellipsis marks a cut)."""
    text = strip_bidi_controls(text or "")
    text = " ".join(_CONTROL_CHARS_RE.sub(" ", text).split())
    if len(text) > max_chars:
        text = text[:max_chars - 1].rstrip() + "…"
    return text

# ReDoS guard (QA, 2026-09-14) -- how long a redaction
# pass (built-in patterns + any user-added custom ones) is allowed to run
# before RedactionWorker gives up on it and reports a timeout instead of
# letting it run forever. Generous relative to a normal pass (live
# verification measured 0.5s for an 8 MB transcript
# with only well-behaved patterns) -- this only ever gets hit by a
# genuinely pathological custom regex, not real usage.
REDACTION_TIMEOUT_SECONDS = 15

# summarize.py (project root, alongside transcribe_with_speakers.py) runs
# in-process in this venv (venv_gui) rather than as a venv312 subprocess --
# see that module's own docstring for why. Needs BASE_DIR on sys.path since
# it isn't inside the gui_pyside package.
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


# ------------------------------------------------------------------ child-process lifetime
#
# Child processes must not outlive the app (2026-11-05). Every child process
# this module starts goes through _spawn_child(), which does two things:
#
# 1. Registers it, so MainWindow can end all of them when the app closes
#    (terminate_child_processes(), from closeEvent() and _force_exit()).
#    Before this, system-scan children ran through subprocess.run()
#    with no handle kept, and os._exit() at the deferred-close cap left them
#    running as orphans.
# 2. On Windows, puts it in its own Job Object with
#    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE. Only this process holds the job
#    handle, so when the GUI dies for ANY reason (crash, ggml abort(), Task
#    Manager, os._exit) the OS closes the handle and kills the child and
#    everything it started. Verified on this machine (Windows 11 26200,
#    nested jobs): the venv launcher stub Popen returns, the real
#    interpreter it starts and that interpreter's own children all landed
#    in the job and all died on CloseHandle. Plain Popen.terminate() on the
#    stub, by contrast, killed the interpreter but left the interpreter's
#    own children running -- so stopping a child also goes through the job
#    (TerminateJobObject) to end the whole tree.
#
#    One job per child, on purpose: AssignProcessToJobObject() on a process
#    that is already in a job (the venv launcher puts its interpreter in
#    one) only works if the target job is empty or already in that
#    process's job chain, so a single shared job would fail from the
#    second child on.
#
#    The child is assigned right after Popen returns, so in theory it could
#    start a grandchild before that. Such a grandchild is outside our job
#    and falls back to the old behaviour (the venv launcher's own job still
#    ends the interpreter with the stub). Fail-open throughout: if any job
#    call fails, the failure is logged and the child runs untied, exactly
#    as before this change.

JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9  # JOBOBJECTINFOCLASS value
_PROCESS_TERMINATE = 0x0001
_PROCESS_SET_QUOTA = 0x0100


class _JobObjectBasicLimitInformation(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _JobObjectExtendedLimitInformation(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JobObjectBasicLimitInformation),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


_kernel32_cache = []


def _kernel32():
    """A private kernel32 handle with explicit signatures (HANDLEs are
    pointer-sized; ctypes' default int would truncate them on 64-bit). A
    separate WinDLL instance, so setting argtypes here can't affect other
    users of ctypes.windll.kernel32. None off Windows."""
    if sys.platform != "win32":
        return None
    if not _kernel32_cache:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle, bool_, dword = ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32
        k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        k32.CreateJobObjectW.restype = handle
        k32.SetInformationJobObject.argtypes = [handle, ctypes.c_int, ctypes.c_void_p, dword]
        k32.SetInformationJobObject.restype = bool_
        k32.OpenProcess.argtypes = [dword, bool_, dword]
        k32.OpenProcess.restype = handle
        k32.AssignProcessToJobObject.argtypes = [handle, handle]
        k32.AssignProcessToJobObject.restype = bool_
        k32.TerminateJobObject.argtypes = [handle, ctypes.c_uint]
        k32.TerminateJobObject.restype = bool_
        k32.CloseHandle.argtypes = [handle]
        k32.CloseHandle.restype = bool_
        _kernel32_cache.append(k32)
    return _kernel32_cache[0]


def _create_kill_on_close_job(pid):
    """A new kill-on-close Job Object holding process `pid`, or None (not
    Windows, no real pid, or any API failure -- logged, never raised)."""
    if not isinstance(pid, int):
        return None
    try:
        k32 = _kernel32()
        if k32 is None:
            return None
        job = k32.CreateJobObjectW(None, None)
        if not job:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            info = _JobObjectExtendedLimitInformation()
            info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not k32.SetInformationJobObject(
                    job, _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info)):
                raise ctypes.WinError(ctypes.get_last_error())
            process = k32.OpenProcess(_PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, pid)
            if not process:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                if not k32.AssignProcessToJobObject(job, process):
                    raise ctypes.WinError(ctypes.get_last_error())
            finally:
                k32.CloseHandle(process)
        except BaseException:
            k32.CloseHandle(job)  # the process isn't in it, so nothing is killed
            raise
        return job
    except Exception as e:  # noqa: BLE001 -- fail-open, see the section comment
        logger.warning(
            "Could not put child process %s in a kill-on-close job object (%s); "
            "it runs as before, but may outlive the app if the app crashes.", pid, e)
        return None


class _ChildRecord:
    __slots__ = ("process", "job", "stopped")

    def __init__(self, process, job):
        self.process = process
        self.job = job          # Windows job handle, or None
        self.stopped = False    # ended by _stop_child(), not by itself


_children_lock = threading.Lock()
_children = {}  # id(Popen) -> _ChildRecord, live children only


def _spawn_child(args, **popen_kwargs):
    """subprocess.Popen() plus registration and a kill-on-close job (see
    the section comment). The owner must call _release_child() once the
    process has exited."""
    process = subprocess.Popen(args, **popen_kwargs)
    record = _ChildRecord(process, _create_kill_on_close_job(getattr(process, "pid", None)))
    with _children_lock:
        _children[id(process)] = record
    return process


def _release_child(process):
    """Unregisters an exited child and closes its job handle (which also
    ends anything it left running). True if it was ended by _stop_child()
    rather than finishing by itself."""
    with _children_lock:
        record = _children.pop(id(process), None)
        if record is None:
            return False
        if record.job:
            _kernel32().CloseHandle(record.job)
            record.job = None
        return record.stopped


def _stop_child(process, kill=False):
    """Ends `process` and, through its job, everything it started.
    Safe on an already-exited or unregistered process."""
    with _children_lock:
        # Under the lock: _release_child() closes the job handle under the
        # same lock, so this can never use a stale (possibly reused) handle.
        record = _children.get(id(process))
        if record is not None:
            record.stopped = True
            if record.job:
                _kernel32().TerminateJobObject(record.job, 1)
    try:
        if kill:
            process.kill()
        else:
            process.terminate()
    except Exception:
        pass


def live_child_processes():
    """Popen objects of every registered child that hasn't been released."""
    with _children_lock:
        return [record.process for record in _children.values()]


def terminate_child_processes(timeout=2.0):
    """Ends every registered child process and its whole tree -- called by
    MainWindow when the app closes. Terminate first, then kill whatever is
    still alive after `timeout` seconds in total (the same call on Windows,
    SIGTERM then SIGKILL elsewhere). Returns how many children it ended.

    The owning workers notice their child is gone and wind down by
    themselves; _run_json_script() returns None for a child ended here, so
    an interrupted system scan is never reported or saved."""
    processes = live_child_processes()
    for process in processes:
        _stop_child(process)
    deadline = time.monotonic() + timeout
    for process in processes:
        try:
            process.wait(max(0.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except Exception:
                pass
        except Exception:
            pass
    if processes:
        logger.info("Ended %d child process(es) at app close.", len(processes))
    return len(processes)


# Settings -> General -> Offline mode: what an engine child gets in its env.
# huggingface_hub reads HF_HUB_OFFLINE (TRANSFORMERS_OFFLINE is its legacy
# alias) ONCE, at import, so it must be in the child's environment from the
# start. The GUI process itself never sets it on os.environ: summarize.py
# runs in THIS process, long after huggingface_hub was imported, and gets
# offline=True passed explicitly instead (see SummarizeWorker).
OFFLINE_ENV = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}


def venv312_child_env(*, unbuffered=False, offline=False):
    """Environment for a venv312 child (engine, system scan): this
    process's env plus the variables every such child needs. With
    offline=True the child also gets OFFLINE_ENV. With offline=False nothing
    is removed: an HF_HUB_OFFLINE the user set in their own environment
    still applies (the pre-setting way to go offline keeps working)."""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if unbuffered:
        env["PYTHONUNBUFFERED"] = "1"
    # Defense in depth for pyannote.audio's default-on usage telemetry --
    # the engine forces this off itself (see the comment above its
    # pyannote import); every venv312 child spawned from this module
    # gets it too, so nothing depends on that one line staying first.
    env["PYANNOTE_METRICS_ENABLED"] = "0"
    # huggingface_hub's optional usage telemetry: with HF_HUB_DISABLE_TELEMETRY
    # unset, every request header it builds (build_hf_headers -> user agent)
    # runs detect_agent(), which fetches https://huggingface.co/api/agent-harnesses
    # (at most once per 24 h, cached on disk) and adds the torch version to the
    # user agent. Read ONCE at import, so it goes in the child's env from the
    # start, Offline mode or not. setdefault, unlike the pyannote line above: a
    # user who explicitly set the variable (even to "0") keeps their value.
    env.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    # Windows without Developer Mode: huggingface_hub warns on every download
    # that the cache can't use symlinks -- a multi-line warning in the GUI log
    # the user can do nothing about (T16 #10). setdefault, as above.
    env.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    if offline:
        env.update(OFFLINE_ENV)
    return env


def _run_json_script(args, timeout):
    """Runs a venv312 script and returns its last stdout line parsed as
    JSON, or {"error": ...}. Returns None when the child was ended by
    terminate_child_processes() (the app is closing): that run has no
    result, and reporting it as an error would get it saved.

    The two errors this function makes up itself also carry "error_kind"
    ("failed_to_run" with "error_detail", or "empty_output"), so
    SettingsTab._render_system() shows them in the UI language and
    re-renders them on a language switch. "error" keeps the English text."""
    try:
        # The system scan makes no network call: offline mode is moot here.
        env = venv312_child_env()
        # Popen + communicate() rather than subprocess.run(): same result and
        # timeout behaviour, but the process is registered (see
        # _spawn_child) so closing the app can end it.
        process = _spawn_child(
            args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW, env=env,
        )
        try:
            try:
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                _stop_child(process, kill=True)
                process.communicate()
                raise
        finally:
            stopped = _release_child(process)
        if stopped:
            return None
        lines = (stdout or "").strip().splitlines()
        if lines:
            return json.loads(lines[-1])
        if stderr:
            return {"error": stderr}  # the script's own (English) output
        return {"error": "empty output", "error_kind": "empty_output"}
    except Exception as e:
        return {"error": f"Failed to run: {e}", "error_kind": "failed_to_run", "error_detail": str(e)}


DOWNLOAD_LINE_PREFIX = "[DOWNLOAD]"
_DOWNLOAD_KINDS = ("speech", "speaker")
DOWNLOAD_SIZE_MB_MAX = 1_000_000  # ~1 TB; the real models are at most a few GB


def parse_download_line(line):
    """One engine `[DOWNLOAD]<event>|<kind>[|<extra>]` line (installer spec
    6.7, `emit_download` in transcribe_with_speakers.py) as
    (event, kind, size_mb), or None for anything else -- never raises: this
    is another process's stdout.

    event: "start" (extra = size in MB, optional), "done" (no extra),
    "failed" / "failed_network". `failed|<kind>|network` becomes
    "failed_network"; a `failed` with any other marker stays "failed" (the
    neutral message, and the bar still comes back -- None here would leave
    it running until the process ends). kind: "speech" / "speaker"."""
    if not isinstance(line, str) or not line.startswith(DOWNLOAD_LINE_PREFIX):
        return None
    fields = line[len(DOWNLOAD_LINE_PREFIX):].strip().split("|")
    if len(fields) not in (2, 3) or fields[1] not in _DOWNLOAD_KINDS:
        return None
    event, kind = fields[0], fields[1]
    extra = fields[2] if len(fields) == 3 else None
    if event == "start":
        if extra is None:
            return ("start", kind, None)
        if not extra.isascii() or not extra.isdigit():
            return None
        size_mb = int(extra)
        # A bogus huge size is shown as "unknown" (it would also overflow
        # the int of LiveTranscribeWorker.download_event).
        return ("start", kind, size_mb if size_mb <= DOWNLOAD_SIZE_MB_MAX else None)
    if event == "done":
        return ("done", kind, None) if extra is None else None
    if event == "failed":
        return ("failed_network" if extra == "network" else "failed", kind, None)
    return None


# Lowercased substrings of torch/ctranslate2/CUDA error text. Out of memory is
# checked first: ctranslate2 reports it as "CUDA failed with error out of
# memory", which also contains the generic driver-error signature below.
_GPU_OOM_SIGNATURES = (
    "cuda out of memory", "cuda failed with error out of memory",
    "outofmemoryerror", "cublas_status_alloc_failed", "cudaerrormemoryallocation",
)
_GPU_UNUSABLE_SIGNATURES = (
    "no cuda-capable device", "cuda driver version is insufficient",
    "found no nvidia driver", "torch not compiled with cuda",
    "not compiled with cuda support", "no kernel image is available",
    "cuda failed with error", "cuda error:", "cudnn_status_",
)
_GPU_LIBRARY_MISSING = re.compile(
    r"(cublas|cudnn)\w*\.dll.*(not found|cannot be loaded|could not)"
    r"|(could not (load|locate)|cannot load).*(cublas|cudnn)\w*\.dll")


def classify_gpu_failure(line):
    """One line of engine output as "oom" (GPU memory ran out), "unusable"
    (no working CUDA, a driver or CUDA library error) or None."""
    if not isinstance(line, str):
        return None
    text = line.lower()
    if any(s in text for s in _GPU_OOM_SIGNATURES):
        return "oom"
    if any(s in text for s in _GPU_UNUSABLE_SIGNATURES) or _GPU_LIBRARY_MISSING.search(text):
        return "unusable"
    return None


def build_live_session_args(language, device, compute_type):
    """Engine launch command for --live-session mode -- no positional
    audio path (unlike TaskTab._build_args()),
    no --output-dir/--speakers/--prompt -- the final, speaker-labeled
    transcript of a live session is built by a COMPLETELY SEPARATE,
    ordinary TranscribeWorker after Stop (the Live design's "Variant A")."""
    return [
        PYTHON_EXE, SCRIPT_PATH, "--live-session",
        "--model", LIVE_MODEL,
        "--language", language,
        "--device", device,
        "--compute-type", compute_type,
    ]


class SystemScanWorker(QThread):
    done = Signal(dict)

    def run(self):
        result = _run_json_script([PYTHON_EXE, SCAN_SCRIPT], timeout=180)
        if result is not None:  # None: ended because the app is closing
            self.done.emit(result)


class TranscribeWorker(QThread):
    """Runs the transcription engine (transcribe_with_speakers.py) and streams
    its stdout line-by-line as it arrives, unlike SystemScanWorker
    above, which waits for the whole output (communicate())
    and only surface a single result once the process has already finished.
    The engine prints `[PROGRESS] stage|percent` lines plus plain log lines
    *while running*, and the Task tab needs to react to each one live
    (progress bar, status text, log panel) — hence incremental reads instead.

    Ported from the retired CustomTkinter GUI's _run_subprocess: same Popen
    args/env, including PYTHONUNBUFFERED=1 -- load-bearing: without it,
    CPython fully block-buffers stdout because it isn't a terminal, so log
    lines pile up in the child's buffer and arrive in a delayed burst instead
    of streaming, which reads as a UI hang even though nothing is actually
    stuck. Delivery is a per-line Qt signal instead of a queue.Queue polled
    by root.after().
    """
    line_received = Signal(str)
    finished_with_code = Signal(int)

    def __init__(self, args, parent=None, offline=False):
        super().__init__(parent)
        self.args = args
        # Settings -> General -> Offline mode, read when the run starts.
        self.offline = bool(offline)
        self.process = None
        self._stop_requested = threading.Event()

    def run(self):
        env = venv312_child_env(unbuffered=True, offline=self.offline)
        try:
            self.process = _spawn_child(
                self.args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW, env=env,
            )
        except Exception as e:
            self.line_received.emit(f"Failed to start: {e}\n")
            self.finished_with_code.emit(-1)
            return
        try:
            if self._stop_requested.is_set():
                # stop() ran while Popen was still starting (Start then an
                # immediate Stop) and found no process -- same race and fix as
                # LiveTranscribeWorker.run(); without it the engine ran the whole
                # file to the end.
                self._terminate()
            for line in self.process.stdout:
                self.line_received.emit(line)
            self.process.wait()
        finally:
            _release_child(self.process)
        self.finished_with_code.emit(self.process.returncode)

    def stop(self):
        """Stop button -> process.terminate(); run() will still observe the
        process exit normally and emit finished_with_code (non-zero). The
        flag covers a stop() that arrives before the process exists."""
        self._stop_requested.set()
        self._terminate()

    def stop_requested(self):
        """stop() was called (the user's Stop, the app closing): the non-zero
        exit code after it is expected, not a failure (T16 #8). Same contract
        as LiveTranscribeWorker.stop_requested()."""
        return self._stop_requested.is_set()

    def _terminate(self):
        # The whole tree, not just the venv launcher stub (see _stop_child).
        if self.process and self.process.poll() is None:
            _stop_child(self.process)


class LiveTranscribeWorker(QThread):
    """Live ASR loop (C6 Phase 1) -- owns the engine subprocess
    (--live-session, see build_live_session_args) AND the boundary-merge
    state (live_dedup.py): accumulates accepted text as [LIVE] lines
    arrive, emits the CUMULATIVE (not per-window) text via
    partial_result so the GUI can just call setPlainText() on every
    signal.

    Unlike TranscribeWorker, this HAS a submit_window() method -- the
    calling code (TaskTab, not this worker itself -- see Task 6 and the
    comment above about signal delivery between two QThreads with no
    event loop) feeds new windows as LiveCaptureWorker produces them.

    submit_window() only enqueues; a writer thread owned by this worker
    does the actual stdin writes (defect D, 2026-11-03: the write used to
    happen on the GUI thread, and an engine lagging behind filled the pipe
    and froze the whole GUI). Backlog policy: see LIVE_MAX_IN_FLIGHT_WINDOWS
    / LIVE_MAX_PENDING_WINDOWS -- the oldest pending window is dropped, with
    a log line, and counted in `dropped_windows`."""

    partial_result = Signal(str)   # cumulative merged live text
    # A [DOWNLOAD] line (parse_download_line): (event, kind, size_mb); size
    # is -1 when the line has none (a Qt int signal carries no None).
    download_event = Signal(str, str, int)
    finished_with_code = Signal(int)

    def __init__(self, args, parent=None, offline=False):
        super().__init__(parent)
        self.args = args
        self.offline = bool(offline)  # see TranscribeWorker
        self.process = None
        self._accepted_text = ""
        self._stop_requested = threading.Event()
        self._window_cond = threading.Condition()
        self._pending_windows = collections.deque()  # (index, wav_path), oldest first
        self._windows_in_flight = 0
        self._writer_done = False
        self.dropped_windows = 0
        # Last plain output lines of the engine (see last_engine_message);
        # written by this thread only, read by the GUI after finished_with_code.
        self._output_tail = collections.deque(maxlen=LIVE_ENGINE_TAIL_LINES)
        # The engine process could not be spawned at all (run() emitted -1).
        self.failed_to_start = False

    def run(self):
        env = venv312_child_env(unbuffered=True, offline=self.offline)
        try:
            self.process = _spawn_child(
                self.args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW, env=env,
            )
        except Exception as e:  # noqa: BLE001 -- any spawn failure, reported to TaskTab
            logger.warning("Live engine could not be started (%s).", type(e).__name__)
            self.failed_to_start = True
            self._output_tail.append(str(e))
            self.finished_with_code.emit(-1)
            return
        try:
            self._run_session()
        finally:
            _release_child(self.process)
        self.finished_with_code.emit(self.process.returncode)

    def _run_session(self):
        if self._stop_requested.is_set():
            # stop() ran while Popen was still starting (Start then a quick
            # Stop) and saw no process to terminate -- without this the
            # engine would run on, blocked reading stdin, and this thread
            # would never finish.
            self._terminate()
        writer = threading.Thread(target=self._write_windows, name="live-window-writer", daemon=True)
        writer.start()
        for line in self.process.stdout:
            if line.startswith(DOWNLOAD_LINE_PREFIX):
                # Machine protocol, not a log line: never in _output_tail
                # (last_engine_message must quote the engine's own words).
                parsed = parse_download_line(line)
                if parsed is not None:
                    event, kind, size_mb = parsed
                    self.download_event.emit(event, kind, -1 if size_mb is None else size_mb)
                continue
            if line.startswith("[LIVE]") or line.startswith("[LIVE-ERROR]"):
                # Either one answers exactly one window command (see the
                # engine's run_live_session) -- frees an in-flight slot.
                with self._window_cond:
                    self._windows_in_flight = max(0, self._windows_in_flight - 1)
                    self._window_cond.notify_all()
            if line.startswith("[LIVE]"):
                try:
                    payload = json.loads(line[len("[LIVE]"):])
                except ValueError:
                    continue
                self._accepted_text, _appended = merge_window(self._accepted_text, payload.get("text") or "")
                self.partial_result.emit(self._accepted_text)
            elif not line.startswith("[LIVE"):
                # Plain log lines (model loading, "Live session ready.", an
                # ERROR: message, a traceback) are not shown while the engine
                # runs, but the last few are kept: if it exits with an error,
                # TaskTab quotes one of them (last_engine_message).
                stripped = line.strip()
                if stripped:
                    self._output_tail.append(stripped)
            # [LIVE-ERROR] lines are intentionally not surfaced -- live text
            # is disposable UI feedback (it is replaced by the batch pass
            # after Stop); a single bad window just silently contributes
            # nothing, same as run_live_session() already tolerates on the
            # engine side.
        self.process.wait()
        self._stop_writer()
        # The process is gone, so a write the writer may still be inside
        # fails right away -- this join doesn't wait on the engine.
        writer.join(5)

    def stop_requested(self):
        """stop() was called (the user's Stop, a microphone error, the app
        closing): a non-zero exit code after it is expected, not a failure."""
        return self._stop_requested.is_set()

    def last_engine_message(self):
        """One sanitized line explaining why the engine ended, or "". Prefers
        the engine's own last `ERROR:` line (e.g. the Offline-mode "model is
        not downloaded" message, whose second line is only advice), otherwise
        the last plain line (for a crash: the exception line that ends the
        traceback, never the traceback itself). Call it after
        finished_with_code -- run() has stopped appending by then."""
        lines = list(self._output_tail)
        chosen = next((line for line in reversed(lines) if line.startswith("ERROR:")), None)
        if chosen is None and lines:
            chosen = lines[-1]
        return sanitize_engine_line(chosen)

    def submit_window(self, index, wav_path):
        """Queues one window for the engine -- called from the GUI thread
        (see class docstring and Task 6), and never blocks it: the stdin
        write happens on this worker's writer thread (_write_windows). A
        window submitted before the process exists waits in the queue;
        after stop() it is ignored."""
        with self._window_cond:
            if self._writer_done:
                return
            if len(self._pending_windows) >= LIVE_MAX_PENDING_WINDOWS:
                dropped_index, _dropped_path = self._pending_windows.popleft()
                self.dropped_windows += 1
                logger.warning(
                    "Live preview is falling behind the engine: dropped window %s "
                    "(policy: keep only the newest %d pending windows; the final "
                    "transcript after Stop is unaffected). %d dropped this session.",
                    dropped_index, LIVE_MAX_PENDING_WINDOWS, self.dropped_windows,
                )
            self._pending_windows.append((index, wav_path))
            self._window_cond.notify_all()

    def _write_windows(self):
        """Writer thread: hands pending windows to the engine, at most
        LIVE_MAX_IN_FLIGHT_WINDOWS unanswered at a time. Blocking on a full
        pipe is fine here -- it's off the GUI thread."""
        while True:
            with self._window_cond:
                while not self._writer_done and (
                    not self._pending_windows or self._windows_in_flight >= LIVE_MAX_IN_FLIGHT_WINDOWS
                ):
                    self._window_cond.wait()
                if self._writer_done:
                    return
                index, wav_path = self._pending_windows.popleft()
                self._windows_in_flight += 1
            # No rolling prompt: in the offline replay Whisper echoed the
            # accepted-text tail or amplified its errors. Key kept for the protocol.
            prompt = ""
            try:
                self.process.stdin.write(json.dumps({
                    "cmd": "window", "index": index, "audio_path": wav_path, "prompt": prompt,
                }) + "\n")
                self.process.stdin.flush()
            except (BrokenPipeError, OSError, ValueError):
                return  # engine gone (stop() or crash) -- nothing more to send

    def _stop_writer(self):
        with self._window_cond:
            self._writer_done = True
            self._pending_windows.clear()
            self._window_cond.notify_all()

    def stop(self):
        """Same pattern as TranscribeWorker.stop() -- process.terminate().
        Unlike batch transcription, losing a window that was in flight at
        Stop time is harmless here: all live text is discarded after Stop
        (Variant A of the Live design) -- only the
        already-saved raw recording (LiveCaptureWorker's SessionRecorder)
        matters, and finalization uses that separately. The flag covers a
        stop() that arrives before the process exists (see run())."""
        self._stop_requested.set()
        self._stop_writer()
        self._terminate()

    def _terminate(self):
        # The whole tree, not just the venv launcher stub (see _stop_child).
        if self.process and self.process.poll() is None:
            _stop_child(self.process)


CAPTURE_UNSUPPORTED_FORMAT = "unsupported_format"
CAPTURE_OTHER = "other"


def _raised_in_soundcard_mediafoundation(error):
    tb = error.__traceback__
    filename = ""
    while tb is not None:
        filename = tb.tb_frame.f_code.co_filename
        tb = tb.tb_next
    parts = [p.lower() for p in os.path.normpath(filename).split(os.sep)]
    return len(parts) >= 2 and parts[-2] == "soundcard" and parts[-1] == "mediafoundation.py"


def classify_capture_error(error):
    """(reason, message, error_type) for LiveCaptureWorker.capture_error
    (T16 #17). str(e) is often empty (a bare AssertionError), so the GUI
    gets a reason code to pick a translated text, the raw message (may be
    "") and the exception type for the log. CAPTURE_UNSUPPORTED_FORMAT:
    soundcard's WASAPI backend asserts that the device's mix format is
    WAVE_FORMAT_EXTENSIBLE (mediafoundation.py) -- some drivers report plain
    WAVEFORMATEX, and the assert stops soundcard writing past that smaller
    struct, so it is never patched around here (T16 #16, option A)."""
    error_type = type(error).__name__
    if isinstance(error, AssertionError) and _raised_in_soundcard_mediafoundation(error):
        return CAPTURE_UNSUPPORTED_FORMAT, "", error_type
    return CAPTURE_OTHER, str(error).strip(), error_type


class LiveCaptureWorker(QThread):
    """Microphone capture (C6 Phase 1) -- owns live_capture.py's
    WindowSlicer/SessionRecorder. `microphone_factory` is dependency
    injection for tests (see
    test_capture_worker_emits_windows_then_the_session_and_deletes_its_chunk_dir):
    defaults to live_capture.open_default_microphone (the real soundcard
    device); tests substitute a fake with the same
    .recorder(samplerate=..., channels=...) context-manager shape."""

    window_ready = Signal(int, str)     # (window_index, chunk_wav_path)
    session_finished = Signal(str)      # full-session wav path
    # Opening the microphone failed (nothing recorded, no session_finished),
    # or the stream failed mid-recording (device unplugged/disabled) -- in
    # that case session_finished still follows right after IF anything was
    # captured (see frames_captured), so what was recorded isn't lost.
    # (reason, message, error_type) -- see classify_capture_error().
    capture_error = Signal(str, str, str)

    _CAPTURE_BLOCK_SECONDS = 0.25

    def __init__(self, session_wav_path, microphone_factory=None, parent=None):
        super().__init__(parent)
        self.session_wav_path = session_wav_path
        self._microphone_factory = microphone_factory or open_default_microphone
        self._stop_event = threading.Event()
        self._chunk_dir = None
        # Samples written to session_wav_path so far -- read by TaskTab's
        # capture_error handler (after the signal, so no race) to tell "keep
        # and transcribe what was recorded" from "nothing to transcribe".
        self.frames_captured = 0

    def run(self):
        try:
            microphone = self._microphone_factory()
        except Exception as e:
            self.capture_error.emit(*classify_capture_error(e))
            return
        recorder = None
        error = None
        try:
            self._chunk_dir = tempfile.mkdtemp(prefix=LIVE_CHUNK_DIR_PREFIX)
            slicer = WindowSlicer()
            recorder = SessionRecorder(self.session_wav_path)
            block_frames = int(self._CAPTURE_BLOCK_SECONDS * LIVE_SAMPLE_RATE)
            with microphone.recorder(samplerate=LIVE_SAMPLE_RATE, channels=1) as mic_recorder:
                while not self._stop_event.is_set():
                    block = mic_recorder.record(numframes=block_frames)
                    # soundcard returns float32 in the range [-1, 1], shaped
                    # (numframes, channels) -- see the [VERIFY] note in
                    # live_capture.open_default_microphone(). Converting to
                    # mono int16 is needed both because WindowSlicer/
                    # SessionRecorder expect int16, and because the engine
                    # expects int16 WAV input. Clipped first: a hot input
                    # can overshoot [-1, 1] slightly, and astype() would
                    # wrap e.g. 1.5 around to a large NEGATIVE sample (a
                    # loud click) instead of saturating.
                    mono = block[:, 0] if block.ndim == 2 else block
                    mono_int16 = (np.clip(mono, -1.0, 1.0) * 32767).astype(np.int16)
                    recorder.write(mono_int16)
                    self.frames_captured += len(mono_int16)
                    for index, window in slicer.push(mono_int16):
                        chunk_path = os.path.join(self._chunk_dir, f"chunk_{index:05d}.wav")
                        write_wav_chunk(chunk_path, window)
                        self.window_ready.emit(index, chunk_path)
        except Exception as e:  # noqa: BLE001 -- any stream failure, see capture_error above
            # Escaping run() here used to emit nothing at all, leaving the UI
            # stuck in "recording" forever with the captured audio unused.
            error = e
        finally:
            if recorder is not None:
                recorder.close()
            # Chunk windows only ever feed the live preview; the session WAV
            # is now complete, so they're dead weight (and other people's
            # voices) -- removed right away, best-effort.
            if self._chunk_dir:
                remove_live_chunk_dir(self._chunk_dir)
        if not self.frames_captured:
            # Nothing captured -- a failure before the first block, or a
            # Stop right after Start: there is nothing to transcribe, so the
            # header-only WAV is removed and finalization is never started.
            remove_live_recording(str(self.session_wav_path))
        if error is not None:
            self.capture_error.emit(*classify_capture_error(error))
        if not self.frames_captured:
            return
        self.session_finished.emit(str(self.session_wav_path))

    def stop(self):
        """threading.Event -- safe to call from the GUI thread, same
        pattern as SummarizeWorker.stop()'s self._cancel_event."""
        self._stop_event.set()


class SummarizeWorker(QThread):
    """Runs summarize.summarize_transcript() (download/load/generate) on a
    background thread so the Qt event loop stays responsive -- same reason
    TranscribeWorker above runs off the UI thread, just a plain Python
    thread instead of a subprocess, since summarize.py runs in-process in
    this venv (see its module docstring for why).

    Must only ever be started after the TranscribeWorker for the same run
    has already emitted finished_with_code -- that's what guarantees the
    STT/diarization subprocess has exited and released its VRAM before this
    worker's model load competes for the same budget (see task_tab.py's
    pipeline wiring and summarize.py's own docstring)."""

    progress = Signal(str, float)  # (stage, percent) -- stage: "download"/"load"/"summarize"
    finished_ok = Signal(str)      # summary text
    # The reason: a summarize.SummarizationError (str() is the English text;
    # its code/params let the window translate it at display time and again
    # after a language switch, see summary_errors.summary_error_text), or a
    # str already in the UI language (the last-resort message below).
    # object, not str: a str signal would drop the code/params.
    finished_error = Signal(object)
    cancelled = Signal()

    def __init__(self, rows, model_key, output_path, system, template_key=None, glossary_text=None, parent=None,
                 offline=False):
        super().__init__(parent)
        # Offline mode: passed to summarize_transcript() as an argument, not
        # through HF_HUB_OFFLINE (see OFFLINE_ENV for why).
        self.offline = bool(offline)
        self.rows = rows
        self.model_key = model_key
        self.output_path = output_path
        self.system = system
        self.template_key = template_key
        self.glossary_text = glossary_text
        self._cancel_event = threading.Event()

    def run(self):
        import summarize
        try:
            summary = summarize.summarize_transcript(
                self.rows, self.model_key, self.output_path,
                system=self.system, template_key=self.template_key, glossary_text=self.glossary_text,
                progress_callback=self._on_progress, cancel_check=self._cancel_event.is_set,
                offline=self.offline, format_file=summary_plain_text,
            )
        except summarize.SummarizationCancelled:
            self.cancelled.emit()
            return
        except summarize.SummarizationError as e:
            # A shallow copy: same class, message, code and params, but no
            # traceback, so the GUI keeping it (TaskTab._summary_error) does
            # not keep the summarization frames (rows, the closed model) alive.
            self.finished_error.emit(copy.copy(e))
            return
        except Exception as e:  # noqa: BLE001 -- last-resort net, see summarize.py's module docstring
            # The value (it can quote a file or template name) loses its bidi
            # controls; the translation's own isolates around {error} stay.
            #: Shown as the reason in "Summary failed: {error}". {error} is the
            #: underlying (English) Python error text.
            self.finished_error.emit(QCoreApplication.translate(
                "SummarizeWorker", "Unexpected error during summarization: {error}").format(
                    error=strip_bidi_controls(str(e))))
            return
        self.finished_ok.emit(summary)

    def _on_progress(self, stage, percent):
        # Called from this worker thread's own run() -- Signal.emit() across
        # threads is safe (Qt auto-queues delivery to slots living on a
        # different thread), same as line_received/finished_with_code above.
        self.progress.emit(stage, percent)

    def stop(self):
        """Best-effort cancellation -- see summarize.SummarizationCancelled's
        docstring for why this can't interrupt a single already-in-flight
        llama.cpp generation call, only prevent the next chunk from
        starting."""
        self._cancel_event.set()


class HfAccessCheckWorker(QThread):
    """ONE Hugging Face access check (hf_access.check_remote) off the UI
    thread, in-process like SummarizeWorker (no child process). Started only
    by a user action: the dialog's «Check my setup» / «Save and check», or
    Start on a diarizing run whose token is unchecked (user decision D1,
    2026-11-24). Same QThread ownership rule as every batch worker: TaskTab
    keeps it in `_access_check_worker`, retires it through `_retire_thread`
    and releases it on QThread.finished.

    `token=None`: the token is resolved HERE, through
    hf_token.get_hf_token_for_request() (the only call that may refresh an
    OAuth token over the network). `token=<str>`: the pasted token (D2); with
    `save=True` it is written with hf_access.save_token() only if Hugging Face
    accepted it and the check was not cancelled. The reference is dropped
    as soon as run() is done with it.

    Emits `result_ready(hf_access.AccessResult)` once (never a token, never
    an exception). `checked_fingerprint` (in memory only) is the SHA-256 of
    the LOCAL token the check stands for, for TaskTab's session memory.

    `save_rollback_failed()` (no payload: no token, no path) is the one
    signal emitted AFTER a cancel: the save was cancelled while login() was
    writing and hf_access.undo_token_save() could not put every token file
    back, so the pasted token may still be on disk and the user is told
    (TaskTab's status line; the dialog is already gone). A write landing
    after save_token()'s timeout is invisible to the undo and not reported."""

    result_ready = Signal(object)
    save_rollback_failed = Signal()

    def __init__(self, *, offline, token=None, save=False, parent=None):
        super().__init__(parent)
        self._offline = bool(offline)
        self._token = token
        self._save = bool(save) and token is not None
        self._cancel_event = threading.Event()
        self.checked_fingerprint = None

    def __repr__(self):  # never show the token, even in a debugger/log
        return f"<HfAccessCheckWorker save={self._save}>"

    def run(self):
        import hf_access
        import hf_token
        token, self._token = self._token, None
        if self._offline:
            # Offline mode: no network path at all (the dialog's button is
            # disabled too; this is the second gate).
            if not self._cancel_event.is_set():
                self.result_ready.emit(hf_access.AccessResult(hf_access.AccessState.UNREACHABLE))
            return
        if token is None:
            local_token, source = hf_token.resolve_hf_token()
            self.checked_fingerprint = hf_access.token_fingerprint(local_token)
            token = hf_token.get_hf_token_for_request() if local_token else None
        else:
            source = None
            self.checked_fingerprint = hf_access.token_fingerprint(token)
        if not token:
            if not self._cancel_event.is_set():
                self.result_ready.emit(hf_access.AccessResult(hf_access.AccessState.NO_TOKEN))
            return
        result = hf_access.check_remote(token)
        result = hf_access.AccessResult(result.state, source=source, http_status=result.http_status)
        if self._save and result.state in hf_access.TOKEN_ACCEPTED_STATES and not self._cancel_event.is_set():
            before = hf_access.snapshot_token_files()
            saved = hf_access.save_token(token)
            if self._cancel_event.is_set():
                # Closed while login() was writing (it can't be stopped):
                # the user cancelled, so the files go back as they were.
                # A login() still running past save_token's timeout is not
                # covered (it restricts its own late write).
                if not hf_access.undo_token_save(before, token):
                    # Delivered despite the cancel: the only thing the user
                    # still needs to know about this check.
                    self.save_rollback_failed.emit()
                saved = False
            before.clear()   # the previous token's bytes: released here
            del before
            # Which source the app will now use: HF_TOKEN still wins over
            # the file just written.
            result = hf_access.AccessResult(result.state, source=hf_token.resolve_hf_token()[1] if saved else None,
                                            http_status=result.http_status,
                                            saved=saved, save_failed=not saved)
        del token
        if not self._cancel_event.is_set():
            self.result_ready.emit(result)

    def stop(self):
        """Cancel: no save after this, no result emitted (only
        save_rollback_failed, see the class docstring). A request already
        in flight finishes (or times out) on its own thread."""
        self._cancel_event.set()


class UpdateCheckWorker(QThread):
    """ONE update check (update_check.check_latest(): a single GET to the
    GitHub releases API) off the UI thread, in-process like
    HfAccessCheckWorker. `auto=True` = the weekly start-up check (a failure
    shows nothing), `False` = the Settings button; the worker itself does not
    care, the owner reads `auto` when the result arrives. Offline mode and the
    off switch are checked by the caller BEFORE creating it: nothing here
    decides whether to go online.

    Emits `result_ready(update_check.CheckResult)` exactly once
    (check_latest() never raises). Ownership: SettingsTab keeps it in its
    `_workers` list and releases it only on QThread.finished, so
    MainWindow._running_background_threads() waits for it on close. The
    request stops at update_check.TOTAL_DEADLINE_SECONDS, except the phases
    listed in update_check._fetch's docstring; the deferred close has its own
    cap (MainWindow.DEFERRED_CLOSE_TIMEOUT_MS)."""

    result_ready = Signal(object)

    def __init__(self, *, auto, parent=None):
        super().__init__(parent)
        self.auto = bool(auto)

    def run(self):
        import update_check
        self.result_ready.emit(update_check.check_latest())


class RedactionWorker(QThread):
    """Runs pii_redaction.export_redacted_txt() (built-in PII patterns plus
    any user-added custom ones) in a genuine child OS process with a hard
    timeout, instead of calling it in-process on the Qt main thread the way
    task_tab.py's _export_redacted() used to.

    ReDoS guard (QA, 2026-09-14): a catastrophic-
    backtracking custom pattern (e.g. `(a+)+$`) hangs Python's `re` engine
    for minutes on even a short, non-matching input, and there is no way to
    interrupt a single re.sub() call from within the same process once it
    has started. A worker THREAD alone would not fix this -- Python threads
    can't be force-killed, so a hung regex would still pin one CPU core
    forever and this "worker" would simply never report back, leaving the
    export button disabled indefinitely; that's a slower-motion version of
    the exact freeze this is meant to fix, just moved off the visible UI
    thread instead of eliminated. A genuine child process is what makes the
    timeout below actually able to terminate the stuck regex from outside
    CPython's C-level `re` engine (self.process.kill(), which on Windows is
    the same TerminateProcess() every other worker in this file already
    uses to stop a subprocess).

    Trade-off accepted deliberately: process-per-export startup cost (tens
    of milliseconds for a plain-stdlib script with no heavy imports) instead
    of a lighter-weight in-process thread, because "reliably bounded" matters
    more here than "cheapest possible" for an action the user triggers with
    one button click, not a hot loop.

    Transcript content (results/custom patterns) is piped to the child via
    stdin as JSON, never written to a temp file -- this can be a real
    transcript, so it shouldn't touch disk an extra time just to cross the
    process boundary."""

    finished_ok = Signal(str)     # output txt path
    finished_timeout = Signal()
    finished_error = Signal(str)  # user-facing message

    def __init__(self, results, custom_patterns, output_path, timeout=REDACTION_TIMEOUT_SECONDS, parent=None):
        super().__init__(parent)
        # Trim each entry to just what export_redacted_txt() actually reads
        # (speaker/text) -- no reason to serialize words/timestamps/etc.
        # across the process boundary.
        self.payload = json.dumps({
            "results": [
                {"speaker": entry.get("speaker"), "text": entry.get("text")}
                for entry in (results or [])
            ],
            "custom_patterns": [
                {"id": p.id, "label": p.label, "pattern": p.pattern} for p in (custom_patterns or [])
            ],
        })
        self.output_path = output_path
        self.timeout = timeout
        self.process = None

    def run(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        try:
            self.process = _spawn_child(
                [sys.executable, PII_REDACTION_SCRIPT, self.output_path],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW, env=env,
            )
        except Exception as e:
            #: Quoted in the "Couldn't export redacted transcript" dialog.
            #: {error} is the operating system's error text.
            self.finished_error.emit(QCoreApplication.translate(
                "RedactionWorker", "Failed to start redaction: {error}").format(error=e))
            return
        try:
            try:
                _, stderr = self.process.communicate(input=self.payload, timeout=self.timeout)
            except subprocess.TimeoutExpired:
                _stop_child(self.process, kill=True)
                self.process.communicate()  # reap the now-dead child, avoid a zombie
                self.finished_timeout.emit()
                return
        finally:
            _release_child(self.process)
        if self.process.returncode != 0:
            #: Quoted in the "Couldn't export redacted transcript" dialog when the
            #: redaction helper process failed without saying why. {code} is
            #: its numeric exit code.
            self.finished_error.emit((stderr or "").strip() or QCoreApplication.translate(
                "RedactionWorker", "exit code {code}").format(code=self.process.returncode))
            return
        self.finished_ok.emit(self.output_path)

    def stop(self):
        """Best-effort early termination -- used by MainWindow.closeEvent()
        so closing the app while a (possibly pathological) custom pattern is
        still being redacted in the child process doesn't leave that process
        running as an orphan after the GUI itself is gone. Same
        try/except-and-kill shape as TranscribeWorker.stop() above."""
        if self.process and self.process.poll() is None:
            _stop_child(self.process, kill=True)
