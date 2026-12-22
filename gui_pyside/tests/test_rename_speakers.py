# coding: utf-8
"""Tests for renaming speakers in the GUI.

Covers:
- transcript_export.py's pure-Python helpers (distinct speakers, applying a
  rename mapping, JSON round-trip, TXT/SRT/VTT regeneration) directly,
  against a real file on disk (tmp_path), not just in-memory lists.
- RenameSpeakersDialog's empty-state handling (no JSON / missing JSON) and
  its Save path against a real _result.json.
- TaskTab's rename-dialog refresh. Path helpers and button gating are in
  test_result_exports_wiring.py.

A regression guard that transcript_export.py's exporters stay byte-
identical to transcribe_with_speakers.py's own (the two intentionally
duplicated copies, see transcript_export.py's module docstring) lives in
the root suite: tests/test_export_parity.py (runs under venv312, the only
venv that can import transcribe_with_speakers.py at all).
"""
import json
import os

import pytest

import speaker_profiles
import transcript_export
from task_tab import RenameSpeakersDialog

RESULTS_TWO_SPEAKERS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Hello there.", "words": []},
    {"start": 1.0, "end": 2.5, "speaker": "Speaker 2", "text": "Hi, how are you?", "words": []},
    {"start": 2.5, "end": 3.0, "speaker": "Speaker 1", "text": "Doing fine.", "words": []},
]


def _write_json(tmp_path, results, name="clip_result.json"):
    path = tmp_path / name
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def _dialog(tmp_path, json_path, **kwargs):
    return RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, **kwargs)


# ---------------------------------------------------------------- transcript_export: loading

@pytest.mark.parametrize("content", [None, "{not valid json"])
def test_load_result_json_returns_none_for_a_missing_or_corrupted_file(tmp_path, content):
    path = tmp_path / "clip_result.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert transcript_export.load_result_json(str(path)) is None


@pytest.mark.parametrize("path", [None, ""])
def test_load_result_json_returns_none_for_falsy_path(path):
    assert transcript_export.load_result_json(path) is None


def test_load_result_json_round_trips_real_file(tmp_path):
    path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    loaded = transcript_export.load_result_json(path)
    assert loaded == RESULTS_TWO_SPEAKERS


# ---------------------------------------------------------------- transcript_export: distinct_speakers

@pytest.mark.parametrize("results,expected", [
    (RESULTS_TWO_SPEAKERS, ["Speaker 1", "Speaker 2"]),  # first-appearance order
    ([{"speaker": "Speaker 1", "text": t} for t in "abc"], ["Speaker 1"]),
    ([], []),
    (None, []),
])
def test_distinct_speakers(results, expected):
    assert transcript_export.distinct_speakers(results) == expected


# ---------------------------------------------------------------- transcript_export: apply_speaker_renames

@pytest.mark.parametrize("mapping,expected", [
    ({"Speaker 1": "Alice", "Speaker 2": "Bob"}, ["Alice", "Bob", "Alice"]),
    ({"Speaker 1": "Nikolai"}, ["Nikolai", "Speaker 2", "Nikolai"]),  # every entry of a label
    ({"Unknown": "Alice"}, ["Speaker 1", "Speaker 2", "Speaker 1"]),  # unmapped labels pass through
])
def test_apply_speaker_renames_maps_matching_entries(mapping, expected):
    renamed = transcript_export.apply_speaker_renames(RESULTS_TWO_SPEAKERS, mapping)
    assert [e["speaker"] for e in renamed] == expected
    assert [e["text"] for e in renamed] == [e["text"] for e in RESULTS_TWO_SPEAKERS]


def test_apply_speaker_renames_does_not_mutate_original_list():
    original = [dict(e) for e in RESULTS_TWO_SPEAKERS]
    transcript_export.apply_speaker_renames(RESULTS_TWO_SPEAKERS, {"Speaker 1": "Alice"})
    assert RESULTS_TWO_SPEAKERS == original


def test_apply_speaker_renames_empty_mapping_returns_equal_copy():
    renamed = transcript_export.apply_speaker_renames(RESULTS_TWO_SPEAKERS, {})
    assert renamed == RESULTS_TWO_SPEAKERS
    assert renamed is not RESULTS_TWO_SPEAKERS


def test_apply_speaker_renames_unmapped_speaker_passes_through():
    results = [{"speaker": "Unknown", "text": "a"}]
    renamed = transcript_export.apply_speaker_renames(results, {"Speaker 1": "Alice"})
    assert renamed[0]["speaker"] == "Unknown"


# ---------------------------------------------------------------- RenameSpeakersDialog

def test_dialog_shows_empty_state_when_json_missing(qapp, tmp_path):
    dialog = RenameSpeakersDialog(
        str(tmp_path / "missing_result.json"),
        str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True,
    )
    assert dialog.empty_msg.isVisible() or not dialog.form_widget.isVisible()
    assert not dialog.save_btn.isEnabled()
    dialog.deleteLater()


def test_dialog_shows_empty_state_when_json_path_is_none(qapp, tmp_path):
    dialog = RenameSpeakersDialog(None, None, None, None, dark=True)
    assert not dialog.save_btn.isEnabled()
    dialog.deleteLater()


def test_dialog_builds_one_field_per_distinct_speaker(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    dialog = _dialog(tmp_path, json_path)
    assert set(dialog._fields.keys()) == {"Speaker 1", "Speaker 2"}
    assert dialog._fields["Speaker 1"].text() == "Speaker 1"
    assert dialog.save_btn.isEnabled()
    dialog.deleteLater()


def test_dialog_save_rewrites_json_and_regenerates_all_three_exports(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    txt_path = tmp_path / "clip_transcript_speakers.txt"
    srt_path = tmp_path / "clip_transcript_speakers.srt"
    vtt_path = tmp_path / "clip_transcript_speakers.vtt"

    dialog = RenameSpeakersDialog(json_path, str(txt_path), str(srt_path), str(vtt_path), dark=True)
    dialog._fields["Speaker 1"].setText("Nikolai")
    dialog._on_save()

    assert dialog.saved is True
    updated = json.loads(open(json_path, encoding="utf-8").read())
    assert updated == [dict(e, speaker=s) for e, s in zip(RESULTS_TWO_SPEAKERS, ["Nikolai", "Speaker 2", "Nikolai"])]
    txt = txt_path.read_text(encoding="utf-8")
    assert "Nikolai: Hello there." in txt
    assert "Speaker 2: Hi, how are you?" in txt
    assert "Nikolai: Doing fine." in txt
    assert "Speaker 1" not in txt  # fully replaced, not just added alongside
    assert "Nikolai: Hello there." in srt_path.read_text(encoding="utf-8")
    vtt = vtt_path.read_text(encoding="utf-8")
    assert vtt.startswith("WEBVTT\n\n")
    assert "Nikolai: Hello there." in vtt
    dialog.deleteLater()


def test_dialog_save_with_no_actual_changes_leaves_saved_false(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    dialog = _dialog(tmp_path, json_path)
    dialog._on_save()  # fields untouched -- same as their pre-filled originals
    assert dialog.saved is False
    dialog.deleteLater()


def test_dialog_save_blank_field_keeps_original_name_not_empty_string(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    dialog = _dialog(tmp_path, json_path)
    dialog._fields["Speaker 1"].setText("   ")  # blank after strip()
    dialog._on_save()
    updated = json.loads(open(json_path, encoding="utf-8").read())
    assert updated[0]["speaker"] == "Speaker 1"
    dialog.deleteLater()


# ---------------------------------------------------------------- RenameSpeakersDialog + B2 (voice ID)

@pytest.fixture(autouse=True)
def isolated_speaker_profiles_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(tmp_path / "profiles"))


def _write_speakers_json(tmp_path, data, name="clip_speakers.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def test_dialog_shows_no_suggestion_ui_when_speaker_id_disabled(qapp, tmp_path):
    """Even with a sidecar file AND a matching saved profile on disk, the
    dialog must show nothing extra when speaker_id_enabled=False (e.g. the
    user turned the feature off after a stale sidecar was left behind) --
    "off" must mean off in the UI too, not just in the engine subprocess
    (opt-out must be honored everywhere)."""
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=False)

    assert dialog._fields["Speaker 1"].text() == "Speaker 1"  # not pre-filled with "Nikolai"
    assert dialog._save_profile_checks == {}
    dialog.deleteLater()


def test_dialog_prefills_suggestion_and_shows_checkbox_when_enabled(qapp, tmp_path):
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(
        tmp_path, {"Speaker 1": [1.0, 0.01, 0.0], "Speaker 2": [0.0, 1.0, 0.0]})

    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=True)

    assert dialog._fields["Speaker 1"].text() == "Nikolai"  # suggested match pre-filled
    assert "Speaker 1" in dialog._save_profile_checks
    assert dialog._save_profile_checks["Speaker 1"].isChecked() is False  # opt-in, never pre-checked
    # Speaker 2 has an embedding but no match above threshold -- field stays
    # unchanged, but the checkbox is still offered (an embedding exists).
    assert dialog._fields["Speaker 2"].text() == "Speaker 2"
    assert "Speaker 2" in dialog._save_profile_checks
    dialog.deleteLater()


def test_dialog_no_checkbox_for_speaker_without_embedding(qapp, tmp_path):
    """Sidecar only covers one of the two speakers (e.g. dialog re-opened
    after an earlier rename already changed the JSON's labels) -- the
    other row must get neither a hint nor a checkbox, not crash."""
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=True)

    assert "Speaker 1" in dialog._save_profile_checks
    assert "Speaker 2" not in dialog._save_profile_checks
    dialog.deleteLater()


def test_dialog_unchecked_checkbox_does_not_save_profile(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=True)
    dialog._fields["Speaker 1"].setText("Nikolai")
    # checkbox left unchecked (default)
    dialog._on_save()

    assert speaker_profiles.list_profiles() == []
    dialog.deleteLater()


def test_dialog_enabled_but_no_sidecar_file_behaves_like_disabled(qapp, tmp_path):
    """speaker_id_enabled=True but the run predates the feature (or the
    user just turned it on and hasn't re-run yet) -- no sidecar file on
    disk. Must degrade to the plain rename form, not crash."""
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)

    dialog = _dialog(tmp_path, json_path, speakers_json_path=str(tmp_path / "clip_speakers.json"), speaker_id_enabled=True)

    assert dialog._fields["Speaker 1"].text() == "Speaker 1"
    assert dialog._save_profile_checks == {}
    dialog.deleteLater()


# ---------------------------------------------------------------- TaskTab wiring

def test_open_rename_dialog_refreshes_transcript_rows_on_save(main_window, tmp_path, monkeypatch):
    tt = main_window.task_tab
    tt.audio_path = str(tmp_path / "clip.wav")
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    folder, txt_path, srt_path = tt._expected_output_paths()
    os.makedirs(folder, exist_ok=True)
    json_path = tt._expected_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS_TWO_SPEAKERS, f)
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(
            "1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: Hello there.\n\n"
            "2\n00:00:01,000 --> 00:00:02,500\nSpeaker 2: Hi, how are you?\n\n"
        )
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("Speaker 1: Hello there.\nSpeaker 2: Hi, how are you?\n")

    tt._set_rename_button_enabled(True)

    # Drives the dialog's Save path directly instead of showing a real modal
    # exec() loop (which would block under the offscreen test platform) --
    # same "fake the modal, drive its handler" shape as
    # test_close_confirmation.py's QMessageBox.question monkeypatch.
    def _fake_exec(self):
        self._fields["Speaker 1"].setText("Nikolai")
        self._on_save()
        return 1  # QDialog.DialogCode.Accepted

    monkeypatch.setattr("task_tab.RenameSpeakersDialog.exec", _fake_exec)
    tt._open_rename_dialog()

    # Rows come from the rewritten _result.json: a custom name keeps its speaker ordinal.
    assert tt._transcript_rows is not None
    by_text = {row["text"]: row["speaker_idx"] for row in tt._transcript_rows}
    assert by_text["Hello there."] == 0  # renamed row keeps its pre-rename ordinal/badge
    assert by_text["Hi, how are you?"] == 1  # untouched speaker unaffected
    assert all(row["speaker_idx"] is not None for row in tt._transcript_rows), (
        "a rename must never push a previously-attributed row into the "
        "neutral '?' bucket"
    )
    updated = json.loads(open(json_path, encoding="utf-8").read())
    assert updated[0]["speaker"] == "Nikolai"


# ---------------------------------------------------------------- QA 2026-09-14: adversarial findings


def test_dialog_save_shows_warning_instead_of_crashing_on_profile_write_race(qapp, tmp_path, monkeypatch):
    """Regression test for QA finding #1 (2026-09-14):
    two "Save this voice as a profile" actions racing on the same profile
    file (e.g. two Scribby windows/processes saving the same speaker name
    within the same moment) can make speaker_profiles._write()'s
    os.replace() raise a raw PermissionError on Windows -- confirmed live
    with a 10-thread race against the real module. Before the fix,
    RenameSpeakersDialog._on_save() only caught
    speaker_profiles.SpeakerProfileError, so a PermissionError propagated
    out of the Qt slot uncaught instead of surfacing the same graceful
    warning every other write failure in this dialog already gets."""
    from PySide6.QtWidgets import QMessageBox

    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=True)
    dialog._fields["Speaker 1"].setText("Nikolai")
    dialog._save_profile_checks["Speaker 1"].setChecked(True)

    def _raise_permission_error(*_a, **_k):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(speaker_profiles, "create_or_update_profile", _raise_permission_error)
    calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: calls.append(a))

    dialog._on_save()  # must not raise

    assert len(calls) == 1
    dialog.deleteLater()


def _answer_replace_questions(monkeypatch, answers):
    """Answers each Replace question from `answers`, then Cancel; returns the texts shown."""
    from PySide6.QtWidgets import QMessageBox

    asked = []

    def _answer(box):
        replace = len(asked) < len(answers) and answers[len(asked)]
        asked.append(box.text())
        assert box.defaultButton() == box.escapeButton()
        button = next(b for b in box.buttons() if b.text() == "Replace") if replace else box.escapeButton()
        button.click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", _answer)
    return asked


def _dialog_with_two_rows_saved_as_nikolai(tmp_path):
    speakers_json_path = _write_speakers_json(
        tmp_path, {"Speaker 1": [1.0, 0.0, 0.0], "Speaker 2": [0.0, 1.0, 0.0]})
    dialog = _dialog(tmp_path, _write_json(tmp_path, RESULTS_TWO_SPEAKERS),
                     speakers_json_path=speakers_json_path, speaker_id_enabled=True)
    for speaker, name in (("Speaker 1", "Nikolai"), ("Speaker 2", "nikolai")):
        dialog._fields[speaker].setText(name)
        dialog._save_profile_checks[speaker].setChecked(True)
    return dialog


@pytest.mark.parametrize("unreadable", [False, True])
def test_save_stopped_by_the_profile_check_writes_nothing(qapp, tmp_path, monkeypatch, unreadable):
    """Stopped by Cancel on the question about the second row, or by an unreadable profiles folder."""
    from PySide6.QtWidgets import QMessageBox

    dialog = _dialog_with_two_rows_saved_as_nikolai(tmp_path)
    asked = _answer_replace_questions(monkeypatch, [False])
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a))
    if unreadable:
        def _denied():
            raise PermissionError(13, "Access is denied")
        monkeypatch.setattr(speaker_profiles, "list_profiles", _denied)

    dialog._on_save()

    assert (len(asked), len(warnings)) == ((0, 1) if unreadable else (1, 0))
    assert not os.path.exists(speaker_profiles.SPEAKER_PROFILES_DIR)
    assert transcript_export.load_result_json(dialog._json_path) == RESULTS_TWO_SPEAKERS
    assert dialog.result() != dialog.DialogCode.Accepted
    dialog.deleteLater()


@pytest.mark.parametrize("first_row_error,asked_about", [
    (None, ["Speaker 2", "Speaker 1", "Speaker 2"]),
    (PermissionError(13, "Access is denied"), ["Speaker 2", "Speaker 2"]),
    (speaker_profiles.SpeakerProfileError("Timed out"), ["Speaker 2", "Speaker 2"]),
])
def test_a_profile_created_after_the_check_is_not_replaced_without_asking(
        qapp, tmp_path, monkeypatch, first_row_error, asked_about):
    from PySide6.QtWidgets import QMessageBox

    dialog = _dialog_with_two_rows_saved_as_nikolai(tmp_path)
    asked = _answer_replace_questions(monkeypatch, [True])
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    real_save = speaker_profiles.create_or_update_profile
    calls = []

    def _save_after_another_window(*args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            real_save("Nikolai", [0.0, 0.0, 1.0])
            if first_row_error is not None:
                raise first_row_error
        return real_save(*args, **kwargs)

    monkeypatch.setattr(speaker_profiles, "create_or_update_profile", _save_after_another_window)
    dialog._on_save()

    (profile,) = speaker_profiles.list_profiles()
    assert profile.embedding == [0.0, 0.0, 1.0]
    assert [text[-len("Speaker 1?"):-1] for text in asked] == asked_about
    dialog.deleteLater()


@pytest.mark.parametrize("replace", [False, True])
def test_saving_under_an_existing_profile_name_asks_before_replacing(qapp, tmp_path, monkeypatch, replace):
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [0.0, 1.0, 0.0]})
    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=True)
    dialog._fields["Speaker 1"].setText(" nikolai ")
    dialog._save_profile_checks["Speaker 1"].setChecked(True)
    asked = _answer_replace_questions(monkeypatch, [replace])
    dialog._on_save()

    assert len(asked) == 1 and "nikolai" in asked[0] and "Speaker 1" in asked[0]
    (profile,) = speaker_profiles.list_profiles()
    assert profile.embedding == ([0.0, 1.0, 0.0] if replace else [1.0, 0.0, 0.0])
    assert (transcript_export.load_result_json(json_path) == RESULTS_TWO_SPEAKERS) is not replace
    assert (dialog.result() == dialog.DialogCode.Accepted) is replace
    dialog.deleteLater()


def test_saving_a_voice_profile_records_its_sidecar_so_delete_can_forget_it(qapp, tmp_path):
    """2026-11-05 (voiceprint-retention fix): the dialog must hand the
    sidecar path + speaker key to create_or_update_profile(), otherwise
    deleting the profile later can't remove the same voiceprint from the
    <name>_speakers.json it was saved from."""
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(
        tmp_path, {"Speaker 1": [1.0, 0.0, 0.0], "Speaker 2": [0.0, 1.0, 0.0]})
    dialog = _dialog(tmp_path, json_path, speakers_json_path=speakers_json_path, speaker_id_enabled=True)
    dialog._fields["Speaker 1"].setText("Nikolai")
    dialog._save_profile_checks["Speaker 1"].setChecked(True)
    dialog._on_save()
    dialog.deleteLater()

    (profile,) = speaker_profiles.list_profiles()
    assert (profile.name, profile.embedding) == ("Nikolai", [1.0, 0.0, 0.0])
    assert [(s.path, s.speaker) for s in profile.sources] == [
        (os.path.abspath(speakers_json_path), "Speaker 1")]

    speaker_profiles.delete_profile(profile.id)

    with open(speakers_json_path, encoding="utf-8") as f:
        assert json.load(f) == {"Speaker 2": [0.0, 1.0, 0.0]}
