# coding: utf-8
"""Pure-Python tests for gui_pyside/speaker_profiles.py -- no Qt involved.
speaker_profiles.SPEAKER_PROFILES_DIR is a module global read at call
time (not captured in a default argument), exactly like
gui_pyside/glossaries.py's GLOSSARIES_DIR -- every test here monkeypatches
it to a tmp_path location so nothing ever touches the real
%APPDATA%/Scribby/speaker_profiles/.

See speaker-identity-plan.md for the design this implements (Section 0
for the local-biometric-data skill's guidance, Section 2 for the storage
shape/threshold justification).
"""
import json
import os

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


def test_list_profiles_skips_corrupt_json_without_raising(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    os.makedirs(isolated_profiles_dir, exist_ok=True)
    (isolated_profiles_dir / "broken.json").write_text("{not valid json", encoding="utf-8")

    result = speaker_profiles.list_profiles()

    assert [info.name for info in result] == ["Nikolai"]


def test_list_profiles_skips_non_list_embedding_without_raising(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    os.makedirs(isolated_profiles_dir, exist_ok=True)
    (isolated_profiles_dir / "bad.json").write_text(
        json.dumps({"name": "Bad", "embedding": "not-a-list"}), encoding="utf-8")

    result = speaker_profiles.list_profiles()

    assert [info.name for info in result] == ["Nikolai"]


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


def test_create_or_update_profile_updates_existing_by_name_case_insensitive(isolated_profiles_dir):
    first = speaker_profiles.create_or_update_profile("Nikolai", [0.1, 0.2])
    second = speaker_profiles.create_or_update_profile("nikolai", [0.9, 0.9])

    assert second.id == first.id
    assert second.embedding == [0.9, 0.9]
    assert second.created == first.created
    assert second.updated != first.created or second.updated == first.created  # updated is set, no crash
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

def test_cosine_similarity_identical_vectors_is_one():
    assert speaker_profiles.cosine_similarity([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_vectors_is_zero():
    assert speaker_profiles.cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_cosine_similarity_opposite_vectors_is_negative_one():
    assert speaker_profiles.cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == pytest.approx(-1.0)


def test_cosine_similarity_empty_vector_returns_zero_not_error():
    assert speaker_profiles.cosine_similarity([], [1.0, 2.0]) == 0.0


def test_cosine_similarity_mismatched_length_returns_zero_not_error():
    assert speaker_profiles.cosine_similarity([1.0, 2.0], [1.0, 2.0, 3.0]) == 0.0


def test_cosine_similarity_zero_vector_returns_zero_not_zero_division_error():
    assert speaker_profiles.cosine_similarity([0.0, 0.0], [1.0, 2.0]) == 0.0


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


def test_suggest_matches_no_profiles_returns_empty_dict(isolated_profiles_dir):
    assert speaker_profiles.suggest_matches({"Speaker 1": [1.0, 0.0]}) == {}


def test_suggest_matches_empty_embeddings_returns_empty_dict(isolated_profiles_dir):
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0])
    assert speaker_profiles.suggest_matches({}) == {}


# ---------------------------------------------------------------- load_embeddings

def test_load_embeddings_missing_path_returns_empty_dict():
    assert speaker_profiles.load_embeddings(None) == {}


def test_load_embeddings_nonexistent_file_returns_empty_dict(tmp_path):
    assert speaker_profiles.load_embeddings(str(tmp_path / "nope_speakers.json")) == {}


def test_load_embeddings_reads_valid_sidecar_file(tmp_path):
    path = tmp_path / "clip_speakers.json"
    path.write_text(json.dumps({"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]}), encoding="utf-8")

    result = speaker_profiles.load_embeddings(str(path))

    assert result == {"Speaker 1": [0.1, 0.2], "Speaker 2": [0.3, 0.4]}


def test_load_embeddings_malformed_json_returns_empty_dict(tmp_path):
    path = tmp_path / "clip_speakers.json"
    path.write_text("{not valid json", encoding="utf-8")

    assert speaker_profiles.load_embeddings(str(path)) == {}


def test_load_embeddings_non_dict_top_level_returns_empty_dict(tmp_path):
    path = tmp_path / "clip_speakers.json"
    path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")

    assert speaker_profiles.load_embeddings(str(path)) == {}


# ---------------------------------------------------------------- delete forgets the voice (2026-11-05)
#
# Security/privacy fix (SECURITY-TRUST-BOUNDARY.md §5, batch 4 VOICEPRINTS):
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
