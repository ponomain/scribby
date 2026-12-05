"""Adversarial-input gap tests (QA audit 2026-12-05, [wl:qa-malformed]).

Fills gaps left by test_input_validation.py / test_input_hardening.py /
test_resilience.py, which already pin: text renamed to every advertised
extension, content-vs-extension mismatch for real media, zero-byte / zero-sample
/ truncated WAV, header-claimed-duration vs decoded-frames cap, NUL in path,
MAX_PATH on the INPUT side, ASCII/Cyrillic/emoji odd names on decode, and a
real TerminateProcess mid-write.

New here:
  1. BINARY non-media (a PE/.exe header, a ZIP, seeded random bytes) under
     advertised audio extensions -- refused, never decoded into "audio".
  2. A truncated MP4 (cut mid-file) -- refused with the explained message.
  3. Output CONTAINMENT: whatever the input file is called, every file main()
     writes with --output-dir lands inside that folder (dot-only / dot-space
     stems, bidi/zero-width/homoglyph names).
  4. Unicode stems are carried into output names byte-for-byte (no
     normalization): NFC and NFD spellings of the same visible name stay two
     separate result sets, never one silently overwriting the other.
  5. OUTPUT side of MAX_PATH: a deep --output-dir either works or fails with
     the engine's explained OSError, never anything else.

All inputs are synthesized in tmp_path; WhisperModel/Pipeline are the
conftest fakes; no network, no %APPDATA%.
"""
import os
import random
import sys
import unicodedata

import pytest

from fixtures.audio import write_tone_wav
from fixtures.video import first_available_encoder, write_video_file

SR = 16000


def _ffmpeg_error():
    import av.error

    return av.error.FFmpegError


def _garbage(n=64 * 1024, seed=1234):
    rng = random.Random(seed)  # deterministic: same bytes every run
    return bytes(rng.getrandbits(8) for _ in range(n))


# ------------------------------------------------ 1. binary posing as media

_PE = b"MZ\x90\x00" + b"\x00" * 56 + b"\x40\x00\x00\x00" + b"PE\x00\x00"
BINARY_CASES = [
    ("pe", ".mp3"), ("pe", ".wav"), ("pe", ".m4a"),
    ("zip", ".m4a"), ("zip", ".mp4"),
    ("random", ".mp3"), ("random", ".wav"), ("random", ".ogg"), ("random", ".flac"),
    ("random", ".aac"), ("random", ".wma"), ("random", ".mp4"), ("random", ".mkv"),
]


def _binary_body(kind):
    if kind == "pe":
        return _PE + _garbage()
    if kind == "zip":
        return b"PK\x03\x04" + _garbage()
    return _garbage()


@pytest.mark.parametrize("kind,ext", BINARY_CASES, ids=[f"{k}-as-{e[1:]}" for k, e in BINARY_CASES])
def test_binary_non_media_under_an_audio_extension_is_never_decoded(engine, tmp_path, capsys, kind, ext):
    """An executable/archive/random blob renamed to .mp3/.wav/... must end in
    one of the two explained refusals -- a decoder error after "couldn't
    read", or exit 1 with "decoded to no audio data" -- and must never come
    back as a waveform that would be transcribed. (Random bytes are
    seeded, so a raw-stream demuxer finding a frame sync is reproducible.)"""
    path = tmp_path / f"payload{ext}"
    path.write_bytes(_binary_body(kind))

    try:
        waveform = engine.decode_audio_or_explain(str(path), SR)
    except SystemExit as e:
        assert e.code == 1
        assert "decoded to no audio data" in capsys.readouterr().out
        return
    except (_ffmpeg_error(), EOFError):
        assert "couldn't read" in capsys.readouterr().out
        return
    pytest.fail(f"{kind} bytes named {ext} decoded to {len(waveform) / SR:.2f}s of 'audio'")


def test_executable_renamed_mp3_fails_before_any_model_loads(engine, monkeypatch, patch_engine, tmp_path):
    """End to end: the refusal happens in step 0, so neither the Whisper
    model nor the diarization pipeline is ever constructed (no GPU/VRAM is
    spent on a file that was never audio) and no output file is written."""
    from conftest import FakeWhisperModel, FakePipeline, run_main

    constructed = []
    monkeypatch.setattr(FakeWhisperModel, "__init__", lambda self, *a, **k: constructed.append("whisper"))
    monkeypatch.setattr(FakePipeline, "from_pretrained", classmethod(lambda cls, *a, **k: constructed.append("pipe")))
    path = tmp_path / "setup.mp3"
    path.write_bytes(_binary_body("pe"))
    out_dir = tmp_path / "out"
    patch_engine(segments=[], decode_audio_fn=engine.decode_audio)

    # run_main() turns SystemExit into its return code; a decoder refusal
    # propagates as libav's exception (pinned as such in test_input_validation).
    try:
        code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(path), "--output-dir", str(out_dir)])
    except (_ffmpeg_error(), EOFError):
        code = "decoder-refused"
    assert code in (1, "decoder-refused")

    assert constructed == []
    assert not out_dir.exists() or not any(out_dir.rglob("*.*"))


# ------------------------------------------------------- 2. truncated MP4


@pytest.mark.parametrize("keep", [0.5, 0.1], ids=["half", "tenth"])
def test_truncated_mp4_is_refused_with_the_explained_message(engine, tmp_path, capsys, keep):
    """An MP4 cut short (interrupted copy/download) loses its trailing moov
    atom, so the demuxer cannot index it: must be the explained refusal,
    not a hang, not a raw non-libav exception, not a silent empty decode."""
    vcodec = first_available_encoder("libx264", "mpeg4")
    acodec = first_available_encoder("aac")
    if not (vcodec and acodec):
        pytest.skip("no mp4 encoders in this PyAV build")
    full = write_video_file(tmp_path / "full.mp4", vcodec, acodec, duration_s=1.0)
    data = full.read_bytes()
    cut = tmp_path / "cut.mp4"
    cut.write_bytes(data[: int(len(data) * keep)])

    try:
        waveform = engine.decode_audio_or_explain(str(cut), SR)
    except SystemExit as e:
        assert e.code == 1
        assert "no audio" in capsys.readouterr().out.lower()
        return
    except (_ffmpeg_error(), EOFError):
        assert "couldn't read" in capsys.readouterr().out
        return
    pytest.fail(f"truncated mp4 decoded to {len(waveform) / SR:.2f}s without any refusal")


# --------------------------------------- 3./4. output containment + unicode


def _files_under(root):
    return {os.path.normcase(os.path.realpath(os.path.join(d, f)))
            for d, _, files in os.walk(root) for f in files}


def _run_named(engine, monkeypatch, patch_engine, tmp_path, file_name):
    """Runs main() on a tiny real WAV called `file_name` with --output-dir and
    returns (exit code, out_dir, files created anywhere under tmp_path)."""
    from conftest import FakeSegment, run_main

    src_dir = tmp_path / "src"
    src_dir.mkdir(exist_ok=True)
    out_dir = tmp_path / "out"
    wav = src_dir / file_name
    write_tone_wav(wav, duration_s=0.3)
    before = _files_under(tmp_path)
    patch_engine(
        segments=[FakeSegment(0.0, 1.0, "a"), FakeSegment(1.0, 2.0, "b")],
        diarization_pairs=[(0.0, 1.0, "SPEAKER_00"), (1.0, 2.0, "SPEAKER_01")],
    )
    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav), "--output-dir", str(out_dir)])
    return code, out_dir, _files_under(tmp_path) - before


CONTAINED_NAMES = {
    "dotdot-noext": "..wav",              # splitext keeps it whole: stem "..wav"
    "triple-dot": "....wav",
    "dots-inside": "a..b.wav",
    "dotdot-x": "..x.wav",
    "rtl-override": "invoice‮gpj.exe.wav",   # displays as "invoiceexe.jpg"-ish
    "zero-width": "re​port‍.wav",
    "cyrillic-homoglyph": "раураl.wav",  # Cyrillic "paypal" look-alike
    "zwj-emoji": "\U0001F469‍\U0001F4BB call.wav",
    "combining": "é́́.wav",
}


@pytest.mark.parametrize("file_name", list(CONTAINED_NAMES.values()), ids=list(CONTAINED_NAMES))
def test_every_output_file_lands_inside_the_chosen_output_folder(engine, monkeypatch, patch_engine, tmp_path, file_name):
    """The per-recording subfolder is built from the input's base name; a
    hostile-but-legal name must not steer any write outside --output-dir,
    and the TXT must carry the exact (un-normalized) stem."""
    code, out_dir, created = _run_named(engine, monkeypatch, patch_engine, tmp_path, file_name)

    assert code is None
    root = os.path.normcase(os.path.realpath(out_dir)) + os.sep
    escaped = sorted(p for p in created if not p.startswith(root))
    assert escaped == [], f"written outside --output-dir: {escaped}"
    stem = os.path.splitext(file_name)[0]
    assert (out_dir / stem / f"{stem}_transcript_speakers.txt").is_file()


@pytest.mark.skipif(sys.platform != "win32", reason="Win32 trailing dot/space path normalization")
@pytest.mark.parametrize("file_name", [".. .wav", ". .wav"], ids=["dotdot-space", "dot-space"])
def test_dot_space_stem_writes_its_transcript(engine, monkeypatch, patch_engine, tmp_path, file_name):
    """FINDING P3 (2026-12-05), fixed: an input named '.. .wav' (stem '.. ')
    used to make os.makedirs(out/'.. ') resolve to out itself (Win32 drops
    the trailing dot/space) while open(out/'.. '/...) failed with ENOENT
    after the whole run. The subfolder name now goes through
    output_naming.output_folder_name() (engine + GUI _expected_output_paths),
    so the transcript lands in a real subfolder inside --output-dir."""
    from output_naming import output_folder_name

    code, out_dir, created = _run_named(engine, monkeypatch, patch_engine, tmp_path, file_name)

    assert code is None
    stem = os.path.splitext(file_name)[0]
    folder = out_dir / output_folder_name(stem)
    assert folder != out_dir and folder.parent == out_dir
    txt = folder / f"{stem}_transcript_speakers.txt"
    assert txt.is_file()
    assert os.path.normcase(os.path.realpath(txt)) in created


@pytest.mark.skipif(sys.platform != "win32", reason="Win32 trailing dot/space path normalization")
@pytest.mark.parametrize("file_name", [".. .wav", ". .wav"], ids=["dotdot-space", "dot-space"])
def test_dot_space_stem_never_writes_outside_the_output_folder(engine, monkeypatch, patch_engine, tmp_path, file_name):
    """The security half of the finding above, which DOES hold today: the
    '.. ' component does not walk up out of --output-dir. Pinned so a
    future 'fix' that e.g. strips only the space (-> '..') is caught."""
    out_dir = tmp_path / "out"
    before = _files_under(tmp_path)  # includes patch_engine's cached_probe.bin
    try:
        _run_named(engine, monkeypatch, patch_engine, tmp_path, file_name)
    except OSError:
        pass  # the P3 finding above; containment is what is checked here
    created = _files_under(tmp_path) - before - _files_under(tmp_path / "src")
    root = os.path.normcase(os.path.realpath(out_dir)) + os.sep
    assert [p for p in created if not p.startswith(root)] == []


def test_nfc_and_nfd_spellings_of_one_name_never_share_outputs(engine, monkeypatch, patch_engine, tmp_path):
    """'café' typed (NFC) and 'café' from a macOS-copied file (NFD) look
    identical. NTFS treats them as different names, so the engine must too:
    two runs give two result folders, the second never overwrites the first."""
    nfc = unicodedata.normalize("NFC", "café notes") + ".wav"
    nfd = unicodedata.normalize("NFD", "café notes") + ".wav"
    assert nfc != nfd

    _run_named(engine, monkeypatch, patch_engine, tmp_path, nfc)
    out_dir = tmp_path / "out"
    first = (out_dir / nfc[:-4] / f"{nfc[:-4]}_transcript_speakers.txt")
    first_bytes = first.read_bytes()
    _run_named(engine, monkeypatch, patch_engine, tmp_path, nfd)

    assert first.read_bytes() == first_bytes
    assert (out_dir / nfd[:-4] / f"{nfd[:-4]}_transcript_speakers.txt").is_file()
    assert len([p for p in out_dir.iterdir() if p.is_dir()]) == 2


# ------------------------------------------------ 5. MAX_PATH, output side


@pytest.mark.skipif(sys.platform != "win32", reason="Windows MAX_PATH")
def test_output_paths_over_max_path_work_or_fail_with_the_explained_error(engine, monkeypatch, patch_engine, tmp_path, capsys):
    """A deep --output-dir pushes the transcript path past 260 chars. With
    LongPathsEnabled it must just work; without it the failure must be the
    engine's own explained OSError ("couldn't create output folder" /
    "couldn't write the transcript"), never a different exception type."""
    import shutil

    long_out = tmp_path / "o"
    while len(str(long_out)) < 230:
        long_out = long_out / ("d" * 40)
    stem = "s" * 40
    wav = tmp_path / f"{stem}.wav"
    write_tone_wav(wav, duration_s=0.3)
    from conftest import FakeSegment, run_main

    patch_engine(segments=[FakeSegment(0.0, 1.0, "a")], diarization_pairs=[(0.0, 1.0, "SPEAKER_00")])
    txt = long_out / stem / f"{stem}_transcript_speakers.txt"
    assert len(str(txt)) > 260
    try:
        try:
            code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav), "--output-dir", str(long_out)])
        except OSError:
            out = capsys.readouterr().out
            assert "couldn't create output folder" in out or "couldn't write the transcript" in out
            return
        assert code is None
        assert os.path.isfile("\\\\?\\" + str(txt))
    finally:
        shutil.rmtree("\\\\?\\" + str(tmp_path / "o"), ignore_errors=True)
