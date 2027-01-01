# coding: utf-8
"""Tests for the PII-masking "Export redacted" button in TaskTab's
Result panel -- covers:

- TaskTab._expected_redacted_path() naming (mirrors _expected_docx_path()).
- The button's VISIBILITY gating on Settings -> "PII masking" (hidden, not
  just disabled, when the toggle is off -- distinct from the ENABLED gating
  on _result.json existing, shared with rename_speakers_btn/export_docx_btn/
  export_pdf_btn, see test_docx_export.py for that half of the contract).
- TaskTab._export_redacted()'s missing-JSON empty-state behavior and real
  file output.
- That the plain TXT export is completely unaffected by a redacted export.
"""
import json
import os
import time

import pii_patterns
import transcript_export
from gui_test_helpers import pump


def _run_export_redacted_and_wait(tt, timeout=15):
    """The redaction runs on a background RedactionWorker; wait until it reports
    back (_redaction_worker is cleared). A no-op when no worker was started."""
    tt._export_redacted()
    deadline = time.time() + timeout
    while tt._redaction_worker is not None and time.time() < deadline:
        pump(0.1)


RESULTS_WITH_PII = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Call me at 5551234567.", "words": []},
    {"start": 61.0, "end": 62.5, "speaker": "Speaker 2", "text": "Email me at a@b.com.", "words": []},
]


def _enable_pii_masking(tt):
    # emit=True: without it the toggled -> visibility signal chain never fires.
    tt.settings_tab.pii_masking_switch.setChecked(True, emit=True)


def _finished_result(tt, tmp_path, results=RESULTS_WITH_PII):
    """Masking on, and a finished run's _result.json on disk; returns the plain TXT path."""
    _enable_pii_masking(tt)
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, _srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(results, f)
    return txt_path


# ---------------------------------------------------------------- _expected_redacted_path

def test_expected_redacted_path_follows_the_docx_naming_and_differs_from_the_txt(main_window):
    tt = main_window.task_tab
    assert tt._expected_redacted_path() is None  # no audio yet
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    assert tt._expected_redacted_path() == os.path.join(
        r"C:\fake\out", "interview", "interview_transcript_speakers.redacted.txt")
    assert tt._expected_redacted_path() != tt._expected_output_paths()[1]


# ---------------------------------------------------------------- visibility gating (hidden, not disabled)

def test_export_redacted_button_is_shown_only_while_masking_is_on(main_window):
    # isVisibleTo(card): the card itself is hidden until a run succeeds.
    tt = main_window.task_tab
    assert tt.settings_tab.collect()["pii_masking_enabled"] is False
    assert tt.export_redacted_btn.isVisibleTo(tt.done_card) is False

    _enable_pii_masking(tt)
    assert tt.export_redacted_btn.isVisibleTo(tt.done_card) is True

    tt.settings_tab.pii_masking_switch.setChecked(False, emit=True)
    assert tt.export_redacted_btn.isVisibleTo(tt.done_card) is False


# ---------------------------------------------------------------- enabled gating (mirrors DOCX/PDF)

def test_export_redacted_button_is_enabled_only_once_a_run_finishes(main_window, tmp_path):
    tt = main_window.task_tab
    txt_path = _finished_result(tt, tmp_path)
    assert tt.export_redacted_btn.isEnabled() is False
    _folder, _txt, srt_path = tt._expected_output_paths()
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("Speaker 1: hi\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: hi\n\n")

    tt._worker = None
    tt._on_finished(0)
    assert tt.export_redacted_btn.isEnabled() is True


# ---------------------------------------------------------------- click behavior

def test_export_redacted_click_writes_real_file_with_placeholders(main_window, tmp_path):
    tt = main_window.task_tab
    _finished_result(tt, tmp_path)

    tt._set_export_redacted_button_enabled(True)
    _run_export_redacted_and_wait(tt)

    redacted_path = tt._expected_redacted_path()
    assert os.path.isfile(redacted_path)
    lines = open(redacted_path, encoding="utf-8").read().splitlines()
    assert lines == [
        "Speaker 1: Call me at [PHONE].",
        "Speaker 2: Email me at [EMAIL].",
    ]
    assert "5551234567" not in "\n".join(lines)
    assert "a@b.com" not in "\n".join(lines)
    assert "Exported" in tt.status_label.text()


def test_export_redacted_click_applies_custom_patterns(main_window, tmp_path):
    tt = main_window.task_tab
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    _finished_result(tt, tmp_path, [{"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Reference CASE-4729."}])

    tt._set_export_redacted_button_enabled(True)
    _run_export_redacted_and_wait(tt)

    lines = open(tt._expected_redacted_path(), encoding="utf-8").read().splitlines()
    assert lines == ["Speaker 1: Reference [CASE NUMBER]."]


def test_export_redacted_missing_json_shows_warning_not_crash(main_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tt = main_window.task_tab
    _enable_pii_masking(tt)
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))

    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    tt._export_redacted()

    assert len(calls) == 1
    assert not os.path.isfile(tt._expected_redacted_path() or "")


def test_export_redacted_click_overwrites_previous_export_silently(main_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tt = main_window.task_tab
    _finished_result(tt, tmp_path)

    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    tt._set_export_redacted_button_enabled(True)
    _run_export_redacted_and_wait(tt)
    _run_export_redacted_and_wait(tt)  # second click, same run -- must not prompt/error

    assert calls == []
    lines = open(tt._expected_redacted_path(), encoding="utf-8").read().splitlines()
    assert len(lines) == 2


# ---------------------------------------------------------------- originals stay untouched

def test_export_redacted_does_not_modify_the_plain_txt_export(main_window, tmp_path):
    """The core guardrail of this feature: the existing plain-text export
    must stay byte-for-byte the full, unredacted transcript, regardless of
    whether a redacted export was ever produced alongside it."""
    tt = main_window.task_tab
    txt_path = _finished_result(tt, tmp_path)
    transcript_export.export_txt(RESULTS_WITH_PII, txt_path)
    original_txt_bytes = open(txt_path, "rb").read()

    tt._set_export_redacted_button_enabled(True)
    _run_export_redacted_and_wait(tt)

    assert open(txt_path, "rb").read() == original_txt_bytes
    assert "5551234567" in original_txt_bytes.decode("utf-8")
