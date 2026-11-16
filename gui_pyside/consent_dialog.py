# coding: utf-8
"""
The Live recording consent dialog (TaskTab._show_live_consent_dialog).

It replaces a QMessageBox because a QMessageBox grows with its text: the
consent wording in Hindi needs ~610 px of height (Devanagari lines are ~21 px)
and the French one ~520-540 px, while a 1366x768 laptop at 125 % scaling has
only ~538 px of client area. The OK/Cancel buttons of such a dialog end up
below the screen edge and the user can neither read the end of the text nor
agree. This dialog caps its own height at the screen's availableGeometry()
and scrolls the TEXT instead, so the buttons are always on screen.

Contract (pinned by tests/test_consent_dialog.py and the older consent tests):

- Pure view: it takes the already-translated title and body (TaskTab's
  `_live_consent_title()` / `_live_consent_text()` own every `self.tr()`
  literal, so lupdate and the English-source hash test are unchanged) and
  returns QDialog.Accepted only through OK. Persisting the acknowledgement is
  the caller's job.
- Cancel, Esc and the window's close button all reject. Cancel is the DEFAULT
  button (Enter rejects while the text has focus): consent must be an active
  choice, never an accidental Enter. Qt's focus-follows-autoDefault still lets
  Enter press OK once the user has Tabbed to it.
- The body is the three paragraphs joined by a blank line; they are shown as
  three separate blocks. The text is selectable/copyable (the folder path in
  the storage paragraph can be copied) and wraps anywhere, so a long unbroken
  path never forces a horizontal scroll bar.
- The text view is a read-only QTextEdit, so it takes the keyboard by itself
  (arrows, PageUp/PageDown, Home/End, Ctrl+A, Ctrl+C) and is the initial
  focus: a keyboard or screen-reader user starts in the text, and Enter still
  means Cancel. Tab order: text -> OK -> Cancel.
- Scroll bar: qfluentwidgets' overlay bar via SmoothScrollDelegate, the same
  family as the Task page's (main._PageScrollArea). It is shown only while
  the text does not fit. Its right edge overlays the viewport, so the text
  keeps a right inset (SCROLLBAR_INSET) that is NOT given back when the bar
  is hidden: the text must not reflow when the bar appears.
- Colours come from theme.tokens(dark), no literals. No minimum width is set
  on anything here; the dialog's own width is fixed at WIDTH (the width the
  old QMessageBox was measured at; narrower only on a screen too narrow for
  it, see _fit_width) and only its height adapts.
"""
import math

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QGuiApplication, QTextBlockFormat, QTextCursor, QTextOption
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QStyle,
    QTextEdit,
    QVBoxLayout,
)

from qfluentwidgets import SmoothScrollDelegate

import theme as th


class ConsentDialog(QDialog):
    WIDTH = 500
    MARGIN_H = 20
    MARGIN_TOP = 14
    MARGIN_BOTTOM = 12
    SPACING = 10                # vertical gap between the rows
    ICON_GAP = 14               # horizontal gap between the icon and the text
    ICON_SIZE = 32
    PARAGRAPH_GAP = 8           # px between the three paragraphs
    DOC_MARGIN = 3              # QTextDocument margin around the text
    SCROLLBAR_INSET = 14        # reserved on the right for the 12 px overlay bar
    MIN_TEXT_HEIGHT = 60        # never squeeze the text below ~3 lines
    # What the window frame plus breathing room take from availableGeometry():
    # a Windows 11 caption (31 logical px, measured on a real display; 36 leaves
    # room for a thicker one) and borders (FRAME_ESTIMATE,
    # also the floor of the measured frame), plus SCREEN_AIR so the dialog
    # never touches the screen edge. A larger real frame, once the window
    # exists, is picked up in showEvent(). SCREEN_AIR is small on purpose
    # (12 made Spanish/German scroll by 5 px on a 1366x768 laptop at 125 %,
    # where ~11 px are left over even now: estimate 36 vs a real 31).
    FRAME_ESTIMATE = 36
    FRAME_SIDES = 16            # left + right borders and air, for the width cap
    SCREEN_AIR = 6

    def __init__(self, title, text, dark, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self._paragraphs = [p for p in text.split("\n\n")]
        self._tok = th.tokens(dark)
        self._frame_extra = None  # measured window-frame overhead, once shown

        outer = QVBoxLayout(self)
        outer.setContentsMargins(self.MARGIN_H, self.MARGIN_TOP, self.MARGIN_H, self.MARGIN_BOTTOM)
        outer.setSpacing(self.SPACING)

        row = QHBoxLayout()
        row.setSpacing(self.ICON_GAP)
        # Warning, not the question mark the old QMessageBox showed: the first
        # paragraph is a legal caution (recording other people may be
        # illegal), not a "do you want to ...?" question. The style's own
        # icon, so it is the platform's and needs no colour.
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(self.ICON_SIZE, self.ICON_SIZE)
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning)
        self.icon_label.setPixmap(icon.pixmap(QSize(self.ICON_SIZE, self.ICON_SIZE)))
        self.icon_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row.addWidget(self.icon_label, 0, Qt.AlignmentFlag.AlignTop)

        self.text_view = QTextEdit()
        self.text_view.setReadOnly(True)
        self.text_view.setFrameShape(QFrame.Shape.NoFrame)
        self.text_view.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.text_view.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.text_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.text_view.setTabChangesFocus(True)
        self.text_view.setAccessibleName(title)
        # Overlay scroll bar (replaces the native one; must come before the
        # policy calls above are relied on -- the delegate takes them over).
        self.scroll_delegate = SmoothScrollDelegate(self.text_view)
        self._fill_document()
        row.addWidget(self.text_view, 1)
        outer.addLayout(row, 1)

        self.footer_line = QFrame()
        self.footer_line.setFrameShape(QFrame.Shape.NoFrame)
        self.footer_line.setFixedHeight(1)
        outer.addWidget(self.footer_line)

        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.ok_button = self.button_box.button(QDialogButtonBox.StandardButton.Ok)
        self.cancel_button = self.button_box.button(QDialogButtonBox.StandardButton.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        outer.addWidget(self.button_box)
        # Cancel is the default (Enter / the accent outline); OK keeps
        # autoDefault so Enter works on it after the user Tabs there. Must run
        # AFTER the box is inside the dialog: setDefault() on a button that has
        # no QDialog ancestor yet never registers as the dialog's default, and
        # QDialog/QDialogButtonBox then hand the default to the first accept
        # button (OK) when the window is shown -- Enter would then consent.
        self.ok_button.setAutoDefault(True)
        self.cancel_button.setAutoDefault(True)
        self.cancel_button.setDefault(True)

        QDialog.setTabOrder(self.text_view, self.ok_button)
        QDialog.setTabOrder(self.ok_button, self.cancel_button)
        self.text_view.setFocus()

        self.apply_theme(dark)
        self._dialog_width = self._fit_width()
        self.setFixedWidth(self._dialog_width)
        self._fit()

    # ------------------------------------------------------------------ content

    def _fill_document(self):
        doc = self.text_view.document()
        doc.setDocumentMargin(self.DOC_MARGIN)
        option = doc.defaultTextOption()
        # Explicit, from the widget's layout direction (install_locale() flips
        # the application's for ar): QTextDocument defaults to LTR otherwise.
        # Alignment is not AlignAbsolute, so Qt mirrors AlignLeft under RTL.
        option.setTextDirection(self.layoutDirection())
        option.setAlignment(Qt.AlignmentFlag.AlignLeft)
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        doc.setDefaultTextOption(option)

        # QTextBlockFormat's right margin is PHYSICAL (measured: it narrows the
        # right edge of an RTL block too), and so is the overlay bar's
        # position, so the same inset serves both directions.
        cursor = QTextCursor(doc)
        for i, paragraph in enumerate(self._paragraphs):
            fmt = QTextBlockFormat()
            fmt.setRightMargin(self.SCROLLBAR_INSET)
            if i < len(self._paragraphs) - 1:
                fmt.setBottomMargin(self.PARAGRAPH_GAP)
            if i == 0:
                cursor.setBlockFormat(fmt)
            else:
                cursor.insertBlock(fmt)
            cursor.insertText(paragraph)
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.text_view.setTextCursor(cursor)

    # ------------------------------------------------------------------ theme

    def apply_theme(self, dark):
        tok = self._tok = th.tokens(dark)
        self.setStyleSheet(f"""
            ConsentDialog {{ background-color: {tok['bg']}; }}
            QLabel {{ background: transparent; border: none; }}
            QTextEdit {{
                background: transparent; color: {tok['fg']}; border: 1px solid transparent;
                border-radius: 4px; padding: 0px;
            }}
            QTextEdit:focus {{ border: 1px solid {tok['acc']}; }}
            QPushButton {{
                background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; padding: 5px 20px;
            }}
            QPushButton:hover {{ background: {tok['btnHi']}; }}
            QPushButton:default, QPushButton:focus {{ border: 1px solid {tok['acc']}; }}
        """)
        self.footer_line.setStyleSheet(f"background: {tok['line']};")

    # ------------------------------------------------------------------ sizing

    def _screen_available_rect(self):
        """availableGeometry() of the screen this dialog will open on (the
        parent's screen, else the primary one). A seam: tests substitute a
        small screen here."""
        parent = self.parentWidget()
        screen = None
        if parent is not None:
            screen = parent.screen()
            if parent.window() is not None and parent.window().isVisible():
                screen = QGuiApplication.screenAt(parent.window().frameGeometry().center()) or screen
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        return screen.availableGeometry() if screen is not None else QRect(0, 0, 1024, 768)

    def max_height(self):
        """The tallest this dialog may be, as a CLIENT height (frame and air
        already subtracted from the screen's available height)."""
        # The estimate is a floor: a frameless/offscreen platform measures ~0
        # here, but a real Windows caption + borders is never smaller.
        frame = max(self._frame_extra or 0, self.FRAME_ESTIMATE)
        return self._screen_available_rect().height() - frame - self.SCREEN_AIR

    def _fit_width(self):
        """WIDTH, unless the screen is narrower than that plus the window
        frame (a 1024 px panel at 200 % is 512 logical px): then the dialog
        narrows to fit and the text wraps more. A cap, not a minimum."""
        room = self._screen_available_rect().width() - self.FRAME_SIDES
        return max(1, min(self.WIDTH, room))

    def _text_width(self):
        """Width the document lays out at: the text view's width minus its
        1 px border either side (known before the dialog is shown)."""
        view_w = (self._dialog_width - 2 * self.MARGIN_H - self.ICON_SIZE - self.ICON_GAP)
        return view_w - 2

    def _content_height(self):
        doc = self.text_view.document()
        doc.setTextWidth(self._text_width())
        return int(math.ceil(doc.size().height())) + 2  # + the 1 px border either side

    def _other_height(self):
        """Everything that is not the text view: margins, spacings, the
        hairline and the button row."""
        return (self.MARGIN_TOP + self.MARGIN_BOTTOM + 2 * self.SPACING
                + self.footer_line.height() + self.button_box.sizeHint().height())

    def _fit(self):
        content = self._content_height()
        room = self.max_height() - self._other_height()
        text_h = max(self.MIN_TEXT_HEIGHT, min(content, room))
        # The icon column is 32 px tall; never let the text row be shorter
        # than that (a one-line body).
        text_h = max(text_h, self.ICON_SIZE)
        self.text_view.setFixedHeight(text_h)
        self.setFixedHeight(self._other_height() + text_h)

    def needs_scroll(self):
        """True if the text is taller than its view (so the overlay scroll
        bar is, or will be, shown)."""
        return self._content_height() > self.text_view.height()

    def showEvent(self, event):
        # Replace the frame estimate with the real one (title bar + borders
        # of THIS window on THIS platform/DPI) the first time it is known.
        super().showEvent(event)
        if self._frame_extra is None and self.isWindow():
            real = self.frameGeometry().height() - self.geometry().height()
            if real > 0:
                self._frame_extra = real
                self._fit()
        # QDialog centres on the parent and clamps to the screen using the
        # frame size known BEFORE it is shown; the real frame can differ by a
        # few px, and a changed height moves the bottom edge. Clamp again.
        self._keep_inside_screen()

    def _keep_inside_screen(self):
        """Move the window (frame included) inside availableGeometry(); the
        top-left wins if the frame is somehow bigger than the screen."""
        if not self.isWindow():
            return
        avail = self._screen_available_rect()
        frame = self.frameGeometry()
        x = max(avail.left(), min(frame.left(), avail.right() - frame.width() + 1))
        y = max(avail.top(), min(frame.top(), avail.bottom() - frame.height() + 1))
        if (x, y) != (frame.left(), frame.top()):
            self.move(x, y)
