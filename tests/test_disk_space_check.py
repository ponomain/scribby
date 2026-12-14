"""Pre-flight disk-space check before a
model download starts.

Covers, in order:
  - `_is_repo_cached` in isolation (cached / not cached / cache-scan raises
    -> must fail OPEN, i.e. return True)
  - `check_disk_space_or_explain` in isolation (no-op when cached; exits
    when not cached + insufficient space; passes through when not cached
    but space is sufficient; fails open on every kind of "can't tell"
    condition the real implementation defends against)
  - an integration check, through `run_main()`, that the real
    `preflight_check_disk_space` is wired into `main()` and stops it before
    any model is constructed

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
import types

import pytest

# Captured at collection time, before any patch_engine stub replaces it.
import transcribe_with_speakers as _engine_module
_ORIGINAL_PREFLIGHT = _engine_module.preflight_check_disk_space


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

@pytest.mark.parametrize("cached, expected", [
    (["Systran/faster-whisper-large-v3", "some/other-repo"], True),
    (["some/other-repo"], False),
    ([], False),
])
def test_is_repo_cached_reads_the_cache_index(engine, monkeypatch, cached, expected):
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", lambda: FakeCacheInfo(cached))
    assert engine._is_repo_cached("Systran/faster-whisper-large-v3") is expected


@pytest.mark.parametrize("error", [
    RuntimeError("simulated: corrupted cache index"),
    PermissionError("simulated: access denied walking HF cache dir"),
])
def test_is_repo_cached_fails_open_when_cache_scan_raises(engine, monkeypatch, error):
    """An unreadable HF cache index must not block a run that might not even
    need a download: any exception counts as cached."""
    def boom():
        raise error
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


@pytest.mark.parametrize("free_gb, exits", [
    (1.0, True),
    (3.1, True),            # == required: the 20 % margin (needed = required * 1.2) still rejects it
    (3.1 * 1.2 + 1, False),
    (100.0, False),
])
def test_check_disk_space_needs_the_size_plus_a_margin(engine, monkeypatch, capsys, free_gb, exits):
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: False)
    monkeypatch.setattr(engine.os.path, "isdir", lambda p: True)  # cache dir "exists"
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(free_gb))
    label = "the 'large-v3' speech-recognition model"

    if exits:
        with pytest.raises(SystemExit) as ei:
            engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, label)
        assert ei.value.code == 1
        out = capsys.readouterr().out
        assert "not enough free disk space" in out and "large-v3" in out
    else:
        engine.check_disk_space_or_explain("Systran/faster-whisper-large-v3", 3.1, label)
        assert "not enough free disk space" not in capsys.readouterr().out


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

@pytest.mark.parametrize("free_gb, expected_code", [(999.0, None), (0.01, 1)])
def test_preflight_check_wired_end_to_end_with_real_function(
    engine, monkeypatch, capsys, tmp_path, patch_engine, whisper_constructions, free_gb, expected_code
):
    """The REAL preflight_check_disk_space (patch_engine stubs it) with only
    the HF cache scan and disk_usage faked to "nothing cached": the whole
    chain main -> preflight_check_disk_space -> check_disk_space_or_explain ->
    _is_repo_cached lets a run through with space, and with too little stops
    main() before any model is constructed, the message reaching the user."""
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])
    monkeypatch.setattr(engine, "preflight_check_disk_space", _ORIGINAL_PREFLIGHT)
    monkeypatch.setattr(engine.huggingface_hub, "scan_cache_dir", lambda: FakeCacheInfo([]))
    monkeypatch.setattr(engine.shutil, "disk_usage", fake_disk_usage(free_gb))

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])

    assert code == expected_code
    if expected_code == 1:
        assert "not enough free disk space" in capsys.readouterr().out
        assert not whisper_constructions
