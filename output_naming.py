"""Shared result naming for the engine and the GUI.

transcribe_with_speakers.py picks the name a run's results get, and the GUI
(gui_pyside/task_tab.py) needs the same answer before a run starts. Both MUST
go through `resolve_output_name()` and `output_folder()` so they never
disagree about which files belong to a recording.

Kept as a dependency-free module (stdlib only) because the GUI runs in its
own venv and cannot import the engine module (torch, pyannote, ...).
"""

import hashlib
import itertools
import json
import os
import re

# Used when stripping leaves nothing (e.g. an input named ". .wav").
EMPTY_FOLDER_NAME = "unnamed"

SOURCE_MARK_SUFFIX = "_source.json"
# Every file that makes a name taken: the engine's outputs, the GUI's exports
# and summary, and the mark itself (an unreadable one still counts).
RESULT_SUFFIXES = (
    "_transcript_speakers.txt",
    "_transcript_speakers.srt",
    "_transcript_speakers.vtt",
    "_transcript_speakers.docx",
    "_transcript_speakers.pdf",
    "_transcript_speakers.redacted.txt",
    "_result.json",
    "_speakers.json",
    ".summary.txt",
    SOURCE_MARK_SUFFIX,
)
_FINGERPRINT_CHUNK_BYTES = 1024 * 1024
# A real mark is about 130 bytes. The output folder may be shared, and a huge
# planted one would hang the GUI or fail the save with MemoryError.
_SOURCE_MARK_MAX_BYTES = 4096


def output_folder_name(base_name: str) -> str:
    """Return `base_name` as a safe single folder-name component.

    Windows silently drops trailing dots and spaces from a created folder
    name, so `os.makedirs("out/.. ")` creates (or resolves to) a different
    folder than the `"out/.. /file.txt"` path later written to, and the write
    fails with ENOENT after the whole transcription already ran. Stripping
    them here makes the folder we name the folder that exists on disk.

    Only trailing dots/spaces are removed (leading ones are legal on
    Windows). A name that becomes empty -- which also covers "." and ".." --
    falls back to EMPTY_FOLDER_NAME, so the subfolder can never resolve to
    --output-dir itself or its parent. Applied on every OS so the folder
    name for a given input is the same everywhere.
    """
    name = base_name.rstrip(". ")
    return name or EMPTY_FOLDER_NAME


def base_output_name(source_path: str, translate: bool) -> str:
    """The name results get when nothing else has taken it."""
    stem = os.path.splitext(os.path.basename(source_path))[0]
    return stem + "_en" if translate else stem


def output_folder(source_path: str, output_dir: str | None, name: str) -> str:
    """The folder results called `name` go to: a subfolder of `output_dir`,
    or the source's own folder when there is no `output_dir`."""
    if output_dir:
        return os.path.join(output_dir, output_folder_name(name))
    return os.path.dirname(source_path)


def source_fingerprint(source_path: str) -> dict | None:
    """Size, modification time and a hash of the first, middle and last chunk,
    so a long video is not read whole. The time catches a same-size edit
    between the chunks. None if the file can't be read."""
    digest = hashlib.sha256()
    try:
        with open(source_path, "rb") as source:
            # Whole seconds: copies to other file systems round the fraction.
            mtime = int(os.fstat(source.fileno()).st_mtime)
            size = source.seek(0, os.SEEK_END)
            last = max(0, size - _FINGERPRINT_CHUNK_BYTES)
            for offset in (0, last // 2, last):
                source.seek(offset)
                digest.update(source.read(_FINGERPRINT_CHUNK_BYTES))
    except OSError:
        return None
    return {"size": size, "mtime": mtime, "sha256": digest.hexdigest()}


def _read_source_mark(folder, name):
    try:
        with open(os.path.join(folder, name + SOURCE_MARK_SUFFIX), "rb") as mark:
            data = mark.read(_SOURCE_MARK_MAX_BYTES + 1)
        return json.loads(data) if len(data) <= _SOURCE_MARK_MAX_BYTES else None
    except (OSError, ValueError, RecursionError):
        return None


def find_unwritable(paths) -> tuple[str, OSError] | None:
    """The first existing file of `paths` that can't be opened for writing
    (open in another program, read-only), with the error. Changes no file."""
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r+b"):
                    pass
            except OSError as e:
                return path, e
    return None


def write_source_mark(folder: str, name: str, fingerprint: dict | None) -> None:
    """Marks `name` (as returned by resolve_output_name) as this source's. An
    existing mark is already the right one, and rewriting it could leave it
    truncated."""
    path = os.path.join(folder, name + SOURCE_MARK_SUFFIX)
    if not os.path.lexists(path):
        with open(path, "w", encoding="utf-8") as mark:
            json.dump(fingerprint, mark)


def resolve_output_name(source_path: str, output_dir: str | None, translate: bool, get_fingerprint) -> str:
    """The name this source's results go under: the one that already carries
    its mark, else the first free of `name`, `name (2)`, `name (3)`, ...

    `get_fingerprint` is called at most once, and only if a mark has to be
    compared, so the GUI doesn't read the source without need."""
    base = base_output_name(source_path, translate)

    # Listed rather than counted up from 1: the user may have deleted a lower
    # number since this source got its own.
    try:
        entries = os.listdir(output_dir or os.path.dirname(source_path) or os.curdir)
    except OSError:
        entries = []
    pattern = re.compile(re.escape(base) + r" \(([0-9]+)\)", re.IGNORECASE)
    numbers = {1} | {int(match[1]) for match in map(pattern.match, entries) if match}
    fingerprint = None
    for number in sorted(numbers):
        name = _numbered(base, number)
        mark = _read_source_mark(output_folder(source_path, output_dir, name), name)
        if mark is None:
            continue
        fingerprint = fingerprint or get_fingerprint()
        if fingerprint is None:
            break
        if mark == fingerprint:
            return name
    return free_output_name(source_path, output_dir, translate)


def _numbered(base, number):
    return base if number == 1 else f"{base} ({number})"


def free_output_name(source_path: str, output_dir: str | None, translate: bool) -> str:
    """The first of `name`, `name (2)`, ... with no results at all, not even
    this source's own."""
    base = base_output_name(source_path, translate)
    for number in itertools.count(1):
        name = _numbered(base, number)
        folder = output_folder(source_path, output_dir, name)
        if not any(os.path.lexists(os.path.join(folder, name + suffix)) for suffix in RESULT_SUFFIXES):
            return name
