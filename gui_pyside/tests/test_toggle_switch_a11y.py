# coding: utf-8
"""Keyboard and screen-reader coverage for widgets.ToggleSwitch (a11y fix,
2026-11-23). Before it, the switch had NoFocus, no key handling and no
accessible name, so a keyboard-only or Narrator user could neither reach nor
identify any of the six Settings switches.

Headless (offscreen) checks: focus policy and key handling, the focus ring via
grabbed pixels, the QAccessible view (role/state/name/action), the accessible
name following a UI-language switch, and the Settings dialog's tab order.
"""
import gc

import pytest
import theme
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAccessible, QAccessibleActionInterface, QColor, QFocusEvent, QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QPushButton, QVBoxLayout, QWidget

from widgets import ToggleSwitch

DARK = theme.tokens(dark=True)
LIGHT = theme.tokens(dark=False)


def _host(qapp, tok=DARK, with_button=False):
    """A shown top-level window holding one switch (and optionally a
    default push button) so focus events are real."""
    host = QDialog() if with_button else QWidget()
    lay = QVBoxLayout(host)
    sw = ToggleSwitch(tok)
    lay.addWidget(sw)
    btn = None
    if with_button:
        btn = QPushButton("Done")
        btn.setDefault(True)
        lay.addWidget(btn)
    host.show()
    qapp.processEvents()
    # A shown window hands initial focus to its first focusable child (the
    # switch itself, here); start every test from "nothing focused".
    sw.clearFocus()
    qapp.processEvents()
    return host, sw, btn


def _recorder(sw):
    got = []
    sw.toggled.connect(got.append)
    return got


# ---------------------------------------------------------------- focus + keys

def test_focus_policy_is_strong_focus(qapp):
    assert ToggleSwitch(DARK).focusPolicy() == Qt.FocusPolicy.StrongFocus


@pytest.mark.parametrize("key", [Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter])
def test_toggle_keys_emit_the_same_signal_as_a_click(qapp, key):
    host, sw, _ = _host(qapp)
    try:
        by_click = ToggleSwitch(DARK)
        click_got = _recorder(by_click)
        QTest.mouseClick(by_click, Qt.LeftButton)

        sw.setFocus(Qt.TabFocusReason)
        key_got = _recorder(sw)
        QTest.keyClick(sw, key)
        assert key_got == click_got == [True]
        assert sw.isChecked() is True
        QTest.keyClick(sw, key)
        assert key_got == [True, False]
        assert sw.isChecked() is False
    finally:
        host.close()


def test_held_key_autorepeat_does_not_flicker(qapp):
    host, sw, _ = _host(qapp)
    try:
        sw.setFocus(Qt.TabFocusReason)
        got = _recorder(sw)
        repeat = QKeyEvent(QEvent.KeyPress, Qt.Key_Space, Qt.NoModifier, " ", True, 1)
        QApplication.sendEvent(sw, repeat)
        assert got == [] and sw.isChecked() is False
    finally:
        host.close()


def test_other_keys_do_not_toggle(qapp):
    host, sw, _ = _host(qapp)
    try:
        sw.setFocus(Qt.TabFocusReason)
        got = _recorder(sw)
        for key in (Qt.Key_A, Qt.Key_Left, Qt.Key_Escape):
            QTest.keyClick(sw, key)
        assert got == [] and sw.isChecked() is False
    finally:
        host.close()


def test_set_checked_api_unchanged(qapp):
    sw = ToggleSwitch(DARK)
    got = _recorder(sw)
    sw.setChecked(True)            # emit defaults to False
    assert sw.isChecked() is True and got == []
    sw.setChecked(False, emit=True)
    assert got == [False]
    sw.setChecked(False, emit=True)  # no change -> no signal
    assert got == [False]


def test_disabled_switch_ignores_keys_and_mouse(qapp):
    host, sw, _ = _host(qapp)
    try:
        sw.setEnabled(False)
        got = _recorder(sw)
        QTest.keyClick(sw, Qt.Key_Space)
        QTest.keyClick(sw, Qt.Key_Return)
        QTest.mouseClick(sw, Qt.LeftButton)
        assert got == [] and sw.isChecked() is False
        assert not sw.hasFocus()
    finally:
        host.close()


def test_enter_on_focused_switch_toggles_without_triggering_default_button(qapp):
    host, sw, btn = _host(qapp, with_button=True)
    try:
        clicked = []
        btn.clicked.connect(lambda: clicked.append(1))
        sw.setFocus(Qt.TabFocusReason)
        assert sw.hasFocus()
        QTest.keyClick(sw, Qt.Key_Return)
        assert sw.isChecked() is True
        assert clicked == [] and host.isVisible(), "Enter reached the dialog's default button"
    finally:
        host.close()


def test_tab_and_backtab_still_move_focus(qapp):
    host, sw, btn = _host(qapp, with_button=True)
    try:
        sw.setFocus(Qt.TabFocusReason)
        QTest.keyClick(sw, Qt.Key_Tab)
        assert btn.hasFocus()
        QTest.keyClick(btn, Qt.Key_Backtab)
        assert sw.hasFocus()
    finally:
        host.close()


# ---------------------------------------------------------------- focus ring

def _img(sw):
    return sw.grab().toImage()


def _close(color, hex_str, tol=8):
    e = QColor(hex_str)
    return all(abs(a - b) <= tol for a, b in ((color.red(), e.red()), (color.green(), e.green()), (color.blue(), e.blue())))


@pytest.mark.parametrize("tok", [DARK, LIGHT], ids=["dark", "light"])
@pytest.mark.parametrize("checked", [False, True])
def test_focus_ring_painted_only_when_focused(qapp, tok, checked):
    host, sw, _ = _host(qapp, tok)
    try:
        sw.setChecked(checked)
        before = _img(sw)
        sw.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        assert sw.hasFocus()
        focused = _img(sw)
        assert focused != before, "no visible focus indicator"
        # Ring colour at the top and bottom edge midpoints, and both sides.
        for xy in ((20, 1), (20, 20), (1, 11), (38, 11)):
            assert _close(focused.pixelColor(*xy), tok["fg"]), (xy, focused.pixelColor(*xy).name())
        sw.clearFocus()
        qapp.processEvents()
        assert _img(sw) == before, "ring left behind after focus loss"
    finally:
        host.close()


def test_focus_ring_hidden_after_mouse_click_but_shown_by_next_key(qapp):
    host, sw, _ = _host(qapp)
    try:
        before = _img(sw)
        sw.setFocus(Qt.MouseFocusReason)
        qapp.processEvents()
        assert _img(sw) == before
        QTest.keyClick(sw, Qt.Key_Space)   # toggles, and shows the ring
        sw.setChecked(False)
        assert _close(_img(sw).pixelColor(20, 1), DARK["fg"])
    finally:
        host.close()


def test_focus_ring_survives_window_deactivation_and_reactivation(qapp):
    """Alt-Tab away and back delivers FocusOut/FocusIn with
    ActiveWindowFocusReason; a keyboard user must not lose the ring."""
    host, sw, _ = _host(qapp)
    try:
        sw.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        ringed = _img(sw)
        QApplication.sendEvent(sw, QFocusEvent(QEvent.FocusOut, Qt.ActiveWindowFocusReason))
        QApplication.sendEvent(sw, QFocusEvent(QEvent.FocusIn, Qt.ActiveWindowFocusReason))
        assert _img(sw) == ringed
    finally:
        host.close()


@pytest.mark.parametrize("checked", [False, True])
def test_focus_ring_in_rtl(qapp, checked):
    host, sw, _ = _host(qapp)
    try:
        sw.setLayoutDirection(Qt.RightToLeft)
        sw.setChecked(checked)
        sw.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        img = _img(sw)
        for xy in ((20, 1), (20, 20), (1, 11), (38, 11)):
            assert _close(img.pixelColor(*xy), DARK["fg"]), (xy, img.pixelColor(*xy).name())
        # The knob is still mirrored (checked knob on the physical left).
        if checked:
            assert _close(img.pixelColor(11, 11), DARK["bg"])
    finally:
        host.close()


def _luminance(hex_str):
    c = QColor(hex_str)
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


@pytest.mark.parametrize("tok", [DARK, LIGHT], ids=["dark", "light"])
def test_focus_ring_contrast_is_at_least_3_to_1(tok):
    """WCAG 1.4.11 non-text contrast: ring vs the surface it sits on (card)
    and vs the 1 px gap inside it (card as well)."""
    hi, lo = sorted((_luminance(tok["fg"]), _luminance(tok["card"])), reverse=True)
    assert (hi + 0.05) / (lo + 0.05) >= 3.0


# ---------------------------------------------------------------- QAccessible

def test_accessible_interface_role_state_and_name(qapp):
    sw = ToggleSwitch(DARK)
    sw.setAccessibleName("VAD filter")
    sw.setAccessibleDescription("Skip stretches without speech")
    iface = QAccessible.queryAccessibleInterface(sw)
    assert iface is not None
    assert iface.role() == QAccessible.Role.CheckBox
    assert iface.text(QAccessible.Text.Name) == "VAD filter"
    assert iface.text(QAccessible.Text.Description) == "Skip stretches without speech"
    assert iface.state().checkable and not iface.state().checked
    assert iface.state().focusable
    sw.setChecked(True)
    gc.collect()
    iface = QAccessible.queryAccessibleInterface(sw)   # still valid after a GC pass
    assert iface.state().checked


def test_accessible_toggle_action_matches_a_click(qapp):
    sw = ToggleSwitch(DARK)
    got = _recorder(sw)
    actions = QAccessible.queryAccessibleInterface(sw).actionInterface()
    assert QAccessibleActionInterface.toggleAction() in actions.actionNames()
    actions.doAction(QAccessibleActionInterface.toggleAction())
    assert got == [True] and sw.isChecked()
    actions.doAction(QAccessibleActionInterface.toggleAction())
    assert got == [True, False]


def test_accessible_toggle_action_ignored_when_disabled(qapp):
    sw = ToggleSwitch(DARK)
    sw.setEnabled(False)
    got = _recorder(sw)
    QAccessible.queryAccessibleInterface(sw).actionInterface().doAction(QAccessibleActionInterface.toggleAction())
    assert got == [] and not sw.isChecked()


def test_accessible_interface_released_with_the_widget(qapp):
    sw = ToggleSwitch(DARK)
    QAccessible.queryAccessibleInterface(sw)
    sw.deleteLater()
    del sw
    gc.collect()
    qapp.sendPostedEvents(None, QEvent.DeferredDelete)   # must not crash


# ---------------------------------------------------------------- Settings dialog

def _en(win):
    st = win.settings_tab
    st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))


def _switch_rows(st):
    return [
        (st.translate_row, st.translate_switch, "translate"),
        (st.vad_row, st.vad_switch, "vad"),
        (st.speaker_id_row, st.speaker_id_switch, "speaker_id"),
        (st.pii_masking_row, st.pii_masking_switch, "pii_masking"),
        (st.summary_row, st.summary_switch, "generate_summary"),
        (st.offline_row, st.offline_switch, "offline_mode"),
        # No "?" on this row (key None): the description is its caption.
        (st.update_auto_row, st.update_auto_switch, None),
    ]


def _description(st, row, key):
    return st._help_texts[key] if key else row._sub_label.text()


def test_every_settings_switch_is_named_after_its_row(main_window):
    st = main_window.settings_tab
    found = st.findChildren(ToggleSwitch)
    assert len(found) == len(_switch_rows(st)), "a ToggleSwitch was added without a row/name entry here"
    for row, sw, key in _switch_rows(st):
        assert sw.accessibleName() == row._label.text() != ""
        assert sw.accessibleDescription() == _description(st, row, key) != ""
        assert sw.focusPolicy() == Qt.FocusPolicy.StrongFocus
    for sw in found:
        assert sw.accessibleName().strip(), "unnamed ToggleSwitch"


def test_accessible_name_follows_a_language_switch(main_window):
    win = main_window
    st = win.settings_tab
    try:
        english = {key: sw.accessibleName() for _row, sw, key in _switch_rows(st)}
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("ru"))
        changed = 0
        for row, sw, key in _switch_rows(st):
            assert sw.accessibleName() == row._label.text()
            assert sw.accessibleDescription() == _description(st, row, key)
            changed += sw.accessibleName() != english[key]
        assert changed >= 2, "accessible names did not follow the language switch"
        qname = QAccessible.queryAccessibleInterface(st.vad_switch).text(QAccessible.Text.Name)
        assert qname == st.vad_row._label.text()
    finally:
        _en(win)
    for row, sw, key in _switch_rows(st):
        assert sw.accessibleName() == english[key]


def _focus_chain_rows(win, dlg, page_key):
    """Visible, Tab-focusable widgets in focus-chain order for one page, as
    (class name, y, x) in settings-content coordinates (scroll-independent)."""
    st = win.settings_tab
    st.settings_seg.setCurrent(page_key, emit=True)
    QApplication.processEvents()
    out = []
    w = dlg
    seen = set()
    while True:
        w = w.nextInFocusChain()
        if id(w) in seen:
            break
        seen.add(id(w))
        if w.isVisible() and w.isEnabled() and (w.focusPolicy() & Qt.TabFocus) and st.isAncestorOf(w):
            p = w.mapTo(st, w.rect().topLeft())
            out.append((type(w).__name__, p.y(), p.x(), w))
    return out


def test_tab_order_in_settings_dialog_follows_visual_order(main_window):
    win = main_window
    dlg = win.settings_dialog
    dlg.show()
    QApplication.processEvents()
    try:
        total_switches = 0
        for page in ("recognition", "privacy", "summarization", "general"):
            rows = _focus_chain_rows(win, dlg, page)
            switches = [r for r in rows if r[0] == "ToggleSwitch"]
            total_switches += len(switches)
            assert switches, f"no focusable switch reachable on the {page} page"
            ys = [r[1] for r in rows]
            # A row's label-side help icon and its control sit a few px apart
            # vertically (icon 16 px, control 22-30 px, both centred), so
            # allow that much jitter; rows themselves are 40+ px apart.
            assert all(b >= a - 12 for a, b in zip(ys, ys[1:])), (
                f"{page}: focus chain jumps against the visual order: {[(r[0], r[1]) for r in rows]}")
        assert total_switches == 7
    finally:
        dlg.hide()


def test_switch_does_not_steal_initial_focus_in_settings_dialog(main_window):
    win = main_window
    dlg = win.settings_dialog
    for page in ("recognition", "privacy", "summarization", "general"):
        win.settings_tab.settings_seg.setCurrent(page, emit=True)
        dlg.show()
        QApplication.processEvents()
        try:
            assert not isinstance(dlg.focusWidget(), ToggleSwitch), page
        finally:
            dlg.hide()
    win.settings_tab.settings_seg.setCurrent("recognition", emit=True)


def test_enter_on_a_settings_switch_toggles_and_keeps_the_dialog_open(main_window):
    win = main_window
    dlg = win.settings_dialog
    st = win.settings_tab
    st.settings_seg.setCurrent("general", emit=True)
    dlg.show()
    QApplication.processEvents()
    try:
        sw = st.offline_switch
        before = sw.isChecked()
        sw.setFocus(Qt.TabFocusReason)
        QTest.keyClick(sw, Qt.Key_Return)
        assert sw.isChecked() is (not before)
        assert dlg.isVisible()
        QTest.keyClick(sw, Qt.Key_Space)
        assert sw.isChecked() is before
    finally:
        dlg.hide()
        st.settings_seg.setCurrent("recognition", emit=True)
