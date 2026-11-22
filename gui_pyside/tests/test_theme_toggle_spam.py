# coding: utf-8
"""QA finding investigated and *ruled out* as a real bug -- kept as a
regression guard rather than a fix, since the investigation is non-obvious
enough that a future change could silently reintroduce it.

Fuzzing "theme toggle spammed rapidly" by calling
MainWindow._on_theme_toggled() in a tight Python loop (no Qt event loop
running between calls) showed each call getting progressively slower --
26ms, then 50ms, then 100ms+, climbing roughly linearly with call count, and
findChildren() on the widget hosting security rendering showing the widget
count growing by exactly one per call. Root cause traced to the (since
removed) security check's _render_security() clear-then-rebuild pattern
(`w.deleteLater()` on the old "no issues" QLabel, then a new one -- the
deleteLater() mechanics below apply to any such rebuild):
QObject.deleteLater() only actually frees the object once a
real Qt event loop processes its posted DeferredDelete event -- a bare
QApplication.processEvents() call *outside* of app.exec() (or a nested
QEventLoop().exec(), see the pump() helper below, same pattern already used
by test_live_subprocess_checks.py) does not reliably do that in this
environment, so a synthetic loop that only ever calls processEvents() (or
nothing at all) between theme toggles leaks one QLabel per call and the
style-sheet re-polish cost on the growing widget tree accounts for the
slowdown.

The real, deployed app never calls _on_theme_toggled() outside of
app.exec()'s real, continuously-running event loop (main.py's main()) --
every rapid click still runs through actual event-loop iterations between
signal deliveries. Re-running the same 150-toggle spam through a real nested
event loop (pump() below) instead of raw processEvents() shows flat
per-call timing and a constant widget count -- confirming this was a test
methodology artifact, not a leak reachable by a real user mashing the
Appearance toggle (or its keyboard/key-repeat equivalent).
"""
import time

from PySide6.QtCore import QEventLoop, QTimer


def pump(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def test_rapid_theme_toggle_does_not_leak_widgets_or_slow_down(main_window):
    win = main_window
    n_toggles = 80

    # baseline widget count once the tabs have settled after construction.
    # Checks settings_tab (the Settings dialog's content) and task_tab (home
    # of the rebuild-on-toggle paths, _update_chips/_render_transcript). The
    # security tab this test was originally written against (its
    # _render_security() clear-then-rebuild) was removed on 2026-11-22.
    pump(0.01)
    baseline_settings = len(win.settings_tab.findChildren(object))
    baseline_task = len(win.task_tab.findChildren(object))

    timings = []
    for i in range(n_toggles):
        t0 = time.time()
        win._on_theme_toggled(i % 2 == 0)
        pump(0.005)  # a real event-loop tick between toggles, like actual clicks
        timings.append(time.time() - t0)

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

    first_quarter_avg = sum(timings[:20]) / 20
    last_quarter_avg = sum(timings[-20:]) / 20
    assert last_quarter_avg < first_quarter_avg * 3, (
        f"per-toggle time grew from {first_quarter_avg*1000:.1f}ms to "
        f"{last_quarter_avg*1000:.1f}ms over {n_toggles} toggles -- looks like an "
        f"accumulating cost, not flat per-call work"
    )


def test_rapid_theme_toggle_during_active_drag_does_not_crash(main_window):
    """One of the specific fuzz scenarios called out for QA: theme toggle
    spammed while DropZone is in its "drag active" visual state."""
    win = main_window
    win.task_tab.dropzone._drag_active = True
    try:
        for i in range(30):
            win._on_theme_toggled(i % 2 == 0)
            pump(0.005)
    finally:
        win.task_tab.dropzone._drag_active = False
    # must still render correctly afterwards
    win.task_tab.dropzone._apply_style()
