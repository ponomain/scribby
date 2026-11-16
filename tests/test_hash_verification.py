"""Backlog item: SHA256 verification of freshly-downloaded model weights
(HANDOFF.md §2.24-adjacent, implemented following the same pattern as the
disk-space preflight check in test_disk_space_check.py).

Covers, in order:
  - `_sha256_of_file` in isolation (small content, chunked/streamed content,
    empty file -- all checked against Python's own hashlib, never a
    hardcoded magic-string digest)
  - `verify_download_hash_or_explain` in isolation: no-LFS-metadata no-op,
    HfApi().model_info() failing open, try_to_load_from_cache failing open
    (both the "confirmed absent" sentinel shape and a plain None), a real
    match, a real mismatch (asserting the error message contains both
    hashes), revision forwarding, and the exact same-basename-in-different-
    subdirs collision scenario (embedding/pytorch_model.bin vs.
    segmentation/pytorch_model.bin) that is the documented reason this
    function uses `try_to_load_from_cache(repo_id, filename, ...)` instead
    of the simpler `scan_cache_dir()`.
  - The verified-hash stamp file (defect A, 2026-11-03): an already-cached
    model is re-verified on every run, cheaply -- full re-hash only when the
    file's size/mtime changed since it last verified clean.
  - Integration checks, through `run_main()`, that the hash check is wired
    into `main()` correctly: called (with the right label/revision) on
    every run whether or not the repo was already cached, the Whisper model
    loaded at its pinned revision, and never called for a repo whose model
    failed to load in the first place.

Mocking convention: `huggingface_hub.HfApi` and
`huggingface_hub.try_to_load_from_cache` are monkeypatched on the *module
object* the engine already imported (`engine.huggingface_hub`), matching
test_disk_space_check.py's convention for `engine.huggingface_hub.scan_cache_dir`
and conftest.py's convention for `engine.WhisperModel`/`engine.Pipeline`.
FakeHfApi is configured via class attributes for the same reason
FakeWhisperModel/FakePipeline are in conftest.py: the engine constructs its
own instance (`huggingface_hub.HfApi()`) rather than receiving one via
injection, so there's no seam to hand a pre-configured instance through.
"""
import hashlib
import random

import pytest


# ---------------------------------------------------------------------------
# _sha256_of_file
# ---------------------------------------------------------------------------

def test_sha256_of_file_matches_hashlib_on_small_content(engine, tmp_path):
    content = b"hello scribby, this is a small test file\n"
    path = tmp_path / "small.bin"
    path.write_bytes(content)
    expected = hashlib.sha256(content).hexdigest()
    assert engine._sha256_of_file(str(path)) == expected


def test_sha256_of_file_streams_correctly_across_multiple_chunks(engine, tmp_path):
    """Content larger than chunk_size must still produce the correct digest --
    proves the chunked read loop doesn't drop/duplicate/reorder bytes across
    several iterations of the read loop, not just a single read() call."""
    rng = random.Random(12345)  # seeded -- deterministic, per project convention
    content = bytes(rng.randrange(256) for _ in range(10_000))
    path = tmp_path / "large.bin"
    path.write_bytes(content)
    expected = hashlib.sha256(content).hexdigest()
    # chunk_size far smaller than the content forces several read() iterations.
    assert engine._sha256_of_file(str(path), chunk_size=777) == expected


def test_sha256_of_file_empty_file_matches_hashlib_empty_digest(engine, tmp_path):
    path = tmp_path / "empty.bin"
    path.write_bytes(b"")
    assert engine._sha256_of_file(str(path)) == hashlib.sha256(b"").hexdigest()


# ---------------------------------------------------------------------------
# verify_download_hash_or_explain -- fakes
# ---------------------------------------------------------------------------

class FakeLfs:
    def __init__(self, sha256):
        self.sha256 = sha256


class FakeSibling:
    """Stands in for a huggingface_hub ModelInfo sibling. `sha256=None`
    (the default) mirrors a non-LFS file (config.json, README.md, ...),
    which only exposes a git blob SHA1 the real code deliberately never
    reads -- see verify_download_hash_or_explain's own docstring."""

    def __init__(self, rfilename, sha256=None):
        self.rfilename = rfilename
        self.lfs = FakeLfs(sha256) if sha256 is not None else None


class FakeModelInfo:
    def __init__(self, siblings):
        self.siblings = siblings


class FakeHfApi:
    """Drop-in for huggingface_hub.HfApi(). Configured via class attributes,
    matching conftest.py's FakeWhisperModel/FakePipeline convention, since
    the engine always constructs its own fresh instance."""

    _model_info_result = None
    _model_info_raises = None
    calls = []

    def model_info(self, repo_id, files_metadata=True, token=None, revision=None):
        FakeHfApi.calls.append(
            dict(repo_id=repo_id, files_metadata=files_metadata, token=token, revision=revision)
        )
        if FakeHfApi._model_info_raises is not None:
            raise FakeHfApi._model_info_raises
        return FakeHfApi._model_info_result


class _FakeHfApiHandle:
    """Per-test configuration handle returned by the fake_hf_api fixture."""

    def set_result(self, info):
        FakeHfApi._model_info_result = info

    def set_raises(self, exc):
        FakeHfApi._model_info_raises = exc

    @property
    def calls(self):
        return FakeHfApi.calls


@pytest.fixture
def fake_hf_api(engine, monkeypatch):
    FakeHfApi._model_info_result = None
    FakeHfApi._model_info_raises = None
    FakeHfApi.calls = []
    monkeypatch.setattr(engine.huggingface_hub, "HfApi", FakeHfApi)
    yield _FakeHfApiHandle()


# A stand-in for huggingface_hub's real "confirmed not in cache" sentinel
# (`_CACHED_NO_EXIST_T`, an object -- specifically NOT a string), used to
# prove the engine's `not isinstance(local_path, str)` check actually
# handles that shape and not just a plain `None`.
NOT_IN_CACHE_SENTINEL = object()


# ---------------------------------------------------------------------------
# verify_download_hash_or_explain -- unit tests
# ---------------------------------------------------------------------------

def test_verify_hash_noop_when_repo_has_no_lfs_metadata(engine, monkeypatch, fake_hf_api, capsys):
    """A repo whose siblings are all non-LFS text files (config.json,
    README.md) has nothing this function is scoped to check -- must return
    cleanly without even attempting a cache lookup."""
    fake_hf_api.set_result(FakeModelInfo([
        FakeSibling("config.json"),
        FakeSibling("README.md"),
    ]))
    lookup_calls = []
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda *a, **kw: lookup_calls.append((a, kw)) or NOT_IN_CACHE_SENTINEL,
    )

    engine.verify_download_hash_or_explain("some/repo", "the model", "hf_dummy")

    assert lookup_calls == []
    assert "ERROR" not in capsys.readouterr().out


def test_verify_hash_fails_open_when_model_info_raises(engine, monkeypatch, fake_hf_api):
    """HF Hub unreachable, token rejected, whatever -- inability to determine
    expected hashes must never turn an otherwise-successful download into a
    hard failure."""
    fake_hf_api.set_raises(RuntimeError("simulated: HF Hub unreachable"))
    engine.verify_download_hash_or_explain("some/repo", "the model", "hf_dummy")
    # No exception propagated, no SystemExit -- reaching this line is the assertion.


def test_verify_hash_fails_open_when_file_not_found_via_confirmed_absent_sentinel(
    engine, monkeypatch, fake_hf_api
):
    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256="a" * 64)]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: NOT_IN_CACHE_SENTINEL,
    )
    engine.verify_download_hash_or_explain("some/repo", "the model", "hf_dummy")


def test_verify_hash_fails_open_when_try_to_load_returns_none(engine, monkeypatch, fake_hf_api):
    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256="a" * 64)]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: None,
    )
    engine.verify_download_hash_or_explain("some/repo", "the model", "hf_dummy")


def test_verify_hash_no_exit_on_real_match(engine, monkeypatch, fake_hf_api, tmp_path):
    content = b"pretend model weights\n" * 100
    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(content)
    real_sha256 = hashlib.sha256(content).hexdigest()

    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256=real_sha256)]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: str(weight_file),
    )

    engine.verify_download_hash_or_explain("some/repo", "the model", "hf_dummy")


def test_verify_hash_exits_with_clear_message_containing_both_hashes_on_mismatch(
    engine, monkeypatch, fake_hf_api, tmp_path, capsys
):
    content = b"corrupted or tampered content"
    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(content)
    actual_sha256 = hashlib.sha256(content).hexdigest()
    expected_sha256 = "f" * 64  # deliberately does not match

    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256=expected_sha256)]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: str(weight_file),
    )

    with pytest.raises(SystemExit) as ei:
        engine.verify_download_hash_or_explain("some/repo", "the 'large-v3' model", "hf_dummy")

    assert ei.value.code == 1
    out = capsys.readouterr().out
    assert expected_sha256 in out
    assert actual_sha256 in out


def test_verify_hash_forwards_revision_to_both_lookup_calls(engine, monkeypatch, fake_hf_api, tmp_path):
    content = b"weights"
    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256=sha)]))

    seen_revisions = []

    def fake_try_to_load(repo_id, filename, revision=None):
        seen_revisions.append(revision)
        return str(weight_file)

    monkeypatch.setattr(engine.huggingface_hub, "try_to_load_from_cache", fake_try_to_load)

    engine.verify_download_hash_or_explain(
        "pyannote/speaker-diarization-community-1", "the model", "hf_dummy", revision="abc123"
    )

    assert seen_revisions == ["abc123"]
    assert fake_hf_api.calls[-1]["revision"] == "abc123"


# ---------------------------------------------------------------------------
# verify_download_hash_or_explain -- the scan_cache_dir() basename-collision
# regression this function exists to avoid
# ---------------------------------------------------------------------------

def test_verify_hash_checks_two_same_basename_files_in_different_subdirs_independently(
    engine, monkeypatch, fake_hf_api, tmp_path
):
    """Regression test for the exact collision scenario the tech-lead flagged
    as the reason this function resolves files via
    try_to_load_from_cache(repo_id, filename, ...) (keyed by the full
    rfilename) instead of scan_cache_dir(): the diarization repo has two
    LFS files both literally named pytorch_model.bin, in different
    subdirectories (embedding/, segmentation/). Both must be resolved and
    hashed independently -- a clean run here proves they aren't conflated."""
    embedding_content = b"embedding weights content"
    segmentation_content = b"segmentation weights content"
    embedding_file = tmp_path / "embedding_pytorch_model.bin"
    segmentation_file = tmp_path / "segmentation_pytorch_model.bin"
    embedding_file.write_bytes(embedding_content)
    segmentation_file.write_bytes(segmentation_content)

    fake_hf_api.set_result(FakeModelInfo([
        FakeSibling("embedding/pytorch_model.bin", sha256=hashlib.sha256(embedding_content).hexdigest()),
        FakeSibling("segmentation/pytorch_model.bin", sha256=hashlib.sha256(segmentation_content).hexdigest()),
    ]))
    path_by_filename = {
        "embedding/pytorch_model.bin": str(embedding_file),
        "segmentation/pytorch_model.bin": str(segmentation_file),
    }
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: path_by_filename[filename],
    )

    engine.verify_download_hash_or_explain(
        "pyannote/speaker-diarization-community-1", "the speaker-identification model", "hf_dummy"
    )
    # No exception, no SystemExit -- both files matched independently.


def test_verify_hash_catches_mismatch_in_only_one_of_two_same_basename_files(
    engine, monkeypatch, fake_hf_api, tmp_path, capsys
):
    """Same collision shape as above, but only the segmentation/ copy is
    corrupted while the embedding/ copy (identical basename) is fine. If the
    two same-named files were ever resolved via basename instead of the full
    rfilename, this would either miss the mismatch entirely or misreport it
    against the wrong file's expected hash."""
    embedding_content = b"embedding weights content, this one is fine"
    good_segmentation_content = b"segmentation weights, this is what HF expects"
    tampered_segmentation_content = b"segmentation weights, TAMPERED locally"

    embedding_file = tmp_path / "embedding_pytorch_model.bin"
    segmentation_file = tmp_path / "segmentation_pytorch_model.bin"
    embedding_file.write_bytes(embedding_content)
    segmentation_file.write_bytes(tampered_segmentation_content)

    expected_segmentation_sha = hashlib.sha256(good_segmentation_content).hexdigest()
    actual_segmentation_sha = hashlib.sha256(tampered_segmentation_content).hexdigest()

    fake_hf_api.set_result(FakeModelInfo([
        FakeSibling("embedding/pytorch_model.bin", sha256=hashlib.sha256(embedding_content).hexdigest()),
        FakeSibling("segmentation/pytorch_model.bin", sha256=expected_segmentation_sha),
    ]))
    path_by_filename = {
        "embedding/pytorch_model.bin": str(embedding_file),
        "segmentation/pytorch_model.bin": str(segmentation_file),
    }
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: path_by_filename[filename],
    )

    with pytest.raises(SystemExit) as ei:
        engine.verify_download_hash_or_explain(
            "pyannote/speaker-diarization-community-1", "the speaker-identification model", "hf_dummy"
        )

    assert ei.value.code == 1
    out = capsys.readouterr().out
    assert "segmentation/pytorch_model.bin" in out
    assert expected_segmentation_sha in out
    assert actual_segmentation_sha in out
    # And the embedding file's own (correct) hash must not be the one blamed.
    assert hashlib.sha256(embedding_content).hexdigest() not in out


# ---------------------------------------------------------------------------
# Verified-hash stamps (cheap re-verification of already-cached models)
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def stamps_path(engine, monkeypatch, tmp_path):
    """Autouse: no test in this module may ever touch the real
    %APPDATA%/Scribby/verified_model_hashes.json."""
    path = tmp_path / "appdata" / "Scribby" / "verified_model_hashes.json"
    monkeypatch.setattr(engine, "MODEL_HASH_STAMPS_PATH", str(path))
    return path


def _count_hashing(engine, monkeypatch):
    hashed = []
    real = engine._sha256_of_file

    def counting(path, *a, **kw):
        hashed.append(path)
        return real(path, *a, **kw)

    monkeypatch.setattr(engine, "_sha256_of_file", counting)
    return hashed


def test_verified_cached_model_is_not_rehashed_or_requeried_while_unchanged(
    engine, monkeypatch, fake_hf_api, tmp_path, stamps_path
):
    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(b"weights v1")
    fake_hf_api.set_result(FakeModelInfo([
        FakeSibling("model.bin", sha256=hashlib.sha256(b"weights v1").hexdigest()),
    ]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: str(weight_file),
    )
    hashed = _count_hashing(engine, monkeypatch)

    engine.verify_download_hash_or_explain("some/repo", "the model", None, revision="rev1")
    assert len(hashed) == 1 and len(fake_hf_api.calls) == 1
    assert stamps_path.is_file()

    engine.verify_download_hash_or_explain("some/repo", "the model", None, revision="rev1")
    assert len(hashed) == 1, "an unchanged, already-verified file must not be re-hashed"
    assert len(fake_hf_api.calls) == 1, "the recorded expected hash must be reused, no network"


def test_cached_model_tampered_after_verification_is_caught_even_offline(
    engine, monkeypatch, fake_hf_api, tmp_path, stamps_path, capsys
):
    """The defect: a cached model was never re-checked. Once verified, a
    later change to the file (size/mtime no longer match the stamp) forces a
    re-hash against the hash recorded for that pinned revision -- works with
    the Hub unreachable, since the expected hash is already on record."""
    import os

    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(b"genuine weights")
    good_sha = hashlib.sha256(b"genuine weights").hexdigest()
    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256=good_sha)]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: str(weight_file),
    )
    engine.verify_download_hash_or_explain("some/repo", "the model", None, revision="rev1")

    weight_file.write_bytes(b"tampered weights!!")
    st = os.stat(weight_file)
    os.utime(weight_file, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))
    fake_hf_api.set_raises(RuntimeError("simulated: offline"))

    with pytest.raises(SystemExit) as ei:
        engine.verify_download_hash_or_explain("some/repo", "the model", None, revision="rev1")
    assert ei.value.code == 1
    assert good_sha in capsys.readouterr().out


def test_unreadable_stamp_file_just_means_verify_again(
    engine, monkeypatch, fake_hf_api, tmp_path, stamps_path
):
    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(b"w")
    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256=hashlib.sha256(b"w").hexdigest())]))
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: str(weight_file),
    )
    stamps_path.parent.mkdir(parents=True)
    stamps_path.write_text("{not json", encoding="utf-8")
    hashed = _count_hashing(engine, monkeypatch)

    engine.verify_download_hash_or_explain("some/repo", "the model", None, revision="rev1")

    assert len(hashed) == 1
    import json
    assert "some/repo@rev1" in json.loads(stamps_path.read_text(encoding="utf-8"))


def test_no_stamp_is_recorded_when_expected_hashes_could_not_be_fetched(
    engine, monkeypatch, fake_hf_api, stamps_path
):
    fake_hf_api.set_raises(RuntimeError("simulated: offline"))
    engine.verify_download_hash_or_explain("some/repo", "the model", None, revision="rev1")
    assert not stamps_path.exists()


def test_unpinned_repo_is_verified_against_its_cached_commit_not_moving_main(
    engine, monkeypatch, fake_hf_api, tmp_path, stamps_path
):
    """Whisper `base` has no pin. Comparing a long-cached snapshot
    with whatever "main" is upstream TODAY would raise a false tamper error
    as soon as upstream moves -- the commit the cache actually holds is used
    for both the Hub query and the cache lookup."""
    weight_file = tmp_path / "model.bin"
    weight_file.write_bytes(b"w")
    fake_hf_api.set_result(FakeModelInfo([FakeSibling("model.bin", sha256=hashlib.sha256(b"w").hexdigest())]))
    seen = []
    monkeypatch.setattr(
        engine.huggingface_hub, "try_to_load_from_cache",
        lambda repo_id, filename, revision=None: seen.append(revision) or str(weight_file),
    )
    monkeypatch.setattr(engine, "_cached_main_revision", lambda repo_id: "cachedcommit")

    engine.verify_download_hash_or_explain("Systran/faster-whisper-base", "the model", None)

    assert fake_hf_api.calls[-1]["revision"] == "cachedcommit"
    assert seen == ["cachedcommit"]


def test_cached_main_revision_reads_the_hf_cache_ref(engine, monkeypatch, tmp_path):
    refs = tmp_path / "models--org--name" / "refs"
    refs.mkdir(parents=True)
    (refs / "main").write_text("abc123\n", encoding="utf-8")
    monkeypatch.setattr(engine.huggingface_hub.constants, "HF_HUB_CACHE", str(tmp_path))
    assert engine._cached_main_revision("org/name") == "abc123"
    assert engine._cached_main_revision("org/missing") is None


# ---------------------------------------------------------------------------
# Integration: wired into main() correctly
# ---------------------------------------------------------------------------

def test_integration_hash_check_runs_for_already_cached_repos_too(
    engine, monkeypatch, tmp_path, patch_engine
):
    """Regression (defect A): verification used to be gated on "the repo was
    NOT already cached", so a cached model was never re-checked on later
    runs. It must run on every run; the stamp file keeps it cheap."""
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])
    monkeypatch.setattr(engine, "_is_repo_cached", lambda repo_id: True)

    calls = []
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain", lambda *a, **kw: calls.append(a[0])
    )

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])

    assert code is None
    assert calls == [
        "Systran/faster-whisper-large-v3",
        "pyannote/speaker-diarization-community-1",
    ]


def test_integration_whisper_model_is_loaded_at_its_pinned_revision(
    engine, monkeypatch, tmp_path, patch_engine
):
    from conftest import FakeWhisperModel, run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])

    assert code is None
    assert FakeWhisperModel._last_revision == engine.WHISPER_MODEL_REVISIONS["large-v3"]
    assert FakeWhisperModel._last_revision == "edaa852ec7e145841d8ffdb056a99866b5f0a478"


def test_integration_live_session_loads_pinned_revision_and_verifies_it(
    engine, monkeypatch, tmp_path, patch_engine
):
    import io

    from conftest import FakeWhisperModel, run_main

    patch_engine(segments=[])
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    calls = []
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain",
        lambda repo_id, label, hf_token, revision=None: calls.append((repo_id, revision)),
    )

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--live-session", "--model", "small",
        "--device", "cpu", "--compute-type", "int8",
    ])

    assert code is None
    assert FakeWhisperModel._last_revision == engine.WHISPER_MODEL_REVISIONS["small"]
    assert calls == [("Systran/faster-whisper-small", engine.WHISPER_MODEL_REVISIONS["small"])]


def test_integration_hash_check_called_with_pinned_revisions_after_successful_load(
    engine, monkeypatch, tmp_path, patch_engine
):
    """verify_download_hash_or_explain is called once per repo, with the
    right label, and the Whisper model's and the diarization pipeline's
    pinned revisions. pyannote/segmentation-3.0 is NOT in the list: the
    pinned pipeline never loads it (see the segmentation-3.0 tests below)."""
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])

    calls = []
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain",
        lambda repo_id, label, hf_token, revision=None: calls.append(
            dict(repo_id=repo_id, label=label, revision=revision)
        ),
    )

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])

    assert code is None
    called_repo_ids = [c["repo_id"] for c in calls]
    assert called_repo_ids == [
        "Systran/faster-whisper-large-v3",
        "pyannote/speaker-diarization-community-1",
    ]
    by_repo = {c["repo_id"]: c for c in calls}
    assert by_repo["pyannote/speaker-diarization-community-1"]["revision"] == (
        engine.DIARIZATION_PIPELINE_REVISION
    )
    assert by_repo["Systran/faster-whisper-large-v3"]["revision"] == (
        engine.WHISPER_MODEL_REVISIONS["large-v3"]
    )


def test_integration_hash_check_uses_requested_model_choice_in_repo_id(
    engine, monkeypatch, tmp_path, patch_engine
):
    """The whisper repo_id checked must reflect --model, not a hardcoded
    default -- otherwise a user picking --model tiny would have large-v3's
    (never-downloaded) files hashed instead of tiny's."""
    from conftest import run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    patch_engine(segments=[], diarization_pairs=[])

    calls = []
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain",
        lambda repo_id, label, hf_token, revision=None: calls.append(repo_id),
    )

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--model", "tiny",
        "--output-dir", str(tmp_path / "out"),
    ])

    assert code is None
    assert "Systran/faster-whisper-tiny" in calls
    assert "Systran/faster-whisper-large-v3" not in calls


def test_integration_hash_check_not_called_when_whisper_construction_fails(
    engine, monkeypatch, tmp_path
):
    """verify_download_hash_or_explain must only run AFTER WhisperModel(...)
    succeeds. If construction itself raises, the run is aborting and there
    is nothing freshly-downloaded-and-loaded to verify -- the hash check for
    that repo must never fire."""
    from conftest import run_main, FakePipeline
    from fixtures.audio import write_silence_wav

    class WhisperConstructionFailed(Exception):
        pass

    wav = write_silence_wav(tmp_path / "clip.wav")
    monkeypatch.setenv("HF_TOKEN", "hf_dummy_token_for_tests")
    monkeypatch.setattr(
        engine, "WhisperModel",
        lambda *a, **kw: (_ for _ in ()).throw(WhisperConstructionFailed()),
    )
    monkeypatch.setattr(engine, "Pipeline", FakePipeline)
    monkeypatch.setattr(
        engine, "decode_audio",
        lambda path, sampling_rate=16000: __import__("numpy").zeros(16000, dtype="float32"),
    )
    monkeypatch.setattr(engine, "preflight_check_disk_space", lambda model_choice, diarize=True: None)

    calls = []
    monkeypatch.setattr(
        engine, "verify_download_hash_or_explain", lambda *a, **kw: calls.append((a, kw))
    )

    with pytest.raises(WhisperConstructionFailed):
        run_main(engine, monkeypatch, [
            "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
        ])

    assert calls == []


# ---------------------------------------------------------------------------
# pyannote/segmentation-3.0 is not loaded, so it is not verified (2026-11-05)
# ---------------------------------------------------------------------------

# Verbatim `pipeline:` section of config.yaml in the pinned snapshot
# models--pyannote--speaker-diarization-community-1/snapshots/
# 3533c8cf8e369892e6b79ff1bf80f7b0286a54ee (read from this machine's HF cache
# on 2026-11-05). Copied here so the test stays hermetic; if the pin is
# bumped, re-read the new snapshot's config.yaml and update this.
PINNED_PIPELINE_CONFIG_SECTION = {
    "name": "pyannote.audio.pipelines.SpeakerDiarization",
    "params": {
        "clustering": "VBxClustering",
        "segmentation": "$model/segmentation",
        "segmentation_batch_size": 32,
        "embedding": "$model/embedding",
        "embedding_batch_size": 32,
        "embedding_exclude_overlap": True,
        "plda": "$model/plda",
    },
}


def test_pinned_pipeline_config_resolves_every_submodel_to_the_pinned_commit(engine):
    """Why segmentation-3.0 is not verified: the installed pyannote's own
    expand_subfolders() turns every `$model/<sub>` entry of the pinned
    config into a subfolder of THE SAME repo at THE SAME pinned revision.
    No sub-model is fetched from an external repo, so the pipeline pin plus
    the community-1 hash check cover everything diarization loads. If a
    pyannote upgrade changes that resolution, this fails and the decision
    has to be revisited."""
    import copy

    from pyannote.audio.core.pipeline import expand_subfolders

    config = copy.deepcopy(PINNED_PIPELINE_CONFIG_SECTION)
    expand_subfolders(
        config,
        "pyannote/speaker-diarization-community-1",
        parent_revision=engine.DIARIZATION_PIPELINE_REVISION,
    )

    params = config["params"]
    for key, subfolder in (("segmentation", "segmentation"), ("embedding", "embedding"), ("plda", "plda")):
        assert params[key]["checkpoint"] == "pyannote/speaker-diarization-community-1", key
        assert params[key]["revision"] == engine.DIARIZATION_PIPELINE_REVISION, key
        assert params[key]["subfolder"] == subfolder, key
    assert "segmentation-3.0" not in repr(config)


def test_engine_never_references_segmentation_3_0_in_code(engine):
    """The engine module must not name the unused repo anywhere a call could
    pick it up (a module constant, a verify/download/disk-space call). Only
    comments/docstrings explaining why it is gone may mention it."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(engine))
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if (node.body and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)):
                docstrings.add(id(node.body[0].value))
    offending = [
        node.lineno for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
        and "segmentation-3.0" in node.value and id(node) not in docstrings
    ]
    assert offending == [], f"segmentation-3.0 string literal(s) at line(s) {offending}"


def test_integration_batch_run_never_queries_the_hub_for_segmentation_3_0(
    engine, monkeypatch, tmp_path, reset_fakes, fake_hf_api, stamps_path
):
    """End to end through main() with the REAL verify function (only HfApi
    faked; patch_engine is not used because it stubs the verify function
    out): the HF API -- which carries HF_TOKEN -- is asked about the two
    repos actually loaded, never about segmentation-3.0, and nothing is
    stamped for it."""
    import json

    from conftest import FakePipeline, FakeWhisperModel, run_main
    from fixtures.audio import write_silence_wav

    wav = write_silence_wav(tmp_path / "clip.wav")
    monkeypatch.setenv("HF_TOKEN", "hf_dummy_token_for_tests")
    monkeypatch.setattr(engine, "WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(engine, "Pipeline", FakePipeline)
    monkeypatch.setattr(engine, "preflight_check_disk_space", lambda model_choice, diarize=True: None)
    monkeypatch.setattr(
        engine, "decode_audio",
        lambda path, sampling_rate=16000: __import__("numpy").zeros(16000, dtype="float32"),
    )
    fake_hf_api.set_result(FakeModelInfo([]))  # no LFS files -> nothing to hash

    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
    ])

    assert code is None
    queried = [c["repo_id"] for c in fake_hf_api.calls]
    assert queried == ["Systran/faster-whisper-large-v3", "pyannote/speaker-diarization-community-1"]
    if stamps_path.exists():
        assert not any("segmentation-3.0" in k for k in json.loads(stamps_path.read_text(encoding="utf-8")))
