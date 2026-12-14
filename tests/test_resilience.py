"""Chaos/interruption scenarios that don't require physical hardware failure:
- network unavailable / gated-model auth failure while reaching HF Hub
- disk full while writing output
- a second run on the same recording overwriting the first run's output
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

@pytest.mark.parametrize("error", [
    ConnectionError("simulated: could not reach huggingface.co (network unavailable)"),
    PermissionError("simulated: 401 Unauthorized / GatedRepoError for HF_TOKEN"),
])
def test_cached_diarization_model_failing_to_load_is_explained_and_writes_nothing(
    engine, monkeypatch, patch_engine, tmp_path, capsys, error
):
    """patch_engine reports the model as cached, so this is the path without
    the [DOWNLOAD] network-failure message."""
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=_happy_segments(engine), pipeline_from_pretrained_raises=error)

    with pytest.raises(type(error)):
        run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        ])
    out = capsys.readouterr().out
    assert f"couldn't load the speaker-identification model: {error}" in out
    assert "https://huggingface.co/settings/tokens" in out
    assert not (out_dir / "clip").exists()


# ---------------------------------------------------------------------------
# Disk full while writing output
# ---------------------------------------------------------------------------

def test_disk_full_while_writing_transcript_is_explained(engine, monkeypatch, patch_engine, tmp_path, capsys):
    """ENOSPC at the `open(txt_path, "w")` call, after transcription and
    diarization are done: the original error propagates after a message that
    points at the disk."""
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
    out = capsys.readouterr().out
    assert "couldn't write the transcript" in out
    assert "Check that the destination disk isn't full" in out


# ---------------------------------------------------------------------------
# Two runs sharing an output path
# ---------------------------------------------------------------------------

def test_second_run_overwrites_first_runs_transcript_with_a_warning(engine, monkeypatch, patch_engine, tmp_path,
                                                                    capsys):
    """Documented behavior (docs/using.md): a new run on the same recording
    overwrites its output files."""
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

    assert "already exists and will be overwritten" not in capsys.readouterr().out

    patch_engine(segments=[FakeSegment(0.0, 1.0, "run two's content")])
    code2 = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
    ])
    assert code2 is None
    assert f"output already exists and will be overwritten: {txt_path}" in capsys.readouterr().out

    final_content = txt_path.read_text(encoding="utf-8")
    assert "run two's content" in final_content
    assert "run one's content" not in final_content


# ---------------------------------------------------------------------------
# Ungraceful kill mid-write (real subprocess, real forceful termination)
# ---------------------------------------------------------------------------

@pytest.mark.slow
def test_killed_mid_write_keeps_the_segments_already_shown(tmp_path):
    """Kills the engine with TerminateProcess (no cleanup code runs: the
    closest automatable proxy for a crash, power loss or a Task Manager kill)
    partway through the output-writing loop. The .txt/.srt writers flush after
    every segment, so the files on disk hold what the console already showed;
    a fresh run afterwards still succeeds."""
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
    # Per segment main() prints the line (buffered), writes and flushes both
    # files, then emit_progress() flushes stdout. So a segment is visible on
    # the console only after it is on disk, and a kill lands at most one
    # segment past the last visible one: disk - console is 0 or 1 (30 runs
    # under load gave only 0 and 1).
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
