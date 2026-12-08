# coding: utf-8
"""Ported from gui_pyside/logic_check_task.py's "result panel state machine"
section -- result_stack switches between result_empty_page/result_log_page
based on (has any log lines yet, still running, done).

Updated for the Transcript/Log-toggle removal (2026-09-01): the Result card
now only ever shows the diagnostic log (result_log_page) or the empty state
(result_empty_page) -- there is no more third "rendered transcript" page or
`_panel_tab`/`_on_result_tab_changed` toggle state to drive. The rendered,
searchable/filterable transcript view moved into its own `TranscriptWindow`
(see test_transcript_window.py), reachable via TaskTab.open_transcript_btn
once a run finishes with a real parsed transcript."""


def test_fresh_tab_shows_empty_page(main_window):
    tt = main_window.task_tab
    tt._reset_log()
    assert tt.result_stack.currentWidget() is tt.result_empty_page


def test_first_log_line_switches_to_log_page(main_window):
    tt = main_window.task_tab
    tt._reset_log()
    tt._append_log_line("Loading model...")
    assert tt.result_stack.currentWidget() is tt.result_log_page


def test_log_buffer_is_capped_at_seven_lines(main_window):
    tt = main_window.task_tab
    tt._reset_log()
    for i in range(10):
        tt._append_log_line(f"line {i}")
    assert len(tt._log_lines) == 7
    # the cap keeps the *most recent* lines
    assert tt._log_lines[-1] == "line 9"
    assert tt._log_lines[0] == "line 3"


def test_blank_lines_are_not_appended_to_the_log(main_window):
    tt = main_window.task_tab
    tt._reset_log()
    tt._append_log_line("   ")
    tt._append_log_line("")
    assert tt._log_lines == []


def test_done_still_shows_log_page_not_a_transcript_page(main_window):
    """Previously (pre-toggle-removal), `done=True` + panel_tab="transcript"
    routed to a dedicated result_transcript_page. That page and the
    _panel_tab state no longer exist -- done always shows the log page now,
    regardless of whether a transcript was parsed."""
    tt = main_window.task_tab
    tt._reset_log()
    tt._append_log_line("some log line")
    tt._log_done = True
    tt._worker = None
    tt._transcript_rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "hi"}]
    tt._refresh_result_panel()
    assert tt.result_stack.currentWidget() is tt.result_log_page
    assert not hasattr(tt, "result_transcript_page")
    assert not hasattr(tt, "_panel_tab")


def test_still_running_stays_on_log_page(main_window):
    tt = main_window.task_tab
    tt._reset_log()
    tt._append_log_line("running...")
    tt._worker = object()  # any truthy stand-in for a running QThread
    tt._refresh_result_panel()
    assert tt.result_stack.currentWidget() is tt.result_log_page
    tt._worker = None  # avoid leaking a fake "running" worker past the test


def test_done_but_no_transcript_rows_still_shows_log_page(main_window):
    tt = main_window.task_tab
    tt._reset_log()
    tt._append_log_line("some log line")
    tt._log_done = True
    tt._worker = None
    tt._transcript_rows = None
    tt._refresh_result_panel()
    assert tt.result_stack.currentWidget() is tt.result_log_page


# ---------------------------------------------------------------- transcript-button gating
#
# The old toggle is gone; "Open transcript" is a plain button
# (TaskTab.open_transcript_btn) gated the same way open_result_btn already
# was -- disabled/hidden-by-disable until a transcript actually exists.

def test_transcript_button_starts_disabled(main_window):
    tt = main_window.task_tab
    assert tt.open_transcript_btn.isEnabled() is False


def test_transcript_button_disabled_again_on_run_start(main_window):
    tt = main_window.task_tab
    tt._transcript_rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "hi"}]
    tt._set_transcript_button_enabled(True)
    assert tt.open_transcript_btn.isEnabled() is True
    tt._reset_log()
    tt._set_transcript_button_enabled(False)
    assert tt.open_transcript_btn.isEnabled() is False


def test_on_finished_enables_transcript_button_only_with_real_rows(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt.audio_path = None  # _expected_output_paths() degrades to (None, None, None)
    tt._transcript_rows = None  # simulates parse_srt_transcript() finding nothing
    tt._on_finished(0)
    assert tt.open_transcript_btn.isEnabled() is False


def test_on_finished_failure_leaves_transcript_button_disabled(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._on_finished(1)
    assert tt.open_transcript_btn.isEnabled() is False


# ---------------------------------------------------------------- log line colours
#
# T16 finding #13 (2026-12-08): a "Summary error" line logged after "Done"
# was painted in the success colour, because _render_log coloured whatever
# line was last once the run was done.

def _log_line_colours(tt):
    doc = tt.log_text.document()
    colours = []
    block = doc.begin()
    while block.isValid():
        if block.text().strip():
            fmt = block.begin().fragment().charFormat()
            colours.append((block.text(), fmt.foreground().color().name().lower()))
        block = block.next()
    return colours


def test_summary_error_after_done_is_not_painted_as_success(main_window):
    import theme as th

    tt = main_window.task_tab
    tt._reset_log()
    tt._start_time = None
    tt.audio_path = None
    tt._append_log_line("Loading model...")
    tt._on_finished(0)
    tt._on_summary_finished_error("Couldn't download the summary model: boom")
    success = th.tokens(tt.dark)["success"].lower()
    colours = _log_line_colours(tt)
    assert [text for text, colour in colours if colour == success] == [
        line for line in tt._log_lines if line.startswith("✓ Done.")]
    assert colours[-1][0].startswith("Summary error:")
    assert colours[-1][1] != success


def test_summary_generated_after_done_keeps_the_success_colour(main_window):
    import theme as th

    tt = main_window.task_tab
    tt._reset_log()
    tt._start_time = None
    tt.audio_path = None
    tt._on_finished(0)
    tt._on_summary_finished_ok("summary text")
    success = th.tokens(tt.dark)["success"].lower()
    colours = _log_line_colours(tt)
    assert colours[-1] == ("✓ Summary generated.", success)
    assert colours[-2][1] == success  # the Done line
