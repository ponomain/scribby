# coding: utf-8
"""Visible keyboard focus for the QSS-styled buttons (a11y pass of 2026-11-23).

Every button with its own QSS (border/background) lost Qt's stock focus
rectangle, so a keyboard user could Tab around the Done/Browse/Start/export
buttons with no sign of where they were. They are now FocusRingButton
(widgets.py), which paints the shared keyboard-only ring. This file pins:
  * no plain QPushButton is left in the app windows, and none can be added
    to gui_pyside/*.py without tripping the source scan;
  * the keyboard-only ring of every custom control (theme, RTL, mouse vs
    keyboard, window reactivation) and its contrast;
  * that click/Space/Enter/default-button behaviour is exactly QPushButton's.
"""
import glob
import os
import re

import pytest
import theme
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QFocusEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QPushButton, QToolTip, QVBoxLayout, QWidget

import settings_tab
import task_tab
from gui_test_helpers import assert_focus_cue, clickable_frame
from widgets import FocusRingButton, HelpIcon, LinkButton, ThemeDayNightToggle, ToggleSwitch, set_focus_ring_tokens

GUI_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _img(w):
    return w.grab().toImage()


def _close(color, hex_str, tol=12):
    e = QColor(hex_str)
    return all(abs(a - b) <= tol for a, b in ((color.red(), e.red()), (color.green(), e.green()), (color.blue(), e.blue())))


def _luminance(hex_str):
    c = QColor(hex_str)

    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


def _contrast(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------- nothing left behind

def test_no_bare_qpushbutton_constructed_in_app_sources():
    """New buttons must be FocusRingButton (or LinkButton / a SegmentedControl
    option): a bare QPushButton(...) with its own QSS has no focus indicator."""
    offenders = []
    for path in glob.glob(os.path.join(GUI_DIR, "*.py")):
        if os.path.basename(path) in ("widgets.py",):
            continue
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if re.search(r"(?<![\w.])QPushButton\(", line) and not line.lstrip().startswith("#"):
                    offenders.append(f"{os.path.basename(path)}:{n}: {line.strip()}")
    assert not offenders, "use FocusRingButton instead of QPushButton:\n" + "\n".join(offenders)


def _plain_buttons(root):
    return [w.text() for w in [root] + root.findChildren(QPushButton) if type(w) is QPushButton]


def test_no_plain_qpushbutton_in_any_app_window(main_window, tmp_path):
    import json

    win = main_window
    tw = task_tab.TranscriptWindow(win.task_tab._mono_font, dark=True)
    tw.load_rows([{"time": "00:00:01", "speaker_idx": i, "text": "x", "words": []} for i in range(3)])
    live = task_tab.LiveTranscriptionWindow(theme.tokens(True), True)
    result = tmp_path / "c_result.json"
    result.write_text(json.dumps([{"start": 0, "end": 1, "speaker": "Speaker 1", "text": "hi", "words": []}]))
    rename = task_tab.RenameSpeakersDialog(str(result), str(tmp_path / "a.txt"), str(tmp_path / "a.srt"),
                                           str(tmp_path / "a.vtt"), dark=True)
    windows = {
        "main": win, "settings dialog": win.settings_dialog, "transcript": tw, "live": live, "rename": rename,
        "glossary dialog": settings_tab.GlossaryEditDialog(None, "n", "t", True),
        "pii dialog": settings_tab.PIIPatternEditDialog(None, "l", "p", True),
    }
    for name, root in windows.items():
        assert _plain_buttons(root) == [], name


# ---------------------------------------------------------------- the ring

def _host(qapp, btn, direction=Qt.LeftToRight):
    host = QWidget()
    host.setLayoutDirection(direction)
    lay = QVBoxLayout(host)
    lay.addWidget(btn)
    lay.addWidget(QLineEdit())          # something else to hold focus
    host.show()
    qapp.processEvents()
    host.focusWidget() and host.focusWidget().clearFocus()
    qapp.processEvents()
    return host


def _make_btn(tok):
    b = FocusRingButton("Browse…")
    b.setStyleSheet(f"QPushButton {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']}; "
                    f"border-radius: 6px; padding: 5px 14px; }}")
    return b


def _switch(tok, checked):
    sw = ToggleSwitch(tok)
    sw.setChecked(checked)
    return sw


def _help_icon(tok, dark):
    h = HelpIcon("Explains the thing.", theme.tokens(not dark))
    h.apply_theme(tok)  # a theme switch after construction must recolour the ring
    return h


def _link(tok):
    b = LinkButton("Rescan")
    b.apply_theme(tok)
    return b


FOCUS_CUE_CONTROLS = {
    "button": lambda tok, dark: _make_btn(tok),
    "switch-off": lambda tok, dark: _switch(tok, False),
    "switch-on": lambda tok, dark: _switch(tok, True),
    "theme-toggle": lambda tok, dark: ThemeDayNightToggle(dark, tok),
    "header-frame": lambda tok, dark: clickable_frame(tok),
    "help-icon": _help_icon,
    "link": lambda tok, dark: _link(tok),   # its focus cue is an underline
}


@pytest.mark.parametrize("direction", [Qt.LeftToRight, Qt.RightToLeft], ids=["ltr", "rtl"])
@pytest.mark.parametrize("dark", [True, False], ids=["dark", "light"])
@pytest.mark.parametrize("control", list(FOCUS_CUE_CONTROLS))
def test_focus_cue_only_for_keyboard_focus(qapp, control, dark, direction):
    tok = theme.tokens(dark)
    set_focus_ring_tokens(tok)
    w = FOCUS_CUE_CONTROLS[control](tok, dark)
    underline = control == "link"
    host = _host(qapp, w, direction)
    try:
        before = _img(w)
        w.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        assert w.hasFocus()
        ringed = _img(w)
        assert_focus_cue(before, ringed, tok["fg"], underline)
        # Alt-Tab away and back must not cost a keyboard user the ring.
        QApplication.sendEvent(w, QFocusEvent(QEvent.FocusOut, Qt.ActiveWindowFocusReason))
        QApplication.sendEvent(w, QFocusEvent(QEvent.FocusIn, Qt.ActiveWindowFocusReason))
        assert _img(w) == ringed
        w.clearFocus()
        qapp.processEvents()
        assert _img(w) == before, "ring left behind after focus loss"
        w.setFocus(Qt.MouseFocusReason)
        qapp.processEvents()
        assert _img(w) == before, "ring shown after mouse focus"
        QTest.keyClick(w, Qt.Key_Space)    # first key press brings it back (and may toggle)
        by_key = _img(w)
        w.clearFocus()                     # no processEvents: a started animation stays put
        assert_focus_cue(_img(w), by_key, tok["fg"], underline)
    finally:
        QToolTip.hideText()
        host.close()


def test_ring_follows_the_theme_switch_of_the_main_window(main_window, qapp):
    win = main_window
    win.show()
    qapp.processEvents()
    btn = win.task_tab.output_browse_btn
    try:
        for dark in (False, True):
            win._on_theme_toggled(dark)
            btn.clearFocus()
            qapp.processEvents()
            btn.setFocus(Qt.TabFocusReason)
            qapp.processEvents()
            assert btn.hasFocus()
            assert _close(_img(btn).pixelColor(btn.width() // 2, 1), theme.tokens(dark)["fg"])
    finally:
        win.hide()


def _assert_ring_on(qapp, buttons):
    for name, btn in buttons:
        btn.clearFocus()
        qapp.processEvents()
        before = _img(btn)
        btn.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        assert btn.hasFocus(), name
        assert _img(btn) != before, f"{name}: no visible focus indicator"


def test_real_main_window_and_settings_buttons_show_the_ring(main_window, qapp):
    win = main_window
    try:
        win.show()
        qapp.processEvents()
        _assert_ring_on(qapp, (("output_browse", win.task_tab.output_browse_btn),
                               ("dropzone browse", win.task_tab.dropzone.browse_btn)))
        win.hide()
        win.settings_dialog.show()
        qapp.processEvents()
        _assert_ring_on(qapp, (("Done", win.settings_dialog.done_btn),))
    finally:
        win.settings_dialog.hide()
        win.hide()


@pytest.mark.parametrize("dark", [True, False], ids=["dark", "light"])
def test_ring_contrast_against_every_surface_it_touches(dark):
    """WCAG 1.4.11: the `fg` ring against the page, card, button, primary and
    Stop fills it sits between."""
    tok = theme.tokens(dark)
    for name in ("bg", "card", "card2", "btn", "btnHi", "seg", "acc_solid", "stop"):
        assert _contrast(tok["fg"], tok[name]) >= 3.0, (name, _contrast(tok["fg"], tok[name]))


# ---------------------------------------------------------------- behaviour unchanged

def test_click_space_enter_and_default_button_semantics_unchanged(qapp):
    dlg = QDialog()
    lay = QVBoxLayout(dlg)
    edit = QLineEdit()
    other = FocusRingButton("Other")
    done = FocusRingButton("Done")
    done.setDefault(True)
    for w in (edit, other, done):
        lay.addWidget(w)
    clicks = {"other": 0, "done": 0}
    other.clicked.connect(lambda: clicks.__setitem__("other", clicks["other"] + 1))
    done.clicked.connect(lambda: clicks.__setitem__("done", clicks["done"] + 1))
    dlg.show()
    qapp.processEvents()
    try:
        QTest.mouseClick(other, Qt.LeftButton)
        assert clicks == {"other": 1, "done": 0}
        other.setFocus(Qt.TabFocusReason)
        QTest.keyClick(other, Qt.Key_Space)
        assert clicks == {"other": 2, "done": 0}
        # Enter in a line edit still triggers the dialog's default button.
        edit.setFocus(Qt.TabFocusReason)
        QTest.keyClick(edit, Qt.Key_Return)
        assert clicks["done"] == 1
        # Enter on a focused (non-default, autoDefault) button clicks that button.
        other.setFocus(Qt.TabFocusReason)
        QTest.keyClick(other, Qt.Key_Return)
        assert clicks["other"] == 3
    finally:
        dlg.close()
