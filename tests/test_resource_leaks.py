"""Resource-leak checks.

Structural note up front: gui_transcribe.py launches transcribe_with_speakers.py
as a **fresh subprocess per file** (subprocess.Popen(PYTHON_EXE, SCRIPT_PATH,
...), see gui_transcribe.py around line 1965) rather than importing the
engine in-process and looping. That means a VRAM/handle leak *within* one
transcription cannot accumulate across files today -- the OS reclaims
everything when each subprocess exits. The in-process leak tests below are
still worth having as a regression guard (they'd matter immediately if
anyone later batches multiple files through one long-lived process), but
they are not covering an active bug in the current architecture.
"""
import gc
import os
import sys

import pytest

from fixtures.audio import write_tone_wav
from fixtures.video import require_encoder, write_video_file


def _happy_segments(engine, n=3):
    from conftest import FakeSegment
    return [FakeSegment(float(i), float(i + 1), f"segment {i}") for i in range(n)]


def test_repeated_runs_leave_exactly_the_four_expected_files(engine, monkeypatch, patch_engine, tmp_path):
    """Runs the engine 5 times against the same output target and checks the
    output folder never accumulates stray files (no "*.tmp", no
    "clip (1).txt"-style collision copies, no leftover lock files) --
    each run should leave exactly transcript.txt + transcript.srt +
    transcript.vtt + result.json behind (JSON added by the Step-0 refactor,
    VTT added by feature-roadmap.md Phase A #2 -- generated unconditionally
    on every run, same as JSON)."""
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"

    for i in range(5):
        patch_engine(segments=_happy_segments(engine, n=i + 1))
        code = run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        ])
        assert code is None
        produced = sorted(os.listdir(out_dir / "clip"))
        assert produced == [
            "clip_result.json", "clip_transcript_speakers.srt",
            "clip_transcript_speakers.txt", "clip_transcript_speakers.vtt",
        ], (
            f"run {i}: unexpected files accumulated: {produced}"
        )


def test_exception_mid_run_does_not_leave_extra_temp_files(engine, monkeypatch, patch_engine, tmp_path):
    """If diarization blows up (network error, bad token, etc. -- see
    test_resilience.py) after the output folder was already created, no
    extra scratch/temp files should be left behind beyond whatever partial
    state the crash itself implies (transcribe_with_speakers.py doesn't use
    the tempfile module at all, so this mostly guards against a future
    regression introducing one without cleanup)."""
    from conftest import run_main

    wav = write_tone_wav(tmp_path / "clip.wav", duration_s=0.3)
    out_dir = tmp_path / "out"
    patch_engine(segments=_happy_segments(engine), pipeline_from_pretrained_raises=ConnectionError("offline"))

    with pytest.raises(ConnectionError):
        run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir),
        ])
    # Diarization fails before the output files are ever opened (step 3 runs
    # after step 2), so nothing should exist yet at all.
    assert not (out_dir / "clip").exists()


def _process_handle_count():
    """Open OS handles (Windows GetProcessHandleCount) / file descriptors
    (elsewhere) of THIS process. Dependency-free on purpose (no psutil)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.GetProcessHandleCount.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        count = wintypes.DWORD()
        assert kernel32.GetProcessHandleCount(kernel32.GetCurrentProcess(), ctypes.byref(count))
        return count.value
    return len(os.listdir("/proc/self/fd"))


def test_repeated_restricted_decodes_do_not_leak_handles_or_lock_the_input_files(engine, monkeypatch, tmp_path):
    """C5 hardening (tests/test_input_hardening.py) opens every input through
    a wrapper around PyAV's container (format/protocol whitelists + duration
    cap). A wrapper that forgot to close/delegate __exit__ would leak one OS
    handle per file -- invisible in a single CLI run, but exactly the kind of
    thing that bites if the engine is ever looped in one process.

    Exercises every exit path of decode_audio_or_explain(): success, refused
    demuxer (ffconcat), corrupt file, muted video (failure-path probe),
    length-cap SystemExit. Baseline is taken AFTER one warm-up round and a
    gc.collect(); 20 further rounds must not grow the handle count by more
    than a few (a leak of even 1 handle/round shows up as +20). On Windows
    an unreleased handle also blocks deleting the file, so each input is
    removed at the end -- a second, deterministic detector."""
    vcodec, acodec = require_encoder("libx264", "mpeg4"), require_encoder("aac")
    good = write_tone_wav(tmp_path / "good.wav", duration_s=0.3)
    long_one = write_tone_wav(tmp_path / "long.wav", duration_s=3.0)
    script = tmp_path / "script.mp4"
    script.write_text("ffconcat version 1.0" + chr(10) + "file 'good.wav'" + chr(10), encoding="utf-8")
    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_text(("not media at all" + chr(10)) * 50, encoding="utf-8")
    muted = write_video_file(tmp_path / "muted.mp4", vcodec, acodec, audio_freqs=())

    def one_round():
        engine.decode_audio_or_explain(str(good), 16000)  # success
        for path in (script, corrupt, muted):  # refused / corrupt / muted-video probe
            with pytest.raises(Exception):
                engine.decode_audio_or_explain(str(path), 16000)
        monkeypatch.setenv(engine.MAX_INPUT_HOURS_ENV, str(1.0 / 3600))  # 1 s cap
        try:
            with pytest.raises(SystemExit):
                engine.decode_audio_or_explain(str(long_one), 16000)
        finally:
            monkeypatch.delenv(engine.MAX_INPUT_HOURS_ENV)

    one_round()  # warm-up: lazy imports, codec init, first-use caches
    gc.collect()
    baseline = _process_handle_count()

    for _ in range(20):
        one_round()
    growth_before_gc = _process_handle_count() - baseline
    gc.collect()
    growth = _process_handle_count() - baseline

    assert growth <= 4, f"handle count grew by {growth} over 20 rounds (before gc.collect: {growth_before_gc})"
    for path in (good, long_one, script, corrupt, muted):
        os.remove(path)  # PermissionError on Windows if a container handle is still open


@pytest.mark.hardware
@pytest.mark.slow
def test_vram_returns_to_baseline_after_repeated_in_process_model_loads():
    """[VERIFY] / manual-adjacent: not part of the default suite. Requires a
    real CUDA GPU and will download the small "tiny" faster-whisper model on
    first run (network + disk, ~75MB) -- deliberately NOT large-v3, to keep
    this runnable as a sanity check rather than a multi-GB download.

    This does NOT reflect an active bug: today's architecture (see module
    docstring) never loads two models in the same long-lived process, so
    there is nothing in production that currently exercises this path. It
    exists so that if someone later batches multiple files through one
    process, there's already a test that would catch a VRAM leak.
    """
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("no CUDA device available on this machine/session")

    from faster_whisper import WhisperModel

    baseline = None
    for i in range(3):
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        before = torch.cuda.memory_allocated()

        model = WhisperModel("tiny", device="cuda", compute_type="int8_float16")
        # Constructing isn't enough to prove GPU memory is actually touched
        # (see whisper-cuda-troubleshooting SKILL.md #7c) -- force a real
        # computation before checking anything.
        import numpy as np
        silence = np.zeros(16000, dtype=np.float32)
        segments, info = model.transcribe(silence, language="en")
        list(segments)

        del model
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        after = torch.cuda.memory_allocated()

        if baseline is None:
            baseline = before
        assert after <= baseline + 5 * 1024 * 1024, (
            f"iteration {i}: VRAM did not return to baseline "
            f"(baseline={baseline}, after={after})"
        )
