# coding: utf-8
"""Pure-Python tests for gui_pyside/speaker_profiles.py -- no Qt involved.
speaker_profiles.SPEAKER_PROFILES_DIR is a module global read at call
time (not captured in a default argument), exactly like
gui_pyside/glossaries.py's GLOSSARIES_DIR -- every test here monkeypatches
it to a tmp_path location so nothing ever touches the real
%APPDATA%/Scribby/speaker_profiles/.

Voice embeddings are biometric data: opt-in, manually confirmed,
user-visible and erasable. See speaker_profiles.py for the storage
shape/threshold justification.
"""
import json
import os
import threading
import time

import pytest

import speaker_profiles


@pytest.fixture(autouse=True)
def isolated_profiles_dir(tmp_path, monkeypatch):
    path = tmp_path / "speaker_profiles"
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(path))
    return path


# ---------------------------------------------------------------- list_profiles

def test_list_profiles_empty_when_directory_does_not_exist(isolated_profiles_dir):
    assert not os.path.isdir(isolated_profiles_dir)
    assert speaker_profiles.list_profiles() == []


def test_list_profiles_sorted_by_name_case_insensitively(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("nikolai", [0.1, 0.2])
    speaker_profiles.create_or_update_profile("Anna", [0.3, 0.4])

    result = speaker_profiles.list_profiles()

    assert [info.name for info in result] == ["Anna", "nikolai"]


@pytest.mark.parametrize("name,content", [
    ("broken.json", "{not valid json"),
    ("bad.json", json.dumps({"name": "Bad", "embedding": "not-a-list"})),
])
def test_list_profiles_skips_an_unusable_file_without_raising(isolated_profiles_dir, name, content):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    (isolated_profiles_dir / name).write_text(content, encoding="utf-8")

    assert [info.name for info in speaker_profiles.list_profiles()] == ["Nikolai"]


# ---------------------------------------------------------------- create_or_update_profile

def test_create_or_update_profile_creates_new_profile(isolated_profiles_dir):
    info = speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2, 0.3])

    assert info.name == "Nikolai"
    assert info.embedding == [0.1, 0.2, 0.3]
    assert info.created == info.updated
    assert os.path.isfile(isolated_profiles_dir / f"{info.id}.json")


def test_create_or_update_profile_rejects_empty_name(isolated_profiles_dir):
    with pytest.raises(speaker_profiles.SpeakerProfileError):
        speaker_profiles.create_or_update_profile("   ", [0.1])


def test_create_or_update_profile_updates_existing_by_name_case_insensitive(isolated_profiles_dir, monkeypatch):
    clock = iter(["2026-01-01T00:00:00", "2026-01-02T00:00:00"])
    monkeypatch.setattr(speaker_profiles, "_now_iso", lambda: next(clock))
    first = speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    second = speaker_profiles.create_or_update_profile("nikolai", [0.9, 0.9])

    assert second.id == first.id
    assert second.embedding == [0.9, 0.9]
    assert (second.created, second.updated) == ("2026-01-01T00:00:00", "2026-01-02T00:00:00")
    assert len(speaker_profiles.list_profiles()) == 1


# ---------------------------------------------------------------- rename_profile

def test_rename_profile_changes_name_keeps_embedding(isolated_profiles_dir):
    info = speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])

    renamed = speaker_profiles.rename_profile(info.id, "Kolya")

    assert renamed.name == "Kolya"
    assert renamed.embedding == [0.1, 0.2]
    assert [p.name for p in speaker_profiles.list_profiles()] == ["Kolya"]


def test_rename_profile_rejects_collision_with_another_profile(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("Anna", [0.1])
    info = speaker_profiles.create_or_update_profile("Nikolai", [0.2])

    with pytest.raises(speaker_profiles.SpeakerProfileError):
        speaker_profiles.rename_profile(info.id, "anna")


def test_rename_profile_missing_id_raises(isolated_profiles_dir):
    with pytest.raises(speaker_profiles.SpeakerProfileError):
        speaker_profiles.rename_profile("does-not-exist", "New Name")


# ---------------------------------------------------------------- delete_profile

def test_delete_profile_removes_file(isolated_profiles_dir):
    info = speaker_profiles.create_or_update_profile("Nikolai", [0.1])

    speaker_profiles.delete_profile(info.id)

    assert speaker_profiles.list_profiles() == []
    assert not os.path.isfile(isolated_profiles_dir / f"{info.id}.json")


def test_delete_profile_missing_id_is_a_no_op(isolated_profiles_dir):
    speaker_profiles.delete_profile("does-not-exist")  # must not raise


# ---------------------------------------------------------------- cosine_similarity

@pytest.mark.parametrize("a,b,expected", [
    ([1.0, 2.0, 3.0], [1.0, 2.0, 3.0], 1.0),
    ([1.0, 0.0], [0.0, 1.0], 0.0),
    ([1.0, 0.0], [-1.0, 0.0], -1.0),
    # Degenerate inputs give 0, never an exception.
    ([], [1.0, 2.0], 0.0),
    ([1.0, 2.0], [1.0, 2.0, 3.0], 0.0),
    ([0.0, 0.0], [1.0, 2.0], 0.0),
])
def test_cosine_similarity(a, b, expected):
    assert speaker_profiles.cosine_similarity(a, b) == pytest.approx(expected)


# ---------------------------------------------------------------- suggest_matches

def test_suggest_matches_picks_best_profile_above_threshold(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])
    speaker_profiles.create_or_update_profile("Anna", [0.0, 1.0, 0.0])

    result = speaker_profiles.suggest_matches({"Speaker 1": [1.0, 0.01, 0.0]}, threshold=0.75)

    assert "Speaker 1" in result
    assert result["Speaker 1"].name == "Nikolai"
    assert result["Speaker 1"].score > 0.75


def test_suggest_matches_omits_speaker_below_threshold(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])

    # Orthogonal-ish vector -- similarity near 0, well below any sane threshold.
    result = speaker_profiles.suggest_matches({"Speaker 1": [0.0, 1.0, 0.0]}, threshold=0.75)

    assert result == {}


@pytest.mark.parametrize("profiles,embeddings", [
    ([], {"Speaker 1": [1.0, 0.0]}),
    ([("Nikolai", [1.0, 0.0])], {}),
])
def test_suggest_matches_with_nothing_to_compare_returns_empty_dict(isolated_profiles_dir, profiles, embeddings):
    for name, vector in profiles:
        speaker_profiles.create_or_update_profile(name, vector)
    assert speaker_profiles.suggest_matches(embeddings) == {}


# ---------------------------------------------------------------- load_embeddings

@pytest.mark.parametrize("content,expected", [
    (None, {}),  # no sidecar file at all
    (json.dumps({"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]}),
     {"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]}),
    ("{not valid json", {}),
    (json.dumps([1, 2, 3]), {}),
])
def test_load_embeddings_reads_a_sidecar_or_returns_empty_dict(tmp_path, content, expected):
    path = tmp_path / "clip_speakers.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert speaker_profiles.load_embeddings(str(path)) == expected


def test_load_embeddings_without_a_path_returns_empty_dict():
    assert speaker_profiles.load_embeddings(None) == {}


# ---------------------------------------------------------------- delete forgets the voice (2026-11-05)
#
# Security/privacy fix (voiceprint retention, 2026-11-05):
# deleting a profile used to remove only %APPDATA%\Scribby\speaker_profiles\
# <id>.json, while the exact voiceprint it was saved from stayed in the
# run's <name>_speakers.json sidecar next to the transcript. A profile now
# records where each saved embedding came from (sidecar path + a sha256 of
# the vector, never a second copy of the vector) and delete_profile() strips
# exactly those entries from exactly those sidecars -- no disk crawl.

def _sidecar(tmp_path, data, name="clip_speakers.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return str(path)


def _read(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_profile_records_source_sidecar_without_copying_the_vector_again(isolated_profiles_dir, tmp_path):
    sidecar = _sidecar(tmp_path, {"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]})

    info = speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=sidecar, source_speaker="Speaker 1")

    raw = _read(isolated_profiles_dir / f"{info.id}.json")
    assert len(raw["sources"]) == 1
    source = raw["sources"][0]
    assert source["path"] == os.path.abspath(sidecar)
    assert source["speaker"] == "Speaker 1"
    assert len(source["sha256"]) == 64
    # The provenance record must not be a second copy of the biometric vector.
    assert "embedding" not in source


def test_delete_profile_strips_its_voice_from_the_source_sidecar(isolated_profiles_dir, tmp_path):
    sidecar = _sidecar(tmp_path, {"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]})
    info = speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=sidecar, source_speaker="Speaker 1")

    speaker_profiles.delete_profile(info.id)

    assert speaker_profiles.list_profiles() == []
    # Only the deleted profile's voice goes; other speakers in that
    # recording are not this delete's business.
    assert _read(sidecar) == {"Speaker 2": [0.3, 0.4]}


def test_delete_profile_strips_every_sidecar_an_update_came_from(isolated_profiles_dir, tmp_path):
    first = _sidecar(tmp_path, {"Speaker 1": [0.1, 0.2]}, name="a_speakers.json")
    second = _sidecar(tmp_path, {"Speaker 3": [0.9, 0.8], "Speaker 1": [0.5, 0.5]}, name="b_speakers.json")
    speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=first, source_speaker="Speaker 1")
    info = speaker_profiles.create_or_update_profile(
        "nikolai", [0.9, 0.8], source_path=second, source_speaker="Speaker 3")

    speaker_profiles.delete_profile(info.id)

    assert _read(first) == {}
    assert _read(second) == {"Speaker 1": [0.5, 0.5]}


def test_delete_profile_leaves_a_sidecar_overwritten_by_a_later_run_alone(isolated_profiles_dir, tmp_path):
    """A re-run of the same file overwrites <name>_speakers.json, and its
    "Speaker 1" may be a different person -- match on the recorded vector
    hash, never on the speaker key alone."""
    sidecar = _sidecar(tmp_path, {"Speaker 1": [0.1, 0.2]})
    info = speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=sidecar, source_speaker="Speaker 1")
    _sidecar(tmp_path, {"Speaker 1": [0.7, 0.7]})  # later run, same path

    speaker_profiles.delete_profile(info.id)

    assert _read(sidecar) == {"Speaker 1": [0.7, 0.7]}
    assert speaker_profiles.list_profiles() == []


def test_delete_profile_with_missing_source_sidecar_still_deletes_profile(isolated_profiles_dir, tmp_path):
    sidecar = _sidecar(tmp_path, {"Speaker 1": [0.1, 0.2]})
    info = speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=sidecar, source_speaker="Speaker 1")
    os.remove(sidecar)  # user moved/deleted the transcript folder

    speaker_profiles.delete_profile(info.id)  # must not raise

    assert speaker_profiles.list_profiles() == []


def test_delete_profile_never_rewrites_a_source_that_is_not_a_speakers_sidecar(isolated_profiles_dir, tmp_path):
    """Defense in depth: a hand-edited/tampered profile file pointing its
    "sources" at some other JSON file must not get that file rewritten."""
    other = tmp_path / "settings.json"
    original = json.dumps({"Speaker 1": [0.1, 0.2], "keep": [1.0]})
    other.write_text(original, encoding="utf-8")
    info = speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    profile_file = isolated_profiles_dir / f"{info.id}.json"
    raw = _read(profile_file)
    raw["sources"] = [{
        "path": str(other), "speaker": "Speaker 1",
        "sha256": speaker_profiles._embedding_sha256([0.1, 0.2]),
    }]
    profile_file.write_text(json.dumps(raw), encoding="utf-8")

    speaker_profiles.delete_profile(info.id)

    assert other.read_text(encoding="utf-8") == original
    assert speaker_profiles.list_profiles() == []


def test_legacy_profile_without_sources_still_deletes(isolated_profiles_dir):
    os.makedirs(isolated_profiles_dir, exist_ok=True)
    (isolated_profiles_dir / "old.json").write_text(
        json.dumps({"name": "Old", "embedding": [0.1], "created": "", "updated": ""}), encoding="utf-8")
    assert [p.name for p in speaker_profiles.list_profiles()] == ["Old"]

    speaker_profiles.delete_profile("old")

    assert speaker_profiles.list_profiles() == []


def test_rename_profile_keeps_sources(isolated_profiles_dir, tmp_path):
    sidecar = _sidecar(tmp_path, {"Speaker 1": [0.1, 0.2]})
    info = speaker_profiles.create_or_update_profile(
        "Nikolai", [0.1, 0.2], source_path=sidecar, source_speaker="Speaker 1")
    speaker_profiles.rename_profile(info.id, "Kolya")

    speaker_profiles.delete_profile(info.id)

    assert _read(sidecar) == {}


def test_list_profiles_tolerates_malformed_sources(isolated_profiles_dir):
    os.makedirs(isolated_profiles_dir, exist_ok=True)
    (isolated_profiles_dir / "odd.json").write_text(json.dumps({
        "name": "Odd", "embedding": [0.1], "sources": ["not-a-dict", {"path": 3}, 7],
    }), encoding="utf-8")

    result = speaker_profiles.list_profiles()

    assert [p.name for p in result] == ["Odd"]
    assert result[0].sources == ()


# ---------------------------------------------------------------- QA 2026-09-14: adversarial findings

def test_concurrent_create_or_update_profile_never_duplicates_a_profile_name(isolated_profiles_dir, monkeypatch):
    """Regression test for the FIX of QA finding #1 (2026-09-14)
    (profile-write race): speaker_profiles.create_or_update_profile() now holds a
    cross-process file lock (_ProfilesLock) around its whole "look up
    existing profile by name, then write" sequence, so two callers racing
    to save the SAME speaker name can no longer both decide "no existing
    profile with this name" before either has written.

    First tried as a real 10-thread race (see this test's own git history --
    it genuinely reproduced the duplicate live in the QA session's
    throwaway script before the fix), but flaky as an automated test: OS
    thread scheduling doesn't reliably land two threads in the exact TOCTOU
    window every run. Rewritten here as a REAL 2-thread race with a
    threading.Barrier (both threads call create_or_update_profile() at
    genuinely the same instant, not sequentially) plus a deterministic
    widening of the critical section (speaker_profiles._write() patched to
    sleep briefly) so the two threads are guaranteed to actually contend
    for the lock on every run, rather than relying on scheduling luck to
    even exercise the race -- this is what makes the test itself
    deterministic, not the outcome being pre-decided by a mock of the
    function under test (the flaw the old xfail version's monkeypatch had:
    it bypassed the real check entirely instead of exercising the lock)."""
    real_write = speaker_profiles._write

    def _slow_write(*args, **kwargs):
        time.sleep(0.05)  # widen the TOCTOU window the lock must close
        return real_write(*args, **kwargs)

    monkeypatch.setattr(speaker_profiles, "_write", _slow_write)

    barrier = threading.Barrier(2)
    errors = []

    def _worker(embedding):
        barrier.wait(timeout=5)
        try:
            speaker_profiles.create_or_update_profile("Nikolai", embedding)
        except Exception as e:  # noqa: BLE001 -- surfaced via `errors` below, not swallowed
            errors.append(e)

    threads = [
        threading.Thread(target=_worker, args=([1.0, 0.0, 0.0],)),
        threading.Thread(target=_worker, args=([0.0, 1.0, 0.0],)),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
        assert not t.is_alive(), "a racing create_or_update_profile() call never returned"

    assert not errors, f"racing create_or_update_profile() calls raised: {errors}"

    names = [p.name for p in speaker_profiles.list_profiles()]
    assert names.count("Nikolai") == 1, (
        f"expected exactly one 'Nikolai' profile after two racing saves of "
        f"the same name, found {names.count('Nikolai')} -- see "
        f"QA finding #1 (profile-write race)"
    )


def test_profile_with_nan_and_infinity_embedding_loads_without_crashing_and_never_matches(isolated_profiles_dir):
    """Regression test for QA finding #2 (2026-09-14):
    Python's json module accepts the non-standard NaN/Infinity/-Infinity
    literals by default, so a hand-edited or corrupted profile file with a
    malformed embedding containing them loads successfully instead of
    being skipped like a genuinely unparseable file. Confirms the actual
    (safe) degrade: list_profiles() still returns it (documented as
    accepted, not fixed -- NaN/Infinity comparisons are always False in
    Python, so this profile can structurally never win a cosine-similarity
    match), and suggest_matches() neither crashes nor produces a spurious
    match because of it."""
    isolated_profiles_dir.mkdir()
    (isolated_profiles_dir / "evil.json").write_text(
        '{"name": "NaNSpeaker", "embedding": [NaN, Infinity, -Infinity, 1.0], '
        '"created": "x", "updated": "x"}',
        encoding="utf-8",
    )

    profiles = speaker_profiles.list_profiles()
    assert [p.name for p in profiles] == ["NaNSpeaker"]

    suggestions = speaker_profiles.suggest_matches({"Speaker 1": [1.0, 2.0, 3.0, 4.0]})
    assert suggestions == {}  # never spuriously matched, never raised


@pytest.mark.slow
def test_suggest_matches_with_a_large_number_of_profiles_completes_quickly(isolated_profiles_dir):
    """Adversarial scale check (QA, 2026-09-14):
    suggest_matches() is O(profiles x speakers x dimension) with plain
    stdlib math, no early exit or indexing -- confirms it degrades to
    "slow" rather than "hangs" at a profile count well beyond anything a
    real single user would accumulate (a few thousand saved voices)."""
    for i in range(2000):
        speaker_profiles.create_or_update_profile(f"Speaker-{i}", [float(i % 7), float(i % 5), 1.0])

    t0 = time.time()
    suggestions = speaker_profiles.suggest_matches({"Speaker 1": [1.0, 2.0, 1.0]})
    elapsed = time.time() - t0
    assert elapsed < 5.0, f"suggest_matches() took {elapsed:.2f}s against 2000 profiles"
    assert isinstance(suggestions, dict)


@pytest.mark.parametrize("raw_name", [
    "../../evil",
    "..\\..\\evil",
    'con',  # Windows-reserved device name
    '<>:"/\\|?*',  # every Windows-illegal filename character, none else
    "\x00\x01\x02",  # control characters only
])
def test_create_or_update_profile_with_path_traversal_or_illegal_characters_in_name(
    raw_name, isolated_profiles_dir,
):
    """Adversarial names (QA, 2026-09-14): a
    speaker name that is (or slugifies to) a path-traversal shape, a
    Windows-reserved device name, every Windows-illegal filename
    character, or pure control characters must never escape
    SPEAKER_PROFILES_DIR or crash -- _slugify()'s `[^a-z0-9]+` allowlist
    already strips everything but lowercase letters/digits, so this test
    pins that behavior down rather than trusting the allowlist by
    inspection alone."""
    profiles_dir = isolated_profiles_dir

    info = speaker_profiles.create_or_update_profile(raw_name, [1.0, 0.0])

    saved_path = os.path.join(str(profiles_dir), f"{info.id}.json")
    assert os.path.isfile(saved_path)
    assert os.path.abspath(saved_path).startswith(os.path.abspath(str(profiles_dir)))
    assert speaker_profiles.list_profiles()[0].name == raw_name.strip()
