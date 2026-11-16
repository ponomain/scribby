# coding: utf-8
"""Tests for feature-roadmap.md C2's "Export redacted" button in TaskTab's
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

from PySide6.QtCore import QEventLoop, QTimer

import pii_patterns
import transcript_export


def _pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def _run_export_redacted_and_wait(tt, timeout=15):
    """_export_redacted() now runs the actual redaction pass on a background
    RedactionWorker (qa-adversarial-findings-2026-09-14.md finding #2)
    instead of synchronously on this thread -- every test below that
    expects the output file/status label to be ready right after calling
    this needs to pump the Qt event loop until the worker reports back
    (tt._redaction_worker is cleared by whichever _on_redaction_* handler
    fires), not check immediately. A call that returns early without
    starting a worker at all (e.g. nothing to export) leaves
    tt._redaction_worker at None the whole time, so this is a no-op wait
    for that path too."""
    tt._export_redacted()
    deadline = time.time() + timeout
    while tt._redaction_worker is not None and time.time() < deadline:
        _pump(0.1)

RESULTS_WITH_PII = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Call me at 5551234567.", "words": []},
    {"start": 61.0, "end": 62.5, "speaker": "Speaker 2", "text": "Email me at a@b.com.", "words": []},
]


def _enable_pii_masking(tt):
    # emit=True -- ToggleSwitch.setChecked() only emits `toggled` (and
    # therefore only triggers SettingsTab._on_param_change() ->
    # paramsChanged -> TaskTab._on_settings_changed() ->
    # _update_export_redacted_visibility()) when explicitly told to, same
    # convention test_persist_no_clobber.py already uses for vad_switch.
    # Without it this only flips the widget's own internal state, which
    # .collect() still reads correctly, but the button-visibility signal
    # chain never fires -- indistinguishable from a real user click only
    # for .collect()-based assertions, not for these.
    tt.settings_tab.pii_masking_switch.setChecked(True, emit=True)


# ---------------------------------------------------------------- _expected_redacted_path

def test_expected_redacted_path_matches_docx_naming_convention(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    redacted_path = tt._expected_redacted_path()
    assert redacted_path == os.path.join(
        r"C:\fake\out", "interview", "interview_transcript_speakers.redacted.txt"
    )


def test_expected_redacted_path_none_without_audio(main_window):
    tt = main_window.task_tab
    tt.audio_path = None
    assert tt._expected_redacted_path() is None


def test_expected_redacted_path_is_distinct_from_plain_txt_path(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    _, txt_path, _ = tt._expected_output_paths()
    assert tt._expected_redacted_path() != txt_path


# ---------------------------------------------------------------- visibility gating (hidden, not disabled)

def test_export_redacted_button_hidden_by_default(main_window):
    # isVisibleTo(tt), not isVisible() -- same reasoning as
    # test_batch_queue.py's queue_card checks (see test_transcript_window.py's
    # module docstring): a never-.show()-ed top-level window makes every
    # child's isVisible() report False regardless of its own setVisible()
    # state, which would make this assertion meaningless either way.
    tt = main_window.task_tab
    assert tt.settings_tab.collect()["pii_masking_enabled"] is False
    assert tt.export_redacted_btn.isVisibleTo(tt) is False


def test_export_redacted_button_visible_once_toggle_is_on(main_window):
    tt = main_window.task_tab
    _enable_pii_masking(tt)
    assert tt.export_redacted_btn.isVisibleTo(tt) is True


def test_export_redacted_button_hides_again_when_toggle_is_turned_off(main_window):
    tt = main_window.task_tab
    _enable_pii_masking(tt)
    assert tt.export_redacted_btn.isVisibleTo(tt) is True

    tt.settings_tab.pii_masking_switch.setChecked(False, emit=True)
    assert tt.export_redacted_btn.isVisibleTo(tt) is False


# ---------------------------------------------------------------- enabled gating (mirrors DOCX/PDF)

def test_export_redacted_button_disabled_until_a_run_finishes(main_window):
    tt = main_window.task_tab
    _enable_pii_masking(tt)
    assert tt.export_redacted_btn.isEnabled() is False


def test_export_redacted_button_enabled_when_result_json_exists_after_a_run(main_window, tmp_path):
    tt = main_window.task_tab
    _enable_pii_masking(tt)
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(RESULTS_WITH_PII, f)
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
    _enable_pii_masking(tt)
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_WITH_PII, f)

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
    _enable_pii_masking(tt)
    pii_patterns.create_pattern("Case number", r"CASE-\d+")
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    results = [{"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Reference CASE-4729."}]
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f)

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
    _enable_pii_masking(tt)
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_WITH_PII, f)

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
    _enable_pii_masking(tt)
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_WITH_PII, f)
    transcript_export.export_txt(RESULTS_WITH_PII, txt_path)
    original_txt_bytes = open(txt_path, "rb").read()

    tt._set_export_redacted_button_enabled(True)
    _run_export_redacted_and_wait(tt)

    assert open(txt_path, "rb").read() == original_txt_bytes
    assert "5551234567" in original_txt_bytes.decode("utf-8")
