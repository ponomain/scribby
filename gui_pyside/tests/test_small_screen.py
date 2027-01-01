# coding: utf-8
"""Small screens (local-ai-app-ux-designer, 2026-11-05).

The bug: MainWindow pinned a 620 px minimum height. On a 1366x768 laptop at
125 % scaling the available logical area is about 1093x576 (taskbar
excluded), ~537 px of client height under the title bar, so the window's
bottom ~75 px -- the Log card and its buttons -- sat under the taskbar and
could not be reached. Below ~800 px Qt also squeezed the cards under their
own minimums (the Log card was cut to half its height).

The fix, pinned here: MainWindow's page (TaskTab) lives in a vertical-only
_PageScrollArea and always gets at least its own height; the window's
minimum height is a 400 px usability floor. On that laptop the window fits
the available area, Start stays visible without scrolling, and everything
below the fold is reachable by scrolling. Larger screens are unchanged (no
scrollbar at the default size).

Geometry is compared against the widgets' own size hints and positions, so
offscreen font metrics don't matter."""
import pytest
from PySide6.QtCore import QMargins, QPoint, QRect, QSize
from PySide6.QtGui import QColor

from gui_test_helpers import show_done_card

LAPTOP_AVAILABLE = QRect(0, 0, 1366, 728)  # 1366x768 at 100 %, minus a 40 px taskbar
SMALL_LAPTOP = QRect(0, 0, 1093, 576)   # 1366x768 at 125 %, minus the taskbar
WIN_FRAME = QMargins(8, 31, 8, 8)


def _settle(qapp):
    for _ in range(4):
        qapp.processEvents()


def _place_small(win, qapp):
    from main import place_on_screen

    place_on_screen(win, available=SMALL_LAPTOP)
    win.show()
    _settle(qapp)
    return win


def _in_viewport(scroll, widget):
    vp = scroll.viewport()
    return QRect(widget.mapTo(vp, QPoint(0, 0)), widget.size())


@pytest.mark.parametrize("available", [
    LAPTOP_AVAILABLE, SMALL_LAPTOP,
    QRect(0, 0, 910, 464),  # 1366x768 at 150 %: 768 / 1.5 = 512 logical px minus a 48 px taskbar
], ids=["1366x768_100", "1366x768_125", "1366x768_150"])
def test_window_fits_the_available_area_of_a_1366x768_screen(main_window, qapp, available):
    from main import place_on_screen

    win = main_window
    place_on_screen(win, available=available)
    _settle(qapp)
    # Not shown yet, so no native frame: place_on_screen must already have
    # reserved room for one so the first map is inside the screen.
    for shown in (False, True):
        outer = QRect(win.pos(), win.size().grownBy(WIN_FRAME))
        assert available.contains(outer), f"shown={shown}: window + frame {outer} leaves {available}"
        assert win.height() >= win.minimumHeight()
        assert win.width() >= win.minimumSizeHint().width()
        win.show()
        _settle(qapp)
    assert win.minimumHeight() <= available.height() - WIN_FRAME.top() - WIN_FRAME.bottom()
    assert win.minimumWidth() <= available.width() - WIN_FRAME.left() - WIN_FRAME.right()


def test_start_is_visible_without_scrolling_on_the_small_screen(main_window, qapp):
    win = _place_small(main_window, qapp)
    scroll, tt = win.page_scroll, win.task_tab

    assert scroll.verticalScrollBar().value() == 0
    assert scroll.viewport().rect().contains(_in_viewport(scroll, tt.run_btn)), (
        f"Start at {_in_viewport(scroll, tt.run_btn)} is outside the visible "
        f"{scroll.viewport().rect()} before any scrolling")


def test_the_page_scrolls_instead_of_squeezing_on_the_small_screen(main_window, qapp):
    win = _place_small(main_window, qapp)
    scroll, tt = win.page_scroll, win.task_tab
    bar = scroll.verticalScrollBar()
    tt._append_log_line("Loading model...")
    _settle(qapp)

    assert tt.height() > scroll.viewport().height(), "precondition: the page is taller than this screen"
    assert bar.maximum() == tt.height() - scroll.viewport().height(), "the whole page is in scroll range"
    assert scroll.vScrollBar.isVisible(), "the overlay scrollbar must show that there is more below"
    assert tt.width() == scroll.viewport().width(), "vertical only: no horizontal overflow"
    for card in (tt.dropzone, tt.list_card, tt.result_card):
        assert card.height() >= card.minimumSizeHint().height(), f"{type(card).__name__} squeezed"
    assert tt.log_text.height() == tt.log_text.minimumHeight(), "Log body squeezed"

    def assert_reachable(*widgets):
        bar.setValue(bar.maximum())
        _settle(qapp)
        for w in widgets:
            assert scroll.viewport().rect().contains(_in_viewport(scroll, w)), (
                f"{w.objectName() or type(w).__name__} not reachable even scrolled to the bottom")

    assert_reachable(tt.result_card)
    show_done_card(tt)
    _settle(qapp)
    assert_reachable(tt.open_transcript_btn, tt.rename_speakers_btn, tt.done_card.details_btn, tt.run_btn)


def test_the_overlay_scrollbar_does_not_cover_page_content(main_window, qapp):
    win = _place_small(main_window, qapp)
    scroll, tt = win.page_scroll, win.task_tab
    tt._append_log_line("Loading model...")
    _settle(qapp)
    bar_left = scroll.vScrollBar.geometry().left()

    for w in (tt.list_card, tt.result_card, tt.dropzone, tt.progress_bar):
        right = w.mapTo(scroll, QPoint(w.width() - 1, 0)).x()
        assert right < bar_left, f"{type(w).__name__} ends at x={right}, under the scrollbar at x={bar_left}"


@pytest.mark.parametrize("page", ["log", "card"])
def test_default_size_on_a_large_screen_has_no_scrollbar(whisper_model_cached, main_window, qapp, page):
    from main import DEFAULT_WINDOW_SIZE, place_on_screen

    win = main_window
    show_done_card(win.task_tab) if page == "card" else win.task_tab._append_log_line("Loading model...")
    place_on_screen(win, available=QRect(0, 0, 1920, 1040))
    win.show()
    _settle(qapp)
    scroll = win.page_scroll

    tt = win.task_tab
    assert win.size() == DEFAULT_WINDOW_SIZE.expandedTo(QSize(win.minimumWidth(), 0))
    assert tt.heightForWidth(tt.width()) <= scroll.viewport().height(), (
        "precondition: the page's own height fits the default window")
    assert scroll.verticalScrollBar().maximum() == 0
    assert not scroll.vScrollBar.isVisible()
    assert tt.height() == scroll.viewport().height(), "page fills the window as before"


def test_page_background_below_the_fold_matches_the_theme(main_window, qapp):
    import theme as th

    for dark in (False, True):
        win = main_window
        win._on_theme_toggled(dark)
        _place_small(win, qapp)
        scroll, tt = win.page_scroll, win.task_tab
        scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
        _settle(qapp)
        img = win.grab().toImage()
        # Bottom-left corner of the visible area: the page's left margin,
        # never covered by a card or by the (right-hand) scrollbar.
        p = scroll.viewport().mapTo(win, QPoint(3, scroll.viewport().height() - 3))
        assert img.pixelColor(p) == QColor(th.tokens(dark)["bg"]), (
            f"{'dark' if dark else 'light'}: page margin shows {img.pixelColor(p).name()}")
