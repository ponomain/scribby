# coding: utf-8
"""Summary-model GGUF downloads (SECURITY-TRUST-BOUNDARY.md section 14 (e),
2026-11-10). No network, no real model: hf_hub_download is mocked and the
"parts" are small files in tmp_path.

- E2: the GGUF repos are public, so hf_hub_download gets token=False -- the
  user's HF token is never sent there (with token=None huggingface_hub sends
  the implicit token and may run an OAuth refresh).
- E1: every part is checked against the SHA256 pinned in SummaryModelSpec
  (Hugging Face's LFS sha256 for the pinned commit, immutable). A mismatch
  fails closed with a clear message; not being able to read the file fails
  open, like the engine's verify_download_hash_or_explain(). A stamp file
  (path/size/mtime_ns) keeps the multi-GB re-hash to once per change.
"""
import dataclasses
import hashlib
import json
import os
import re

import pytest

import summarize


def _spec_for(tmp_path, contents):
    """A spec whose parts are tmp files with `contents`, hashes pinned to them."""
    names = tuple(f"part{i}.gguf" for i in range(len(contents)))
    for name, data in zip(names, contents):
        (tmp_path / name).write_bytes(data)
    base = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    return dataclasses.replace(
        base, filenames=names, sha256s=tuple(hashlib.sha256(d).hexdigest() for d in contents))


@pytest.fixture
def fake_hub(monkeypatch, tmp_path):
    calls = []

    def fake_download(repo_id, filename, revision, **kwargs):
        calls.append(dict(repo_id=repo_id, filename=filename, revision=revision, **kwargs))
        return str(tmp_path / filename)

    monkeypatch.setattr(summarize.huggingface_hub, "hf_hub_download", fake_download)
    monkeypatch.setattr(summarize, "_is_fully_cached", lambda spec: True)
    return calls


# ---------------------------------------------------------------- E2

@pytest.mark.parametrize("key", sorted(summarize.MODEL_CATALOG))
def test_every_gguf_part_is_downloaded_without_the_users_token(fake_hub, monkeypatch, key):
    spec = summarize.MODEL_CATALOG[key]
    monkeypatch.setattr(summarize, "_verify_parts", lambda spec, paths: None)

    summarize.download_model(spec)

    assert [c["filename"] for c in fake_hub] == list(spec.filenames)
    assert all(c["token"] is False for c in fake_hub), fake_hub
    assert all(c["revision"] == spec.revision for c in fake_hub)


# ---------------------------------------------------------------- E1: the catalog

def test_every_catalog_part_has_a_pinned_sha256():
    for spec in summarize.MODEL_CATALOG.values():
        assert len(spec.sha256s) == len(spec.filenames), spec.key
        for digest in spec.sha256s:
            assert re.fullmatch(r"[0-9a-f]{64}", digest), (spec.key, digest)


# ---------------------------------------------------------------- E1: verification

def test_a_matching_download_passes_and_is_stamped(fake_hub, tmp_path):
    spec = _spec_for(tmp_path, [b"first part", b"second part"])

    assert summarize.download_model(spec) == tmp_path / "part0.gguf"

    stamps = json.loads(open(summarize.SUMMARY_HASH_STAMPS_PATH, encoding="utf-8").read())
    record = stamps[f"{spec.repo_id}@{spec.revision}"]
    assert set(record) == {"part0.gguf", "part1.gguf"}
    assert record["part0.gguf"]["sha256"] == spec.sha256s[0]


def test_a_mismatch_fails_closed_with_a_clear_message(fake_hub, tmp_path):
    spec = _spec_for(tmp_path, [b"first part", b"second part"])
    (tmp_path / "part1.gguf").write_bytes(b"tampered or corrupted")

    with pytest.raises(summarize.SummarizationError) as err:
        summarize.download_model(spec)

    message = str(err.value)
    assert "part1.gguf" in message and spec.label in message
    assert spec.sha256s[1] in message
    assert "delete" in message.lower()


def test_an_unchanged_stamped_file_is_not_hashed_again(fake_hub, tmp_path, monkeypatch):
    spec = _spec_for(tmp_path, [b"weights"])
    summarize.download_model(spec)
    hashed = []
    real = summarize._sha256_of_file
    monkeypatch.setattr(summarize, "_sha256_of_file", lambda p: hashed.append(p) or real(p))

    summarize.download_model(spec)

    assert hashed == []


def test_a_file_changed_after_stamping_is_rehashed_and_caught(fake_hub, tmp_path):
    spec = _spec_for(tmp_path, [b"weights"])
    summarize.download_model(spec)
    part = tmp_path / "part0.gguf"
    part.write_bytes(b"swapped!")  # same size class, new mtime
    st = os.stat(part)
    os.utime(part, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))

    with pytest.raises(summarize.SummarizationError):
        summarize.download_model(spec)


def test_an_unreadable_part_fails_open(fake_hub, tmp_path, monkeypatch):
    spec = _spec_for(tmp_path, [b"weights"])

    def unreadable(path):
        raise PermissionError(13, "locked by antivirus")

    monkeypatch.setattr(summarize, "_sha256_of_file", unreadable)
    assert summarize.download_model(spec) == tmp_path / "part0.gguf"
    assert not os.path.exists(summarize.SUMMARY_HASH_STAMPS_PATH)  # nothing verified, nothing stamped


def test_a_missing_part_path_fails_open(fake_hub, tmp_path):
    spec = _spec_for(tmp_path, [b"weights"])
    os.remove(tmp_path / "part0.gguf")
    assert summarize.download_model(spec) == tmp_path / "part0.gguf"


@pytest.mark.parametrize("junk", ["not json", "[]", '{"x": 1}', '{"%s": "nope"}'])
def test_a_corrupt_stamp_file_just_means_verify_again(fake_hub, tmp_path, junk):
    spec = _spec_for(tmp_path, [b"weights"])
    os.makedirs(os.path.dirname(summarize.SUMMARY_HASH_STAMPS_PATH), exist_ok=True)
    with open(summarize.SUMMARY_HASH_STAMPS_PATH, "w", encoding="utf-8") as f:
        f.write(junk.replace("%s", f"{spec.repo_id}@{spec.revision}") if "%s" in junk else junk)

    assert summarize.download_model(spec) == tmp_path / "part0.gguf"


def test_a_stamp_cannot_whitelist_a_different_hash(fake_hub, tmp_path):
    """A stamp recorded for another expected hash (e.g. an older pin) never
    lets a file through: the pinned hash is what counts."""
    spec = _spec_for(tmp_path, [b"weights"])
    part = tmp_path / "part0.gguf"
    st = os.stat(part)
    os.makedirs(os.path.dirname(summarize.SUMMARY_HASH_STAMPS_PATH), exist_ok=True)
    with open(summarize.SUMMARY_HASH_STAMPS_PATH, "w", encoding="utf-8") as f:
        json.dump({f"{spec.repo_id}@{spec.revision}": {"part0.gguf": {
            "sha256": "0" * 64, "path": str(part), "size": st.st_size, "mtime_ns": st.st_mtime_ns}}}, f)
    part.write_bytes(b"other!!")
    os.utime(part, ns=(st.st_atime_ns, st.st_mtime_ns))
    bad = dataclasses.replace(spec, sha256s=("1" * 64,))

    with pytest.raises(summarize.SummarizationError):
        summarize.download_model(bad)


def test_stamp_path_is_redirected_in_tests():
    assert "pytest" in summarize.SUMMARY_HASH_STAMPS_PATH or "tmp" in summarize.SUMMARY_HASH_STAMPS_PATH.lower()
