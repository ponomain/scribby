# coding: utf-8
"""Defect B (2026-11-03): after a run, TaskTab used to derive every result
path (Open result / transcript / Rename speakers / exports / summary, and
the "_en" Translate suffix) from the CURRENT output-dir field and Settings,
not from what the run actually used -- so changing either during or after a
run pointed the UI at another run's files (or at nothing). The run's
effective inputs are now snapshotted at start (TaskTab._run_snapshot).

Second half of the same defect: re-running the same file silently replaced
its previous outputs, including the user's speaker renames. Chosen
behavior: Start asks before replacing a result whose speakers were renamed
(the only part of the output that is the user's own work -- an unedited
result is reproducible by just running again, so that case is not asked
about); answering No starts nothing, and inside a batch it skips to the next
queued file instead of stalling the queue.

TranscribeWorker is faked at task_tab's module level, same convention as
test_batch_queue.py."""
import json
import os

import pytest
from PySide6.QtWidgets import QMessageBox

import task_tab
from task_tab import QueuedFile


class _NullSignal:
    def connect(self, _slot):
        pass


class FakeTranscribeWorker:
    instances = []

    def __init__(self, args, parent=None, offline=False):
        self.args = args
        self.started = False
        self.line_received = _NullSignal()
        self.finished_with_code = _NullSignal()
        self.finished = _NullSignal()  # QThread.finished
        FakeTranscribeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return False

    def stop(self):
        pass


@pytest.fixture(autouse=True)
def fake_worker(monkeypatch):
    FakeTranscribeWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)


RESULTS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "hi", "words": []},
    {"start": 1.0, "end": 2.0, "speaker": "Speaker 2", "text": "hello", "words": []},
]


def _write_result(tt, snapshot=None, results=RESULTS):
    folder, txt_path, srt_path = tt._expected_output_paths(snapshot)
    os.makedirs(folder, exist_ok=True)
    with open(tt._expected_json_path(snapshot), "w", encoding="utf-8") as f:
        json.dump(results, f)
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:01,000\nSpeaker 1: hi\n\n")
    return folder


def _audio(tmp_path, name="clip.wav"):
    p = tmp_path / name
    p.write_bytes(b"")
    return str(p)


# ---------------------------------------------------------------- snapshot of the run's paths

def test_result_paths_follow_the_run_not_settings_changed_mid_run(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_file_chosen(_audio(tmp_path))
    tt.output_dir_edit.setText(str(tmp_path / "run_out"))
    tt.settings_tab.translate_switch.setChecked(False)
    tt._start_transcription_worker()
    run_folder = _write_result(tt)

    # The user changes both while the run is in flight / after it.
    tt.output_dir_edit.setText(str(tmp_path / "somewhere_else"))
    tt.settings_tab.translate_switch.setChecked(True)
    tt._worker = None
    tt._on_finished(0)

    folder, txt_path, _ = tt._expected_output_paths()
    assert folder == run_folder
    assert not os.path.basename(txt_path).startswith("clip_en")
    assert tt._transcript_rows, "rows must be read from the run's own output"
    assert tt.rename_speakers_btn.isEnabled() is True
    assert tt._expected_json_path() == os.path.join(run_folder, "clip_result.json")


def test_translate_suffix_comes_from_the_queued_snapshot_the_run_used(main_window, tmp_path):
    tt = main_window.task_tab
    tt.settings_tab.translate_switch.setChecked(False)
    sc = dict(tt.settings_tab.collect())
    sc["translate"] = True
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    tt._batch_queue = [QueuedFile(_audio(tmp_path, "queued.wav"), sc)]

    tt._maybe_advance_queue()

    assert FakeTranscribeWorker.instances, "the queued file must have started"
    assert "translate" in FakeTranscribeWorker.instances[-1].args
    _, txt_path, _ = tt._expected_output_paths()
    assert os.path.basename(txt_path) == "queued_en_transcript_speakers.txt"


def test_without_any_run_the_paths_still_follow_the_current_inputs(main_window, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = _audio(tmp_path)
    tt.output_dir_edit.setText(str(tmp_path / "a"))
    assert tt._expected_output_paths()[0] == os.path.join(str(tmp_path / "a"), "clip")


# ---------------------------------------------------------------- re-run over renamed speakers

def _questions(monkeypatch, answer):
    """Answers the overwrite prompt with `answer`; anything else (the
    fake CPU-only test system's "Run anyway?" hardware prompt) with Yes."""
    asked = []

    def question(*a, **k):
        if "Run anyway?" in a[2]:
            return QMessageBox.StandardButton.Yes
        asked.append(a)
        return answer

    monkeypatch.setattr(QMessageBox, "question", question)
    return asked


def test_rerun_over_renamed_speakers_asks_and_no_keeps_the_result(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt._on_file_chosen(_audio(tmp_path))
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    renamed = [dict(r, speaker="Alice") if r["speaker"] == "Speaker 1" else r for r in RESULTS]
    _write_result(tt, results=renamed)
    asked = _questions(monkeypatch, QMessageBox.StandardButton.No)

    tt._on_run_clicked()

    assert len(asked) == 1
    assert "renamed" in asked[0][2].lower() or "speaker" in asked[0][2].lower()
    assert FakeTranscribeWorker.instances == [], "No must not start a run that overwrites the edits"
    with open(tt._expected_json_path(), encoding="utf-8") as f:
        assert json.load(f) == renamed


def test_rerun_over_renamed_speakers_yes_runs(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt._on_file_chosen(_audio(tmp_path))
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    _write_result(tt, results=[dict(RESULTS[0], speaker="Alice")])
    _questions(monkeypatch, QMessageBox.StandardButton.Yes)

    tt._on_run_clicked()

    assert len(FakeTranscribeWorker.instances) == 1


def test_rerun_over_an_unedited_result_does_not_ask(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt._on_file_chosen(_audio(tmp_path))
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    _write_result(tt, results=RESULTS + [dict(RESULTS[0], speaker="Unknown")])
    asked = _questions(monkeypatch, QMessageBox.StandardButton.No)

    tt._on_run_clicked()

    assert asked == []
    assert len(FakeTranscribeWorker.instances) == 1


def test_declining_the_overwrite_inside_a_batch_skips_to_the_next_file(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    first = _audio(tmp_path, "first.wav")
    second = _audio(tmp_path, "second.wav")
    tt.audio_path = first
    _write_result(tt, results=[dict(RESULTS[0], speaker="Alice")])
    sc = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(first, sc), QueuedFile(second, sc)]
    tt.audio_path = None
    _questions(monkeypatch, QMessageBox.StandardButton.No)

    tt._maybe_advance_queue()

    assert [w.args[-1] for w in FakeTranscribeWorker.instances] == [second]
    assert tt._batch_queue == []


# ---------------------------------------------------------------- "Run anyway?" declined

def _run_anyway_answers(tt, monkeypatch, *answers):
    """Plants a critical (⛔) banner warning so Start asks "Serious warnings
    ... Run anyway?", and answers that prompt with `answers` in order;
    anything else with Yes. A GPU warning, not the missing-token one: since
    the first-run token flow (2026-11-24) a missing token opens the setup
    dialog instead and is never quoted by this box."""
    original = task_tab.TaskTab._revalidate

    def revalidate_with_gpu_warning(self):
        original(self)
        self._hw_warnings.append("⛔ GPU is selected, but no working CUDA was detected (test).")

    monkeypatch.setattr(task_tab.TaskTab, "_revalidate", revalidate_with_gpu_warning)
    tt._revalidate()
    assert any(w.startswith("⛔") for w in tt.hw_warnings), "needs a critical warning to gate Start"
    pending = list(answers)
    asked = []

    def question(*a, **k):
        if "Run anyway?" in a[2]:
            asked.append(a[2])
            return pending.pop(0)
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", question)
    return asked


def test_declining_run_anyway_during_auto_advance_skips_to_the_next_file(main_window, monkeypatch, tmp_path):
    """Used to stall: No returned with the batch's next file never started
    and the declined file's snapshot still staged."""
    tt = main_window.task_tab
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    first = _audio(tmp_path, "first.wav")
    second = _audio(tmp_path, "second.wav")
    sc = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(first, sc), QueuedFile(second, sc)]
    asked = _run_anyway_answers(tt, monkeypatch, QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)

    tt._maybe_advance_queue()

    assert len(asked) == 2, "the next queued file must be offered too"
    assert [w.args[-1] for w in FakeTranscribeWorker.instances] == [second]
    assert tt._batch_queue == []
    assert tt._active_run_settings is None


def test_declined_queued_snapshot_does_not_leak_into_the_next_manual_run(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    tt.settings_tab.translate_switch.setChecked(False)
    queued = dict(tt.settings_tab.collect())
    queued["translate"] = True
    only = _audio(tmp_path, "only.wav")
    tt._batch_queue = [QueuedFile(only, queued)]
    tt._batch_active = True
    _run_anyway_answers(tt, monkeypatch, QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)

    tt._maybe_advance_queue()

    assert FakeTranscribeWorker.instances == []
    assert tt._active_run_settings is None
    assert tt._batch_active is False, "the batch is over once its last file was declined"

    tt._on_run_clicked()  # manual Start on the same, now current file

    assert len(FakeTranscribeWorker.instances) == 1
    assert "translate" not in FakeTranscribeWorker.instances[0].args, \
        "the manual run must use live Settings, not the declined queued snapshot"


def test_declining_run_anyway_on_a_manual_start_keeps_the_queue_waiting(main_window, monkeypatch, tmp_path):
    """Judgment call: on a manual Start, No means "not now" -- nothing
    starts, queued files are not auto-started behind the user's back."""
    tt = main_window.task_tab
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    tt._on_files_chosen([_audio(tmp_path, "a.wav"), _audio(tmp_path, "b.wav")])
    _run_anyway_answers(tt, monkeypatch, QMessageBox.StandardButton.No)

    tt._on_run_clicked()

    assert FakeTranscribeWorker.instances == []
    assert [item.path for item in tt._batch_queue] == [_audio(tmp_path, "b.wav")]


def test_a_queued_file_deleted_before_its_turn_is_skipped_not_stalled(main_window, monkeypatch, tmp_path):
    """Same stall through the other early return in _on_run_clicked: the
    queued file no longer exists when auto-advance reaches it."""
    tt = main_window.task_tab
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    gone = str(tmp_path / "gone.wav")  # never created
    second = _audio(tmp_path, "second.wav")
    sc = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(gone, sc), QueuedFile(second, sc)]

    tt._maybe_advance_queue()

    assert [w.args[-1] for w in FakeTranscribeWorker.instances] == [second]
    assert tt._active_run_settings is None
