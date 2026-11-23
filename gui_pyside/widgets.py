# coding: utf-8
"""
Small reusable custom-painted controls shared between settings_tab.py and
task_tab.py, matching the UI design spec's segmented
control / switch / day-night toggle pixel spec (colors keyed by exact
`--token` names) more closely than reaching for qfluentwidgets' own themed
equivalents, which don't expose these particular numbers per-token.
"""
import html
import math

from PySide6.QtCore import QEasingCurve, QRect, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QAccessible, QAccessibleActionInterface, QAccessibleStateChangeEvent, QColor, QFont, QLinearGradient,
    QPainter, QPen,
)
from PySide6.QtWidgets import (
    QAccessibleWidget, QFrame, QHBoxLayout, QLabel, QLayout, QPushButton, QStyle, QWidget,
)

import theme as th


def wrap_tooltip(text, max_width=320):
    """Wraps plain tooltip text as rich text with a CSS max-width, so Qt's
    QToolTip word-wraps it into a paragraph instead of its default
    plain-text behavior -- one line sized to fit the whole string, which
    for this app's multi-sentence explanations (HELP_TEXT in
    settings_tab.py, summarize.py's per-model tooltips) rendered as a
    single line stretching across the entire screen."""
    if not text:
        return text
    escaped = html.escape(text).replace("\n", "<br>")
    return f'<div style="max-width:{max_width}px;">{escaped}</div>'


class HelpIcon(QLabel):
    """Small round "?" affordance that shows an explanatory native QToolTip
    on hover -- used next to setting-row labels (settings_tab.py) that need
    a short explanation. Plain `setToolTip()` (via `wrap_tooltip()` so long
    explanations word-wrap -- see that function's docstring) rather than a
    custom popup, matching the one tooltip pattern already in this codebase
    (task_tab.py's `ElidingLabel.setFullText()`).

    Deliberately painted as a *solid* accent circle with a white glyph, not
    a tinted/low-opacity dot: the equivalent "?" badge in the old
    gui_transcribe.py used a background mixed at ~12% opacity over the
    surface color with muted gray text, which rendered as a near-invisible
    pale dot -- the actual reason a user couldn't find it. Uses the fixed
    `acc_solid` token (same blue as the primary Start/Done button and the
    selected SegmentedControl state) rather than the theme-varying `acc`
    token, so contrast against the card background stays strong in both
    light and dark themes without a separate light/dark color to maintain.
    """

    SIZE = 16

    def __init__(self, tooltip_text, tok=None, parent=None):
        super().__init__("?", parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.WhatsThisCursor)
        f = QFont()
        f.setPointSize(8)
        f.setWeight(QFont.Weight.DemiBold)
        self.setFont(f)
        self.setToolTip(tooltip_text)
        self.apply_theme(tok or th.tokens(True))

    def setToolTip(self, text):
        super().setToolTip(wrap_tooltip(text))

    def apply_theme(self, tok):
        self.setStyleSheet(
            f"background: {tok['acc_solid']}; color: #ffffff; "
            f"border-radius: {self.SIZE // 2}px; border: none;"
        )


class Card(QFrame):
    """radius-8 card with `inset 0 0 0 1px var(--line)` -- Qt has no inset
    box-shadow, approximated with a real 1px border, used by every card in
    both the main window and the settings dialog."""

    def __init__(self, tok, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.apply_theme(tok)

    def apply_theme(self, tok):
        self.setStyleSheet(f"Card {{ background: {tok['card']}; border: 1px solid {tok['line']}; border-radius: 8px; }}")


def row_divider(tok):
    """1px `--sep` divider between the rows of a list-card."""
    d = QFrame()
    d.setFixedHeight(1)
    d.setStyleSheet(f"background-color: {tok['sep']}; border: none;")
    return d


class TrailingFlowLayout(QLayout):
    """A row of buttons that wraps onto further lines instead of shrinking
    them, every line aligned to the trailing edge (right in LTR, left in
    RTL) -- the Log card's Rename/Export/Open-transcript row (UX layout
    audit, 2026-11-03: in de/es/fr/hi/pt_BR/ru, and in every locale once PII
    masking adds "Export redacted", that row alone needed more width than
    the window's 700 px minimum, so Qt clipped the button labels mid-glyph).

    Not qfluentwidgets' FlowLayout (used for the profile chips): that one
    reports its sizeHint() as a single item's width (so beside a stretch it
    would always collapse to one button per line), lays items out
    left-to-right only (no RTL mirroring) and keeps hidden items' slots
    unless isTight=True. Here:
      * sizeHint() is the whole row on one line, so with room to spare the
        row looks exactly like the QHBoxLayout it replaced;
      * minimumSize() is the widest visible item -- no item is ever given
        less than its own sizeHint(); a narrower slot means another line;
      * hidden widgets take no space (QLayoutItem.isEmpty());
      * heightForWidth() lets the parent card grow by a line when it wraps;
      * lines are computed in LTR terms and mirrored with QStyle.visualRect,
        the same way QBoxLayout itself mirrors for RTL."""

    def __init__(self, parent=None, h_spacing=10, v_spacing=6):
        super().__init__(parent)
        self._items = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing

    # QLayout's item bookkeeping
    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            item = self._items.pop(index)
            self.invalidate()
            return item
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def _visible(self):
        return [it for it in self._items if not it.isEmpty()]

    def _margins_wh(self):
        m = self.contentsMargins()
        return m.left() + m.right(), m.top() + m.bottom()

    def sizeHint(self):
        items = self._visible()
        mw, mh = self._margins_wh()
        if not items:
            return QSize(mw, mh)
        width = sum(it.sizeHint().width() for it in items) + self._h_spacing * (len(items) - 1)
        height = max(it.sizeHint().height() for it in items)
        return QSize(width + mw, height + mh)

    def minimumSize(self):
        items = self._visible()
        mw, mh = self._margins_wh()
        if not items:
            return QSize(mw, mh)
        return QSize(max(it.sizeHint().width() for it in items) + mw,
                     max(it.sizeHint().height() for it in items) + mh)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, apply=True)

    def _lines(self, avail):
        lines, line, used = [], [], 0
        for it in self._visible():
            w = it.sizeHint().width()
            needed = w if not line else used + self._h_spacing + w
            if line and needed > avail:
                lines.append(line)
                line, used = [it], w
            else:
                line.append(it)
                used = needed
        if line:
            lines.append(line)
        return lines

    def _do_layout(self, rect, apply):
        m = self.contentsMargins()
        inner = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        y = inner.y()
        lines = self._lines(inner.width())
        parent = self.parentWidget()
        direction = parent.layoutDirection() if parent is not None else Qt.LayoutDirection.LeftToRight
        for n, line in enumerate(lines):
            line_h = max(it.sizeHint().height() for it in line)
            line_w = sum(it.sizeHint().width() for it in line) + self._h_spacing * (len(line) - 1)
            x = inner.x() + max(0, inner.width() - line_w)  # trailing-aligned, LTR terms
            if apply:
                for it in line:
                    hint = it.sizeHint()
                    ltr = QRect(x, y + (line_h - hint.height()) // 2, hint.width(), hint.height())
                    it.setGeometry(QStyle.visualRect(direction, inner, ltr))
                    x += hint.width() + self._h_spacing
            y += line_h + (self._v_spacing if n < len(lines) - 1 else 0)
        return y - rect.y() + m.bottom()


class ClickableFrame(QFrame):
    """QFrame that emits `clicked` -- used for the secondary "N warnings" /
    "Settings" buttons in the titlebar row, which need custom multi-widget
    content (a colored dot + text, or a glyph + text) that a plain
    QPushButton can't host as cleanly."""

    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(e)


class LinkButton(QPushButton):
    """Text-only "link" action -- e.g. "Change…", "Rescan", "Check now",
    "Reset to recommended"."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)
        self.apply_theme(th.tokens(True))

    def apply_theme(self, tok):
        self.setStyleSheet(f"""
            QPushButton {{
                border: none; background: transparent; color: {tok['acc']};
                font-size: 12px; text-align: left; padding: 0;
            }}
            QPushButton:hover {{ color: {tok['accHi']}; text-decoration: underline; }}
            QPushButton:disabled {{ color: {tok['dis']}; text-decoration: none; }}
        """)


class SectionHeader(QWidget):
    """11px/600 uppercase section title, optional trailing extra text and a
    link button -- design spec: "Recognition" / "System … Rescan"."""

    def __init__(self, text, tok, link_text=None, on_link=None, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 0, 0, 0)
        layout.setSpacing(10)

        self.title = QLabel(text.upper())
        f = QFont()
        f.setPointSize(8)
        f.setWeight(QFont.Weight.DemiBold)
        self.title.setFont(f)
        layout.addWidget(self.title)
        layout.addStretch(1)

        self.extra = QLabel("")
        # Word-wrap -- an unwrapped extra label sizes to its full single-line
        # width and can then pin the dialog's minimumSizeHint() wider than
        # its floor (test_dialog_resize.py's former xfail finding, fixed
        # 2026-09-16). Wrapping only kicks in once the row is squeezed
        # narrower than the text needs. No current header sets extra text
        # (its only user, the removed security check's status line, is
        # gone); the label is kept so the row layout stays unchanged.
        self.extra.setWordWrap(True)
        layout.addWidget(self.extra)

        self.link = None
        if link_text:
            self.link = LinkButton(link_text)
            if on_link:
                self.link.clicked.connect(on_link)
            layout.addWidget(self.link)

        self.apply_theme(tok)

    def apply_theme(self, tok):
        self.title.setStyleSheet(f"color: {tok['fg4']}; letter-spacing: 1px; border: none; background: transparent;")
        self.extra.setStyleSheet(f"font-size: 11.5px; color: {tok['fg5']}; border: none; background: transparent;")
        if self.link:
            self.link.apply_theme(tok)


class SegmentedControl(QWidget):
    """Flex row of buttons on a `--seg` track, selected item filled with the
    fixed primary color -- reused for Speakers Auto/Exact/Range, Device
    GPU/CPU, and the Result panel's Transcript/Log toggle (the design spec's
    segmented-control markup is identical in all three places)."""

    currentChanged = Signal(str)

    def __init__(self, options, tok, small=False, parent=None):
        """options: list of (key, label)."""
        super().__init__(parent)
        self._options = list(options)
        self._current = self._options[0][0] if self._options else None
        self._buttons = {}
        self._small = small

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)

        for key, label in self._options:
            btn = QPushButton(label)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFlat(True)
            btn.clicked.connect(lambda _checked=False, k=key: self.setCurrent(k, emit=True))
            layout.addWidget(btn)
            self._buttons[key] = btn

        self.apply_theme(tok)

    def setCurrent(self, key, emit=False):
        if key not in self._buttons or key == self._current:
            return
        self._current = key
        self._refresh()
        if emit:
            self.currentChanged.emit(key)

    def currentKey(self):
        return self._current

    def setKeyEnabled(self, key, enabled):
        if key in self._buttons:
            self._buttons[key].setEnabled(enabled)
        self._refresh()

    def setKeyToolTip(self, key, text):
        if key in self._buttons:
            self._buttons[key].setToolTip(text)

    def apply_theme(self, tok):
        self._tok = tok
        self.setStyleSheet(f"SegmentedControl {{ background: {tok['seg']}; border-radius: 7px; }}")
        self._refresh()

    def _refresh(self):
        tok = self._tok
        pad = "3px 10px" if self._small else "4px 13px"
        fsize = "11.5px" if self._small else "12.5px"
        for key, btn in self._buttons.items():
            on = key == self._current
            enabled = btn.isEnabled()
            bg = th.ACC_SOLID if on else "transparent"
            fg = "#ffffff" if on else (tok["dis"] if not enabled else tok["fg3"])
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: none; border-radius: 5px; padding: {pad};
                    font-size: {fsize}; background: {bg}; color: {fg};
                }}
                QPushButton:disabled {{ color: {tok['dis']}; background: transparent; }}
            """)


def _knob_x_on_side(on, is_rtl, low_x, high_x):
    """Physical x-coordinate for a slide-toggle knob given its on/off state
    and the widget's layoutDirection() -- shared by ToggleSwitch and
    ThemeDayNightToggle below, whose paintEvents are otherwise near-
    duplicates of each other per the RTL-mirroring UX audit finding that
    introduced this helper.

    In LTR, "on" always renders at the trailing edge (`high_x`, physically
    the right side, matching this app's existing LTR toggle art). iOS/
    Android RTL toggle convention mirrors that so "on" still renders at the
    trailing edge once reading direction flips -- which is the *left* edge
    (`low_x`) in RTL. Swapping which edge "on" maps to (rather than
    swapping `low_x`/`high_x` themselves) keeps the two candidate x
    positions fixed to the widget's own physical geometry regardless of
    direction.
    """
    if is_rtl:
        on = not on
    return high_x if on else low_x


class ToggleSwitch(QWidget):
    """40x22 pill switch -- VAD filter. Uses the theme-dependent `--acc`
    (not the fixed primary color) per the design spec's vadBg/vadRing/vadKnob.

    Keyboard (a11y fix, 2026-11-23): the switch is Tab-focusable
    (Qt.StrongFocus); Space, Enter and Return toggle it exactly like a click
    (same `toggled` emission). Enter is consumed here on purpose -- with the
    switch focused it flips the switch instead of reaching the dialog's
    default "Done" button, so toggling never closes the Settings dialog by
    accident (Esc still closes it). Held-key auto-repeat is ignored so
    holding Space does not flicker the setting.

    Focus ring: a 2 px `fg`-coloured outline (plus a 1 px `card`-coloured gap
    inside it, so it also separates from the accent-filled track) painted
    inside the widget's own 40x22 bounds -- the fixed size is kept so the
    row layouts and the pixel-sampling tests do not move. It is shown for
    keyboard focus only (Tab/Backtab/shortcut/programmatic) and hidden after
    a mouse click (platform convention); the first key press while focused
    brings it back.

    Screen readers: `_ToggleSwitchAccessible` below exposes it as a
    checkable CheckBox with a Toggle action. The accessible *name* is set by
    whoever places the switch next to its label (settings_tab's
    `_param_row`), because this widget has no text of its own."""

    toggled = Signal(bool)

    _TOGGLE_KEYS = (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)

    def __init__(self, tok, parent=None):
        super().__init__(parent)
        self.setFixedSize(40, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._checked = False
        self._tok = tok
        self._focus_visible = False

    def isChecked(self):
        return self._checked

    def setChecked(self, checked, emit=False):
        checked = bool(checked)
        if checked == self._checked:
            return
        self._checked = checked
        self.update()
        if QAccessible.isActive():
            state = QAccessible.State()
            state.checked = True
            QAccessible.updateAccessibility(QAccessibleStateChangeEvent(self, state))
        if emit:
            self.toggled.emit(self._checked)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked, emit=True)
        super().mousePressEvent(e)

    def keyPressEvent(self, e):
        if e.key() in self._TOGGLE_KEYS and self.isEnabled():
            e.accept()
            if not e.isAutoRepeat():
                if not self._focus_visible:
                    self._focus_visible = True
                    self.update()
                self.setChecked(not self._checked, emit=True)
            return
        super().keyPressEvent(e)

    # Window (de)activation and popups also deliver focus events; they say
    # nothing about HOW the switch got focus, so they keep the ring state
    # (Alt-Tab away and back must not lose a keyboard user's ring).
    _FOCUS_KEEP_REASONS = (Qt.FocusReason.ActiveWindowFocusReason, Qt.FocusReason.PopupFocusReason)

    def focusInEvent(self, e):
        if e.reason() not in self._FOCUS_KEEP_REASONS:
            self._focus_visible = e.reason() != Qt.FocusReason.MouseFocusReason
        self.update()
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        if e.reason() not in self._FOCUS_KEEP_REASONS:
            self._focus_visible = False
        self.update()
        super().focusOutEvent(e)

    def apply_theme(self, tok):
        self._tok = tok
        self.update()

    def paintEvent(self, _e):
        tok = self._tok
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)  # disabled (e.g. VAD forced on in bilingual mode)
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(tok["acc"]) if self._checked else QColor(0, 0, 0, 0))
        p.drawRoundedRect(rect, 11, 11)

        ring = QColor(tok["acc"] if self._checked else tok["fg4"])
        pen = QPen(ring)
        pen.setWidthF(1)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, 11, 11)

        knob_d = 18
        is_rtl = self.layoutDirection() == Qt.RightToLeft
        x = _knob_x_on_side(self._checked, is_rtl, 2, self.width() - 2 - knob_d)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(tok["bg"] if self._checked else tok["fg3"]))
        p.drawEllipse(QRectF(x, 2, knob_d, knob_d))

        if self._focus_visible and self.hasFocus():
            # Symmetric, so nothing to mirror for RTL. Painted last, over the
            # track edge and the knob's outer pixel.
            p.setBrush(Qt.BrushStyle.NoBrush)
            inner = QPen(QColor(tok["card"]))
            inner.setWidthF(1)
            p.setPen(inner)
            p.drawRoundedRect(QRectF(2.5, 2.5, self.width() - 5, self.height() - 5), 8.5, 8.5)
            outer = QPen(QColor(tok["fg"]))
            outer.setWidthF(2)
            p.setPen(outer)
            p.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 10, 10)


class _ToggleSwitchAccessible(QAccessibleWidget, QAccessibleActionInterface):
    """Screen-reader view of a ToggleSwitch (Qt's default for a bare QWidget
    is an unnamed "client" pane with no state): role CheckBox, `checkable` +
    `checked` state read live from the widget, and a Toggle action (what UI
    Automation's Toggle/Invoke patterns call). Name and description come from
    the widget's accessibleName/accessibleDescription, handled by
    QAccessibleWidget itself."""

    def __init__(self, widget):
        QAccessibleWidget.__init__(self, widget, QAccessible.Role.CheckBox)

    def state(self):
        st = super().state()
        sw = self.widget()
        st.checkable = True
        st.checked = bool(sw.isChecked())
        return st

    def actionNames(self):
        return [QAccessibleActionInterface.toggleAction(), QAccessibleActionInterface.setFocusAction()]

    def doAction(self, action_name):
        sw = self.widget()
        if action_name in (QAccessibleActionInterface.toggleAction(), QAccessibleActionInterface.pressAction()):
            if sw.isEnabled():
                sw.setChecked(not sw.isChecked(), emit=True)
            return True
        if action_name == QAccessibleActionInterface.setFocusAction():
            sw.setFocus(Qt.FocusReason.OtherFocusReason)
            return True
        return super().doAction(action_name)


def _accessible_factory(class_name, obj):
    if class_name == "ToggleSwitch" and isinstance(obj, ToggleSwitch):
        return _ToggleSwitchAccessible(obj)
    return None


QAccessible.installFactory(_accessible_factory)


class ThemeDayNightToggle(QWidget):
    """44x24 day/night switch -- compact variant of the design spec's
    original 118x32/"Light"/"Dark"-labelled Appearance slider, shrunk after
    that size read as too long
    next to the settings dialog's other rows: same white 20px knob with a
    sun/moon glyph, same gradient/`--seg` track and 280ms slide (per
    theme_toggle.py's reference Tkinter widget, reproduced here with
    QVariantAnimation since that widget itself isn't portable to PySide6),
    just without the inline text label that drove the old width.
    Light track is a `#2e8bd6 -> #4cc2ff` gradient; dark track is `--seg`.
    """

    toggled = Signal(bool)  # emits the new `dark` value

    KNOB_TRAVEL = 20

    def __init__(self, dark, tok, parent=None):
        super().__init__(parent)
        self.setFixedSize(44, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._dark = dark
        self._tok = tok
        is_rtl = self.layoutDirection() == Qt.RightToLeft
        self._knob_x = _knob_x_on_side(not dark, is_rtl, 0.0, float(self.KNOB_TRAVEL))

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(280)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_value)

    def _on_anim_value(self, v):
        self._knob_x = float(v)
        self.update()

    def setDark(self, dark, animate=True):
        self._dark = dark
        is_rtl = self.layoutDirection() == Qt.RightToLeft
        target = _knob_x_on_side(not dark, is_rtl, 0.0, float(self.KNOB_TRAVEL))
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self._knob_x)
            self._anim.setEndValue(target)
            self._anim.start()
        else:
            self._knob_x = target
            self.update()

    def apply_theme(self, tok, dark):
        self._tok = tok
        # A click on this widget itself starts a 280ms animation *and*
        # synchronously emits `toggled` -> SettingsTab.themeToggled ->
        # MainWindow._on_theme_toggled -> back into this same apply_theme()
        # call, all within the same call stack as the click. If that were
        # allowed to force an instant animate=False jump here, it would
        # stomp the animation already in flight toward the same target,
        # producing a jump-then-animate-back glitch. Skip the instant jump
        # when an animation we're already driving toward this exact state
        # is running; any *other* theme-change path (initial construction,
        # a future non-widget theme switch) still gets the instant sync.
        if self._anim.state() == QVariantAnimation.State.Running and self._dark == dark:
            self.update()
            return
        self.setDark(dark, animate=False)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            new_dark = not self._dark
            self.setDark(new_dark)
            self.toggled.emit(new_dark)
        super().mousePressEvent(e)

    def paintEvent(self, _e):
        tok = self._tok
        light = not self._dark
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(0, 0, self.width(), self.height())

        p.setPen(Qt.PenStyle.NoPen)
        if light:
            grad = QLinearGradient(rect.topLeft(), rect.topRight())
            grad.setColorAt(0.0, QColor("#2e8bd6"))
            grad.setColorAt(1.0, QColor("#4cc2ff"))
            p.setBrush(grad)
        else:
            p.setBrush(QColor(tok["seg"]))
        p.drawRoundedRect(rect, 12, 12)

        ring = QColor("#7fd3ff") if light else QColor(tok["btnLine"])
        pen = QPen(ring)
        pen.setWidthF(1)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)

        knob_rect = QRectF(2 + self._knob_x, 2, 20, 20)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(knob_rect)

        # Icon geometry scaled by knob_d(20)/knob_d_orig(26) = ~0.77 from
        # the original 118x32 layout's numbers, so the glyph keeps the same
        # proportions relative to the knob after the shrink.
        icon_color = QColor("#f0a800") if light else QColor("#4b45cf")
        pen = QPen(icon_color)
        pen.setWidthF(1.3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = knob_rect.center().x(), knob_rect.center().y()
        if light:
            r = 2.6
            p.drawEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r))
            for i in range(8):
                ang = math.radians(i * 45)
                x1, y1 = cx + (r + 1.0) * math.cos(ang), cy + (r + 1.0) * math.sin(ang)
                x2, y2 = cx + (r + 2.6) * math.cos(ang), cy + (r + 2.6) * math.sin(ang)
                p.drawLine(int(x1), int(y1), int(x2), int(y2))
        else:
            p.setBrush(icon_color)
            p.setPen(Qt.PenStyle.NoPen)
            r = 4.6
            p.drawEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r))
            p.setBrush(QColor("#ffffff"))
            # theme_toggle.py's reference widget cuts the crescent by
            # offsetting a same-color-as-background circle -- here we use
            # the knob's own white fill for the cutout instead, since we're
            # not guaranteed the page bg color at this paint level.
            p.drawEllipse(QRectF(cx - r + 2.0, cy - r + 0.9, 2 * r, 2 * r))
