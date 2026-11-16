# coding: utf-8
"""QA finding investigated and *ruled out* as a real bug -- kept as a
regression guard rather than a fix, since the investigation is non-obvious
enough that a future change could silently reintroduce it.

Fuzzing "theme toggle spammed rapidly" by calling
MainWindow._on_theme_toggled() in a tight Python loop (no Qt event loop
running between calls) showed each call getting progressively slower --
26ms, then 50ms, then 100ms+, climbing roughly linearly with call count, and
findChildren() on the widget hosting security rendering showing the widget
count growing by exactly one per call. Root cause traced to
_render_security()'s clear-then-rebuild pattern (`w.deleteLater()` on the
old "no issues" QLabel, then a new one -- this method has since moved from
settings_tab.py to security_tab.py, but the deleteLater() mechanics below
are unchanged): QObject.deleteLater() only actually frees the object once a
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
    # Checks security_tab (home of _render_security's clear-then-rebuild,
    # the pattern this test was originally written against) and task_tab
    # (home of the other rebuild-on-toggle paths, _update_chips/
    # _render_transcript) -- settings_tab no longer rebuilds anything on
    # apply_theme() since Security moved out of it.
    pump(0.01)
    baseline_security = len(win.security_tab.findChildren(object))
    baseline_task = len(win.task_tab.findChildren(object))

    timings = []
    for i in range(n_toggles):
        t0 = time.time()
        win._on_theme_toggled(i % 2 == 0)
        pump(0.005)  # a real event-loop tick between toggles, like actual clicks
        timings.append(time.time() - t0)

    after_security = len(win.security_tab.findChildren(object))
    after_task = len(win.task_tab.findChildren(object))
    assert after_security == baseline_security, (
        f"security_tab widget count grew from {baseline_security} to {after_security} "
        f"across {n_toggles} theme toggles -- possible widget leak in "
        f"SecurityTab.apply_theme()'s _render_security() rebuild"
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
