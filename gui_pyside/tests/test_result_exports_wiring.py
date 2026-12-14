# coding: utf-8
"""TaskTab wiring shared by the result-file exports (JSON/VTT names, DOCX, PDF):
expected paths, button gating, and the click handlers."""
import json
import os

import pytest
from docx import Document
from PySide6.QtWidgets import QMessageBox
from pypdf import PdfReader

RESULTS_TWO_SPEAKERS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Hello there.", "words": []},
    {"start": 61.0, "end": 62.5, "speaker": "Speaker 2", "text": "Hi, how are you?", "words": []},
    {"start": 62.5, "end": 63.0, "speaker": "Speaker 1", "text": "Doing fine.", "words": []},
]


def _docx_holds_every_entry(path):
    assert len(Document(path).paragraphs) == len(RESULTS_TWO_SPEAKERS)


def _pdf_holds_every_entry(path):
    text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    for entry in RESULTS_TWO_SPEAKERS:
        assert entry["text"] in text


EXPORTS = pytest.mark.parametrize("kind,holds_every_entry", [
    ("docx", _docx_holds_every_entry),
    ("pdf", _pdf_holds_every_entry),
])


def _write_result_json(tt, tmp_path):
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)
    return txt_path, srt_path


@pytest.mark.parametrize("method,file_suffix", [
    ("_expected_json_path", "_result.json"),
    ("_expected_vtt_path", "_transcript_speakers.vtt"),
    ("_expected_docx_path", "_transcript_speakers.docx"),
    ("_expected_pdf_path", "_transcript_speakers.pdf"),
])
def test_expected_paths_match_the_engine_naming(main_window, method, file_suffix):
    tt = main_window.task_tab
    expected = getattr(tt, method)
    assert expected() is None  # no audio yet
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    assert expected() == os.path.join(r"C:\fake\out", "interview", "interview" + file_suffix)
    tt.settings_tab.translate_switch.setChecked(True)
    assert expected() == os.path.join(r"C:\fake\out", "interview_en", "interview_en" + file_suffix)


def test_result_buttons_are_enabled_only_once_a_run_finishes(main_window, tmp_path):
    tt = main_window.task_tab
    buttons = [tt.rename_speakers_btn, tt.export_docx_btn, tt.export_pdf_btn]
    assert [b.isEnabled() for b in buttons] == [False, False, False]

    txt_path, srt_path = _write_result_json(tt, tmp_path)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("Speaker 1: hi\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: hi\n\n")
    tt._worker = None
    tt._on_finished(0)
    assert [b.isEnabled() for b in buttons] == [True, True, True]


@EXPORTS
def test_export_click_writes_the_file_next_to_the_other_outputs(main_window, tmp_path, kind, holds_every_entry):
    tt = main_window.task_tab
    _write_result_json(tt, tmp_path)
    getattr(tt, f"_set_export_{kind}_button_enabled")(True)
    getattr(tt, f"_export_{kind}")()

    path = getattr(tt, f"_expected_{kind}_path")()
    assert os.path.isfile(path)
    holds_every_entry(path)
    assert "Exported" in tt.status_label.text()


@EXPORTS
def test_export_click_without_result_json_warns_and_writes_nothing(
        main_window, tmp_path, monkeypatch, kind, holds_every_entry):
    # The button was enabled, then _result.json got deleted/moved before the click.
    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    getattr(tt, f"_export_{kind}")()

    assert len(calls) == 1
    assert not os.path.isfile(getattr(tt, f"_expected_{kind}_path")() or "")


@EXPORTS
def test_second_export_click_overwrites_silently(main_window, tmp_path, monkeypatch, kind, holds_every_entry):
    tt = main_window.task_tab
    _write_result_json(tt, tmp_path)
    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    getattr(tt, f"_set_export_{kind}_button_enabled")(True)
    getattr(tt, f"_export_{kind}")()
    getattr(tt, f"_export_{kind}")()

    assert calls == []
    holds_every_entry(getattr(tt, f"_expected_{kind}_path")())
