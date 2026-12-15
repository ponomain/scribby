# coding: utf-8
"""Rapid theme toggling must not leak widgets.

QObject.deleteLater() frees an object only when a real event loop handles
its DeferredDelete event; a bare QApplication.processEvents() outside
app.exec() does not reliably do that. So the loop below runs a nested
QEventLoop (pump()) between toggles, as the real app's event loop does
between clicks; with raw processEvents() a clear-then-rebuild path would
look like a leak that no user can reach.
"""
from PySide6.QtCore import QEventLoop, QTimer


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def test_rapid_theme_toggle_does_not_leak_widgets(main_window):
    win = main_window
    n_toggles = 80

    # task_tab holds the rebuild-on-toggle paths (_update_chips/_render_transcript).
    pump(0.01)
    baseline_settings = len(win.settings_tab.findChildren(object))
    baseline_task = len(win.task_tab.findChildren(object))

    for i in range(n_toggles):
        win._on_theme_toggled(i % 2 == 0)
        pump(0.005)

    after_settings = len(win.settings_tab.findChildren(object))
    after_task = len(win.task_tab.findChildren(object))
    assert after_settings == baseline_settings, (
        f"settings_tab widget count grew from {baseline_settings} to {after_settings} "
        f"across {n_toggles} theme toggles -- possible widget leak in "
        f"SettingsTab.apply_theme()"
    )
    assert after_task == baseline_task, (
        f"task_tab widget count grew from {baseline_task} to {after_task} across "
        f"{n_toggles} theme toggles -- possible widget leak in TaskTab.apply_theme()'s "
        f"rebuild-on-toggle paths (_update_chips/_render_transcript)"
    )
