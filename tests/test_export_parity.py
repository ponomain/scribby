# coding: utf-8
"""Regression guard for renaming speakers in the GUI against the (a)/(b)
architecture decision documented in
gui_pyside/transcript_export.py's module docstring: that module
duplicates transcribe_with_speakers.py's format_timestamp/
format_timestamp_vtt/export_txt/export_srt/export_vtt line-for-line rather
than importing them (cross-venv import is impossible -- see that
docstring). This test is the only thing standing between that duplication
staying in sync and silently drifting apart the next time either copy is
edited.

Runs under venv312 (the `engine` fixture needs the real
transcribe_with_speakers module, which only that venv can import) but
gui_pyside/transcript_export.py itself has zero engine dependencies
(stdlib `json`/`os` only) -- it's added to sys.path here purely so this one
test file can import it for comparison; gui_pyside's own test suite
(venv_gui) never needs to reach into transcribe_with_speakers.py at all.
"""
import os
import sys

import pytest

GUI_PYSIDE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui_pyside")
if GUI_PYSIDE_DIR not in sys.path:
    sys.path.insert(0, GUI_PYSIDE_DIR)

import transcript_export  # noqa: E402  (path setup must happen first)

RESULTS = [
    {"start": 0.0, "end": 1.5, "speaker": "Speaker 1", "text": "Hello there, how are you?", "words": []},
    {"start": 1.5, "end": 3.75, "speaker": "Speaker 2", "text": "I am doing fine, thanks.", "words": []},
    {"start": 3.75, "end": 4.0, "speaker": "Unknown", "text": "(unintelligible)", "words": []},
]

DATASETS = {
    "plain": RESULTS,
    "empty": [],
    # The case speaker renaming exists for: exporters re-run on renamed labels.
    "renamed": transcript_export.apply_speaker_renames(RESULTS, {"Speaker 1": "Nikolai"}),
    # Single-speaker / not-diarized runs store an empty speaker: no "<speaker>: " prefix.
    "unlabelled": [{**entry, "speaker": ""} for entry in RESULTS],
}


@pytest.mark.parametrize("name", ["format_timestamp", "format_timestamp_vtt"])
def test_timestamp_formatters_match(engine, name):
    for seconds in (0.0, 1.234, 59.999, 3600.5, 7325.001):
        assert getattr(transcript_export, name)(seconds) == getattr(engine, name)(seconds)


@pytest.mark.parametrize("dataset", list(DATASETS))
@pytest.mark.parametrize("name", ["export_txt", "export_srt", "export_vtt"])
def test_exporters_produce_byte_identical_output(engine, tmp_path, name, dataset):
    ext = name.split("_")[-1]
    engine_path = tmp_path / f"engine_out.{ext}"
    gui_path = tmp_path / f"gui_out.{ext}"
    getattr(engine, name)(DATASETS[dataset], str(engine_path))
    getattr(transcript_export, name)(DATASETS[dataset], str(gui_path))
    gui_bytes = gui_path.read_bytes()
    assert engine_path.read_bytes() == gui_bytes, (
        f"{name}: gui_pyside/transcript_export.py has drifted from "
        f"transcribe_with_speakers.py's own exporter -- update the duplicated copy to match.")
    if dataset == "renamed":
        assert b"Nikolai" in gui_bytes
    if dataset == "unlabelled":
        assert b": " not in gui_bytes.replace(b" --> ", b"")
