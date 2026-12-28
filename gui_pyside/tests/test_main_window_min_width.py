# coding: utf-8
"""MainWindow must never be narrower than its own content needs, in any UI
language (local-ai-app-ux-designer layout audit, 2026-11-03).

The bug: MainWindow pinned `setMinimumSize(700, 620)`. An explicit minimum
width overrides the one Qt's layout system would compute, so in ru/es/fr/
pt_BR/de/hi -- whose translated labels need 696-760 px (and up to ~925 px
with PII masking's extra "Export redacted" button) -- the window could be
dragged to 700 px and the layout had to hand buttons less than their
minimumSizeHint(), clipping their text mid-glyph with no ellipsis
("Диапазон" -> "иапазо", "Sprecher umbenennen…" cut on both ends).

The fix, pinned here:
  * the window's minimum width follows the content's real minimum (with a
    700 px floor), recomputed by Qt itself whenever any layout changes --
    a language switch, a button shown/hidden;
  * the result card's action buttons wrap onto another line instead of
    forcing the window wider (TrailingFlowLayout, RTL-mirrored);
  * text whose length is content-driven (the status line next to Start,
    the header subtitle) elides with an ellipsis and a full-text tooltip
    instead of driving the window minimum.

Font-independent by construction: every assertion compares widths/positions
against the same widgets' own size hints, and a lengthening QTranslator (the
"XX"-prefix technique from test_live_window_retranslate.py, with a longer
prefix) stands in for a long real locale, so offscreen font metrics don't
matter."""
import pytest
from PySide6.QtCore import QTranslator, Qt
from PySide6.QtWidgets import QLabel

from gui_test_helpers import show_done_card

WINDOW_FLOOR = 700
WINDOW_MIN_HEIGHT = 400  # MainWindow.MIN_HEIGHT -- the page scrolls below its own height (2026-11-05)
PREFIX = "XXXXXXXXXXXXXXXXXXXXXXXX "


class _LengtheningTranslator(QTranslator):
    def translate(self, context, source, disambiguation=None, n=-1):
        return PREFIX + source

    def isEmpty(self):
        return False


@pytest.fixture
def long_language(qapp):
    """Installs the lengthening translator and runs the same retranslate
    pass a real language switch does (MainWindow._on_ui_language_changed
    minus i18n.install_locale, which would load a real .qm instead)."""
    translator = _LengtheningTranslator()
    installed = []

    def switch(win):
        qapp.installTranslator(translator)
        installed.append(translator)
        win.settings_tab.retranslate_ui()
        win.task_tab.retranslate_ui()
        qapp.processEvents()
        qapp.processEvents()

    yield switch
    for t in installed:
        qapp.removeTranslator(t)


def _settle(qapp):
    for _ in range(3):
        qapp.processEvents()


def _shown(win, qapp, width=1100, height=800):
    win.resize(width, height)
    win.show()
    _settle(qapp)
    return win


def _content_min_width(win):
    """What the central widget's layout itself needs -- not
    TaskTab.minimumSizeHint(), which already includes the 700 px floor."""
    return win.task_tab.layout().totalMinimumSize().width()


def _card_buttons(tt):
    """The wrapping row under "Open transcript"."""
    return [b for b in (tt.rename_speakers_btn, tt.export_docx_btn, tt.export_pdf_btn,
                        tt.export_redacted_btn, tt.open_result_btn) if b.isVisibleTo(tt)]


# ---------------------------------------------------------------- window minimum

def test_window_minimum_covers_content_after_construction(main_window, qapp):
    win = _shown(main_window, qapp)

    assert win.minimumWidth() >= WINDOW_FLOOR
    assert win.minimumWidth() >= _content_min_width(win)
    assert win.minimumHeight() == WINDOW_MIN_HEIGHT


def test_window_minimum_grows_with_a_longer_language(main_window, qapp, long_language):
    win = _shown(main_window, qapp, width=WINDOW_FLOOR)
    long_language(win)
    _settle(qapp)

    need = _content_min_width(win)
    assert need > WINDOW_FLOOR, (
        "precondition: the lengthening translator must push the content past the 700 px floor, "
        f"otherwise this test proves nothing (content needs {need}px)")
    assert win.minimumWidth() >= need, (
        f"window can still be dragged to {win.minimumWidth()}px, content needs {need}px -- "
        "the explicit 700 px minimum is overriding the layout again")
    assert win.width() >= need, "a window already narrower than the new minimum must be grown, not left clipped"


def test_no_main_window_button_is_squeezed_below_its_minimum_at_the_minimum_width(
        whisper_model_cached, main_window, qapp, long_language):
    # whisper_model_cached: a page taller than the window shows the scroll bar, whose 10 px arrows are buttons too.
    from PySide6.QtWidgets import QAbstractButton

    win = _shown(main_window, qapp)
    show_done_card(win.task_tab, details=True)
    win.task_tab.export_redacted_btn.setVisible(True)  # PII masking on: the widest button row
    long_language(win)
    win.resize(win.minimumWidth(), 1200)
    _settle(qapp)

    squeezed = [
        f"{b.text()!r} {b.width()}<{b.minimumSizeHint().width()}"
        for b in win.findChildren(QAbstractButton)
        if b.isVisibleTo(win) and b.width() < b.minimumSizeHint().width()
    ]
    assert not squeezed, f"buttons clipped at {win.width()}px: {squeezed}"


def test_a_long_status_message_elides_instead_of_widening_the_window(main_window, qapp):
    win = _shown(main_window, qapp, width=WINDOW_FLOOR)
    before = win.minimumWidth()
    long_text = "Exported " + "very_long_recording_name_" * 12 + ".docx"

    win.task_tab.status_label.setText(long_text)
    _settle(qapp)

    assert win.minimumWidth() == before, "a long status message must not raise the window minimum"
    lbl = win.task_tab.status_label
    assert lbl.text() == long_text, "callers (and tests) still read the full message"
    assert lbl.toolTip() == long_text
    shown = QLabel.text(lbl)
    assert shown != long_text and "…" in shown, f"expected an ellipsized display, got {shown!r}"
    assert "\n" not in shown and shown.endswith(".docx"), "elided in the middle, on one line"
    assert lbl.fontMetrics().horizontalAdvance(shown) <= lbl.contentsRect().width()


def test_header_subtitle_elides_with_the_full_text_as_tooltip(main_window, qapp, long_language):
    win = _shown(main_window, qapp)
    long_language(win)
    sub = win.task_tab.page_subtitle
    full = PREFIX + "Local transcription with speaker labels"

    assert sub.text() == full
    assert sub.toolTip() == full

    # Make the subtitle the only thing too long for the header: Qt then has
    # to elide it rather than widen the window for it.
    sub.setText(full * 6)
    win.resize(win.minimumWidth(), 800)
    _settle(qapp)
    shown = QLabel.text(sub)
    assert "…" in shown
    assert sub.fontMetrics().horizontalAdvance(shown) <= sub.contentsRect().width()


# ---------------------------------------------------------------- result card button row

def _rows(buttons):
    return sorted({b.y() for b in buttons})


def test_card_buttons_stay_on_one_line_under_the_main_one_when_there_is_room(main_window, qapp):
    show_done_card(main_window.task_tab)
    win = _shown(main_window, qapp, width=2400)
    tt = win.task_tab
    buttons = _card_buttons(tt)

    assert len(_rows(buttons)) == 1
    xs = [b.x() for b in buttons]
    assert xs == sorted(xs), "LTR: buttons keep their declared left-to-right order"
    assert buttons[0].x() == tt.open_transcript_btn.x() == tt.done_card.details_btn.x(), "row starts at the left edge"


def test_card_buttons_wrap_instead_of_shrinking_when_narrow(main_window, qapp, long_language):
    win = _shown(main_window, qapp)
    tt = win.task_tab
    show_done_card(tt)
    tt.export_redacted_btn.setVisible(True)
    long_language(win)
    win.resize(win.minimumWidth(), 800)
    _settle(qapp)
    buttons = _card_buttons(tt)
    card = tt.done_card

    assert len(_rows(buttons)) > 1, "with PII masking on and long labels the row has to wrap"
    for b in buttons:
        assert b.width() >= b.sizeHint().width(), f"{b.text()!r} shrunk to {b.width()}px"
        assert card.rect().contains(b.geometry()), f"{b.text()!r} spills out of the card"
    for i, a in enumerate(buttons):
        for b in buttons[i + 1:]:
            assert not a.geometry().intersects(b.geometry()), f"{a.text()!r} overlaps {b.text()!r}"
    assert tt.open_transcript_btn.geometry().bottom() < buttons[0].y()
    assert max(b.geometry().bottom() for b in buttons) < card.details_btn.y(), "the card must grow with the row"


def test_card_buttons_mirror_in_rtl(main_window, qapp):
    tt = main_window.task_tab
    show_done_card(tt)
    win = _shown(main_window, qapp, width=2400)
    tt.done_card.setLayoutDirection(Qt.RightToLeft)
    _settle(qapp)
    buttons = _card_buttons(tt)

    xs = [b.x() for b in buttons]
    assert xs == sorted(xs, reverse=True), "RTL: the first button sits rightmost"
    assert buttons[0].geometry().right() == tt.open_transcript_btn.geometry().right(), "RTL: starts at the right edge"
    assert "◂" in tt.done_card.details_btn.text(), "RTL: the closed Details arrow points left"
    del win


@pytest.mark.parametrize("direction", [Qt.LeftToRight, Qt.RightToLeft])
def test_trailing_flow_layout_wraps_lines_to_the_trailing_edge(qapp, direction):
    from PySide6.QtWidgets import QPushButton, QWidget
    from widgets import TrailingFlowLayout

    host = QWidget()
    host.setLayoutDirection(direction)
    flow = TrailingFlowLayout(host, h_spacing=10, v_spacing=6)
    flow.setContentsMargins(0, 0, 0, 0)
    buttons = [QPushButton(f"Button number {i}") for i in range(4)]
    hidden = QPushButton("Hidden one")
    for b in buttons[:2] + [hidden] + buttons[2:]:
        flow.addWidget(b)
    hidden.setVisible(False)
    widest = max(b.sizeHint().width() for b in buttons)
    width = 2 * widest + 10  # room for exactly two buttons per line
    host.resize(width, flow.heightForWidth(width))
    host.show()
    _settle(qapp)

    assert flow.minimumSize().width() == widest, "minimum = widest visible item, so nothing is ever shrunk"
    assert flow.sizeHint().width() == sum(b.sizeHint().width() for b in buttons) + 3 * 10, "hint = one line"
    assert len(_rows(buttons)) == 2
    assert flow.heightForWidth(width) == 2 * buttons[0].sizeHint().height() + 6
    for b in buttons:
        assert b.size() == b.sizeHint()
    first_line, second_line = buttons[:2], buttons[2:]
    for line in (first_line, second_line):
        if direction == Qt.LeftToRight:
            assert line[0].x() < line[1].x()
            assert line[-1].geometry().right() == host.width() - 1
        else:
            assert line[0].x() > line[1].x()
            assert line[-1].x() == 0
    host.close()


def test_speakers_stepper_label_minimum_tracks_its_text(qapp):
    """Stepper.value_lbl had an explicit setMinimumWidth(44): explicit
    minimums override QLabel's own, so at the window's minimum width the
    layout squeezed a long Auto label ("Automático", "Automatisch") back to
    44 px and clipped it. Its minimum must follow whatever text it shows."""
    import theme
    from task_tab import Stepper

    stepper = Stepper(1, 12, theme.tokens(dark=True))
    stepper.set_locked(True, display_text=PREFIX + "Automatic")
    lbl = stepper.value_lbl
    assert lbl.minimumWidth() >= lbl.sizeHint().width() > 44

    stepper.set_locked(False)  # back to a number: compact again
    assert lbl.minimumWidth() == 44
