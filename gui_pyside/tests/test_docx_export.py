# coding: utf-8
"""Tests for feature-roadmap.md Phase A #5, DOCX half only (PDF explicitly
out of scope -- see feature-roadmap.md's own caveat about PDF libraries and
Cyrillic font embedding, a separate problem this session did not attempt).

Covers:
- transcript_export.export_docx()'s output structure, read back with
  python-docx's own Document() reader (real paragraph count, real bold
  runs, real gray color, real text content -- not just "file exists").
- TaskTab._expected_docx_path() naming (mirrors _expected_vtt_path(),
  including the "_en" translate-suffix case).
- The "Export as DOCX" button's enable/disable gating, same contract as
  rename_speakers_btn (see test_rename_speakers.py).
- TaskTab._export_docx()'s missing-JSON empty-state behavior.
"""
import json
import os

import pytest
from docx import Document
from docx.shared import RGBColor

import transcript_export

RESULTS_TWO_SPEAKERS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Hello there.", "words": []},
    {"start": 61.0, "end": 62.5, "speaker": "Speaker 2", "text": "Hi, how are you?", "words": []},
    {"start": 62.5, "end": 63.0, "speaker": "Speaker 1", "text": "Doing fine.", "words": []},
]

RESULTS_CYRILLIC = [
    {"start": 0.0, "end": 1.0, "speaker": "Спикер 1", "text": "Привет, как дела?", "words": []},
    {"start": 1.0, "end": 2.0, "speaker": "Спикер 2", "text": "Всё хорошо, спасибо!", "words": []},
]

# qa-adversarial-findings-2026-09-14.md Finding 9 -- U+202E RIGHT-TO-LEFT
# OVERRIDE / U+202C POP DIRECTIONAL FORMATTING wrapped around ordinary text.
_RLO, _PDF_C = "‮", "‬"
RESULTS_BIDI_OVERRIDE = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": f"SSN {_RLO}123-45-6789{_PDF_C} on file", "words": []},
]

# feature-roadmap.md Phase C4(c) already verified genuine RTL script support
# elsewhere (glossaries.py); this fixture is the DOCX-export-side check that
# strip_bidi_controls() (added for Finding 9 above) never touches real
# Arabic script text.
RESULTS_ARABIC = [
    {"start": 0.0, "end": 1.0, "speaker": "متحدث 1", "text": "مصطلحات تقنية بالعربية: الذكاء الاصطناعي", "words": []},
]


def _write_json(tmp_path, results, name="clip_result.json"):
    path = tmp_path / name
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------- transcript_export.export_docx


def test_export_docx_writes_one_paragraph_per_entry(tmp_path):
    docx_path = tmp_path / "out.docx"
    transcript_export.export_docx(RESULTS_TWO_SPEAKERS, str(docx_path))

    document = Document(str(docx_path))
    assert len(document.paragraphs) == len(RESULTS_TWO_SPEAKERS)


def test_export_docx_paragraph_has_gray_timecode_bold_speaker_and_text_runs():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        docx_path = os.path.join(tmp, "out.docx")
        transcript_export.export_docx(RESULTS_TWO_SPEAKERS, docx_path)

        document = Document(docx_path)
        first = document.paragraphs[0]
        assert len(first.runs) == 3
        time_run, speaker_run, text_run = first.runs

        assert time_run.text == "[00:00:00] "
        assert time_run.font.color.rgb == RGBColor(*transcript_export.DOCX_TIMECODE_RGB)

        assert speaker_run.text == "Speaker 1: "
        assert speaker_run.bold is True

        assert text_run.text == "Hello there."
        assert not text_run.bold


def test_export_docx_timecode_reflects_minutes_not_just_seconds():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        docx_path = os.path.join(tmp, "out.docx")
        transcript_export.export_docx(RESULTS_TWO_SPEAKERS, docx_path)

        document = Document(docx_path)
        second = document.paragraphs[1]
        assert second.runs[0].text == "[00:01:01] "  # 61.0s -> 00:01:01
        assert second.runs[1].text == "Speaker 2: "
        assert second.runs[2].text == "Hi, how are you?"


def test_export_docx_overwrites_existing_file_silently(tmp_path):
    docx_path = tmp_path / "out.docx"
    transcript_export.export_docx(RESULTS_TWO_SPEAKERS, str(docx_path))
    transcript_export.export_docx(RESULTS_TWO_SPEAKERS[:1], str(docx_path))

    document = Document(str(docx_path))
    assert len(document.paragraphs) == 1


def test_export_docx_malformed_entry_degrades_instead_of_raising(tmp_path):
    docx_path = tmp_path / "out.docx"
    malformed = [{"text": "no speaker or start field"}]
    transcript_export.export_docx(malformed, str(docx_path))

    document = Document(str(docx_path))
    time_run, speaker_run, text_run = document.paragraphs[0].runs
    assert time_run.text == "[00:00:00] "
    assert speaker_run.text == "Unknown: "
    assert text_run.text == "no speaker or start field"


def test_export_docx_preserves_cyrillic_text_round_trip(tmp_path):
    docx_path = tmp_path / "out_ru.docx"
    transcript_export.export_docx(RESULTS_CYRILLIC, str(docx_path))

    document = Document(str(docx_path))
    assert document.paragraphs[0].runs[1].text == "Спикер 1: "
    assert document.paragraphs[0].runs[2].text == "Привет, как дела?"
    assert document.paragraphs[1].runs[1].text == "Спикер 2: "
    assert document.paragraphs[1].runs[2].text == "Всё хорошо, спасибо!"


def test_export_docx_strips_bidi_override_control_characters(tmp_path):
    """qa-adversarial-findings-2026-09-14.md Finding 9."""
    docx_path = tmp_path / "out_bidi.docx"
    transcript_export.export_docx(RESULTS_BIDI_OVERRIDE, str(docx_path))

    document = Document(str(docx_path))
    text_run = document.paragraphs[0].runs[2]
    assert "‮" not in text_run.text and "‬" not in text_run.text
    assert text_run.text == "SSN 123-45-6789 on file"


def test_export_docx_preserves_arabic_rtl_text_round_trip(tmp_path):
    """Critical constraint: this fix (strip_bidi_controls()) must not touch
    genuine RTL script text -- same guarantee feature-roadmap.md Phase C4(c)
    already verified for glossaries.py, checked here for the DOCX export
    path this task modified."""
    docx_path = tmp_path / "out_ar.docx"
    transcript_export.export_docx(RESULTS_ARABIC, str(docx_path))

    document = Document(str(docx_path))
    speaker_run, text_run = document.paragraphs[0].runs[1], document.paragraphs[0].runs[2]
    assert speaker_run.text == "متحدث 1: "
    assert text_run.text == "مصطلحات تقنية بالعربية: الذكاء الاصطناعي"


# ---------------------------------------------------------------- TaskTab wiring


def test_expected_docx_path_matches_vtt_naming_convention(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    docx_path = tt._expected_docx_path()
    assert docx_path == os.path.join(
        r"C:\fake\out", "interview", "interview_transcript_speakers.docx"
    )


def test_expected_docx_path_none_without_audio(main_window):
    tt = main_window.task_tab
    tt.audio_path = None
    assert tt._expected_docx_path() is None


def test_expected_docx_path_accounts_for_translate_suffix(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    tt.settings_tab.translate_switch.setChecked(True)
    docx_path = tt._expected_docx_path()
    assert docx_path == os.path.join(
        r"C:\fake\out", "interview_en", "interview_en_transcript_speakers.docx"
    )


def test_export_docx_button_disabled_until_a_run_finishes(main_window):
    tt = main_window.task_tab
    assert tt.export_docx_btn.isEnabled() is False


def test_export_docx_button_enabled_when_result_json_exists_after_a_run(main_window, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("Speaker 1: hi\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: hi\n\n")

    tt._worker = None
    tt._on_finished(0)
    assert tt.export_docx_btn.isEnabled() is True


def test_export_docx_click_writes_real_file_next_to_other_outputs(main_window, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)

    tt._set_export_docx_button_enabled(True)
    tt._export_docx()

    docx_path = tt._expected_docx_path()
    assert os.path.isfile(docx_path)
    document = Document(docx_path)
    assert len(document.paragraphs) == 3
    assert "Exported" in tt.status_label.text()


def test_export_docx_missing_json_shows_warning_not_crash(main_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    # No _result.json ever written -- same race the docstring describes
    # (button enabled, then the file got deleted/moved before the click).

    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    tt._export_docx()

    assert len(calls) == 1
    assert not os.path.isfile(tt._expected_docx_path() or "")


def test_export_docx_click_overwrites_previous_export_silently(main_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)

    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    tt._set_export_docx_button_enabled(True)
    tt._export_docx()
    tt._export_docx()  # second click, same run -- must not prompt/error

    assert calls == []
    document = Document(tt._expected_docx_path())
    assert len(document.paragraphs) == 3
