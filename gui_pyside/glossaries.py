# coding: utf-8
"""Storage and CRUD for user-managed terminology presets -- one JSON
file per preset under
%APPDATA%\\Scribby\\glossaries\\<id>.json, shape {"name": ..., "text": ...}.

This module owns the *only* copy of terminology-preset text in the
project. transcribe_with_speakers.py (venv312, subprocess) never reads
this storage -- gui_pyside/task_tab.py resolves the text here and passes
it through the engine's existing free-text `--prompt <text>` flag instead.
summarize.py (venv_gui, in-process) no longer looks presets up by id
either -- it takes the already-resolved `glossary_text` string directly.
This closes the "two hardcoded dicts kept in sync by hand" duplication
that used to exist between transcribe_with_speakers.py's PROMPT_PRESETS
and summarize.py's _GLOSSARY_PRESETS.

GLOSSARIES_DIR is a module-level global, read at call time (not captured
in a default argument) -- exactly like gui_pyside/store.py's
SETTINGS_DIR -- so tests can point it at a tmp_path via
monkeypatch.setattr(glossaries, "GLOSSARIES_DIR", ...) without touching
the real user profile.
"""
import json
import os
import re
import tempfile
from dataclasses import dataclass
from typing import List, Optional

from PySide6.QtCore import QCoreApplication

GLOSSARIES_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Scribby", "glossaries")

# Ported verbatim from transcribe_with_speakers.py's PROMPT_PRESETS /
# summarize.py's _GLOSSARY_PRESETS at the moment this module replaced
# both -- used only to seed the two default preset files the very first
# time GLOSSARIES_DIR doesn't exist yet (see _seed_defaults_if_missing()).
# After seeding, these are ordinary user-editable/deletable presets like
# any other -- nothing here protects the ids "android"/"java" specially.
_DEFAULT_PRESETS = [
    ("android", "Android", (
        "Technical conversation of an Android developer. Terms: Kotlin, Java, "
        "Jetpack Compose, Coroutines, Flow, StateFlow, LiveData, ViewModel, "
        "Activity, Fragment, Lifecycle, Room, Retrofit, OkHttp, Dagger, Hilt, "
        "Koin, Gradle, Multiplatform, KMP, Clean Architecture, MVVM, MVI, "
        "RecyclerView, Espresso, JUnit, Mockito, Proguard, ANR, Play Console."
    )),
    ("java", "Java", (
        "Technical conversation of a Java developer. Terms: Spring Boot, "
        "Hibernate, Kafka, Docker, Kubernetes, microservices, heap, "
        "garbage collector, multithreading, concurrency, REST API, "
        "SQL, JVM, Maven, Gradle, JUnit, CI/CD."
    )),
]


class GlossaryError(Exception):
    """Validation or name-collision error raised by create_glossary()/
    update_glossary() -- callers (GlossaryEditDialog) catch this and show
    str(e) directly to the user. The message is already in the UI language
    (QCoreApplication.translate, context "Glossaries"), English source."""


@dataclass(frozen=True)
class GlossaryInfo:
    id: str
    name: str
    text: str


def _seed_defaults_if_missing():
    if os.path.isdir(GLOSSARIES_DIR):
        return
    os.makedirs(GLOSSARIES_DIR, exist_ok=True)
    for preset_id, name, text in _DEFAULT_PRESETS:
        _write(preset_id, name, text)


def _path(preset_id: str) -> str:
    return os.path.join(GLOSSARIES_DIR, f"{preset_id}.json")


def _write(preset_id: str, name: str, text: str) -> None:
    # Write to a sibling temp file and os.replace() it over the real path
    # instead of truncating in place -- same rationale/pattern as
    # store.py's save_settings(): a plain `open(path, "w")` is visible to
    # any other reader (list_glossaries()/get_glossary_text() called from
    # a second copy of this GUI, or this GUI's own next call) the instant
    # it truncates, so a crash mid-json.dump leaves a truncated/unparseable
    # file on disk. os.replace() is an atomic rename on both Windows and
    # POSIX: a reader always sees either the fully-old or fully-new file.
    os.makedirs(GLOSSARIES_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        dir=GLOSSARIES_DIR, prefix=f".{preset_id}-", suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"name": name, "text": text}, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, _path(preset_id))
    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "preset"


def _unique_id(base_id: str) -> str:
    candidate = base_id
    n = 2
    while os.path.exists(_path(candidate)):
        candidate = f"{base_id}-{n}"
        n += 1
    return candidate


def list_glossaries() -> List[GlossaryInfo]:
    """Scans GLOSSARIES_DIR (seeding the two built-in defaults first if the
    directory doesn't exist yet), sorted by name (case-insensitive). A file
    that fails to parse as the expected {"name", "text"} JSON shape is
    skipped rather than raising -- one corrupted preset must not make every
    other preset disappear from the GUI (same tolerance
    store.load_settings() already applies to a corrupted settings.json)."""
    _seed_defaults_if_missing()
    result = []
    for fname in os.listdir(GLOSSARIES_DIR):
        if not fname.endswith(".json"):
            continue
        preset_id = fname[:-len(".json")]
        try:
            with open(os.path.join(GLOSSARIES_DIR, fname), "r", encoding="utf-8") as f:
                data = json.load(f)
            name = data["name"]
            text = data["text"]
            if not isinstance(name, str) or not isinstance(text, str):
                # Syntactically valid JSON with a wrong-typed "name"/"text"
                # (e.g. {"name": 42, ...}) would otherwise reach the
                # .sort() below and blow up on info.name.lower() -- treat
                # it as malformed, same bucket as invalid JSON/missing keys.
                raise TypeError(f"{fname!r} has a non-string name/text")
        except (OSError, ValueError, KeyError, TypeError):
            continue
        result.append(GlossaryInfo(id=preset_id, name=name, text=text))
    result.sort(key=lambda info: info.name.lower())
    return result


def get_glossary_text(preset_id: Optional[str]) -> Optional[str]:
    """None for None/""/"none"/an id that no longer resolves to a file --
    callers never need a separate "is there a glossary" branch beyond a
    truthiness check on the return value. Seeds the built-in defaults if
    GLOSSARIES_DIR doesn't exist yet, same as list_glossaries() -- a caller
    (e.g. task_tab.py's _build_args()) may call this directly, without ever
    calling list_glossaries() first, e.g. with an older settings.json whose
    prompt_preset is "android" (the default before 2026-11-12; it is "none"
    now)."""
    if not preset_id or preset_id == "none":
        return None
    _seed_defaults_if_missing()
    path = _path(preset_id)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        text = data["text"]
        if not isinstance(text, str):
            raise TypeError(f"{preset_id!r} has a non-string text")
        return text
    except (OSError, ValueError, KeyError, TypeError):
        return None


def create_glossary(name: str, text: str) -> GlossaryInfo:
    name = name.strip()
    text = text.strip()
    if not name or not text:
        #: Shown in the terminology-preset edit dialog when Save is pressed with
        #: an empty name or an empty terms box.
        raise GlossaryError(QCoreApplication.translate("Glossaries", "Name and terms can't be empty."))
    existing_names = {info.name.lower() for info in list_glossaries()}
    if name.lower() in existing_names:
        #: Terminology-preset edit dialog. {name} is the preset name the user typed.
        raise GlossaryError(QCoreApplication.translate(
            "Glossaries", 'A preset named "{name}" already exists.').format(name=name))
    preset_id = _unique_id(_slugify(name))
    _write(preset_id, name, text)
    return GlossaryInfo(id=preset_id, name=name, text=text)


def update_glossary(preset_id: str, name: str, text: str) -> GlossaryInfo:
    name = name.strip()
    text = text.strip()
    if not name or not text:
        #: Shown in the terminology-preset edit dialog when Save is pressed with
        #: an empty name or an empty terms box.
        raise GlossaryError(QCoreApplication.translate("Glossaries", "Name and terms can't be empty."))
    if not os.path.isfile(_path(preset_id)):
        #: Terminology-preset edit dialog: the preset was deleted (e.g. in another
        #: Scribby window) while it was being edited. {preset_id} is its file id.
        raise GlossaryError(QCoreApplication.translate(
            "Glossaries", 'Preset "{preset_id}" no longer exists.').format(preset_id=preset_id))
    existing_names = {info.name.lower() for info in list_glossaries() if info.id != preset_id}
    if name.lower() in existing_names:
        #: Terminology-preset edit dialog. {name} is the preset name the user typed.
        raise GlossaryError(QCoreApplication.translate(
            "Glossaries", 'A preset named "{name}" already exists.').format(name=name))
    _write(preset_id, name, text)
    return GlossaryInfo(id=preset_id, name=name, text=text)


def delete_glossary(preset_id: str) -> None:
    try:
        os.remove(_path(preset_id))
    except FileNotFoundError:
        pass
