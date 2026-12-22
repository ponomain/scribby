# coding: utf-8
"""Storage and CRUD for locally-saved voice-identity profiles
(persistent speaker identification). Voice embeddings are biometric
data, so the shape and consent model follow established guidance for
locally stored biometric identifiers -- explicit opt-in, manual
confirmation, user-visible and erasable -- not an invented privacy model.

One JSON file per profile under %APPDATA%\\Scribby\\speaker_profiles\\
<id>.json, shape {"name": ..., "embedding": [float, ...], "created": ...,
"updated": ...} -- deliberately modeled on gui_pyside/glossaries.py's
already-reviewed pattern (atomic write via tempfile.mkstemp + os.replace,
SPEAKER_PROFILES_DIR read at call time rather than captured in a default
argument so tests can monkeypatch it to a tmp_path, tolerant-skip of a
corrupt profile file in list_profiles() rather than one bad file taking
down the whole list).

create_or_update_profile()/rename_profile() additionally hold a cross-
process file lock (_ProfilesLock, a plain os.open(O_CREAT|O_EXCL) mutex
with stale-lock takeover) for their whole "check existing profile by name,
then write" sequence -- glossaries.py's/pii_patterns.py's atomic-write
pattern only protects a single write from being observed half-finished, it
does not stop two racing callers from both deciding "no existing profile"
before either writes (QA finding, fixed 2026-09-14 -- see _ProfilesLock).

There are no default profiles and, unlike glossaries.py, no `create_glossary`-style bare "New"
path from Settings -- profiles are only ever created via
create_or_update_profile(), called from task_tab.py's RenameSpeakersDialog
when the user explicitly checks "Save this voice as a profile" next to a
speaker they just renamed. This is deliberate, not an oversight: as the
strictest consent option for biometric data, a voice enters this
database only through a manual, per-speaker confirmation tied to an
actual embedding -- never automatically, and never as an empty/nameless
placeholder a user could create from this module's own management UI.

Since 2026-11-05 a profile also records a "sources" list (ProfileSource:
sidecar path, speaker key, sha256 of the saved vector -- not the vector
again), so delete_profile() can strip that voiceprint from the
<name>_speakers.json sidecar(s) the profile was saved from. See
delete_profile() for what it does NOT reach.

This module never talks to transcribe_with_speakers.py or torch/pyannote
directly -- it only ever reads the small <name>_speakers.json sidecar
file the engine optionally writes (see that module's --speaker-embeddings
flag), same module-boundary reasoning as glossaries.py/transcript_export.py
(heavy ML imports stay in venv312; venv_gui only ever sees plain
lists-of-floats already extracted by the engine subprocess).
"""
import hashlib
import json
import math
import os
import re
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QCoreApplication

SPEAKER_PROFILES_DIR = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "Scribby", "speaker_profiles")

# Profile-write race fix (QA, 2026-09-14) -- a lock file's own
# name, kept out of SPEAKER_PROFILES_DIR's "*.json" convention (a leading
# dot AND a non-".json" suffix) so list_profiles()'s `fname.endswith(".json")`
# scan never picks it up as a profile.
_LOCK_FILENAME = ".profiles.lock"
_LOCK_STALE_SECONDS = 30  # see _ProfilesLock's docstring
_LOCK_POLL_SECONDS = 0.05
_LOCK_TIMEOUT_SECONDS = 5.0

# A deliberately conservative starting point, not an empirically
# calibrated value (the 2026-09-13 spike's 0.87-0.90 same-clip,
# same-speaker, cross-extraction-method similarity is an upper bound, not
# a cross-session baseline; no real multi-session corpus exists yet to
# calibrate against). Needs future empirical tuning once one does.
DEFAULT_MATCH_THRESHOLD = 0.75


class SpeakerProfileError(Exception):
    """Validation/name-collision error raised by rename_profile() --
    callers (the Settings "Voice profiles" manager) catch this and show
    str(e) directly to the user, same convention as glossaries.GlossaryError
    (the message is already translated, context "SpeakerProfiles")."""


class ProfileExistsError(SpeakerProfileError):
    """The name is taken and the caller passed overwrite=False. Raised after
    _ProfilesLock is released, so the caller may open a dialog on it."""


@dataclass(frozen=True)
class ProfileSource:
    """Where one embedding saved into a profile came from (2026-11-05,
    voiceprint-retention fix): the absolute path of the run's
    <name>_speakers.json sidecar, the speaker key in it, and a sha256 of
    that exact vector -- never a second copy of the vector itself. Lets
    delete_profile() remove the same voiceprint from the sidecar(s) it was
    saved from, without crawling the disk."""
    path: str
    speaker: str
    sha256: str


@dataclass(frozen=True)
class ProfileInfo:
    id: str
    name: str
    embedding: List[float]
    created: str
    updated: str
    sources: Tuple[ProfileSource, ...] = ()


@dataclass(frozen=True)
class MatchSuggestion:
    name: str
    score: float


class _ProfilesLock:
    """Cross-process exclusive lock scoped to the "list existing profiles,
    decide new-vs-update, then write" sequence in create_or_update_profile()/
    rename_profile() -- QA finding (2026-09-14):
    without it, two callers (two Scribby windows/processes, or two rapid
    clicks) can each run list_profiles() and independently conclude "no
    profile named X yet" before either has written, so both create a
    separate profile file for what the user intended to be one identity.

    os.open(path, O_CREAT | O_EXCL) is the primitive: it atomically fails
    with FileExistsError if the lock file already exists, even across
    processes (unlike a threading.Lock, which only serializes within one
    process -- two separate Scribby.exe processes need a filesystem-level
    lock). A losing caller polls until the winner removes the lock file
    (release()) or, if the winner's process crashed/was force-killed while
    holding it, until the lock file is older than _LOCK_STALE_SECONDS --
    an abandoned lock must not wedge every future save shut forever, the
    same "degrade, don't hang" principle this project applies to its other
    background operations (see e.g. TranscribeWorker.stop()). Waiting is
    itself bounded by _LOCK_TIMEOUT_SECONDS; a caller that can't acquire
    the lock in time gets a clear SpeakerProfileError instead of blocking
    the GUI thread indefinitely (RenameSpeakersDialog._on_save() already
    catches SpeakerProfileError and shows it as a warning)."""

    def __init__(self, path: Optional[str] = None):
        self._path = path or os.path.join(SPEAKER_PROFILES_DIR, _LOCK_FILENAME)
        self._fd: Optional[int] = None

    def acquire(self, timeout: float = _LOCK_TIMEOUT_SECONDS) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        deadline = time.monotonic() + timeout
        while True:
            try:
                self._fd = os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return
            except FileExistsError:
                try:
                    age = time.time() - os.path.getmtime(self._path)
                    if age > _LOCK_STALE_SECONDS:
                        os.remove(self._path)  # abandoned by a crashed holder -- steal it
                        continue
                except OSError:
                    continue  # someone else already removed/replaced it -- retry immediately
                if time.monotonic() >= deadline:
                    #: Shown when saving or renaming a voice profile while another
                    #: Scribby window holds the profile lock for too long.
                    raise SpeakerProfileError(QCoreApplication.translate(
                        "SpeakerProfiles",
                        "Timed out waiting for another Scribby window to finish "
                        "saving a voice profile. Try again."
                    ))
                time.sleep(_LOCK_POLL_SECONDS)

    def release(self) -> None:
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None
        try:
            os.remove(self._path)
        except OSError:
            pass

    def __enter__(self) -> "_ProfilesLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


def _path(profile_id: str) -> str:
    return os.path.join(SPEAKER_PROFILES_DIR, f"{profile_id}.json")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _embedding_sha256(embedding: List[float]) -> str:
    """Stable fingerprint of one embedding vector, used to recognize the
    exact entry a profile was saved from inside a sidecar. Floats go
    through float() on both sides (load_embeddings() does the same) and
    json.dumps() writes the shortest repr that round-trips, so the
    sidecar's value and the value the dialog passed in hash equal."""
    canonical = json.dumps([float(x) for x in embedding], separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _sources_to_json(sources) -> List[dict]:
    return [{"path": s.path, "speaker": s.speaker, "sha256": s.sha256} for s in sources]


def _parse_sources(raw) -> Tuple[ProfileSource, ...]:
    """Tolerant: a missing/malformed "sources" (a profile saved before
    2026-11-05, or a hand-edited file) yields () or just the well-formed
    entries -- never an exception that would hide the profile."""
    if not isinstance(raw, list):
        return ()
    result = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        path, speaker, digest = entry.get("path"), entry.get("speaker"), entry.get("sha256")
        if isinstance(path, str) and isinstance(speaker, str) and isinstance(digest, str) and path and digest:
            result.append(ProfileSource(path=path, speaker=speaker, sha256=digest))
    return tuple(result)


def _write(
    profile_id: str, name: str, embedding: List[float], created: str, updated: str,
    sources: Tuple[ProfileSource, ...] = (),
) -> None:
    # Same atomic-write rationale as glossaries.py's _write()/store.py's
    # save_settings(): os.replace() over a sibling temp file, so a reader
    # (list_profiles(), or this GUI's own next call) never observes a
    # truncated/interleaved file, and a crash mid-json.dump leaves the
    # previous good file untouched.
    os.makedirs(SPEAKER_PROFILES_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        dir=SPEAKER_PROFILES_DIR, prefix=f".{profile_id}-", suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(
                {"name": name, "embedding": embedding, "created": created, "updated": updated,
                 "sources": _sources_to_json(sources)},
                f, ensure_ascii=False, indent=2,
            )
        os.replace(tmp_path, _path(profile_id))
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "profile"


def _unique_id(base_id: str) -> str:
    candidate = base_id
    n = 2
    while os.path.exists(_path(candidate)):
        candidate = f"{base_id}-{n}"
        n += 1
    return candidate


def list_profiles() -> List[ProfileInfo]:
    """Sorted by name (case-insensitive), same convention as
    glossaries.list_glossaries(). A profile file that fails to parse as
    the expected shape is skipped, not raised -- one corrupted profile
    must not make the whole "Voice profiles" list (or matching) disappear.
    Returns [] (not an error) if SPEAKER_PROFILES_DIR doesn't exist yet."""
    if not os.path.isdir(SPEAKER_PROFILES_DIR):
        return []
    result = []
    for fname in os.listdir(SPEAKER_PROFILES_DIR):
        if not fname.endswith(".json"):
            continue
        profile_id = fname[:-len(".json")]
        try:
            with open(os.path.join(SPEAKER_PROFILES_DIR, fname), "r", encoding="utf-8") as f:
                data = json.load(f)
            name = data["name"]
            embedding = data["embedding"]
            created = data.get("created", "")
            updated = data.get("updated", created)
            if not isinstance(name, str) or not isinstance(embedding, list):
                raise TypeError(f"{fname!r} has a non-string name or non-list embedding")
            embedding = [float(x) for x in embedding]
            sources = _parse_sources(data.get("sources"))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        result.append(ProfileInfo(
            id=profile_id, name=name, embedding=embedding, created=created, updated=updated,
            sources=sources))
    result.sort(key=lambda info: info.name.lower())
    return result


def find_profile(name: str) -> Optional[ProfileInfo]:
    """The profile that saving under `name` would replace, or None."""
    key = name.strip().lower()
    return next((info for info in list_profiles() if info.name.lower() == key), None)


def create_or_update_profile(
    name: str, embedding: List[float],
    source_path: Optional[str] = None, source_speaker: Optional[str] = None,
    overwrite: bool = True,
) -> ProfileInfo:
    """Creates a new profile, or -- if a profile with this name (case-
    insensitive) already exists -- overwrites its embedding with this one
    and bumps `updated` (with overwrite=False: raises ProfileExistsError and
    writes nothing). Deliberate simplification: a profile stores the single most
    recently confirmed embedding, not a running average across multiple
    confirmed samples -- a possible future accuracy improvement, not
    implemented here.

    The existing-name check and the write it decides between happen under
    _ProfilesLock --
    without it this is a classic TOCTOU: two racing callers can each see
    "no profile named X yet" and both create one, leaving two files for
    what was meant to be a single identity. With the lock held for the
    whole check-then-write sequence, a second racing caller's own
    list_profiles() call only runs after the first caller's write has
    already become visible (release() happens after _write() returns), so
    it correctly takes the update branch instead of creating a duplicate.

    `source_path`/`source_speaker` (2026-11-05, voiceprint-retention
    fix): the run's <name>_speakers.json sidecar and the speaker key the
    embedding was read from. Recorded as a ProfileSource and accumulated
    across updates (an update replaces the profile's embedding, but the
    earlier vector still sits in its own sidecar), so delete_profile() can
    strip every copy Scribby itself saved this profile from."""
    name = name.strip()
    if not name:
        #: Voice profile save/rename: the name field is empty.
        raise SpeakerProfileError(QCoreApplication.translate("SpeakerProfiles", "Name can't be empty."))
    embedding = [float(x) for x in embedding]
    new_source = None
    if source_path:
        new_source = ProfileSource(
            path=os.path.abspath(source_path), speaker=str(source_speaker or ""),
            sha256=_embedding_sha256(embedding))
    with _ProfilesLock():
        existing = find_profile(name)
        if existing is not None and not overwrite:
            raise ProfileExistsError(QCoreApplication.translate(
                "SpeakerProfiles", 'A profile named "{name}" already exists.').format(name=name))
        now = _now_iso()
        sources = tuple(existing.sources) if existing is not None else ()
        if new_source is not None and not any(
                s.path == new_source.path and s.sha256 == new_source.sha256 for s in sources):
            sources = sources + (new_source,)
        if existing is not None:
            _write(existing.id, name, embedding, existing.created, now, sources)
            return ProfileInfo(
                id=existing.id, name=name, embedding=embedding, created=existing.created, updated=now,
                sources=sources)
        profile_id = _unique_id(_slugify(name))
        _write(profile_id, name, embedding, now, now, sources)
        return ProfileInfo(
            id=profile_id, name=name, embedding=embedding, created=now, updated=now, sources=sources)


def rename_profile(profile_id: str, new_name: str) -> ProfileInfo:
    """Same _ProfilesLock coverage as create_or_update_profile() above, for
    the same TOCTOU reason: the collision check against every other
    profile's name must not be able to race against a concurrent rename/
    create landing on the same name in between the check and this write."""
    new_name = new_name.strip()
    if not new_name:
        #: Voice profile save/rename: the name field is empty.
        raise SpeakerProfileError(QCoreApplication.translate("SpeakerProfiles", "Name can't be empty."))
    with _ProfilesLock():
        existing = next((info for info in list_profiles() if info.id == profile_id), None)
        if existing is None:
            #: Renaming a voice profile that was deleted meanwhile (e.g. in another
            #: Scribby window). {profile_id} is the profile's file id.
            raise SpeakerProfileError(QCoreApplication.translate(
                "SpeakerProfiles", 'Profile "{profile_id}" no longer exists.').format(profile_id=profile_id))
        collision = next(
            (info for info in list_profiles()
             if info.id != profile_id and info.name.lower() == new_name.lower()), None)
        if collision is not None:
            #: Renaming a voice profile. {name} is the new name the user typed.
            raise SpeakerProfileError(QCoreApplication.translate(
                "SpeakerProfiles", 'A profile named "{name}" already exists.').format(name=new_name))
        now = _now_iso()
        _write(profile_id, new_name, existing.embedding, existing.created, now, existing.sources)
        return ProfileInfo(
            id=profile_id, name=new_name, embedding=existing.embedding, created=existing.created, updated=now,
            sources=existing.sources)


_SIDECAR_SUFFIX = "_speakers.json"


def _strip_from_sidecar(source: ProfileSource) -> bool:
    """Removes every entry whose vector hashes to `source.sha256` from the
    sidecar at `source.path`. Returns True if the file is now free of that
    voiceprint (stripped, never there, or the file no longer exists),
    False if it could not be checked/rewritten (unreadable, locked, or
    refused by the guards below).

    Guards, since the path comes from a profile file a user could
    hand-edit: only a regular, non-symlink file named *_speakers.json is
    touched, its top level must be a JSON object, and only matching keys
    are removed -- the rest is written back as-is (atomic mkstemp +
    os.replace in the same folder, same as _write()). Matching is by
    vector hash, not by speaker key: a later run of the same recording
    overwrites the sidecar, and its "Speaker 1" may be someone else."""
    path = source.path
    if not os.path.basename(path).lower().endswith(_SIDECAR_SUFFIX):
        return False
    if not os.path.lexists(path):
        return True
    if os.path.islink(path) or not os.path.isfile(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    keep = {}
    removed = False
    for key, value in data.items():
        try:
            matches = isinstance(value, list) and _embedding_sha256(value) == source.sha256
        except (TypeError, ValueError):
            matches = False
        if matches:
            removed = True
        else:
            keep[key] = value
    if not removed:
        return True
    try:
        fd, tmp_path = tempfile.mkstemp(
            dir=os.path.dirname(path), prefix=".speakers-", suffix=".json.tmp")
    except OSError:
        return False
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(keep, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except OSError:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        return False
    return True


def _read_sources(profile_id: str) -> Tuple[ProfileSource, ...]:
    try:
        with open(_path(profile_id), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return ()
    return _parse_sources(data.get("sources")) if isinstance(data, dict) else ()


def delete_profile(profile_id: str) -> List[str]:
    """Real, irreversible deletion (os.remove) -- for biometric data,
    deletion must actually erase: it should default to irreversible, not a
    soft "deleted=true" flag. Same
    best-effort-on-missing-file convention as glossaries.delete_glossary().

    2026-11-05 (voiceprint-retention fix): before removing the
    profile file, also strips this profile's voiceprint from every
    <name>_speakers.json sidecar it was saved from (its recorded
    ProfileSource list). Sidecars first, profile file last: if anything
    fails in between, the profile and its source list survive and a second
    Delete retries. A sidecar that can't be cleaned does not block deleting
    the profile. Returns the sidecar paths that could NOT be cleaned
    (empty = every copy Scribby knows of is gone).

    Limits, by design: profiles saved before 2026-11-05 have no source
    list, so only the profile file goes; sidecars that never fed this
    profile (other recordings of the same person) are not touched --
    Scribby keeps no index of them and does not crawl the disk."""
    failed = []
    for source in _read_sources(profile_id):
        if not _strip_from_sidecar(source):
            failed.append(source.path)
    try:
        os.remove(_path(profile_id))
    except FileNotFoundError:
        pass
    return failed


# ---------------------------------------------------------------- matching

def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Plain-stdlib cosine similarity -- no numpy dependency in venv_gui
    for this one function. Returns
    0.0 for a zero-length vector on either side (rather than raising
    ZeroDivisionError) since that can only happen for a malformed/corrupt
    stored profile, and "no similarity" is the correct degrade, not a
    crash of the whole suggestion flow."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def suggest_matches(
    embeddings: Dict[str, List[float]],
    threshold: float = DEFAULT_MATCH_THRESHOLD,
) -> Dict[str, MatchSuggestion]:
    """For each raw speaker key in `embeddings` (typically "Speaker 1",
    "Speaker 2", ... as loaded from a run's <name>_speakers.json sidecar),
    finds the stored profile with the highest cosine similarity and
    includes it in the result only if that similarity is >= threshold.
    A speaker with no profile meeting the threshold is simply absent from
    the result -- callers must treat "no suggestion" as the normal case,
    not an error."""
    profiles = list_profiles()
    if not profiles:
        return {}
    result = {}
    for speaker, vector in embeddings.items():
        best_profile = None
        best_score = -1.0
        for profile in profiles:
            score = cosine_similarity(vector, profile.embedding)
            if score > best_score:
                best_score = score
                best_profile = profile
        if best_profile is not None and best_score >= threshold:
            result[speaker] = MatchSuggestion(name=best_profile.name, score=best_score)
    return result


def load_embeddings(speakers_json_path: Optional[str]) -> Dict[str, List[float]]:
    """Reads a run's optional <name>_speakers.json sidecar file (only
    written by the engine when --speaker-embeddings was passed -- see
    transcribe_with_speakers.py). Returns {} for a missing/unreadable/
    malformed file, same tolerant-empty convention as the rest of this
    module and glossaries.get_glossary_text() -- an absent or disabled
    feature must never surface as an exception to the caller."""
    if not speakers_json_path or not os.path.isfile(speakers_json_path):
        return {}
    try:
        with open(speakers_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {}
        return {
            k: [float(x) for x in v]
            for k, v in data.items()
            if isinstance(k, str) and isinstance(v, list)
        }
    except (OSError, ValueError, TypeError):
        return {}
