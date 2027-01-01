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
import json
import os
import subprocess
import sys
import threading
import time

import pytest

import output_naming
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


def _transcribe(engine, monkeypatch, patch_engine, source, text, *extra):
    from conftest import run_main, FakeSegment

    patch_engine(segments=[FakeSegment(0.0, 1.0, text)])
    assert run_main(engine, monkeypatch, ["transcribe_with_speakers.py", *extra, str(source)]) is None


@pytest.mark.parametrize("first, second, flags, name, with_output_dir", [
    ("a/встреча.wav", "b/встреча.wav", [], "встреча", True),
    pytest.param("a/meeting.wav", "a/Meeting.mp3", [], "Meeting", True,
                 marks=pytest.mark.skipif(sys.platform != "win32", reason="case-insensitive file names")),
    ("a/meeting.wav", "a/meeting_en.wav", ["--task", "translate"], "meeting_en", True),
    ("a/meeting.wav", "a/meeting.mp3", [], "meeting", False),
], ids=["other-folder", "other-case-and-extension", "translate-suffix", "next-to-the-source"])
def test_a_different_source_with_a_taken_name_leaves_the_first_results_intact(
    engine, monkeypatch, patch_engine, tmp_path, capsys, first, second, flags, name, with_output_dir
):
    sources = [tmp_path / first, tmp_path / second]
    for i, source in enumerate(sources):
        source.parent.mkdir(exist_ok=True)
        write_tone_wav(source, duration_s=0.3 + i / 10)
    out_dir = tmp_path / "out"
    extra = ["--output-dir", str(out_dir)] if with_output_dir else []

    _transcribe(engine, monkeypatch, patch_engine, sources[0], "first recording", *flags, *extra)
    _transcribe(engine, monkeypatch, patch_engine, sources[1], "second recording", *extra)

    root = out_dir / name if with_output_dir else tmp_path / "a"
    second_root = out_dir / f"{name} (2)" if with_output_dir else root
    assert "first recording" in (root / f"{name}_transcript_speakers.txt").read_text(encoding="utf-8")
    assert "second recording" in (second_root / f"{name} (2)_transcript_speakers.txt").read_text(encoding="utf-8")
    out = capsys.readouterr().out
    assert f"[OUTPUT]{json.dumps(name + ' (2)')}" in out
    assert f"Saved as '{name} (2)'" in out


def test_a_source_removed_during_the_run_keeps_its_name_when_run_again_from_another_folder(
    engine, monkeypatch, patch_engine, tmp_path
):
    out_dir = tmp_path / "out"
    source = write_tone_wav(tmp_path / "meeting.wav", duration_s=0.3)
    moved = tmp_path / "elsewhere" / "meeting.wav"
    moved.parent.mkdir()

    def move_the_source_away(model_choice, device, compute_type, revision):
        if source.exists():
            source.rename(moved)
        return engine.WhisperModel(model_choice)

    monkeypatch.setattr(engine, "load_whisper_model_or_explain", move_the_source_away)
    _transcribe(engine, monkeypatch, patch_engine, source, "first run", "--output-dir", str(out_dir))
    _transcribe(engine, monkeypatch, patch_engine, moved, "second run", "--output-dir", str(out_dir))

    assert os.listdir(out_dir) == ["meeting"]
    assert "second run" in (out_dir / "meeting" / "meeting_transcript_speakers.txt").read_text(encoding="utf-8")
    mark = json.loads((out_dir / "meeting" / "meeting_source.json").read_text(encoding="utf-8"))
    assert set(mark) == {"size", "mtime", "sha256"}, "the mark must not say what the source is called or where it is"


@pytest.mark.parametrize("blocked, flags", [
    ("meeting_transcript_speakers.srt", []),
    ("meeting_result.json", []),
    ("meeting_speakers.json", ["--speaker-embeddings"]),
    # Not written by this run, but it must not stay beside a new transcript.
    ("meeting_speakers.json", []),
    ("meeting.summary.txt", []),
])
def test_a_run_that_cannot_replace_a_previous_file_is_saved_under_a_free_name(
    engine, monkeypatch, patch_engine, tmp_path, capsys, blocked, flags
):
    out_dir = tmp_path / "out"
    source = write_tone_wav(tmp_path / "meeting.wav", duration_s=0.3)
    args = ["--output-dir", str(out_dir), *flags]
    _transcribe(engine, monkeypatch, patch_engine, source, "first run", *args)
    (out_dir / "meeting" / blocked).touch()  # the GUI's summary, or voice data of a run that had it on
    # An earlier fallback: the same source's mark, and possibly renamed speakers.
    second = out_dir / "meeting (2)"
    second.mkdir()
    for suffix in ("_source.json", "_result.json"):
        (second / f"meeting (2){suffix}").write_bytes((out_dir / "meeting" / f"meeting{suffix}").read_bytes())
    before = {path: path.read_bytes() for path in out_dir.rglob("*.*")}
    (out_dir / "meeting" / blocked).chmod(0o444)
    capsys.readouterr()

    _transcribe(engine, monkeypatch, patch_engine, source, "second run", *args)

    assert {path: path.read_bytes() for path in before} == before
    third = out_dir / "meeting (3)"
    assert "second run" in (third / "meeting (3)_transcript_speakers.txt").read_text(encoding="utf-8")
    assert "second run" in (third / "meeting (3)_result.json").read_text(encoding="utf-8")
    out = capsys.readouterr().out
    assert [line for line in out.splitlines() if "[OUTPUT]" in line] == [f"[OUTPUT]{json.dumps('meeting (3)')}"]
    assert f"Couldn't write to '{blocked}'" in out


def _resolve(source, out_dir):
    return output_naming.resolve_output_name(
        str(source), str(out_dir), False, lambda: output_naming.source_fingerprint(str(source)))


@pytest.mark.parametrize("leftover, content, expected", [
    ("meeting_result.json", "[]", "meeting (2)"),
    ("meeting_transcript_speakers.docx", "", "meeting (2)"),
    ("meeting_transcript_speakers.redacted.txt", "", "meeting (2)"),
    ("meeting.summary.txt", "", "meeting (2)"),
    ("meeting_source.json", "{", "meeting (2)"),
    ("notes.txt", "", "meeting"),
])
def test_results_without_a_readable_source_mark_are_never_reused(tmp_path, leftover, content, expected):
    source = tmp_path / "meeting.mp3"
    source.write_bytes(b"audio")
    folder = tmp_path / "out" / "meeting"
    folder.mkdir(parents=True)
    (folder / leftover).write_text(content)

    assert _resolve(source, tmp_path / "out") == expected


def test_oversized_source_mark_is_ignored_and_keeps_old_results(tmp_path):
    source = tmp_path / "meeting.mp3"
    source.write_bytes(b"audio")
    folder = tmp_path / "out" / "meeting"
    folder.mkdir(parents=True)
    # The right fingerprint, so only the size can make the mark unusable.
    mark = json.dumps(output_naming.source_fingerprint(str(source))) + " " * 4096
    (folder / "meeting_source.json").write_text(mark)
    (folder / "meeting_result.json").write_text("[]")

    assert _resolve(source, tmp_path / "out") == "meeting (2)"
    assert (folder / "meeting_source.json").read_text() == mark
    assert (folder / "meeting_result.json").read_text() == "[]"


def test_a_source_goes_back_to_its_own_number_and_changed_content_gets_a_new_one(tmp_path):
    source = tmp_path / "meeting.mp3"
    source.write_bytes(b"a" * 5_000_000)
    os.utime(source, (1_000_000, 1_000_000))
    own = tmp_path / "out" / "meeting (3)"  # "meeting" and "meeting (2)" were deleted since
    own.mkdir(parents=True)
    output_naming.write_source_mark(str(own), own.name, output_naming.source_fingerprint(str(source)))
    assert _resolve(source, tmp_path / "out") == "meeting (3)"

    # Same size, and the byte is between the hashed chunks: only the time tells.
    source.write_bytes(b"a" * 1_500_000 + b"b" + b"a" * 3_499_999)
    os.utime(source, (2_000_000, 2_000_000))
    assert _resolve(source, tmp_path / "out") == "meeting"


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
