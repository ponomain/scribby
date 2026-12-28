# coding: utf-8
"""TaskTab's log buffer and line colours, and when the transcript button is
enabled. Which page is shown when: test_done_card.py."""
import pytest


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


# ---------------------------------------------------------------- transcript-button gating

def test_transcript_button_starts_disabled(main_window):
    tt = main_window.task_tab
    assert tt.open_transcript_btn.isEnabled() is False


@pytest.mark.parametrize("code", [0, 1], ids=["success_without_rows", "failure"])
def test_on_finished_leaves_the_transcript_button_disabled_without_rows(main_window, code):
    tt = main_window.task_tab
    tt._start_time = None
    tt.audio_path = None  # _expected_output_paths() degrades to (None, None, None)
    tt._transcript_rows = None  # simulates parse_srt_transcript() finding nothing
    tt._on_finished(code)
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
