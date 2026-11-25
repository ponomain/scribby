# coding: utf-8
"""Single-speaker transcripts on the GUI side (2026-11-05 user request:
"if there is only one speaker, don't identify them -- a plain transcript").

The engine marks a transcript without speaker labels with
``"speaker": ""`` on every `_result.json` entry (diarization skipped via
Exact = 1, or fewer than two speakers found). Everything that renders or
consumes that JSON must then show no label at all -- not "Unknown", not a
"?" badge -- and the speaker-only actions (Rename speakers, the HF_TOKEN
run gate) must step aside. See tests/test_single_speaker.py in
the root suite for the engine half.
"""
import json
import os

from docx import Document
from pypdf import PdfReader
from PySide6.QtWidgets import QLabel, QMessageBox

import pii_redaction
import summarize
import transcript_export
from task_tab import (
    RenameSpeakersDialog,
    TaskTab,
    TranscriptWindow,
    load_transcript_rows,
    parse_srt_transcript,
    transcript_rows_from_json,
)

UNLABELLED = [
    {"start": 0.0, "end": 1.0, "speaker": "", "text": "Hello there.", "words": []},
    {"start": 1.0, "end": 2.5, "speaker": "", "text": "Second line.", "words": []},
]
TWO_SPEAKERS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Hello there.", "words": []},
    {"start": 1.0, "end": 2.5, "speaker": "Speaker 2", "text": "Second line.", "words": []},
]
# ---------------------------------------------------------------- transcript_export

def test_txt_srt_vtt_have_no_prefix_for_unlabelled_entries(tmp_path):
    txt, srt, vtt = tmp_path / "a.txt", tmp_path / "a.srt", tmp_path / "a.vtt"
    transcript_export.regenerate_exports(UNLABELLED, str(txt), str(srt), str(vtt))
    assert txt.read_text(encoding="utf-8") == "Hello there.\nSecond line.\n"
    assert "\nHello there.\n\n" in srt.read_text(encoding="utf-8")
    assert "Unknown" not in srt.read_text(encoding="utf-8")
    assert "\nSecond line.\n\n" in vtt.read_text(encoding="utf-8")


def test_docx_has_no_speaker_run_for_unlabelled_entries(tmp_path):
    path = tmp_path / "a.docx"
    transcript_export.export_docx(UNLABELLED, str(path))
    paragraphs = [p for p in Document(str(path)).paragraphs if p.text]
    assert [p.text for p in paragraphs] == ["[00:00:00] Hello there.", "[00:00:01] Second line."]
    assert not any(run.bold for p in paragraphs for run in p.runs)


def test_docx_missing_speaker_key_still_falls_back_to_unknown(tmp_path):
    """Only the explicit "" marker means "no label"; a malformed entry
    without the key keeps its old "Unknown" fallback."""
    path = tmp_path / "a.docx"
    transcript_export.export_docx([{"start": 0.0, "text": "x"}], str(path))
    assert Document(str(path)).paragraphs[0].text == "[00:00:00] Unknown: x"


def test_pdf_has_no_speaker_label_for_unlabelled_entries(tmp_path):
    path = tmp_path / "a.pdf"
    transcript_export.export_pdf(UNLABELLED, str(path))
    text = "\n".join(page.extract_text() for page in PdfReader(str(path)).pages)
    assert "Hello there." in text and "Second line." in text
    assert "Unknown" not in text
    assert ": " not in text


def test_redacted_txt_has_no_prefix_for_unlabelled_entries(tmp_path):
    path = tmp_path / "a.redacted.txt"
    pii_redaction.export_redacted_txt(UNLABELLED, str(path))
    assert path.read_text(encoding="utf-8") == "Hello there.\nSecond line.\n"


def test_distinct_speakers_ignores_the_no_label_marker():
    assert transcript_export.distinct_speakers(UNLABELLED) == []
    assert transcript_export.distinct_speakers(TWO_SPEAKERS) == ["Speaker 1", "Speaker 2"]


# ---------------------------------------------------------------- rows

def test_rows_from_json_mark_unlabelled_entries():
    rows = transcript_rows_from_json(UNLABELLED)
    assert [r["speaker_idx"] for r in rows] == [None, None]
    assert [r["labelled"] for r in rows] == [False, False]
    labelled = transcript_rows_from_json(TWO_SPEAKERS)
    assert [r["labelled"] for r in labelled] == [True, True]


def test_srt_fallback_with_no_speaker_prefix_anywhere_is_unlabelled(tmp_path):
    srt = tmp_path / "a.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:01,000\nHello there.\n\n"
        "2\n00:00:01,000 --> 00:00:02,000\nSecond line.\n\n", encoding="utf-8")
    rows = parse_srt_transcript(str(srt))
    assert [r["labelled"] for r in rows] == [False, False]
    assert load_transcript_rows(None, str(srt))[0]["labelled"] is False


def test_srt_fallback_with_speaker_prefixes_stays_labelled(tmp_path):
    srt = tmp_path / "a.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: Hello there.\n\n"
        "2\n00:00:01,000 --> 00:00:02,000\nunprefixed line\n\n", encoding="utf-8")
    rows = parse_srt_transcript(str(srt))
    assert rows[0]["labelled"] is True and rows[0]["speaker_idx"] == 0
    assert rows[1]["labelled"] is True and rows[1]["speaker_idx"] is None


# ---------------------------------------------------------------- TranscriptWindow

def test_transcript_window_shows_no_badge_for_unlabelled_rows(main_window):
    tt = main_window.task_tab
    win = TranscriptWindow(tt._mono_font, dark=True)
    win.show()
    win.load_rows(transcript_rows_from_json(UNLABELLED))
    texts = [lbl.text() for lbl in win.findChildren(QLabel)]
    assert "?" not in texts and not any(t.startswith("S") and t[1:].isdigit() for t in texts)
    assert "Hello there." in texts
    assert not win.speaker_wrap.isVisible()
    win.close()


# ---------------------------------------------------------------- summarize

def test_summary_transcript_text_has_no_speaker_prefix_for_unlabelled_rows():
    rows = transcript_rows_from_json(UNLABELLED)
    assert summarize._format_rows(rows) == "Hello there.\nSecond line."


def test_summary_prompts_do_not_mention_speakers_for_unlabelled_rows():
    rows = transcript_rows_from_json(UNLABELLED)
    for prompt in summarize._render_system_prompts(summarize.DEFAULT_TEMPLATE_KEY, rows, None):
        assert "speaker" not in prompt.lower()


def test_summary_prompts_still_say_speaker_labelled_for_labelled_rows():
    rows = transcript_rows_from_json(TWO_SPEAKERS)
    summary_prompt, chunk_prompt, _ = summarize._render_system_prompts(
        summarize.DEFAULT_TEMPLATE_KEY, rows, None)
    assert "speaker-labelled" in summary_prompt
    assert "speaker-labelled" in chunk_prompt


# ---------------------------------------------------------------- TaskTab: Exact = 1

def test_speakers_control_can_choose_exact_one(main_window):
    tt = main_window.task_tab
    tt.speakers_control.set_state("exact", 2)
    tt.speakers_control.stepper._dec()
    assert tt.speakers_control.value() == 1
    assert tt._speaker_args() == ["--speakers", "1"]
    assert tt.speakers_control.single_speaker() is True
    tt.speakers_control.set_state("range", 1)
    assert tt.speakers_control.single_speaker() is False
    tt.speakers_control.set_state("auto", 1)
    assert tt.speakers_control.single_speaker() is False


def test_speakers_hint_mentions_the_exact_one_choice(main_window):
    tt = main_window.task_tab
    assert tt.speakers_sub.text() == "Detect automatically or set the count; 1 = no speaker labels"


def _hf_warnings(tt):
    return [w for w in tt.hw_warnings if "HF_TOKEN" in w]


def test_missing_hf_token_warning_is_dropped_for_exact_one(main_window, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt = main_window.task_tab
    tt.speakers_control.set_state("auto", 2)
    tt._revalidate()
    assert _hf_warnings(tt), "Auto still needs the token for diarization"

    tt.speakers_control._on_mode_changed("exact")
    tt.speakers_control.stepper.set_value(1, emit=True)
    assert _hf_warnings(tt) == [], "switching to Exact 1 re-validates and drops the warning"

    tt.speakers_control.stepper.set_value(2, emit=True)
    assert _hf_warnings(tt), "back to Exact 2 -> the warning returns"


def _prepare_run(tt, tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)  # no token anywhere (conftest hides the file)
    audio = tmp_path / "solo.wav"
    audio.write_bytes(b"")
    tt.audio_path = str(audio)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    started = []
    monkeypatch.setattr(TaskTab, "_start_transcription_worker", lambda self: started.append(True))
    asked = []

    def fake_question(self_, title, text, *a, **k):
        asked.append(text)
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", fake_question)
    return started, asked


def test_missing_token_does_not_block_an_exact_one_run(main_window, tmp_path, monkeypatch):
    tt = main_window.task_tab
    started, asked = _prepare_run(tt, tmp_path, monkeypatch)
    tt.speakers_control.set_state("exact", 1)
    tt._revalidate()
    assert _hf_warnings(tt) == []
    tt._on_run_clicked()
    assert asked == []
    assert started == [True]


def test_missing_token_still_gates_a_diarized_run(main_window, tmp_path, monkeypatch):
    """Since the first-run token flow (2026-11-24) a missing token opens the
    setup dialog (conftest: exec() -> Rejected) instead of the "Run anyway?"
    box, which no longer quotes the token line; closing it starts nothing."""
    tt = main_window.task_tab
    started, asked = _prepare_run(tt, tmp_path, monkeypatch)
    tt.speakers_control.set_state("exact", 2)
    tt._revalidate()
    (warning,) = _hf_warnings(tt)
    tt._on_run_clicked()
    assert not any(warning in text for text in asked)
    assert started == []


# ---------------------------------------------------------------- TaskTab: after a run

def _finish_run(tt, tmp_path, results, srt_text):
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(), "w", encoding="utf-8") as f:
        json.dump(results, f)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("x\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt_text)
    tt._worker = None
    tt._on_finished(0)


def test_rename_button_disabled_with_reason_when_transcript_has_no_speakers(main_window, tmp_path):
    tt = main_window.task_tab
    _finish_run(tt, tmp_path, UNLABELLED, "1\n00:00:00,000 --> 00:00:01,000\nHello there.\n\n")
    assert tt.rename_speakers_btn.isEnabled() is False
    reason = "This transcript has no speaker labels — there are no speakers to rename."
    assert tt.rename_speakers_btn.toolTip() == reason
    # Export stays available -- only renaming has nothing to act on.
    assert tt.export_docx_btn.isEnabled() is True
    tt.retranslate_ui()
    assert tt.rename_speakers_btn.toolTip() == reason


def test_rename_button_enabled_again_for_a_labelled_transcript(main_window, tmp_path):
    tt = main_window.task_tab
    _finish_run(tt, tmp_path, UNLABELLED, "1\n00:00:00,000 --> 00:00:01,000\nHello there.\n\n")
    _finish_run(tt, tmp_path, TWO_SPEAKERS, "1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: Hi\n\n")
    assert tt.rename_speakers_btn.isEnabled() is True
    assert tt.rename_speakers_btn.toolTip() == ""


def test_unlabelled_result_does_not_count_as_renamed(tmp_path):
    path = tmp_path / "clip_result.json"
    path.write_text(json.dumps(UNLABELLED), encoding="utf-8")
    assert TaskTab._has_renamed_speakers(str(path)) is False


def test_rename_dialog_with_unlabelled_json_and_no_sidecar_shows_empty_state(qapp, tmp_path):
    json_path = tmp_path / "clip_result.json"
    json_path.write_text(json.dumps(UNLABELLED), encoding="utf-8")
    dialog = RenameSpeakersDialog(
        str(json_path), str(tmp_path / "a.txt"), str(tmp_path / "a.srt"), str(tmp_path / "a.vtt"),
        dark=True, speakers_json_path=str(tmp_path / "clip_speakers.json"), speaker_id_enabled=True,
    )
    assert dialog._fields == {}
    assert dialog.save_btn.isEnabled() is False
