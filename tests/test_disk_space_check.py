"""Pre-flight disk-space check before a
model download starts.

Covers, in order:
  - `_is_repo_cached` in isolation (cached / not cached / cache-scan raises
    -> must fail OPEN, i.e. return True)
  - `check_disk_space_or_explain` in isolation (no-op when cached; exits
    when not cached + insufficient space; passes through when not cached
    but space is sufficient; fails open on every kind of "can't tell"
    condition the real implementation defends against)
  - an integration check, through `run_main()`, that
    `preflight_check_disk_space` is actually wired into `main()` -- called
    before `WhisperModel` construction, not just defined and orphaned

Everything here calls `engine._is_repo_cached` / `engine.check_disk_space_or_explain`
directly for the unit-level tests (fast, no argparse/main() plumbing needed),
and goes through `run_main()` only for the integration-level tests, matching
the split already used elsewhere in this suite (see test_cli_validation.py).

Mocking convention: `huggingface_hub.scan_cache_dir` and `shutil.disk_usage`
are monkeypatched on the *module objects* the engine already imported
(`engine.huggingface_hub`, `engine.shutil`) rather than reassigned as new
imports, so the patch reaches the exact call sites inside
transcribe_with_speakers.py. This mirrors how conftest.py's `patch_engine`
patches `engine.WhisperModel` / `engine.Pipeline` in place.
"""
import sys
import types

import pytest


class FakeCachedRepo:
    def __init__(self, repo_id):
        self.repo_id = repo_id


class FakeCacheInfo:
    def __init__(self, repo_ids):
        self.repos = [FakeCachedRepo(r) for r in repo_ids]


def fake_disk_usage(free_gb):
    """Returns a stand-in for shutil.disk_usage()'s return value with only
    the `.free` attribute the engine actually reads."""
    return lambda path: types.SimpleNamespace(free=free_gb * 1e9)


# ---------------------------------------------------------------------------
# _is_repo_cached
# ---------------------------------------------------------------------------

def test_is_repo_cached_true_when_repo_present_in_cache(engine, monkeypatch):
    monkeypatch.setattr(
        engine.huggingface_hub, "scan_cache_dir",
        lambda: FakeCacheInfo(["Systran/faster-whisper-large-v3", "some/other-repo"]),
    )
    assert engine._is_repo_cached("Systran/faster-whisper-large-v3") is True


def test_is_repo_cached_false_when_repo_absent_from_cache(engine, monkeypatch):
    monkeypatch.setattr(
        engine.huggingface_hub, "scan_cache_dir",
        lambda: FakeCacheInfo(["some/other-repo"]),
    )
    assert engine._is_repo_cached("Systran/faster-whisper-large-v3") is False


def test_is_repo_cached_false_when_cache_is_empty(engine, monkeypatch):
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", lambda: FakeCacheInfo([]))
    assert engine._is_repo_cached("Systran/faster-whisper-large-v3") is False


def test_is_repo_cached_fails_open_when_cache_scan_raises(engine, monkeypatch):
    """A corrupted/unreadable HF cache index must not block a run that might
    not even need a download -- fails open (treats as cached)."""
    def boom():
        raise RuntimeError("simulated: corrupted cache index")
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", boom)
    assert engine._is_repo_cached("Systran/faster-whisper-large-v3") is True


def test_is_repo_cached_fails_open_on_os_error_too(engine, monkeypatch):
    """Not just RuntimeError -- the bare `except Exception` is meant to
    catch any failure mode (e.g. a permissions error walking the cache
    directory tree), not one specific exception type."""
    def boom():
        raise PermissionError("simulated: access denied walking HF cache dir")
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", boom)
    assert engine._is_repo_cached("Systran/faster-whisper-large-v3") is True


# ---------------------------------------------------------------------------
# check_disk_space_or_explain
# ---------------------------------------------------------------------------

def test_check_disk_space_is_noop_when_already_cached(engine, monkeypatch):
    """Must not even look at free disk space for a fully-cached repo --
    that repo triggers no download regardless of how full the disk is."""
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: True)

    def disk_usage_should_not_be_called(path):
        raise AssertionError("disk_usage() must not be called for an already-cached repo")
    monkeypatch.setattr(engine.shutil, "disk_usage", disk_usage_should_not_be_called)

    engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")
    # No exception, no SystemExit -- reaching this line is the assertion.


def test_check_disk_space_exits_with_clear_message_when_insufficient(engine, monkeypatch, capsys):
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: True)  # cache dir "exists"
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(1.0))  # 1 GB free

    with pytest.raises(SystemExit) as ei:
        engine.check_disk_space_or_explain(
            "Systran/faster-whisper-large-v3", 3.1, "the 'large-v3' speech-recognition model"
        )
    assert ei.value.code == 1
    out = capsys.readouterr().out
    assert "not enough free disk space" in out
    assert "large-v3" in out


def test_check_disk_space_no_exit_when_not_cached_but_space_sufficient(engine, monkeypatch, capsys):
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: True)
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(100.0))  # 100 GB free

    engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")
    assert "not enough free disk space" not in capsys.readouterr().out


def test_check_disk_space_applies_safety_margin_not_just_raw_size(engine, monkeypatch):
    """needed_gb = required_gb * 1.2 -- free space exactly equal to the raw
    required_gb (no margin at all) must still be rejected, proving the 20%
    safety margin in the source is actually applied, not dead code."""
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: True)
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(3.1))  # == required_gb, no margin

    with pytest.raises(SystemExit):
        engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")


def test_check_disk_space_passes_when_margin_is_met(engine, monkeypatch):
    """Sanity complement to the margin test above: comfortably over
    required_gb * 1.2 must NOT exit."""
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: True)
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(3.1 * 1.2 + 1))

    engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")


def test_check_disk_space_fails_open_when_disk_usage_raises_oserror(engine, monkeypatch):
    """shutil.disk_usage() can raise OSError (e.g. a disconnected network
    drive backing HF_HOME) -- must not block the run over an unrelated
    filesystem failure."""
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: True)

    def boom(path):
        raise OSError("simulated: disk_usage failed")
    monkeypatch.setattr(engine.shutil, "disk_usage", boom)

    engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")
    # No exception propagated, no SystemExit -- reaching this line is the assertion.


def test_check_disk_space_fails_open_when_no_existing_ancestor_directory(engine, monkeypatch):
    """If HF_HUB_CACHE points somewhere where not even the drive root can be
    confirmed to exist (e.g. a disconnected/unmapped network drive as
    HF_HOME), the probe-dir walk-up never finds anywhere to call
    disk_usage() against. Must fail open rather than raise.

    Only os.path.isdir is forced to always report False -- os.path.dirname
    is left real, so the walk-up genuinely climbs to the drive root (where
    dirname(root) == root) and terminates there on its own, the same way it
    would on a real disconnected drive.
    """
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: False)

    disk_usage_calls = []
    def record_and_return(path):
        disk_usage_calls.append(path)
        return types.SimpleNamespace(free=0)
    monkeypatch.setattr(engine.shutil, "disk_usage", record_and_return)

    engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")
    assert disk_usage_calls == []  # never reached disk_usage at all


def test_check_disk_space_walks_up_to_existing_ancestor_on_first_ever_run(
    engine, monkeypatch, tmp_path
):
    """The realistic "first run ever" case: HF_HUB_CACHE itself doesn't
    exist yet (nothing downloaded before), but its parent does. The walk-up
    must find that ancestor and check space there, not bail out entirely."""
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    cache_dir = tmp_path / "not_created_yet" / "huggingface" / "hub"
    monkeypatch.setattr(engine.huggingface_hub.constants, "HF_HUB_CACHE", str(cache_dir))

    probed_paths = []
    def record_and_return(path):
        probed_paths.append(path)
        return types.SimpleNamespace(free=100 * 1e9)
    monkeypatch.setattr(engine.shutil, "disk_usage", record_and_return)

    engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, "the model")
    assert len(probed_paths) == 1
    assert probed_paths[0] == str(tmp_path)  # nearest existing ancestor


# ---------------------------------------------------------------------------
# Integration: preflight_check_disk_space is actually wired into main()
# ---------------------------------------------------------------------------

def test_preflight_check_runs_before_whisper_model_construction(
    engine, monkeypatch, capsys, tmp_path, patch_engine
):
    """Proves preflight_check_disk_space() is really called from main(),
    before WhisperModel is constructed -- not just defined and orphaned.

    Rigged two ways at once: (1) the exit code of the whole run is
    determined by the preflight spy's sys.exit(1), and (2) WhisperModel is
    set up to raise a distinctive exception on construction. If a future
    change ever moved the preflight call to *after* model construction,
    that distinctive exception would surface instead of a clean exit code,
    and this test would fail loudly rather than silently keep passing.
    """
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    class WhisperConstructedTooEarly(Exception):
        pass

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(
        segments=[],
        whisper_construct_raises=WhisperConstructedTooEarly("should never run"),
    )

    calls = []
    def spy_preflight(model_choice, diarize=True):
        calls.append(model_choice)
        print("PREFLIGHT SPY RAN")
        sys.exit(1)
    monkeypatch.setattr(engine, "preflight_check_disk_space", spy_preflight)

    code = run_main(engine, monkeypatch, ["transcribe_with_speakers.py", str(wav)])

    assert code == 1
    assert calls == ["large-v3"]
    assert "PREFLIGHT SPY RAN" in capsys.readouterr().out


def test_preflight_check_uses_the_requested_model_choice(
    engine, monkeypatch, capsys, tmp_path, patch_engine
):
    """The model name actually passed to preflight_check_disk_space must
    match --model, not a hardcoded default -- otherwise a user picking
    --model tiny would get disk-space-checked against large-v3's ~3GB."""
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])

    calls = []
    def spy_preflight(model_choice, diarize=True):
        calls.append(model_choice)
    monkeypatch.setattr(engine, "preflight_check_disk_space", spy_preflight)

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--model", "tiny",
        "--output-dir", str(tmp_path / "out"),
    ])

    assert code is None
    assert calls == ["tiny"]


def test_preflight_check_wired_end_to_end_with_real_function_when_space_sufficient(
    engine, monkeypatch, capsys, tmp_path, reset_fakes
):
    """End-to-end: the REAL preflight_check_disk_space (not stubbed, unlike
    every other test in this suite via patch_engine's default no-op) is left
    in place, with only its two external dependencies (the HF cache scan and
    disk_usage) faked to say "nothing cached, plenty of free space" --
    confirming the whole call chain (main -> preflight_check_disk_space ->
    check_disk_space_or_explain -> _is_repo_cached) is wired correctly and
    lets a normal run through when space is fine.
    """
    from conftest import run_main, FakeWhisperModel, FakePipeline
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    monkeypatch.setenv("HF_TOKEN", "hf_dummy_token_for_tests")
    monkeypatch.setattr(engine, "WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(engine, "Pipeline", FakePipeline)
    monkeypatch.setattr(
        engine, "decode_audio",
        lambda path, sampling_rate=16000: __import__("numpy").zeros(16000, dtype="float32"),
    )
    FakeWhisperModel._next_segments = []
    FakePipeline._next_pairs = []
    # preflight_check_disk_space is intentionally left as the real function
    # here -- only its filesystem/network-adjacent dependencies are faked.
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", lambda: FakeCacheInfo([]))
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(999.0))

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])
    assert code is None


def test_preflight_check_wired_end_to_end_with_real_function_blocks_when_insufficient(
    engine, monkeypatch, capsys, tmp_path, reset_fakes
):
    """Same end-to-end wiring as above, but with insufficient free space --
    confirms the real preflight check actually stops main() before any
    model gets loaded, with a SystemExit(1) and the explanatory message
    reaching the user (not swallowed somewhere in the call chain)."""
    from conftest import run_main, FakeWhisperModel, FakePipeline
    from fixtures.audio import write_silence_wav

    class WhisperShouldNeverBeConstructed(Exception):
        pass

    wav = write_silence_wav(tmp_path / "clip.wav")
    monkeypatch.setenv("HF_TOKEN", "hf_dummy_token_for_tests")
    monkeypatch.setattr(
        engine, "WhisperModel",
        lambda *a, **kw: (_ for _ in ()).throw(WhisperShouldNeverBeConstructed()),
    )
    monkeypatch.setattr(engine, "Pipeline", FakePipeline)
    monkeypatch.setattr(
        engine, "decode_audio",
        lambda path, sampling_rate=16000: __import__("numpy").zeros(16000, dtype="float32"),
    )
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", lambda: FakeCacheInfo([]))
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(0.01))  # ~10MB free

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])

    assert code == 1
    out = capsys.readouterr().out
    assert "not enough free disk space" in out


# ---------------------------------------------------------------------------
# App-data isolation. The end-to-end test above leaves the REAL
# verify_download_hash_or_explain in place, which rewrote the developer's real
# %APPDATA%\Scribby\verified_model_hashes.json (seen with a redirected HF_HOME:
# no cached files -> fingerprint-less record != stored record -> save). Engine
# modules compute app-data paths at IMPORT time from APPDATA, and child
# processes inherit the environment, not monkeypatches -- so conftest points
# APPDATA at a session scratch folder before anything is imported and blocks
# (and fails the test for) any in-process write under the real folder.
# ---------------------------------------------------------------------------

def _real_appdata():
    import os
    import conftest
    # Before the fix conftest had no REAL_APPDATA and APPDATA was the real one.
    return getattr(conftest, "REAL_APPDATA", os.environ.get("APPDATA"))


def _under(path, root):
    import os
    path = os.path.normcase(os.path.abspath(path))
    root = os.path.normcase(os.path.abspath(root)).rstrip("\\/")
    return path == root or path.startswith(root + os.sep)


def test_appdata_env_is_not_the_real_one():
    import os
    assert _real_appdata()
    assert not _under(os.environ["APPDATA"], _real_appdata())


def test_engine_app_data_paths_are_not_under_the_real_appdata(engine):
    import summarize

    for path in (engine.MODEL_HASH_STAMPS_PATH, summarize.SUMMARY_HASH_STAMPS_PATH,
                 str(summarize.USER_TEMPLATES_DIR)):
        assert not _under(path, _real_appdata()), path


def test_child_processes_inherit_the_scratch_appdata():
    import subprocess
    out = subprocess.run(
        [sys.executable, "-I", "-c", "import os; print(os.environ.get('APPDATA', ''))"],
        capture_output=True, text=True, timeout=60, check=True,
    ).stdout.strip()
    assert out
    assert not _under(out, _real_appdata())


def test_in_process_write_under_a_guarded_folder_is_blocked_and_recorded(tmp_path):
    """Proves the write guard against a stand-in folder, never the real one."""
    import os
    import conftest

    fake_real = tmp_path / "fake_real_appdata" / "Scribby"
    conftest._GUARDED_ROOTS.append(os.path.normcase(str(fake_real)))
    try:
        with pytest.raises(conftest.RealAppDataWriteBlocked):
            os.makedirs(fake_real, exist_ok=True)
        with pytest.raises(conftest.RealAppDataWriteBlocked):
            open(fake_real / "x.json", "w", encoding="utf-8").close()
        # A best-effort engine writer that swallows OSError can't hide it:
        # the block is not an OSError, and it is recorded either way.
        with pytest.raises(conftest.RealAppDataWriteBlocked):
            try:
                open(fake_real / "y.json", "w", encoding="utf-8").close()
            except OSError:
                pass
        assert not fake_real.exists()
        assert len(conftest._BLOCKED_WRITES) == 3
    finally:
        conftest._GUARDED_ROOTS.pop()
        conftest._BLOCKED_WRITES.clear()  # expected here; must not fail this test
