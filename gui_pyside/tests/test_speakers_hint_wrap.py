# coding: utf-8
"""The Speakers row hint ("Detect automatically or set the count; 1 = no
speaker labels") must be fully readable at every locale's minimum window
width (2026-11-05). It used to be a right-eliding single line, so the
important "1 = no speaker labels" part was the first thing cut off: at the
700 px minimum the hint gets ~190-290 px, while its translations need
~310-435 px on one line. It now word-wraps (two or three lines at the
narrowest widths) instead of eliding, without becoming what sets the
window's minimum width and without overlapping the Speakers control.

Real translations (.qm via i18n.install_locale, the same path a language
switch takes). Assertions compare each label against its own font metrics,
so the offscreen platform's fonts don't matter."""
import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtWidgets import QLabel

import i18n

SOURCE = "Detect automatically or set the count; 1 = no speaker labels"


def _settle(qapp):
    for _ in range(4):
        qapp.processEvents()


@pytest.fixture
def switch_locale(qapp):
    windows = []

    def switch(win, locale):
        windows.append(win)
        win._on_ui_language_changed(locale)
        _settle(qapp)

    yield switch
    for win in windows:
        win._on_ui_language_changed("en")
    _settle(qapp)


def _show_at_min_width(win, qapp, height=800):
    win.resize(1100, height)
    win.show()
    _settle(qapp)
    win.resize(win.minimumSizeHint().width(), height)
    _settle(qapp)


def _needed_height(label):
    rect = label.contentsRect()
    return label.fontMetrics().boundingRect(
        QRect(0, 0, rect.width(), 100000), int(Qt.TextFlag.TextWordWrap), label.text()).height()


def _assert_fully_readable(tt):
    lab = tt.speakers_sub
    text = lab.text()
    assert QLabel.text(lab) == text, "the painted text must be the full hint, not an elided one"
    assert lab.wordWrap()
    rect = lab.contentsRect()
    widest_word = max(lab.fontMetrics().horizontalAdvance(w) for w in text.split())
    assert widest_word <= rect.width(), "a single word would be clipped horizontally"
    assert _needed_height(lab) <= rect.height(), (
        f"wrapped hint needs {_needed_height(lab)} px but has {rect.height()} px")
    # Never under the Speakers control (either layout direction).
    row = tt.speakers_control.parentWidget()
    lab_rect = QRect(lab.mapTo(row, lab.rect().topLeft()), lab.size())
    ctl = tt.speakers_control.geometry()
    assert not lab_rect.intersects(ctl)


@pytest.mark.parametrize("locale", i18n.SUPPORTED_UI_LOCALE_CODES)
def test_speakers_hint_fully_readable_at_minimum_width(main_window, qapp, switch_locale, locale):
    win = main_window
    switch_locale(win, locale)
    tt = win.task_tab
    if locale != "en":
        assert tt.speakers_sub.text() != SOURCE, f"no {locale} translation installed"
    _show_at_min_width(win, qapp)

    _assert_fully_readable(tt)


@pytest.mark.parametrize("locale", ["de", "fr"])
def test_speakers_hint_readable_in_a_short_window(main_window, qapp, switch_locale, locale):
    """The page scrolls instead of squeezing (main._PageScrollArea): the
    wrapped hint keeps its full height even at MainWindow.MIN_HEIGHT."""
    win = main_window
    switch_locale(win, locale)
    _show_at_min_width(win, qapp, height=win.MIN_HEIGHT)

    _assert_fully_readable(win.task_tab)


def test_speakers_hint_never_sets_the_minimum_width(main_window, qapp, switch_locale):
    """Its minimum is one word, not the whole sentence."""
    win = main_window
    switch_locale(win, "fr")
    lab = win.task_tab.speakers_sub
    widest_word = max(lab.fontMetrics().horizontalAdvance(w) for w in lab.text().split())
    chrome = lab.width() - lab.contentsRect().width()
    assert lab.minimumSizeHint().width() <= widest_word + chrome + 2


def test_speakers_hint_is_one_line_when_there_is_room(main_window, qapp):
    win = main_window
    win.resize(1400, 800)
    win.show()
    _settle(qapp)
    lab = win.task_tab.speakers_sub
    assert lab.height() <= lab.fontMetrics().lineSpacing() + 2
