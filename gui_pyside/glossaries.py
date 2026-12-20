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
No presets ship with the app: a new installation has an empty list, and
GLOSSARIES_DIR is created by the first save. Existing preset files are
the user's data and are never deleted except through delete_glossary().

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
    """Scans GLOSSARIES_DIR, sorted by name (case-insensitive); [] if the
    directory doesn't exist yet. A file
    that fails to parse as the expected {"name", "text"} JSON shape is
    skipped rather than raising -- one corrupted preset must not make every
    other preset disappear from the GUI (same tolerance
    store.load_settings() already applies to a corrupted settings.json)."""
    try:
        fnames = os.listdir(GLOSSARIES_DIR)
    except FileNotFoundError:
        return []
    result = []
    for fname in fnames:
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
    truthiness check on the return value. An older settings.json may still
    name a preset id whose file is gone (e.g. "android", once shipped as a
    built-in preset); that resolves to None, i.e. no hint."""
    if not preset_id or preset_id == "none":
        return None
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


# faster-whisper keeps only the last max_length // 2 - 1 = 223 prompt tokens.
WHISPER_PROMPT_TOKEN_LIMIT = 223


def count_terms(text: str) -> int:
    return sum(1 for part in re.split(r"[,;\n]", text) if part.strip())


def estimate_whisper_tokens(text: str) -> int:
    """Character-based estimate: venv_gui has no Whisper tokenizer. Calibrated
    on large-v3's tokenizer (2026-12-20): ~2.9 chars/token for Latin terms,
    ~2.1 for Cyrillic; non-ASCII is weighted at 2.0 so the estimate errs high."""
    ascii_chars = sum(1 for c in text if c < "\x80")
    return round(ascii_chars / 2.8 + (len(text) - ascii_chars) / 2.0)


def delete_glossary(preset_id: str) -> None:
    try:
        os.remove(_path(preset_id))
    except FileNotFoundError:
        pass
