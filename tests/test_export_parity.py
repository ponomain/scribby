# coding: utf-8
"""Regression guard for feature-roadmap.md Phase A #4 (rename speakers in
the GUI) against the (a)/(b) architecture decision documented in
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

GUI_PYSIDE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui_pyside")
if GUI_PYSIDE_DIR not in sys.path:
    sys.path.insert(0, GUI_PYSIDE_DIR)

import transcript_export  # noqa: E402  (path setup must happen first)

RESULTS = [
    {"start": 0.0, "end": 1.5, "speaker": "Speaker 1", "text": "Hello there, how are you?", "words": []},
    {"start": 1.5, "end": 3.75, "speaker": "Speaker 2", "text": "I am doing fine, thanks.", "words": []},
    {"start": 3.75, "end": 4.0, "speaker": "Unknown", "text": "(unintelligible)", "words": []},
]

EXPORTER_NAMES = ["export_txt", "export_srt", "export_vtt"]


def test_format_timestamp_matches(engine):
    for seconds in (0.0, 1.234, 59.999, 3600.5, 7325.001):
        assert transcript_export.format_timestamp(seconds) == engine.format_timestamp(seconds)


def test_format_timestamp_vtt_matches(engine):
    for seconds in (0.0, 1.234, 59.999, 3600.5, 7325.001):
        assert transcript_export.format_timestamp_vtt(seconds) == engine.format_timestamp_vtt(seconds)


def test_exporters_produce_byte_identical_output(engine, tmp_path):
    for name in EXPORTER_NAMES:
        engine_fn = getattr(engine, name)
        gui_fn = getattr(transcript_export, name)
        ext = name.split("_")[-1]
        engine_path = tmp_path / f"engine_out.{ext}"
        gui_path = tmp_path / f"gui_out.{ext}"
        engine_fn(RESULTS, str(engine_path))
        gui_fn(RESULTS, str(gui_path))
        assert engine_path.read_bytes() == gui_path.read_bytes(), (
            f"{name}: gui_pyside/transcript_export.py has drifted from "
            f"transcribe_with_speakers.py's own exporter -- update the "
            f"duplicated copy to match (see both modules' cross-referencing "
            f"comments)."
        )


def test_exporters_produce_byte_identical_output_on_empty_results(engine, tmp_path):
    for name in EXPORTER_NAMES:
        engine_fn = getattr(engine, name)
        gui_fn = getattr(transcript_export, name)
        ext = name.split("_")[-1]
        engine_path = tmp_path / f"engine_empty.{ext}"
        gui_path = tmp_path / f"gui_empty.{ext}"
        engine_fn([], str(engine_path))
        gui_fn([], str(gui_path))
        assert engine_path.read_bytes() == gui_path.read_bytes()


def test_exporters_produce_byte_identical_output_after_a_rename(engine, tmp_path):
    """The realistic case this feature exists for: exporters called again
    against a result list whose speaker labels have been changed."""
    renamed = transcript_export.apply_speaker_renames(RESULTS, {"Speaker 1": "Nikolai"})
    for name in EXPORTER_NAMES:
        engine_fn = getattr(engine, name)
        gui_fn = getattr(transcript_export, name)
        ext = name.split("_")[-1]
        engine_path = tmp_path / f"engine_renamed.{ext}"
        gui_path = tmp_path / f"gui_renamed.{ext}"
        engine_fn(renamed, str(engine_path))
        gui_fn(renamed, str(gui_path))
        assert engine_path.read_bytes() == gui_path.read_bytes()
        assert b"Nikolai" in gui_path.read_bytes()


def test_exporters_produce_byte_identical_output_for_unlabelled_entries(engine, tmp_path):
    """Single-speaker / not-diarized runs store ``"speaker": ""`` -- both
    copies must drop the "<speaker>: " prefix identically (2026-11-05)."""
    unlabelled = [{**entry, "speaker": ""} for entry in RESULTS]
    for name in EXPORTER_NAMES:
        engine_fn = getattr(engine, name)
        gui_fn = getattr(transcript_export, name)
        ext = name.split("_")[-1]
        engine_path = tmp_path / f"engine_unlabelled.{ext}"
        gui_path = tmp_path / f"gui_unlabelled.{ext}"
        engine_fn(unlabelled, str(engine_path))
        gui_fn(unlabelled, str(gui_path))
        assert engine_path.read_bytes() == gui_path.read_bytes()
        assert b": " not in gui_path.read_bytes().replace(b" --> ", b"")
