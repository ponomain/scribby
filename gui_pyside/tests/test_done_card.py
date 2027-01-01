# coding: utf-8
"""Which page TaskTab shows before, during and after a run, and the
"Transcript ready" card. Visibility is read through isHidden(): the window is
never shown here."""
import json
import os

import pytest

import task_tab
from gui_test_helpers import FakeSummarizeWorker, FakeTranscribeWorker, audio

ROWS = [{"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "hello"}]


@pytest.fixture
def tt(main_window, monkeypatch, tmp_path):
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    tab = main_window.task_tab
    monkeypatch.setattr(tab, "_passes_hf_access_gate", lambda: True)
    tab.output_dir_edit.setText(str(tmp_path / "out"))
    tab.settings_tab.summary_switch.setChecked(False)
    return tab


def _finish(tt, code=0, rows=ROWS):
    """Ends the run in progress, with the result file a real engine leaves."""
    if code == 0:
        path = tt._expected_json_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f)
    tt._on_finished(code)


def _run(tt, path, code=0, rows=ROWS):
    tt._on_files_chosen([path])
    tt._on_run_clicked()
    _finish(tt, code, rows)


def _page(tt):
    """(card, progress, log) visible."""
    return (not tt.done_card.isHidden(), not tt.progress_bar.isHidden(), not tt.result_card.isHidden())


CARD, RUN, IDLE = (True, False, False), (False, True, True), (False, False, False)


def _is_main(btn):
    return task_tab.th.ACC_SOLID in btn.styleSheet()


def test_only_start_is_offered_before_the_first_run(tt, tmp_path):
    for _ in range(2):
        assert _page(tt) == IDLE
        assert tt.percent_label.isHidden() and tt.overall_caption.isHidden() and tt.timing_label.isHidden()
        tt._on_files_chosen([audio(tmp_path, "a.wav")])
    assert _is_main(tt.run_btn)


def test_success_shows_the_card_with_collapsed_details(tt, tmp_path):
    tt._on_files_chosen([audio(tmp_path, "a.wav")])
    tt._on_run_clicked()
    assert _page(tt) == RUN
    _finish(tt)

    assert _page(tt) == CARD
    assert tt.done_card.name_label.text() == "a.wav"
    assert tt.done_card.isAncestorOf(tt.rename_speakers_btn) and tt.rename_speakers_btn.isEnabled()
    assert _is_main(tt.open_transcript_btn) and not _is_main(tt.run_btn)
    tt.done_card.details_btn.click()
    assert _page(tt) == (True, False, True) and not tt.timing_label.isHidden()


@pytest.mark.parametrize("stopped", [False, True], ids=["error", "stop"])
def test_failed_or_stopped_run_shows_the_log_not_the_card(tt, tmp_path, stopped):
    _run(tt, audio(tmp_path, "a.wav"))
    tt._on_run_clicked()
    tt._worker.stop_requested = lambda: stopped
    _finish(tt, code=1)
    assert _page(tt) == RUN
    assert tt.status_label.text().startswith("Stopped." if stopped else "Stopped with an error")


def test_queue_shows_the_card_during_a_summary_and_after_the_last_file(tt, tmp_path):
    tt._on_files_chosen([audio(tmp_path, "a.wav"), audio(tmp_path, "b.wav")])
    tt._on_run_clicked()
    tt.settings_tab.summary_switch.setChecked(True)
    _finish(tt)
    assert tt._summarize_worker is not None and _page(tt) == CARD  # a.wav's summary, b.wav waits
    assert tt.done_card.name_label.text() == "a.wav" and tt.export_docx_btn.isEnabled()
    assert tt.done_card.summary_label.text() == "Writing the summary… 0%"
    assert "Stop" in tt.run_btn.text() and tt.run_btn.isEnabled() and not tt.queue_card.isHidden()
    tt.settings_tab.summary_switch.setChecked(False)
    tt._on_summary_finished_ok("text")
    assert tt._worker is not None and _page(tt) == RUN
    _finish(tt)
    assert _page(tt) == CARD and tt.done_card.name_label.text() == "b.wav"


def test_a_paused_queue_shows_the_last_finished_file(tt, tmp_path, monkeypatch):
    from hf_access import AccessResult, AccessState

    tt._on_files_chosen([audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav")])
    tt._on_run_clicked()
    monkeypatch.setattr(tt, "_passes_hf_access_gate",
                        lambda: tt._handle_hf_gate_failure(AccessResult(AccessState.INVALID_TOKEN), True))
    _finish(tt)
    assert tt._batch_queue and _page(tt) == CARD
    assert tt.done_card.name_label.text() == "a.wav" and tt.export_docx_btn.isEnabled()


@pytest.mark.parametrize("names", [("b.wav",), ("b.wav", "c.wav")], ids=["one", "several"])
def test_previous_results_stay_reachable_after_another_file_is_chosen(tt, tmp_path, names):
    _run(tt, audio(tmp_path, "a.wav"))
    tt._on_files_chosen([audio(tmp_path, n) for n in names])
    assert _page(tt) == CARD
    assert tt.done_card.name_label.text() == "a.wav" and tt.export_docx_btn.isEnabled()
    assert _is_main(tt.run_btn) and not _is_main(tt.open_transcript_btn)


@pytest.mark.parametrize("end", ["error", "cancelled"])
def test_summary_failure_keeps_the_card_and_says_so(tt, tmp_path, end):
    tt.settings_tab.summary_switch.setChecked(True)
    _run(tt, audio(tmp_path, "a.wav"))
    tt._on_summary_progress("load", 100)
    assert tt.done_card.summary_label.text() == "Writing the summary… 0%"
    tt._on_summary_progress("summarize", 40)
    assert tt.done_card.summary_label.text() == "Writing the summary… 40%"
    assert not _is_main(tt.open_transcript_btn)  # Stop is

    tt._on_summary_finished_error("boom") if end == "error" else tt._on_summary_cancelled()

    assert _page(tt) == CARD and not tt.done_card.summary_label.isHidden()
    assert tt.done_card.summary_label.text() == "No summary — see Details"


def test_empty_transcript_offers_the_folder_but_not_the_window(tt, tmp_path):
    _run(tt, audio(tmp_path, "a.wav"), rows=[])
    assert _page(tt) == CARD
    assert not tt.open_transcript_btn.isEnabled()
    assert tt.open_result_btn.isEnabled()
    tt.retranslate_ui()
    assert tt.done_card.title_label.text() == "The transcript is empty"
    _run(tt, audio(tmp_path, "b.wav"))
    assert tt.done_card.title_label.text() == "Transcript ready"
