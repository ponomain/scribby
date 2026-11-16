# coding: utf-8
"""Tests for feature-roadmap.md Phase A #4 (rename speakers in the GUI).

Covers:
- transcript_export.py's pure-Python helpers (distinct speakers, applying a
  rename mapping, JSON round-trip, TXT/SRT/VTT regeneration) directly,
  against a real file on disk (tmp_path), not just in-memory lists.
- RenameSpeakersDialog's empty-state handling (no JSON / missing JSON) and
  its Save path against a real _result.json.
- TaskTab's path helpers (_expected_json_path/_expected_vtt_path) and the
  Rename-speakers button's enable/disable gating.

A regression guard that transcript_export.py's exporters stay byte-
identical to transcribe_with_speakers.py's own (the two intentionally
duplicated copies, see transcript_export.py's module docstring) lives in
the root suite: tests/test_export_parity.py (runs under venv312, the only
venv that can import transcribe_with_speakers.py at all).
"""
import json
import os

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


# ---------------------------------------------------------------- transcript_export: loading

def test_load_result_json_returns_none_for_missing_file(tmp_path):
    assert transcript_export.load_result_json(str(tmp_path / "nope.json")) is None


def test_load_result_json_returns_none_for_falsy_path():
    assert transcript_export.load_result_json(None) is None
    assert transcript_export.load_result_json("") is None


def test_load_result_json_returns_none_for_corrupted_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not valid json", encoding="utf-8")
    assert transcript_export.load_result_json(str(path)) is None


def test_load_result_json_round_trips_real_file(tmp_path):
    path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    loaded = transcript_export.load_result_json(path)
    assert loaded == RESULTS_TWO_SPEAKERS


# ---------------------------------------------------------------- transcript_export: distinct_speakers

def test_distinct_speakers_preserves_first_appearance_order():
    assert transcript_export.distinct_speakers(RESULTS_TWO_SPEAKERS) == ["Speaker 1", "Speaker 2"]


def test_distinct_speakers_collapses_repeated_labels_to_one_entry():
    results = [
        {"speaker": "Speaker 1", "text": "a"},
        {"speaker": "Speaker 1", "text": "b"},
        {"speaker": "Speaker 1", "text": "c"},
    ]
    assert transcript_export.distinct_speakers(results) == ["Speaker 1"]


def test_distinct_speakers_empty_list_gives_empty_list():
    assert transcript_export.distinct_speakers([]) == []
    assert transcript_export.distinct_speakers(None) == []


# ---------------------------------------------------------------- transcript_export: apply_speaker_renames

def test_apply_speaker_renames_maps_matching_entries():
    renamed = transcript_export.apply_speaker_renames(
        RESULTS_TWO_SPEAKERS, {"Speaker 1": "Alice", "Speaker 2": "Bob"}
    )
    assert [e["speaker"] for e in renamed] == ["Alice", "Bob", "Alice"]
    # Non-speaker fields untouched.
    assert [e["text"] for e in renamed] == [e["text"] for e in RESULTS_TWO_SPEAKERS]


def test_apply_speaker_renames_two_entries_sharing_original_label_both_renamed():
    results = [
        {"speaker": "Speaker 1", "text": "a"},
        {"speaker": "Speaker 2", "text": "b"},
        {"speaker": "Speaker 1", "text": "c"},
    ]
    renamed = transcript_export.apply_speaker_renames(results, {"Speaker 1": "Nikolai"})
    assert [e["speaker"] for e in renamed] == ["Nikolai", "Speaker 2", "Nikolai"]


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


# ---------------------------------------------------------------- transcript_export: save + regenerate

def test_save_result_json_writes_readable_json(tmp_path):
    path = tmp_path / "out_result.json"
    transcript_export.save_result_json(RESULTS_TWO_SPEAKERS, str(path))
    assert json.loads(path.read_text(encoding="utf-8")) == RESULTS_TWO_SPEAKERS


def test_regenerate_exports_writes_renamed_speaker_into_all_three_formats(tmp_path):
    renamed = transcript_export.apply_speaker_renames(
        RESULTS_TWO_SPEAKERS, {"Speaker 1": "Nikolai"}
    )
    txt_path = tmp_path / "out.txt"
    srt_path = tmp_path / "out.srt"
    vtt_path = tmp_path / "out.vtt"
    transcript_export.regenerate_exports(renamed, str(txt_path), str(srt_path), str(vtt_path))

    txt = txt_path.read_text(encoding="utf-8")
    srt = srt_path.read_text(encoding="utf-8")
    vtt = vtt_path.read_text(encoding="utf-8")

    assert "Nikolai: Hello there." in txt
    assert "Speaker 2: Hi, how are you?" in txt
    assert "Nikolai: Doing fine." in txt
    assert "Speaker 1" not in txt  # fully replaced, not just added alongside

    assert "Nikolai: Hello there." in srt
    assert vtt.startswith("WEBVTT\n\n")
    assert "Nikolai: Hello there." in vtt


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
    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True,
    )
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
    assert [e["speaker"] for e in updated] == ["Nikolai", "Speaker 2", "Nikolai"]
    assert "Nikolai: Hello there." in txt_path.read_text(encoding="utf-8")
    assert "Nikolai: Hello there." in srt_path.read_text(encoding="utf-8")
    assert "Nikolai: Hello there." in vtt_path.read_text(encoding="utf-8")
    dialog.deleteLater()


def test_dialog_save_with_no_actual_changes_leaves_saved_false(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True,
    )
    dialog._on_save()  # fields untouched -- same as their pre-filled originals
    assert dialog.saved is False
    dialog.deleteLater()


def test_dialog_save_blank_field_keeps_original_name_not_empty_string(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True,
    )
    dialog._fields["Speaker 1"].setText("   ")  # blank after strip()
    dialog._on_save()
    updated = json.loads(open(json_path, encoding="utf-8").read())
    assert updated[0]["speaker"] == "Speaker 1"
    dialog.deleteLater()


# ---------------------------------------------------------------- RenameSpeakersDialog + B2 (voice ID)

import threading
import time

import pytest

import speaker_profiles


@pytest.fixture(autouse=True)
def isolated_speaker_profiles_dir(tmp_path, monkeypatch):
    """Same isolation rationale as gui_pyside/tests/test_speaker_profiles.py
    -- every test in this section that saves a profile must never touch
    the real %APPDATA%/Scribby/speaker_profiles/."""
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
    (speaker-identity-plan.md Section 4)."""
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=False,
    )

    assert dialog._fields["Speaker 1"].text() == "Speaker 1"  # not pre-filled with "Nikolai"
    assert dialog._save_profile_checks == {}
    dialog.deleteLater()


def test_dialog_prefills_suggestion_and_shows_checkbox_when_enabled(qapp, tmp_path):
    speaker_profiles.create_or_update_profile("Nikolai", [1.0, 0.0, 0.0])
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(
        tmp_path, {"Speaker 1": [1.0, 0.01, 0.0], "Speaker 2": [0.0, 1.0, 0.0]})

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=True,
    )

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

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=True,
    )

    assert "Speaker 1" in dialog._save_profile_checks
    assert "Speaker 2" not in dialog._save_profile_checks
    dialog.deleteLater()


def test_dialog_checked_checkbox_saves_profile_on_save(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=True,
    )
    dialog._fields["Speaker 1"].setText("Nikolai")
    dialog._save_profile_checks["Speaker 1"].setChecked(True)
    dialog._on_save()

    saved = speaker_profiles.list_profiles()
    assert [p.name for p in saved] == ["Nikolai"]
    assert saved[0].embedding == [1.0, 0.0, 0.0]
    dialog.deleteLater()


def test_dialog_unchecked_checkbox_does_not_save_profile(qapp, tmp_path):
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(tmp_path, {"Speaker 1": [1.0, 0.0, 0.0]})

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=True,
    )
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

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=str(tmp_path / "clip_speakers.json"), speaker_id_enabled=True,
    )

    assert dialog._fields["Speaker 1"].text() == "Speaker 1"
    assert dialog._save_profile_checks == {}
    dialog.deleteLater()


# ---------------------------------------------------------------- TaskTab wiring

def test_expected_json_path_matches_engine_naming(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    json_path = tt._expected_json_path()
    assert json_path == os.path.join(r"C:\fake\out", "interview", "interview_result.json")


def test_expected_vtt_path_matches_engine_naming(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    vtt_path = tt._expected_vtt_path()
    assert vtt_path == os.path.join(
        r"C:\fake\out", "interview", "interview_transcript_speakers.vtt"
    )


def test_expected_json_path_none_without_audio(main_window):
    tt = main_window.task_tab
    tt.audio_path = None
    assert tt._expected_json_path() is None
    assert tt._expected_vtt_path() is None


def test_expected_json_path_accounts_for_translate_suffix(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    tt.settings_tab.translate_switch.setChecked(True)
    json_path = tt._expected_json_path()
    assert json_path == os.path.join(
        r"C:\fake\out", "interview_en", "interview_en_result.json"
    )


def test_rename_button_disabled_until_a_run_finishes(main_window):
    tt = main_window.task_tab
    assert tt.rename_speakers_btn.isEnabled() is False


def test_rename_button_enabled_when_result_json_exists_after_a_run(main_window, tmp_path):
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
    assert tt.rename_speakers_btn.isEnabled() is True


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

    # FIXED (was a documented regression): _open_rename_dialog() used to
    # refresh tt._transcript_rows by re-parsing the just-regenerated .srt
    # via parse_srt_transcript(), whose _SPEAKER_PREFIX_RE only recognizes
    # the engine's own literal "Speaker N"/"Unknown" prefixes. A custom name
    # like "Nikolai" doesn't match that regex, so the renamed line used to
    # come back with speaker_idx=None -- the same neutral "?" bucket a
    # genuinely-unknown speaker gets -- losing its colored badge and its own
    # filter chip in TranscriptWindow even though the underlying data was
    # correct. _open_rename_dialog() now calls load_transcript_rows(), which
    # reads the just-rewritten _result.json directly (task_tab.py's
    # transcript_rows_from_json(): speaker_idx by first-appearance order of
    # distinct `speaker` strings, not by parsing a "Speaker N" numeral) --
    # "Speaker 1" renamed to "Nikolai" is still the first speaker
    # encountered, so it keeps ordinal 0, i.e. the exact badge/filter chip
    # it had before the rename. "Speaker 2" (untouched) stays ordinal 1.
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
    """Regression test for qa-adversarial-findings-2026-09-14.md finding #1:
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

    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=True,
    )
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


def test_concurrent_create_or_update_profile_never_duplicates_a_profile_name(tmp_path, monkeypatch):
    """Regression test for the FIX of qa-adversarial-findings-2026-09-14.md
    finding #1: speaker_profiles.create_or_update_profile() now holds a
    cross-process file lock (_ProfilesLock) around its whole "look up
    existing profile by name, then write" sequence, so two callers racing
    to save the SAME speaker name can no longer both decide "no existing
    profile with this name" before either has written.

    First tried as a real 10-thread race (see this test's own git history --
    it genuinely reproduced the duplicate live in the QA session's
    throwaway script before the fix), but flaky as an automated test: OS
    thread scheduling doesn't reliably land two threads in the exact TOCTOU
    window every run. Rewritten here as a REAL 2-thread race with a
    threading.Barrier (both threads call create_or_update_profile() at
    genuinely the same instant, not sequentially) plus a deterministic
    widening of the critical section (speaker_profiles._write() patched to
    sleep briefly) so the two threads are guaranteed to actually contend
    for the lock on every run, rather than relying on scheduling luck to
    even exercise the race -- this is what makes the test itself
    deterministic, not the outcome being pre-decided by a mock of the
    function under test (the flaw the old xfail version's monkeypatch had:
    it bypassed the real check entirely instead of exercising the lock)."""
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(tmp_path / "profiles"))

    real_write = speaker_profiles._write

    def _slow_write(*args, **kwargs):
        time.sleep(0.05)  # widen the TOCTOU window the lock must close
        return real_write(*args, **kwargs)

    monkeypatch.setattr(speaker_profiles, "_write", _slow_write)

    barrier = threading.Barrier(2)
    errors = []

    def _worker(embedding):
        barrier.wait(timeout=5)
        try:
            speaker_profiles.create_or_update_profile("Nikolai", embedding)
        except Exception as e:  # noqa: BLE001 -- surfaced via `errors` below, not swallowed
            errors.append(e)

    threads = [
        threading.Thread(target=_worker, args=([1.0, 0.0, 0.0],)),
        threading.Thread(target=_worker, args=([0.0, 1.0, 0.0],)),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
        assert not t.is_alive(), "a racing create_or_update_profile() call never returned"

    assert not errors, f"racing create_or_update_profile() calls raised: {errors}"

    names = [p.name for p in speaker_profiles.list_profiles()]
    assert names.count("Nikolai") == 1, (
        f"expected exactly one 'Nikolai' profile after two racing saves of "
        f"the same name, found {names.count('Nikolai')} -- see "
        f"qa-adversarial-findings-2026-09-14.md finding #1"
    )


def test_profile_with_nan_and_infinity_embedding_loads_without_crashing_and_never_matches(
    tmp_path, monkeypatch,
):
    """Regression test for qa-adversarial-findings-2026-09-14.md finding #2:
    Python's json module accepts the non-standard NaN/Infinity/-Infinity
    literals by default, so a hand-edited or corrupted profile file with a
    malformed embedding containing them loads successfully instead of
    being skipped like a genuinely unparseable file. Confirms the actual
    (safe) degrade: list_profiles() still returns it (documented as
    accepted, not fixed -- NaN/Infinity comparisons are always False in
    Python, so this profile can structurally never win a cosine-similarity
    match), and suggest_matches() neither crashes nor produces a spurious
    match because of it."""
    profiles_dir = tmp_path / "profiles"
    profiles_dir.mkdir()
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(profiles_dir))
    (profiles_dir / "evil.json").write_text(
        '{"name": "NaNSpeaker", "embedding": [NaN, Infinity, -Infinity, 1.0], '
        '"created": "x", "updated": "x"}',
        encoding="utf-8",
    )

    profiles = speaker_profiles.list_profiles()
    assert [p.name for p in profiles] == ["NaNSpeaker"]

    suggestions = speaker_profiles.suggest_matches({"Speaker 1": [1.0, 2.0, 3.0, 4.0]})
    assert suggestions == {}  # never spuriously matched, never raised


def test_suggest_matches_with_a_large_number_of_profiles_completes_quickly(tmp_path, monkeypatch):
    """Adversarial scale check for qa-adversarial-findings-2026-09-14.md:
    suggest_matches() is O(profiles x speakers x dimension) with plain
    stdlib math, no early exit or indexing -- confirms it degrades to
    "slow" rather than "hangs" at a profile count well beyond anything a
    real single user would accumulate (a few thousand saved voices)."""
    import time

    profiles_dir = tmp_path / "profiles"
    profiles_dir.mkdir()
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(profiles_dir))
    for i in range(2000):
        speaker_profiles.create_or_update_profile(f"Speaker-{i}", [float(i % 7), float(i % 5), 1.0])

    t0 = time.time()
    suggestions = speaker_profiles.suggest_matches({"Speaker 1": [1.0, 2.0, 1.0]})
    elapsed = time.time() - t0
    assert elapsed < 5.0, f"suggest_matches() took {elapsed:.2f}s against 2000 profiles"
    assert isinstance(suggestions, dict)


@pytest.mark.parametrize("raw_name", [
    "../../evil",
    "..\\..\\evil",
    'con',  # Windows-reserved device name
    '<>:"/\\|?*',  # every Windows-illegal filename character, none else
    "\x00\x01\x02",  # control characters only
])
def test_create_or_update_profile_with_path_traversal_or_illegal_characters_in_name(
    raw_name, tmp_path, monkeypatch,
):
    """Adversarial names for qa-adversarial-findings-2026-09-14.md: a
    speaker name that is (or slugifies to) a path-traversal shape, a
    Windows-reserved device name, every Windows-illegal filename
    character, or pure control characters must never escape
    SPEAKER_PROFILES_DIR or crash -- _slugify()'s `[^a-z0-9]+` allowlist
    already strips everything but lowercase letters/digits, so this test
    pins that behavior down rather than trusting the allowlist by
    inspection alone."""
    profiles_dir = tmp_path / "profiles"
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(profiles_dir))

    info = speaker_profiles.create_or_update_profile(raw_name, [1.0, 0.0])

    saved_path = os.path.join(str(profiles_dir), f"{info.id}.json")
    assert os.path.isfile(saved_path)
    assert os.path.abspath(saved_path).startswith(os.path.abspath(str(profiles_dir)))
    assert speaker_profiles.list_profiles()[0].name == raw_name.strip()


def test_saving_a_voice_profile_records_its_sidecar_so_delete_can_forget_it(qapp, tmp_path):
    """2026-11-05 (SECURITY-TRUST-BOUNDARY.md §5): the dialog must hand the
    sidecar path + speaker key to create_or_update_profile(), otherwise
    deleting the profile later can't remove the same voiceprint from the
    <name>_speakers.json it was saved from."""
    json_path = _write_json(tmp_path, RESULTS_TWO_SPEAKERS)
    speakers_json_path = _write_speakers_json(
        tmp_path, {"Speaker 1": [1.0, 0.0, 0.0], "Speaker 2": [0.0, 1.0, 0.0]})
    dialog = RenameSpeakersDialog(
        json_path, str(tmp_path / "out.txt"), str(tmp_path / "out.srt"), str(tmp_path / "out.vtt"),
        dark=True, speakers_json_path=speakers_json_path, speaker_id_enabled=True,
    )
    dialog._fields["Speaker 1"].setText("Nikolai")
    dialog._save_profile_checks["Speaker 1"].setChecked(True)
    dialog._on_save()
    dialog.deleteLater()

    (profile,) = speaker_profiles.list_profiles()
    assert [(s.path, s.speaker) for s in profile.sources] == [
        (os.path.abspath(speakers_json_path), "Speaker 1")]

    speaker_profiles.delete_profile(profile.id)

    with open(speakers_json_path, encoding="utf-8") as f:
        assert json.load(f) == {"Speaker 2": [0.0, 1.0, 0.0]}
