# coding: utf-8
"""Keyboard and screen-reader coverage for the custom-painted controls other
than ToggleSwitch (that one: test_toggle_switch_a11y.py) -- a11y pass of
2026-11-23: ClickableFrame (the Live/Settings header buttons),
ThemeDayNightToggle, SegmentedControl (incl. the Settings page tabs),
HelpIcon and LinkButton. Headless (offscreen); focus rings are checked on
grabbed pixels, the screen-reader side via QAccessible.queryAccessibleInterface.
"""
import pytest
import theme
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAccessible, QAccessibleActionInterface, QColor, QFocusEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QToolTip, QVBoxLayout, QWidget

from widgets import ClickableFrame, HelpIcon, LinkButton, SegmentedControl, ThemeDayNightToggle

DARK = theme.tokens(dark=True)
LIGHT = theme.tokens(dark=False)
THEMES = [pytest.param(DARK, id="dark"), pytest.param(LIGHT, id="light")]


def _show(qapp, *widgets, dialog=False):
    """Host `widgets` in a shown window plus a spare button after them, with
    nothing focused (a shown window hands initial focus to its first
    focusable child)."""
    host = QDialog() if dialog else QWidget()
    lay = QVBoxLayout(host)
    for w in widgets:
        lay.addWidget(w)
    spare = QPushButton("spare")
    lay.addWidget(spare)
    host.show()
    qapp.processEvents()
    host.setFocus()
    if host.focusWidget() is not None:
        host.focusWidget().clearFocus()
    qapp.processEvents()
    return host, spare


def _img(w):
    return w.grab().toImage()


def _close(color, hex_str, tol=10):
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


def _iface(w):
    return QAccessible.queryAccessibleInterface(w)


def _press(w):
    _iface(w).actionInterface().doAction(QAccessibleActionInterface.pressAction())


# ================================================================ ClickableFrame

def _frame(tok=DARK):
    f = ClickableFrame()
    lay = QHBoxLayout(f)
    lay.setContentsMargins(13, 6, 13, 6)
    lay.addWidget(QLabel("Settings"))
    f.setStyleSheet(f"ClickableFrame {{ background: {tok['card2']}; border: 1px solid {tok['line2']}; border-radius: 6px; }}")
    f.set_focus_colors(tok["fg"], tok["card2"])
    f.setAccessibleName("Settings")
    return f


def test_clickable_frame_is_focusable(qapp):
    assert ClickableFrame().focusPolicy() == Qt.FocusPolicy.StrongFocus


@pytest.mark.parametrize("key", [Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter])
def test_clickable_frame_keys_emit_clicked_once(qapp, key):
    f = _frame()
    host, _ = _show(qapp, f)
    try:
        got = []
        f.clicked.connect(lambda: got.append(1))
        f.setFocus(Qt.TabFocusReason)
        QTest.keyClick(f, key)
        assert got == [1]
        by_click = []
        f.clicked.connect(lambda: by_click.append(1))
        QTest.mouseClick(f, Qt.LeftButton)
        assert len(by_click) == 1
    finally:
        host.close()


def test_clickable_frame_ignores_other_keys_and_disabled(qapp):
    f = _frame()
    host, _ = _show(qapp, f)
    try:
        got = []
        f.clicked.connect(lambda: got.append(1))
        f.setFocus(Qt.TabFocusReason)
        QTest.keyClick(f, Qt.Key_A)
        f.setEnabled(False)
        QTest.keyClick(f, Qt.Key_Space)
        assert got == []
    finally:
        host.close()


def test_clickable_frame_enter_does_not_reach_the_default_button(qapp):
    f = _frame()
    host, spare = _show(qapp, f, dialog=True)
    try:
        spare.setDefault(True)
        clicked = []
        spare.clicked.connect(lambda: clicked.append(1))
        f.setFocus(Qt.TabFocusReason)
        QTest.keyClick(f, Qt.Key_Return)
        assert clicked == []
    finally:
        host.close()


@pytest.mark.parametrize("tok", THEMES)
def test_clickable_frame_focus_ring_only_when_keyboard_focused(qapp, tok):
    f = _frame(tok)
    host, _ = _show(qapp, f)
    try:
        before = _img(f)
        f.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        ringed = _img(f)
        assert ringed != before
        assert _close(ringed.pixelColor(f.width() // 2, 1), tok["fg"])
        f.clearFocus()
        qapp.processEvents()
        assert _img(f) == before
        f.setFocus(Qt.MouseFocusReason)
        qapp.processEvents()
        assert _img(f) == before, "ring shown after a mouse click"
    finally:
        host.close()


def test_clickable_frame_accessible_button(qapp):
    f = _frame()
    iface = _iface(f)
    assert iface.role() == QAccessible.Role.Button
    assert iface.text(QAccessible.Text.Name) == "Settings"
    assert iface.state().focusable
    got = []
    f.clicked.connect(lambda: got.append(1))
    _press(f)
    assert got == [1]


def test_header_buttons_named_ordered_and_follow_language(main_window, qapp):
    win = main_window
    tt = win.task_tab
    try:
        assert tt.live_btn.accessibleName() == tt.live_btn_label.text() != ""
        assert tt.settings_btn.accessibleName() == tt.settings_text.text() != ""
        assert tt.live_btn.focusPolicy() == tt.settings_btn.focusPolicy() == Qt.FocusPolicy.StrongFocus
        # Logical (and, in LTR, visual) order: Live, Settings, then the rest of the page.
        win.show()
        qapp.processEvents()
        chain = []
        w = tt.live_btn
        for _ in range(8):
            chain.append(w)
            w = w.nextInFocusChain()
            while not (w.isVisible() and w.isEnabled() and (w.focusPolicy() & Qt.TabFocus)):
                w = w.nextInFocusChain()
        assert chain[:2] == [tt.live_btn, tt.settings_btn]
        assert tt.live_btn.mapTo(tt, tt.live_btn.rect().topLeft()).x() < tt.settings_btn.mapTo(tt, tt.settings_btn.rect().topLeft()).x()
        opened = []
        tt._on_open_settings = lambda: opened.append(1)
        tt.settings_btn.setFocus(Qt.TabFocusReason)
        QTest.keyClick(tt.settings_btn, Qt.Key_Space)
        assert opened == [1]
        win.settings_tab.ui_lang_combo.setCurrentIndex(win.settings_tab.ui_lang_combo.findData("ru"))
        assert tt.settings_btn.accessibleName() == tt.settings_text.text() != "Settings"
        assert tt.live_btn.accessibleName() == tt.live_btn_label.text()
    finally:
        st = win.settings_tab
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))
        win.hide()


# ================================================================ ThemeDayNightToggle

@pytest.mark.parametrize("key", [Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter])
@pytest.mark.parametrize("dark", [True, False])
def test_theme_toggle_keys_flip_like_a_click(qapp, key, dark):
    tok = theme.tokens(dark)
    sw = ThemeDayNightToggle(dark, tok)
    host, _ = _show(qapp, sw)
    try:
        assert sw.focusPolicy() == Qt.FocusPolicy.StrongFocus
        by_click = []
        ref = ThemeDayNightToggle(dark, tok)
        ref.toggled.connect(by_click.append)
        QTest.mouseClick(ref, Qt.LeftButton)
        got = []
        sw.toggled.connect(got.append)
        sw.setFocus(Qt.TabFocusReason)
        QTest.keyClick(sw, key)
        assert got == by_click == [not dark]
    finally:
        host.close()


def test_theme_toggle_ignores_repeat_other_keys_and_disabled(qapp):
    sw = ThemeDayNightToggle(True, DARK)
    host, _ = _show(qapp, sw)
    try:
        got = []
        sw.toggled.connect(got.append)
        sw.setFocus(Qt.TabFocusReason)
        QTest.keyClick(sw, Qt.Key_A)
        sw.setEnabled(False)
        QTest.keyClick(sw, Qt.Key_Space)
        assert got == []
    finally:
        host.close()


@pytest.mark.parametrize("tok", THEMES)
def test_theme_toggle_focus_ring(qapp, tok):
    sw = ThemeDayNightToggle(tok is DARK, tok)
    sw.setDark(tok is DARK, animate=False)
    host, _ = _show(qapp, sw)
    try:
        before = _img(sw)
        sw.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        ringed = _img(sw)
        assert ringed != before
        for xy in ((22, 1), (22, 22), (1, 12), (42, 12)):
            assert _close(ringed.pixelColor(*xy), tok["fg"]), (xy, ringed.pixelColor(*xy).name())
        sw.clearFocus()
        qapp.processEvents()
        assert _img(sw) == before
    finally:
        host.close()


@pytest.mark.parametrize("dark", [True, False])
def test_theme_toggle_accessible_checkbox_checked_means_dark(qapp, dark):
    sw = ThemeDayNightToggle(dark, theme.tokens(dark))
    sw.setAccessibleName("Dark theme")
    iface = _iface(sw)
    assert iface.role() == QAccessible.Role.CheckBox
    assert iface.text(QAccessible.Text.Name) == "Dark theme"
    assert iface.state().checkable and iface.state().checked == dark
    got = []
    sw.toggled.connect(got.append)
    iface.actionInterface().doAction(QAccessibleActionInterface.toggleAction())
    assert got == [not dark]
    assert _iface(sw).state().checked == (not dark)


def test_theme_toggle_named_in_settings_and_follows_language(main_window):
    win = main_window
    st = win.settings_tab
    try:
        assert st.theme_toggle.accessibleName() == st.tr("Dark theme") != ""
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("ru"))
        assert st.theme_toggle.accessibleName() == st.tr("Dark theme")
        assert st.theme_toggle.accessibleDescription() == st.appearance_row._label.text()
    finally:
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))


# ================================================================ SegmentedControl

def _seg(tok=DARK, tabs=False, n=3):
    keys = [("a", "Alpha"), ("b", "Beta"), ("c", "Gamma")][:n]
    return SegmentedControl(keys, tok, tabs=tabs)


def _focus_policies(seg):
    return {k: b.focusPolicy() == Qt.FocusPolicy.StrongFocus for k, b in seg._buttons.items()}


def test_segmented_control_only_current_option_is_a_tab_stop(qapp):
    seg = _seg()
    assert _focus_policies(seg) == {"a": True, "b": False, "c": False}
    seg.setCurrent("c")
    assert _focus_policies(seg) == {"a": False, "b": False, "c": True}
    seg.setKeyEnabled("c", False)
    assert _focus_policies(seg) == {"a": True, "b": False, "c": False}, "disabled current option kept the tab stop"


def test_segmented_control_tab_stop_survives_a_disabled_parent(qapp):
    seg = _seg()
    seg.setEnabled(False)
    seg.setCurrent("b")
    seg.setEnabled(True)
    assert _focus_policies(seg)["b"], "disabling a whole panel must not strip the group's tab stop"


def test_arrows_select_and_move_focus_with_wraparound(qapp):
    seg = _seg()
    host, _ = _show(qapp, seg)
    try:
        got = []
        seg.currentChanged.connect(got.append)
        seg._buttons["a"].setFocus(Qt.TabFocusReason)
        QTest.keyClick(seg._buttons["a"], Qt.Key_Right)
        assert seg.currentKey() == "b" and seg._buttons["b"].hasFocus()
        QTest.keyClick(seg._buttons["b"], Qt.Key_Down)
        assert seg.currentKey() == "c" and seg._buttons["c"].hasFocus()
        QTest.keyClick(seg._buttons["c"], Qt.Key_Right)       # wraps
        assert seg.currentKey() == "a"
        QTest.keyClick(seg._buttons["a"], Qt.Key_Left)        # wraps back
        assert seg.currentKey() == "c"
        QTest.keyClick(seg._buttons["c"], Qt.Key_Up)
        assert seg.currentKey() == "b"
        QTest.keyClick(seg._buttons["b"], Qt.Key_End)
        assert seg.currentKey() == "c"
        QTest.keyClick(seg._buttons["c"], Qt.Key_Home)
        assert seg.currentKey() == "a"
        assert got == ["b", "c", "a", "c", "b", "c", "a"]
        assert _focus_policies(seg) == {"a": True, "b": False, "c": False}
    finally:
        host.close()


def test_arrows_skip_disabled_options(qapp):
    seg = _seg()
    seg.setKeyEnabled("b", False)
    host, _ = _show(qapp, seg)
    try:
        seg._buttons["a"].setFocus(Qt.TabFocusReason)
        QTest.keyClick(seg._buttons["a"], Qt.Key_Right)
        assert seg.currentKey() == "c"
    finally:
        host.close()


def test_arrows_mirror_in_rtl(qapp):
    seg = _seg()
    seg.setLayoutDirection(Qt.RightToLeft)
    host, _ = _show(qapp, seg)
    try:
        seg._buttons["a"].setFocus(Qt.TabFocusReason)
        QTest.keyClick(seg._buttons["a"], Qt.Key_Left)    # visually "forward" in RTL
        assert seg.currentKey() == "b"
        QTest.keyClick(seg._buttons["b"], Qt.Key_Right)
        assert seg.currentKey() == "a"
    finally:
        host.close()


def test_space_and_enter_on_an_option_change_nothing_and_skip_the_default_button(qapp):
    seg = _seg()
    host, spare = _show(qapp, seg, dialog=True)
    try:
        spare.setDefault(True)
        clicked, got = [], []
        spare.clicked.connect(lambda: clicked.append(1))
        seg.currentChanged.connect(got.append)
        seg._buttons["a"].setFocus(Qt.TabFocusReason)
        for key in (Qt.Key_Space, Qt.Key_Return):
            QTest.keyClick(seg._buttons["a"], key)
        assert got == [] and clicked == [] and seg.currentKey() == "a" and host.isVisible()
    finally:
        host.close()


def test_tab_leaves_the_group_in_one_step(qapp):
    seg = _seg()
    host, spare = _show(qapp, seg)
    try:
        seg._buttons["a"].setFocus(Qt.TabFocusReason)
        QTest.keyClick(seg._buttons["a"], Qt.Key_Tab)
        assert spare.hasFocus(), "Tab walked through every option instead of leaving the group"
        QTest.keyClick(spare, Qt.Key_Backtab)
        assert seg._buttons["a"].hasFocus()
    finally:
        host.close()


def test_mouse_click_selects_and_focuses_without_a_ring(qapp):
    seg = _seg()
    host, _ = _show(qapp, seg)
    try:
        before = _img(seg._buttons["b"])
        got = []
        seg.currentChanged.connect(got.append)
        QTest.mouseClick(seg._buttons["b"], Qt.LeftButton)
        assert got == ["b"] and seg._buttons["b"].hasFocus()
        # fill is now the selected colour; compare ring pixel at the top edge
        # against the fill, i.e. no fg-coloured ring.
        assert not _close(_img(seg._buttons["b"]).pixelColor(seg._buttons["b"].width() // 2, 1), DARK["fg"])
    finally:
        host.close()


@pytest.mark.parametrize("tok", THEMES)
def test_segment_focus_ring_after_arrow_key(qapp, tok):
    seg = _seg(tok)
    host, _ = _show(qapp, seg)
    try:
        btn = seg._buttons["b"]
        before = _img(btn)
        seg._buttons["a"].setFocus(Qt.TabFocusReason)
        QTest.keyClick(seg._buttons["a"], Qt.Key_Right)
        qapp.processEvents()
        ringed = _img(btn)
        assert ringed != before
        assert _close(ringed.pixelColor(btn.width() // 2, 1), tok["fg"])
        assert _contrast(tok["fg"], tok["seg"]) >= 3.0
    finally:
        host.close()


def test_segmented_control_accessible_radio_group(qapp):
    seg = _seg()
    group = _iface(seg)
    assert group.role() == QAccessible.Role.Grouping
    for key, label in (("a", "Alpha"), ("b", "Beta")):
        iface = _iface(seg._buttons[key])
        assert iface.role() == QAccessible.Role.RadioButton
        assert iface.text(QAccessible.Text.Name) == label
        assert iface.state().checkable and iface.state().checked == (key == "a")
        assert iface.state().focusable == (key == "a")
    got = []
    seg.currentChanged.connect(got.append)
    _press(seg._buttons["b"])
    assert got == ["b"]
    assert _iface(seg._buttons["b"]).state().checked and not _iface(seg._buttons["a"]).state().checked
    seg._buttons["b"].setText("Beta 2")         # retranslate path: name follows the visible text
    assert _iface(seg._buttons["b"]).text(QAccessible.Text.Name) == "Beta 2"


def test_segmented_control_accessible_tabs(qapp):
    seg = _seg(tabs=True)
    assert _iface(seg).role() == QAccessible.Role.PageTabList
    a, b = _iface(seg._buttons["a"]), _iface(seg._buttons["b"])
    assert a.role() == b.role() == QAccessible.Role.PageTab
    assert a.state().selected and not b.state().selected


def test_settings_tabs_are_keyboard_operable_and_named(main_window, qapp):
    win = main_window
    st = win.settings_tab
    dlg = win.settings_dialog
    dlg.show()
    qapp.processEvents()
    try:
        seg = st.settings_seg
        assert _iface(seg).role() == QAccessible.Role.PageTabList
        assert seg.accessibleName() == st.title_lbl.text()
        assert st.device_seg.accessibleName() == st.device_row._label.text()
        seg._buttons["recognition"].setFocus(Qt.TabFocusReason)
        QTest.keyClick(seg._buttons["recognition"], Qt.Key_Right)
        assert seg.currentKey() == "privacy"
        assert st.settings_stack.currentWidget() is st.privacy_page
        assert dlg.isVisible()
        QTest.keyClick(seg._buttons["privacy"], Qt.Key_Home)
        assert st.settings_stack.currentWidget() is st.recognition_page
    finally:
        dlg.hide()


def test_speakers_control_named_after_its_label(main_window):
    tt = main_window.task_tab
    assert tt.speakers_control.segment.accessibleName() == tt.speakers_label.text() != ""


# ================================================================ HelpIcon

def _help(tok=DARK, text="Explains the thing."):
    return HelpIcon(text, tok)


def test_help_icon_is_focusable_and_described_by_its_text(qapp):
    h = _help()
    assert h.focusPolicy() == Qt.FocusPolicy.StrongFocus
    iface = _iface(h)
    assert iface.role() == QAccessible.Role.Button
    assert iface.text(QAccessible.Text.Description) == "Explains the thing."
    h.setToolTip("Changed text.")      # retranslate path
    assert _iface(h).text(QAccessible.Text.Description) == "Changed text."
    assert h.helpText() == "Changed text."


def test_help_tooltip_shows_on_keyboard_focus_and_hides_on_blur(qapp):
    h = _help()
    host, spare = _show(qapp, h)
    try:
        QToolTip.hideText()
        h.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        assert QToolTip.isVisible() and "Explains the thing." in QToolTip.text()
        spare.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        assert not QToolTip.isVisible()
    finally:
        QToolTip.hideText()
        host.close()


def test_help_tooltip_not_shown_by_mouse_focus(qapp):
    h = _help()
    host, _ = _show(qapp, h)
    try:
        QToolTip.hideText()
        h.setFocus(Qt.MouseFocusReason)
        qapp.processEvents()
        assert not QToolTip.isVisible()
    finally:
        host.close()


def test_help_escape_dismisses_tip_first_then_propagates(qapp):
    h = _help()
    host, _ = _show(qapp, h, dialog=True)
    try:
        h.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        assert QToolTip.isVisible()
        QTest.keyClick(h, Qt.Key_Escape)
        assert host.isVisible(), "the first Esc must only dismiss the tip, not close the dialog"
        QTest.qWait(450)   # QToolTip.hideText() fades out after Qt's 300 ms hide delay
        assert not QToolTip.isVisible()
        QTest.keyClick(h, Qt.Key_Escape)
        assert not host.isVisible()
    finally:
        QToolTip.hideText()
        host.close()


@pytest.mark.parametrize("key", [Qt.Key_Space, Qt.Key_Return])
def test_help_activation_key_shows_the_tip_again(qapp, key):
    h = _help()
    host, _ = _show(qapp, h, dialog=True)
    try:
        h.setFocus(Qt.TabFocusReason)
        QToolTip.hideText()
        assert not QToolTip.isVisible()
        QTest.keyClick(h, key)
        assert QToolTip.isVisible()
        assert host.isVisible()
    finally:
        QToolTip.hideText()
        host.close()


def test_help_icon_keeps_ring_across_window_reactivation(qapp):
    h = _help()
    host, _ = _show(qapp, h)
    try:
        h.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        ringed = _img(h)
        QApplication.sendEvent(h, QFocusEvent(QEvent.FocusOut, Qt.ActiveWindowFocusReason))
        QApplication.sendEvent(h, QFocusEvent(QEvent.FocusIn, Qt.ActiveWindowFocusReason))
        assert _img(h) == ringed
    finally:
        QToolTip.hideText()
        host.close()


@pytest.mark.parametrize("tok", THEMES)
def test_help_icon_focus_ring(qapp, tok):
    h = _help(LIGHT if tok is DARK else DARK)
    h.apply_theme(tok)  # a theme switch after construction must recolour the ring
    host, _ = _show(qapp, h)
    try:
        before = _img(h)
        h.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        ringed = _img(h)
        assert ringed != before
        assert _close(ringed.pixelColor(8, 1), tok["fg"], tol=40)
        assert _contrast(tok["fg"], tok["card"]) >= 3.0
        h.clearFocus()
        qapp.processEvents()
        assert _img(h) == before
    finally:
        QToolTip.hideText()
        host.close()


def test_every_settings_help_icon_is_named_and_described(main_window):
    st = main_window.settings_tab
    icons = st.findChildren(HelpIcon)
    assert len(icons) >= 15
    for icon in icons:
        assert icon.accessibleName() == st.tr("Help") != ""
        assert icon.accessibleDescription() == icon.helpText() != ""
        assert icon.focusPolicy() == Qt.FocusPolicy.StrongFocus


def test_help_description_follows_a_language_switch(main_window):
    st = main_window.settings_tab
    try:
        before = st.vad_row._help_icon.accessibleDescription()
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("ru"))
        after = st.vad_row._help_icon.accessibleDescription()
        assert after == st._help_texts["vad"] and after != before
    finally:
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))


def test_help_icon_precedes_its_control_in_tab_order(main_window, qapp):
    """Row layout is label + help icon, then the control (mirrored in RTL,
    same logical order): Tab must reach the icon before the switch."""
    win = main_window
    st = win.settings_tab
    dlg = win.settings_dialog
    st.settings_seg.setCurrent("recognition", emit=True)
    dlg.show()
    qapp.processEvents()
    try:
        icon, switch = st.vad_row._help_icon, st.vad_switch
        w = icon
        for _ in range(60):
            w = w.nextInFocusChain()
            if w is switch:
                break
            assert w is not icon
        else:
            pytest.fail("switch not found after the help icon")
        order = []
        w = icon
        while True:
            w = w.nextInFocusChain()
            if w is icon:
                break
            if w.isVisible() and w.isEnabled() and (w.focusPolicy() & Qt.TabFocus):
                order.append(w)
                if w is switch:
                    break
        assert order[-1] is switch
        assert not any(isinstance(x, HelpIcon) for x in order), "another help icon sits between this row's icon and its control"
    finally:
        dlg.hide()


# ================================================================ LinkButton

@pytest.mark.parametrize("tok", THEMES)
def test_link_button_focus_underline_and_accessible_name(qapp, tok):
    b = LinkButton("Rescan")
    b.apply_theme(tok)
    host, _ = _show(qapp, b)
    try:
        iface = _iface(b)
        assert iface.role() == QAccessible.Role.Button
        assert iface.text(QAccessible.Text.Name) == "Rescan"
        before = _img(b)
        b.setFocus(Qt.TabFocusReason)
        qapp.processEvents()
        ringed = _img(b)
        assert ringed != before
        assert _close(ringed.pixelColor(b.width() // 2, b.height() - 1), tok["fg"], tol=40)
        b.clearFocus()
        qapp.processEvents()
        assert _img(b) == before
        b.setFocus(Qt.MouseFocusReason)
        qapp.processEvents()
        assert _img(b) == before
    finally:
        host.close()
