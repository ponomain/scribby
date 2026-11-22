# coding: utf-8
"""Hardware/setup warnings are shown in TaskTab's inline banner.

Ported from gui_pyside/logic_check_task.py's "warnings-button aggregation"
section. The aggregated warning-count badge it originally covered (hardware
warnings plus the security check's findings, on a header button that had
already been hidden since 2026-09-23) was removed together with the
security check on 2026-11-22; what remains user-visible is the banner."""


def test_no_warnings_hides_the_banner(main_window):
    tt = main_window.task_tab
    tt._hw_warnings = []
    tt._render_warning_banner()
    assert tt.warning_frame.isVisibleTo(tt) is False


def test_hardware_warnings_are_listed_in_the_banner(main_window):
    tt = main_window.task_tab
    tt._hw_warnings = ["\u26d4 test critical", "\u26a0 test warning"]
    tt._render_warning_banner()
    assert tt.warning_frame.isVisibleTo(tt) is True
    assert tt.warning_label.text() == "\u26d4 test critical\n\u26a0 test warning"

    tt._hw_warnings = []
    tt._render_warning_banner()
    assert tt.warning_frame.isVisibleTo(tt) is False


def test_output_dir_changes_propagate_from_task_tab_to_main_window(main_window):
    win = main_window
    win.task_tab.output_dir_edit.setText(r"C:\somewhere\else")
    assert win._get_output_dir() == r"C:\somewhere\else"


def test_missing_hf_token_banner_names_both_ways_to_provide_one(main_window, monkeypatch):
    """The banner used to send the user to "Settings → General → Security &
    Updates…"; that dialog is gone, so it names the two ways the README
    documents instead (and nothing that no longer exists)."""
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt = main_window.task_tab
    tt.speakers_control.set_state("auto", 2)
    tt._revalidate()
    (warning,) = [w for w in tt.hw_warnings if "Hugging Face token" in w]
    assert warning.startswith("⛔")
    assert "HF_TOKEN" in warning and "hf auth login" in warning
    assert "Security" not in warning
