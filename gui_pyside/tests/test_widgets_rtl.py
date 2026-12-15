# coding: utf-8
"""The knob of ToggleSwitch and ThemeDayNightToggle mirrors in RTL (UX audit,
2026-09-17). ToggleSwitch keeps no knob state, so it is checked by sampled
pixels; ThemeDayNightToggle's sun/moon glyph covers its knob, so its
precomputed `_knob_x` is checked instead."""
import pytest
import theme
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from widgets import ThemeDayNightToggle, ToggleSwitch

TOK = theme.tokens(dark=True)
TRAVEL = float(ThemeDayNightToggle.KNOB_TRAVEL)
LEFT_X, RIGHT_X = 8, 32


def _pixel(widget, x, y):
    return widget.grab().toImage().pixelColor(x, y)


def _close(color, hex_str, tol=6):
    expected = QColor(hex_str)
    return (
        abs(color.red() - expected.red()) <= tol
        and abs(color.green() - expected.green()) <= tol
        and abs(color.blue() - expected.blue()) <= tol
    )


@pytest.mark.parametrize("checked, direction, samples", [
    (True, Qt.LeftToRight, {RIGHT_X: "bg", LEFT_X: "acc"}),     # knob right, fill left
    (True, Qt.RightToLeft, {LEFT_X: "bg", RIGHT_X: "acc"}),
    (False, Qt.RightToLeft, {RIGHT_X: "fg3"}),                  # the off knob swaps sides too
], ids=["checked-ltr", "checked-rtl", "unchecked-rtl"])
def test_toggle_switch_knob_follows_the_layout_direction(qapp, checked, direction, samples):
    sw = ToggleSwitch(TOK)
    sw.setChecked(checked)
    sw.setLayoutDirection(direction)
    for x, key in samples.items():
        assert _close(_pixel(sw, x, 11), TOK[key]), (x, key, _pixel(sw, x, 11).name())


@pytest.mark.parametrize("direction, via, light_x, dark_x", [
    (Qt.LeftToRight, "setDark", TRAVEL, 0.0),
    (Qt.RightToLeft, "setDark", 0.0, TRAVEL),
    (Qt.RightToLeft, "construction", 0.0, TRAVEL),   # the app is already RTL when it is built
], ids=["ltr-setdark", "rtl-setdark", "rtl-construction"])
def test_theme_toggle_knob_x_follows_the_layout_direction(qapp, direction, via, light_x, dark_x):
    if via == "construction":
        qapp.setLayoutDirection(direction)
    try:
        for dark, expected in ((False, light_x), (True, dark_x)):
            toggle = ThemeDayNightToggle(dark, TOK)
            if via == "setDark":
                toggle.setLayoutDirection(direction)
                toggle.setDark(dark, animate=False)
            assert toggle._knob_x == expected, (dark, toggle._knob_x)
    finally:
        qapp.setLayoutDirection(Qt.LeftToRight)
