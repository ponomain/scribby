# coding: utf-8
"""Regression coverage for the RTL knob-mirroring fix in widgets.py's
ToggleSwitch/ThemeDayNightToggle paintEvents (UX audit finding, 2026-09-17):
both widgets' knob previously rendered at a hardcoded LTR x position
regardless of layoutDirection(), reading backward for Arabic (ar) users even
though the surrounding QHBoxLayout row already mirrors correctly on its own
(confirmed fine by the same audit, no coverage needed here).

ToggleSwitch computes its knob's x inline inside paintEvent with no stored
state to inspect from the outside, so its coverage below renders the widget
via QWidget.grab() (offscreen-safe -- conftest.py already forces
QT_QPA_PLATFORM=offscreen before any QApplication exists) and samples actual
pixel colors, the same technique the UX audit itself used to find this bug.

ThemeDayNightToggle, by contrast, precomputes its knob's target x
(`_knob_x`) outside paintEvent (in __init__/setDark(), to support its 280ms
slide animation) -- pixel-sampling would additionally have to dodge the
sun/moon glyph painted over the knob, so a direct structural assertion on
`_knob_x` against `KNOB_TRAVEL` is both simpler and a tighter pin on the
actual code path the fix touched.

Every test sets layoutDirection() explicitly -- either on the widget itself
(the setDark()/apply_theme() re-sync path) or via a temporary
QApplication-level flip (the __init__ path, mirroring
test_dialog_resize.py's test_switching_to_arabic_then_resizing_keeps_rtl_layout)
-- rather than going through i18n.install_locale(), since this suite only
cares about the widgets' own mirroring logic, not locale/translation
plumbing.
"""
import theme
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from widgets import ThemeDayNightToggle, ToggleSwitch

TOK = theme.tokens(dark=True)


def _pixel(widget, x, y):
    return widget.grab().toImage().pixelColor(x, y)


def _close(color, hex_str, tol=6):
    expected = QColor(hex_str)
    return (
        abs(color.red() - expected.red()) <= tol
        and abs(color.green() - expected.green()) <= tol
        and abs(color.blue() - expected.blue()) <= tol
    )


# ---------------------------------------------------------------- ToggleSwitch (pixel-sampled)

def test_toggle_switch_knob_renders_on_the_right_in_ltr(qapp):
    """Baseline, unchanged by the fix: a checked switch's knob sits on the
    physical right edge in LTR, matching this app's existing toggle art."""
    sw = ToggleSwitch(TOK)
    sw.setChecked(True)
    sw.setLayoutDirection(Qt.LeftToRight)

    assert _close(_pixel(sw, 32, 11), TOK["bg"]), "knob not found on the right edge in LTR"
    assert _close(_pixel(sw, 8, 11), TOK["acc"]), "track fill not found on the left edge in LTR"


def test_toggle_switch_knob_mirrors_to_the_left_in_rtl(qapp):
    """The bug: same checked state, RightToLeft layoutDirection() -- the
    knob must now render on the physical left (iOS/Android RTL toggle
    convention), not stay pinned to the right like the LTR case above."""
    sw = ToggleSwitch(TOK)
    sw.setChecked(True)
    sw.setLayoutDirection(Qt.RightToLeft)

    assert _close(_pixel(sw, 8, 11), TOK["bg"]), "knob did not mirror to the left edge in RTL"
    assert _close(_pixel(sw, 32, 11), TOK["acc"]), "track fill did not mirror to the right edge in RTL"


def test_toggle_switch_unchecked_knob_also_mirrors_in_rtl(qapp):
    """Off state too, not just on -- both candidate x positions swap sides
    under RTL, not just the checked one."""
    sw = ToggleSwitch(TOK)
    sw.setChecked(False)
    sw.setLayoutDirection(Qt.RightToLeft)

    assert _close(_pixel(sw, 32, 11), TOK["fg3"]), "unchecked knob did not mirror to the right edge in RTL"


# ---------------------------------------------------------------- ThemeDayNightToggle (structural)

def test_theme_toggle_knob_x_unchanged_in_ltr(qapp):
    """Baseline: re-running setDark() (the apply_theme()/click re-sync path)
    under explicit LTR must keep producing the same target x as before this
    fix -- light -> right (KNOB_TRAVEL), dark -> left (0.0)."""
    light = ThemeDayNightToggle(False, TOK)
    light.setLayoutDirection(Qt.LeftToRight)
    light.setDark(False, animate=False)
    assert light._knob_x == float(ThemeDayNightToggle.KNOB_TRAVEL)

    dark = ThemeDayNightToggle(True, TOK)
    dark.setLayoutDirection(Qt.LeftToRight)
    dark.setDark(True, animate=False)
    assert dark._knob_x == 0.0


def test_theme_toggle_knob_x_mirrors_in_rtl_via_setdark(qapp):
    """The bug, via the setDark()/apply_theme() re-sync path: under RTL the
    target x for each state must swap relative to the LTR baseline above."""
    light = ThemeDayNightToggle(False, TOK)
    light.setLayoutDirection(Qt.RightToLeft)
    light.setDark(False, animate=False)
    assert light._knob_x == 0.0, "light-theme knob did not mirror to the left in RTL"

    dark = ThemeDayNightToggle(True, TOK)
    dark.setLayoutDirection(Qt.RightToLeft)
    dark.setDark(True, animate=False)
    assert dark._knob_x == float(ThemeDayNightToggle.KNOB_TRAVEL), (
        "dark-theme knob did not mirror to the right in RTL"
    )


def test_theme_toggle_knob_x_mirrors_in_rtl_at_construction(qapp):
    """Same mirroring, but exercised through __init__ itself (constructed
    while the QApplication is already RTL) rather than a follow-up
    setDark() call -- covers the other place _knob_x_on_side() is used."""
    qapp.setLayoutDirection(Qt.RightToLeft)
    try:
        light = ThemeDayNightToggle(False, TOK)
        assert light._knob_x == 0.0, "light-theme initial knob_x did not mirror in RTL"

        dark = ThemeDayNightToggle(True, TOK)
        assert dark._knob_x == float(ThemeDayNightToggle.KNOB_TRAVEL), (
            "dark-theme initial knob_x did not mirror in RTL"
        )
    finally:
        qapp.setLayoutDirection(Qt.LeftToRight)
