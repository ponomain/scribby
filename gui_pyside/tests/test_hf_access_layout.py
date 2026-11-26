# coding: utf-8
"""HfAccessDialog layout in all 9 UI locales (UX review 2026-11-25, design
first-run-token-flow-design.md §8-§9): nothing the dialog shows is clipped,
focus that lands inside the scroll area is scrolled into view on a short
screen, and the "To do" arrow is mirrored in RTL.

Regressions pinned here:
- the status block (_FitTextView) had a vertical Fixed size policy, so its
  height was capped at a sizeHint() computed from a stale width: the last
  1-2 lines (the gate sentence, the Live retention paragraph) were cut off
  in every locale, English included;
- on a short screen «Save and check» with an existing token file moved focus
  to «Replace it» below the fold: nothing visibly happened, the keyboard
  focus was off view; Tab from Close back to the status block left it
  scrolled away too."""
import os

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget

import hf_access
import i18n
from hf_access import AccessResult, AccessState
from hf_access_dialog import HfAccessDialog, _FitTextView

LOCALES = list(i18n.SUPPORTED_UI_LOCALE_CODES)
CMD = "& 'C:\\Scribby\\venv312\\Scripts\\hf.exe' auth login"
WINDOWS_FONTS = r"C:\Windows\Fonts"
FONT_FILES = ("segoeui.ttf", "segoeuib.ttf", "Nirmala.ttc", "msyh.ttc", "msyhbd.ttc")
SMALL = QRect(0, 0, 1024, 546)   # 1280x720 at 125 % minus a taskbar


def _noop_check(cb, token=None, save=False):
    pass


@pytest.fixture
def platform_fonts(qapp):
    if not all(os.path.isfile(os.path.join(WINDOWS_FONTS, f)) for f in FONT_FILES):
        pytest.skip("Windows fonts not available")
    ids = [QFontDatabase.addApplicationFont(os.path.join(WINDOWS_FONTS, f)) for f in FONT_FILES]
    old = qapp.font()
    qapp.setFont(QFont("Segoe UI", 9))
    yield
    qapp.setFont(old)
    for i in ids:
        if i != -1:
            QFontDatabase.removeApplicationFont(i)


def _paste_result(saved, failed, source):
    def post(d):
        d._last_check_was_paste = True
        d._on_check_result(AccessResult(AccessState.VERIFIED, source=source, saved=saved, save_failed=failed))
    return post


STATES = {
    "no_token+confirm+copied": (AccessResult(AccessState.NO_TOKEN), False,
                                lambda d: (d.confirm_frame.setVisible(True), d.copy_btn.click())),
    "needs_accept": (AccessResult(AccessState.NEEDS_ACCEPT, source="file"), False, None),
    "unreachable_cached": (AccessResult(AccessState.UNREACHABLE, source="env"), True, None),
    "checking": (AccessResult(AccessState.TOKEN_UNCHECKED, source="env"), False, lambda d: d._begin_checking()),
    "rejected_paste": (AccessResult(AccessState.NO_TOKEN), False,
                       lambda d: (d.token_edit.setText("not a token"), d.save_btn.click())),
    "save_failed": (AccessResult(AccessState.NO_TOKEN), False, _paste_result(False, True, None)),
    "saved_env": (AccessResult(AccessState.NO_TOKEN), False, _paste_result(True, False, "env")),
    # Plain 403: the found-token text (cached, so "Try anyway" shows too) and the pasted-token text.
    "forbidden_found": (AccessResult(AccessState.FORBIDDEN, source="env", http_status=403), True, None),
    "forbidden_paste": (AccessResult(AccessState.NO_TOKEN), False,
                        lambda d: (setattr(d, "_last_check_was_paste", True),
                                   d._on_check_result(AccessResult(AccessState.FORBIDDEN, http_status=403)))),
}


def _build(qapp, monkeypatch, initial, cached, post, screen, gate=True):
    monkeypatch.setattr(HfAccessDialog, "_screen_available_rect", lambda self: screen)
    dlg = HfAccessDialog(False, gate=gate, cached=cached, live_hours=24 if gate else None, initial=initial,
                         start_check=_noop_check, cancel_check=lambda: None, login_command=CMD)
    if post:
        post(dlg)
    dlg.show()
    qapp.processEvents()
    return dlg


def _clipped(dlg):
    out = []
    for w in dlg.findChildren(QWidget):
        if not w.isVisibleTo(dlg) or w.width() <= 0:
            continue
        if isinstance(w, _FitTextView):
            if w.heightForWidth(w.width()) > w.height() + 1:
                out.append(("text", w.objectName(), w.heightForWidth(w.width()), w.height()))
        elif isinstance(w, QLabel) and w.text():
            if w.wordWrap():
                if w.heightForWidth(w.width()) > w.height() + 1:
                    out.append(("label", w.text()[:30], w.heightForWidth(w.width()), w.height()))
            elif w.sizeHint().width() > w.width() + 1:
                out.append(("label-w", w.text()[:30], w.sizeHint().width(), w.width()))
        elif isinstance(w, QAbstractButton) and w.text():
            if w.sizeHint().width() > w.width() + 1:
                out.append(("button", w.text()[:30], w.sizeHint().width(), w.width()))
    return out


@pytest.mark.parametrize("locale", LOCALES)
def test_nothing_is_clipped_in_any_locale(qapp, platform_fonts, monkeypatch, locale):
    translators = i18n.install_locale(qapp, locale)
    try:
        for label, (initial, cached, post) in STATES.items():
            for screen in (QRect(0, 0, 1920, 2400), SMALL):
                for gate in (True, False):
                    dlg = _build(qapp, monkeypatch, initial, cached, post, screen, gate)
                    try:
                        assert _clipped(dlg) == [], (locale, label, screen.height(), gate)
                        assert dlg.scroll.horizontalScrollBar().maximum() == 0, (locale, label)
                    finally:
                        dlg.close()
                        dlg.deleteLater()
    finally:
        i18n.install_locale(qapp, "en", translators)


def test_status_block_shows_its_last_line(qapp, monkeypatch):
    """The Live paragraph is the status block's last line; it was cut off."""
    dlg = _build(qapp, monkeypatch, AccessResult(AccessState.NO_TOKEN), False, None, QRect(0, 0, 1920, 2400))
    try:
        v = dlg.status_view
        assert v.sizePolicy().verticalPolicy() != v.sizePolicy().Policy.Fixed
        assert v.height() >= v.heightForWidth(v.width())
    finally:
        dlg.close()
        dlg.deleteLater()


def _in_view(dlg, w):
    vp = dlg.scroll.viewport()
    tl, br = w.mapTo(vp, QPoint(0, 0)), w.mapTo(vp, QPoint(w.width() - 1, w.height() - 1))
    return vp.rect().contains(tl) and vp.rect().contains(br)


@pytest.mark.parametrize("locale", ["en", "de", "ar"])
def test_overwrite_question_is_scrolled_into_view(qapp, platform_fonts, monkeypatch, locale):
    monkeypatch.setattr(hf_access, "token_file_exists", lambda: True)
    translators = i18n.install_locale(qapp, locale)
    try:
        dlg = _build(qapp, monkeypatch, AccessResult(AccessState.NO_TOKEN), False, None, SMALL)
        assert dlg.needs_scroll()
        dlg.token_edit.setFocus()
        dlg.token_edit.setText("hf_" + "a" * 34)
        dlg.save_btn.click()
        qapp.processEvents()
        assert qapp.focusWidget() is dlg.replace_btn
        assert _in_view(dlg, dlg.replace_btn) and _in_view(dlg, dlg.keep_btn)
        dlg.close()
        dlg.deleteLater()
    finally:
        i18n.install_locale(qapp, "en", translators)


def test_tab_back_into_the_scroll_area_scrolls_to_the_focus(qapp, platform_fonts, monkeypatch):
    dlg = _build(qapp, monkeypatch, AccessResult(AccessState.NO_TOKEN), False, None, SMALL)
    try:
        assert dlg.needs_scroll()
        dlg.status_view.setFocus()
        qapp.processEvents()
        for _ in range(15):
            QTest.keyClick(qapp.focusWidget(), Qt.Key.Key_Tab)
            qapp.processEvents()
            w = qapp.focusWidget()
            if dlg.content.isAncestorOf(w):
                assert _in_view(dlg, w), w.accessibleName()
        dlg.copy_btn.setFocus()
        dlg.copy_btn.click()
        qapp.processEvents()
        assert _in_view(dlg, dlg.copied_label)
    finally:
        dlg.close()
        dlg.deleteLater()


@pytest.mark.parametrize("locale,arrow", [("en", "→"), ("de", "→"), ("ar", "←")])
def test_to_do_arrow_points_at_the_word(qapp, locale, arrow):
    translators = i18n.install_locale(qapp, locale)
    try:
        dlg = HfAccessDialog(False, initial=AccessResult(AccessState.NO_TOKEN), login_command=CMD)
        assert dlg.step_rows[3]["state"].text().startswith(arrow + " ")
        dlg.deleteLater()
    finally:
        i18n.install_locale(qapp, "en", translators)
