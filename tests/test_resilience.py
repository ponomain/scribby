"""Chaos/interruption scenarios that don't require physical hardware failure:
- network unavailable / gated-model auth failure while reaching HF Hub
- disk full while writing output
- no output-collision protection between two runs sharing a target file
- an ungraceful kill mid-write (real subprocess, real TerminateProcess)

Physical GPU-driver crashes and real disk-full-at-the-OS-level are out of
reach for automated tests on this machine and are called out as manual/
[VERIFY] instead of faked into false coverage.
"""
import builtins
import errno
import os
import subprocess
import sys
import threading
import time

import pytest

from fixtures.audio import write_tone_wav


def _happy_segments(engine):
    from conftest import FakeSegment
    return [FakeSegment(0.0, 1.0, "hello"), FakeSegment(1.0, 2.0, "world")]


# ---------------------------------------------------------------------------
# Network-insensitive paths: HF Hub unreachable / token rejected
# ---------------------------------------------------------------------------

def test_hf_hub_unreachable_during_diarization_load_crashes_uncaught(engine, monkeypatch, patch_engine, tmp_path):
    """FINDING (P3, fix: architectural — needs a try/except around
    load_diarization_pipeline with a clear offline-mode message): if the
    network drops (or is simply off — a very plausible situation for a
    *local, privacy-motivated* transcription tool) exactly when pyannote
    needs to fetch the gated model, main() has no try/except around
    load_diarization_pipeline(). The real huggingface_hub/requests
    exception propagates raw, with no "check your internet connection /
    the model isn't cached yet" message — confusing given the tool's whole
    pitch is "your audio never leaves the machine", which invites users to
    assume it also never needs the network."""
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_happy_segments(engine),
        pipeline_from_pretrained_raises=ConnectionError(
            "simulated: could not reach huggingface.co (network unavailable)"
        ),
    )
    with pytest.raises(ConnectionError):
        run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])


def test_hf_token_rejected_by_server_crashes_uncaught(engine, monkeypatch, patch_engine, tmp_path):
    """FINDING (P3): same gap for an expired/invalid/wrong-scope token — the
    only token check in main() is "is the string non-empty" (see
    test_cli_validation.py); an actually-invalid token is only discovered
    deep inside pyannote's HTTP call, and again surfaces as a raw
    exception, not a "your HF_TOKEN was rejected, get a fresh one at ..."
    message the way the module's own docstring setup instructions imply."""
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    patch_engine(
        segments=_happy_segments(engine),
        pipeline_from_pretrained_raises=PermissionError(
            "simulated: 401 Unauthorized / GatedRepoError for HF_TOKEN"
        ),
    )
    with pytest.raises(PermissionError):
        run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])


# ---------------------------------------------------------------------------
# Disk full while writing output
# ---------------------------------------------------------------------------

def test_disk_full_while_writing_transcript_crashes_uncaught(engine, monkeypatch, patch_engine, tmp_path):
    """FINDING (P0, fix: architectural): simulates ENOSPC (disk full) at the
    exact `open(txt_path, "w", ...)` call in main(). There is no try/except
    around output writing at all -- the OSError propagates raw. Worse. this
    happens after both the (slow, GPU-bound in real life) transcription AND
    diarization steps have already completed, so all of that work is thrown
    away with an ugly traceback instead of a clear "couldn't write output,
    is the disk full?" message and a chance to retry into a different
    folder."""
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=_happy_segments(engine))

    base_name = "clip"
    target_txt = str(out_dir / base_name / f"{base_name}_transcript_speakers.txt")
    real_open = builtins.open

    def flaky_open(file, *args, **kwargs):
        if str(file) == target_txt:
            raise OSError(errno.ENOSPC, "No space left on device")
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", flaky_open)

    with pytest.raises(OSError) as ei:
        run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        ])
    assert ei.value.errno == errno.ENOSPC


# ---------------------------------------------------------------------------
# No collision protection: two runs sharing an output path
# ---------------------------------------------------------------------------

def test_second_run_silently_overwrites_first_runs_completed_transcript(engine, monkeypatch, patch_engine, tmp_path):
    """FINDING (P1, fix: architectural): main() opens the output .txt/.srt
    with mode "w" (truncate) and never checks whether a result already sits
    there, never takes a lock file, never asks "overwrite?". Two runs that
    happen to produce the same base output filename (same audio file name,
    same --output-dir — plausible if two different recordings share a
    generic name like "meeting.m4a" from two different days) silently
    destroy each other's completed, correct output with zero warning."""
    from conftest import run_main, FakeSegment

    wav = write_tone_wav(tmp_path / "meeting.wav", duration_s=0.3)
    out_dir = tmp_path / "out"

    patch_engine(segments=[FakeSegment(0.0, 1.0, "run one's content")])
    code1 = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code1 is None
    txt_path = out_dir / "meeting" / "meeting_transcript_speakers.txt"
    assert "run one's content" in txt_path.read_text(encoding="utf-8")

    patch_engine(segments=[FakeSegment(0.0, 1.0, "run two's content")])
    code2 = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code2 is None

    final_content = txt_path.read_text(encoding="utf-8")
    assert "run two's content" in final_content
    # Run one's finished, correct transcript is now gone without a trace.
    assert "run one's content" not in final_content


def test_no_locking_or_atomic_write_primitives_present(engine):
    """Characterization test (fix: architectural), not a desired behavior --
    documents that the source has no lock file, no os.replace/atomic
    rename, no O_EXCL exclusive-create anywhere near the output-writing
    code. If someone adds real collision protection later, this test
    should be deleted, not "fixed"."""
    import inspect
    src = inspect.getsource(engine)
    assert "os.replace" not in src
    assert ".lock" not in src
    assert "O_EXCL" not in src
    assert "filelock" not in src


# ---------------------------------------------------------------------------
# Ungraceful kill mid-write (real subprocess, real forceful termination)
# ---------------------------------------------------------------------------

@pytest.mark.slow
def test_killed_mid_write_loses_all_already_processed_segments(tmp_path):
    """FINDING (P0, Data loss, fix: architectural): kills the engine
    (TerminateProcess -- no chance to run cleanup code, the closest
    automatable proxy for a crash/power loss/task-manager kill) partway
    through the output-writing loop, then compares what the user *saw*
    (console lines) against what's actually on disk.

    Empirically confirmed here (this was NOT the expected result going in --
    the original hypothesis was "a partial-but-unmarked file", which turned
    out to be wrong and less severe than reality): main() opens the .txt/
    .srt files with plain `open(path, "w", encoding="utf-8")` and writes
    per-segment with no manual `.flush()` and no line-buffering. Default
    buffered I/O only reaches disk once the buffer fills or the file is
    closed. A transcript's per-line size never comes close to filling that
    buffer before the loop finishes normally, so on a forceful kill, EVERY
    already-processed segment is lost -- not just the ones after the kill
    point. The console clearly showed N segments' worth of progress
    scrolling by; the resulting .txt/.srt are 0 bytes. A user watching the
    terminal, killing the process because it "seems stuck", loses the
    entire transcript even though most of it had, from their point of view,
    already completed.
    """
    harness = os.path.join(os.path.dirname(__file__), "fixtures", "kill_harness.py")
    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    n_segments = 40
    delay = 0.12  # ~4.8s total write-loop time if left uninterrupted

    lines_seen = []

    def reader(proc):
        for line in proc.stdout:
            lines_seen.append(line.rstrip())

    proc = subprocess.Popen(
        [sys.executable, harness, str(wav), str(out_dir), str(n_segments), str(delay)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
    )
    reader_thread = threading.Thread(target=reader, args=(proc,), daemon=True)
    reader_thread.start()
    try:
        deadline = time.time() + 30
        while time.time() < deadline and not any("HARNESS_STARTING" in l for l in lines_seen):
            time.sleep(0.05)
        assert any("HARNESS_STARTING" in l for l in lines_seen), (
            "harness never reached main() -- heavy import likely failed"
        )

        time.sleep(2.5)  # let it get well into the ~4.8s write loop
        proc.terminate()  # TerminateProcess on Windows -- no cleanup code runs
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
    reader_thread.join(timeout=2)

    assert proc.returncode != 0

    segments_shown_on_console = [l for l in lines_seen if "segment number" in l]
    assert len(segments_shown_on_console) >= 5, (
        "expected several segments' worth of visible progress before the kill -- "
        f"only saw {len(segments_shown_on_console)}, tune timing constants if flaky"
    )

    txt_path = out_dir / "clip" / "clip_transcript_speakers.txt"
    srt_path = out_dir / "clip" / "clip_transcript_speakers.srt"
    assert txt_path.exists() and srt_path.exists(), "files are created empty at open() time"
    # FIXED: main() now calls .flush() on both files after every segment, so
    # a forceful kill only loses the single segment that was in flight at
    # the moment of termination (if any) -- not the whole file. Verify the
    # loss is now partial, matching what the console already showed, rather
    # than total.
    #
    # The exact bound below is derived from main()'s per-segment write-loop
    # ordering, not guessed/widened arbitrarily (see backlog item, HANDOFF.md
    # §4.1 -- this replaced a tighter `0 < disk <= console` bound that flaked
    # under system load with observed failures like "21 <= 20"):
    #   1. print(segment line)                    -- buffered, NOT flushed
    #   2. txt_file.write(...); srt_file.write(...)
    #   3. txt_file.flush(); srt_file.flush()      -- disk now durable for i
    #   4. emit_progress(...) -> print(..., flush=True)  -- flushes the
    #      *entire* stdout buffer, which is what makes segment i's console
    #      line (queued in step 1) actually visible to the parent process
    # Console visibility for segment i is therefore only possible *after*
    # disk has already been made durable for segment i (step 3 always
    # precedes step 4), so disk_count can never be less than console_count.
    # And because steps 3-4 run back-to-back before the next iteration's
    # text access (which is where the sleep/kill-window lives), a kill can
    # land the process at most one full iteration ahead of the last
    # console-visible one -- i.e. disk_count - console_count is 0 or 1,
    # never more. Confirmed empirically: 30 concurrent-load repro runs
    # produced diff in {0, 1} only (10/30 hit diff=1, matching the reported
    # flake signature), 0 runs violated this tighter bound.
    console_count = len(segments_shown_on_console)
    txt_lines = [l for l in txt_path.read_text(encoding="utf-8").splitlines() if l]
    assert console_count <= len(txt_lines) <= console_count + 1, (
        f"expected {console_count} or {console_count + 1} persisted lines (disk flush "
        f"always happens strictly before the console-visibility flush for the same "
        f"segment, so disk can trail by 0 or lead by at most the one in-flight "
        f"segment at kill time, but never fall behind console) -- got {len(txt_lines)}"
    )
    assert srt_path.stat().st_size > 0, "SRT should also have persisted already-flushed segments"

    # Resilience check: a fresh, un-killed run afterwards must still succeed
    # cleanly (no crash-loop, no stale lock blocking it).
    proc2 = subprocess.run(
        [sys.executable, harness, str(wav), str(out_dir), "5", "0.0"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    assert "HARNESS_DONE" in proc2.stdout
    final_lines = [l for l in txt_path.read_text(encoding="utf-8").splitlines() if l]
    assert len(final_lines) == 5
