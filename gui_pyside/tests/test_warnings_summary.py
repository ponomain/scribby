# coding: utf-8
"""Ported from gui_pyside/logic_check_task.py's "warnings-button
aggregation" section -- MainWindow._update_warning_summary() combines
TaskTab's hardware warnings with SecurityTab's security-check findings into
a single critical/warning count shown on the titlebar warnings button."""


def test_no_warnings_shows_default_text(main_window):
    win = main_window
    tt = win.task_tab
    tt._hw_warnings = []
    win._update_warning_summary()
    assert sum(tt._last_warn_counts) == 0
    assert tt.warn_text.text() == "No warnings"


def test_hardware_warnings_are_counted_by_severity_icon(main_window):
    win = main_window
    tt = win.task_tab
    tt._hw_warnings = []
    win._update_warning_summary()
    baseline = sum(tt._last_warn_counts)

    tt._hw_warnings = ["\u26d4 test critical", "\u26a0 test warning"]
    win._update_warning_summary()
    with_fake = sum(tt._last_warn_counts)

    assert with_fake == baseline + 2
    assert tt.warn_text.text() == f"{with_fake} warnings"

    tt._hw_warnings = []
    win._update_warning_summary()
    assert sum(tt._last_warn_counts) == baseline


def test_security_findings_are_included_in_the_total(main_window):
    win = main_window
    win.security_tab.settings["security_result"] = {
        "findings": [
            {"severity": "critical", "title": "outdated package X"},
            {"severity": "warning", "title": "outdated package Y"},
            {"severity": "warning", "title": "outdated package Z"},
        ],
    }
    win.task_tab._hw_warnings = []
    win._update_warning_summary()
    n_critical, n_warning = win.task_tab._last_warn_counts
    assert n_critical == 1
    assert n_warning == 2


def test_singular_warning_text_for_exactly_one(main_window):
    win = main_window
    win.security_tab.settings["security_result"] = {"findings": []}
    win.task_tab._hw_warnings = ["\u26a0 only one"]
    win._update_warning_summary()
    assert win.task_tab.warn_text.text() == "1 warning"


def test_output_dir_changes_propagate_from_task_tab_to_main_window(main_window):
    win = main_window
    win.task_tab.output_dir_edit.setText(r"C:\somewhere\else")
    assert win._get_output_dir() == r"C:\somewhere\else"
