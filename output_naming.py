"""Shared output-folder naming for the engine and the GUI.

transcribe_with_speakers.py creates a per-recording subfolder under
--output-dir named after the input's base name, and the GUI
(gui_pyside/task_tab.py, `_expected_output_paths`) predicts that same path
to open/show the result. Both MUST go through `output_folder_name()` so they
never disagree about which folder the transcript is in.

Kept as a dependency-free module (stdlib only) because the GUI runs in its
own venv and cannot import the engine module (torch, pyannote, ...).
"""

# Used when stripping leaves nothing (e.g. an input named ". .wav").
EMPTY_FOLDER_NAME = "unnamed"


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
