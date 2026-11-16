# coding: utf-8
"""The Live consent dialog (consent_dialog.ConsentDialog).

It replaced a QMessageBox whose height grew with the text: the Hindi wording
needs ~610 px, French ~520-540, and a 1366x768 laptop at 125 % has ~538 px of
client area, so OK/Cancel could end up below the screen edge. The dialog must
cap its height at the screen and scroll the text instead.

The sizing tests build the dialog with the REAL .qm of every locale, a short
and a very long folder path, a forced small screen (the `_screen_available_rect`
seam) and the Windows fonts the offscreen platform lacks (Segoe UI 9 pt +
Nirmala UI + Microsoft YaHei UI fallbacks, as the i18n engineer measured);
without those fonts the heights mean nothing, so those tests skip.

No test here calls exec(): the dialog is shown non-modally (or open()ed) and
driven with QTest; conftest also stubs ConsentDialog.exec() suite-wide.
"""
import os

import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QWidget

import consent_dialog
import i18n
import task_tab
from consent_dialog import ConsentDialog

WINDOWS_FONTS = r"C:\Windows\Fonts"
FONT_FILES = ("segoeui.ttf", "segoeuib.ttf", "Nirmala.ttc", "msyh.ttc", "msyhbd.ttc")

LOCALES = ["en", "ru", "zh_CN", "hi", "es", "fr", "ar", "pt_BR", "de"]
SHORT_FOLDER = r"C:\Users\ab\AppData\Local\Temp\Scribby\live_recordings"
# An unbroken 80-character folder name on top of a long profile name: the
# worst case for "the path must wrap" (the old QMessageBox grew to 800 px).
LONG_FOLDER = (r"C:\Users\someone-with-a-long-name\AppData\Local\Temp\Scribby\live_recordings"
               + "\\" + "x" * 80)
# availableGeometry sizes in logical px (taskbar ~40 off the height). The first
# two are 1366x768 at 125 % (the real worst case is the smaller one), then a
# 1024x600 panel at 100 %, 1280x720 and 1366x768 at 150 %, 1366x768 at 200 %, and
# two screens NARROWER than the dialog's 500 px (1024x768 at 200 % is 512 wide).
SCREENS = [(1092, 574), (1092, 614), (1024, 560), (853, 440), (910, 472),
           (683, 364), (512, 344), (400, 260)]
SCREEN_IDS = [f"{w}x{h}" for w, h in SCREENS]


# ------------------------------------------------------------------ fixtures / helpers

@pytest.fixture
def platform_fonts(qapp):
    if not all(os.path.isfile(os.path.join(WINDOWS_FONTS, f)) for f in FONT_FILES):
        pytest.skip("Windows fonts not available: dialog heights would not be meaningful")
    ids = [QFontDatabase.addApplicationFont(os.path.join(WINDOWS_FONTS, f)) for f in FONT_FILES]
    old = qapp.font()
    qapp.setFont(QFont("Segoe UI", 9))
    yield
    qapp.setFont(old)
    for i in ids:
        if i != -1:
            QFontDatabase.removeApplicationFont(i)


@pytest.fixture
def locale_set(qapp):
    """locale_set(code) installs that UI locale (translators + layout
    direction); every locale is reset to English afterwards."""
    state = {"translators": None}

    def install(code):
        state["translators"] = i18n.install_locale(qapp, code, state["translators"])

    yield install
    i18n.install_locale(qapp, "en", state["translators"])


@pytest.fixture(scope="module")
def consent_texts(qapp):
    """{locale: {"title": str, "short": str, "long": str}}: the real
    translated consent title and body for each locale and folder path. Built
    once (a MainWindow per module, not per test)."""
    import conftest
    import glossaries
    import hf_token
    import pii_patterns
    import speaker_profiles
    import store
    import tempfile
    from main import MainWindow

    mp = pytest.MonkeyPatch()
    tmp = tempfile.mkdtemp()
    mp.setattr(glossaries, "GLOSSARIES_DIR", os.path.join(tmp, "g"))
    mp.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", os.path.join(tmp, "s"))
    mp.setattr(pii_patterns, "PII_PATTERNS_DIR", os.path.join(tmp, "p"))
    mp.setattr(store, "load_settings", lambda: conftest.make_fake_settings())
    mp.setattr(store, "save_settings", lambda s: None)
    mp.setattr(hf_token, "token_file_path", lambda: os.path.join(tmp, "no_token"))
    win = MainWindow()
    try:
        tt, st = win.task_tab, win.settings_tab
        out = {}
        for loc in LOCALES:
            st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData(loc))
            qapp.processEvents()
            entry = {"title": tt._live_consent_title()}
            for key, folder in (("short", SHORT_FOLDER), ("long", LONG_FOLDER)):
                mp.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", folder)
                entry[key] = tt._live_consent_text()
            out[loc] = entry
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))
        yield out
    finally:
        win.close()
        win.deleteLater()
        mp.undo()


def _small_screen(monkeypatch, height, width=1092):
    monkeypatch.setattr(ConsentDialog, "_screen_available_rect",
                        lambda self: QRect(0, 0, width, height))


def _build(texts, loc, size="short", dark=True):
    d = ConsentDialog(texts[loc]["title"], texts[loc][size], dark)
    d.show()
    QTest.qWait(0)
    return d


def _scrollbar_shown(d):
    return d.scroll_delegate.vScrollBar.isVisible()


def _simple(dark=True, text="One.\n\nTwo.\n\nThree."):
    d = ConsentDialog("Before you record", text, dark)
    d.show()
    return d


# ------------------------------------------------------------------ sizing, all locales

@pytest.mark.parametrize("screen", SCREENS, ids=SCREEN_IDS)
@pytest.mark.parametrize("size", ["short", "long"])
@pytest.mark.parametrize("loc", LOCALES)
def test_dialog_never_exceeds_the_screen_and_buttons_are_always_visible(
        platform_fonts, locale_set, consent_texts, monkeypatch, loc, size, screen):
    avail_w, avail_h = screen
    _small_screen(monkeypatch, avail_h, avail_w)
    locale_set(loc)
    d = _build(consent_texts, loc, size)
    try:
        # The dialog plus its window frame (>= FRAME_ESTIMATE) and the air to
        # the screen edge fit in the available height ...
        assert d.height() + ConsentDialog.FRAME_ESTIMATE + ConsentDialog.SCREEN_AIR <= avail_h, (
            loc, size, d.height())
        # ... and in the width: 500 px, narrower only on a screen too narrow.
        assert d.width() == min(ConsentDialog.WIDTH, avail_w - ConsentDialog.FRAME_SIDES)
        assert d.width() <= avail_w
        # OK/Cancel are inside the dialog, below the text, without scrolling.
        box = d.button_box.geometry()
        assert d.rect().contains(box)
        assert d.text_view.geometry().bottom() < d.footer_line.geometry().top() < box.top()
        for b in (d.ok_button, d.cancel_button):
            assert b.isVisible() and b.isEnabled()
            assert d.rect().contains(b.mapTo(d, b.rect().topLeft()))
            assert d.rect().contains(b.mapTo(d, b.rect().bottomRight()))
    finally:
        d.close()
        d.deleteLater()


@pytest.mark.parametrize("screen", SCREENS, ids=SCREEN_IDS)
@pytest.mark.parametrize("size", ["short", "long"])
@pytest.mark.parametrize("loc", LOCALES)
def test_scroll_bar_appears_only_when_the_text_does_not_fit(
        platform_fonts, locale_set, consent_texts, monkeypatch, loc, size, screen):
    _small_screen(monkeypatch, screen[1], screen[0])
    locale_set(loc)
    d = _build(consent_texts, loc, size)
    try:
        native = d.text_view.verticalScrollBar()
        scrolls = native.maximum() > 0
        assert scrolls == d.needs_scroll()
        assert _scrollbar_shown(d) == scrolls
        assert d.text_view.horizontalScrollBar().maximum() == 0, "a long path must wrap, not scroll sideways"
        if scrolls:
            # the whole text is reachable: viewport + scroll range = content
            assert d.text_view.viewport().height() + native.maximum() >= d._content_height() - 2
        else:
            assert d.text_view.viewport().height() >= d._content_height() - 2
        # laid out at exactly the width the sizing assumed
        assert d.text_view.document().textWidth() == d.text_view.viewport().width()
    finally:
        d.close()
        d.deleteLater()


def test_hindi_does_not_fit_a_small_screen_so_it_scrolls_and_english_does_not(
        platform_fonts, locale_set, consent_texts, monkeypatch):
    _small_screen(monkeypatch, 574)
    locale_set("hi")
    hi = _build(consent_texts, "hi")
    locale_set("en")
    en = _build(consent_texts, "en")
    try:
        assert hi.needs_scroll() and _scrollbar_shown(hi)
        assert hi._content_height() > 574 - ConsentDialog.FRAME_ESTIMATE  # the old box would not fit
        assert not en.needs_scroll() and not _scrollbar_shown(en)
    finally:
        for d in (hi, en):
            d.close()
            d.deleteLater()


@pytest.mark.parametrize("loc", ["en", "zh_CN", "ar", "pt_BR", "es", "de"])
def test_a_locale_that_fits_a_1366x768_laptop_at_125_percent_does_not_scroll(
        platform_fonts, locale_set, consent_texts, monkeypatch, loc):
    """The old message box fit these (ru and fr only just: ~5-10 px either
    way, so they are left out); the dialog's own chrome plus the screen air
    must not push them into a scroll bar for a few pixels."""
    _small_screen(monkeypatch, 574)
    locale_set(loc)
    d = _build(consent_texts, loc, "short")
    try:
        assert not d.needs_scroll() and not _scrollbar_shown(d), (loc, d._content_height(), d.text_view.height())
    finally:
        d.close()
        d.deleteLater()


def test_a_tall_screen_shows_everything_without_a_scroll_bar(
        platform_fonts, locale_set, consent_texts, monkeypatch):
    _small_screen(monkeypatch, 1040, width=1920)
    locale_set("hi")
    d = _build(consent_texts, "hi", "long")
    try:
        assert not d.needs_scroll() and not _scrollbar_shown(d)
    finally:
        d.close()
        d.deleteLater()


def test_the_real_screen_geometry_is_used_without_the_seam(qapp):
    d = ConsentDialog("T", "word " * 4000, True)
    d.show()
    try:
        avail = qapp.primaryScreen().availableGeometry().height()
        assert d.height() + ConsentDialog.FRAME_ESTIMATE + ConsentDialog.SCREEN_AIR <= avail
        assert d.needs_scroll()
    finally:
        d.close()
        d.deleteLater()


def test_on_an_absurdly_small_screen_the_text_keeps_a_floor_and_still_scrolls(qapp, monkeypatch):
    _small_screen(monkeypatch, 120)
    d = _simple(text="line\n\n" * 40)
    try:
        assert d.text_view.height() == ConsentDialog.MIN_TEXT_HEIGHT
        assert d.needs_scroll()
        assert d.ok_button.isVisible() and d.cancel_button.isVisible()
    finally:
        d.close()
        d.deleteLater()


def _pixels_right_of(image, x0):
    return [(x, y) for x in range(max(0, x0), image.width()) for y in range(image.height())
            if image.pixelColor(x, y).alpha() > 0]


@pytest.mark.parametrize("loc", ["hi", "ar"])
@pytest.mark.parametrize("dark", [True, False])
def test_the_overlay_scroll_bar_never_covers_the_text_in_either_direction(
        platform_fonts, locale_set, consent_texts, monkeypatch, loc, dark):
    """The right inset keeps the 12 px overlay bar off the lines; Qt's block
    margin is physical, so it also holds for ar, whose text hugs the right."""
    _small_screen(monkeypatch, 330)
    locale_set(loc)
    d = _build(consent_texts, loc, "short", dark)
    try:
        bar = d.scroll_delegate.vScrollBar
        assert d.needs_scroll() and bar.isVisible()
        view = d.text_view.viewport()
        image = view.grab().toImage()
        assert image.width() == view.width()
        bar_left = bar.geometry().left() - view.geometry().left()
        assert bar_left < view.width()
        assert not _pixels_right_of(image, bar_left), "text pixels run under the scroll bar"
        # ... and the text really is there (not a blank grab)
        assert _pixels_right_of(image, 0)
    finally:
        d.close()
        d.deleteLater()


@pytest.mark.parametrize("corner", ["top-left", "top-right", "bottom-left", "bottom-right"])
def test_a_parent_at_a_screen_corner_leaves_the_dialog_fully_on_screen(qapp, corner):
    """No seam: the real (offscreen) screen. QDialog centres on the parent and
    clamps with the frame size it knew before showing; the dialog re-clamps
    once the real frame is known."""
    avail = qapp.primaryScreen().availableGeometry()
    x = avail.left() if "left" in corner else avail.right() - 120
    y = avail.top() if "top" in corner else avail.bottom() - 60
    parent = QWidget()
    parent.setGeometry(x, y, 150, 100)
    parent.show()
    d = ConsentDialog("T", "word " * 500 + "\n\nb\n\nc", True, parent)
    d.show()
    QTest.qWait(0)
    try:
        assert avail.contains(d.frameGeometry()), (corner, d.frameGeometry(), avail)
        assert d.ok_button.isVisible() and d.cancel_button.isVisible()
    finally:
        d.close()
        d.deleteLater()
        parent.close()
        parent.deleteLater()


# ------------------------------------------------------------------ text

def test_three_paragraphs_stay_three_separate_blocks_with_the_same_text(qapp):
    text = "First paragraph.\n\nSecond one, with {folder-less} text.\n\nThird."
    d = _simple(text=text)
    try:
        doc = d.text_view.document()
        assert doc.blockCount() == 3
        assert d.text_view.toPlainText().split("\n") == ["First paragraph.",
                                                         "Second one, with {folder-less} text.", "Third."]
    finally:
        d.close()
        d.deleteLater()


def test_the_real_consent_text_is_shown_unchanged(main_window):
    tt = main_window.task_tab
    d = ConsentDialog(tt._live_consent_title(), tt._live_consent_text(), tt.dark, tt)
    try:
        assert d.windowTitle() == tt._live_consent_title() == "Before you record"
        assert d.text_view.document().blockCount() == 3
        assert d.text_view.toPlainText() == tt._live_consent_text().replace("\n\n", "\n")
        assert task_tab.LIVE_RECORDINGS_TEMP_DIR in d.text_view.toPlainText()
    finally:
        d.deleteLater()


def test_the_text_is_selectable_and_copyable_but_not_editable(qapp):
    d = _simple()
    try:
        assert d.text_view.isReadOnly()
        flags = d.text_view.textInteractionFlags()
        assert flags & Qt.TextInteractionFlag.TextSelectableByMouse
        assert not flags & Qt.TextInteractionFlag.TextEditable
        # Ctrl+A selects it all (Ctrl+C / the context menu's Copy then copy
        # it; the clipboard itself is deliberately not touched here).
        QTest.keyClick(d.text_view, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        assert d.text_view.textCursor().selectedText() == "One. Two. Three."
    finally:
        d.close()
        d.deleteLater()


def test_a_long_unbroken_path_wraps_inside_the_view(qapp, monkeypatch):
    _small_screen(monkeypatch, 1040, width=1920)
    path = "C:\\" + "x" * 400
    d = _simple(text=f"Saved in {path} now.")
    try:
        assert d.text_view.horizontalScrollBar().maximum() == 0
        doc = d.text_view.document()
        assert doc.idealWidth() <= doc.textWidth() + 1
        assert doc.size().height() > 4 * d.fontMetrics().height(), "the path should have wrapped over several lines"
    finally:
        d.close()
        d.deleteLater()


# ------------------------------------------------------------------ result contract

def _opened(**kw):
    d = ConsentDialog("Before you record", "One.\n\nTwo.\n\nThree.", True, **kw)
    d.open()
    return d


def test_ok_accepts(qapp):
    d = _opened()
    QTest.mouseClick(d.ok_button, Qt.MouseButton.LeftButton)
    assert d.result() == QDialog.DialogCode.Accepted and not d.isVisible()
    d.deleteLater()


def test_cancel_rejects(qapp):
    d = _opened()
    QTest.mouseClick(d.cancel_button, Qt.MouseButton.LeftButton)
    assert d.result() == QDialog.DialogCode.Rejected and not d.isVisible()
    d.deleteLater()


def test_escape_rejects_from_the_text_and_from_a_button(qapp):
    for target in ("text_view", "ok_button", "cancel_button"):
        d = _opened()
        QTest.keyClick(getattr(d, target), Qt.Key.Key_Escape)
        assert d.result() == QDialog.DialogCode.Rejected and not d.isVisible(), target
        d.deleteLater()


def test_closing_the_window_rejects(qapp):
    d = _opened()
    d.close()
    assert d.result() == QDialog.DialogCode.Rejected
    d.deleteLater()


def test_cancel_is_the_default_button_so_enter_in_the_text_does_not_consent(qapp):
    d = _opened()
    try:
        assert d.cancel_button.isDefault() and not d.ok_button.isDefault()
        QTest.keyClick(d.text_view, Qt.Key.Key_Return)
        assert d.result() == QDialog.DialogCode.Rejected
    finally:
        d.deleteLater()


def test_the_default_survives_show_when_the_button_box_would_pick_ok(qapp):
    """QDialogButtonBox hands the default to the first accept button when
    the window is shown unless the dialog already registered another one --
    setDefault() on Cancel before the box is inside the dialog loses that."""
    d = ConsentDialog("T", "a\n\nb\n\nc", True)
    assert d.cancel_button.isDefault()
    d.show()
    QTest.qWait(0)
    assert d.cancel_button.isDefault() and not d.ok_button.isDefault()
    d.close()
    d.deleteLater()


def test_enter_on_the_focused_ok_button_accepts(qapp):
    d = _opened()
    try:
        d.ok_button.setFocus()
        QTest.keyClick(d.ok_button, Qt.Key.Key_Return)
        assert d.result() == QDialog.DialogCode.Accepted
    finally:
        d.deleteLater()


def test_space_on_the_focused_ok_button_accepts(qapp):
    d = _opened()
    try:
        d.ok_button.setFocus()
        QTest.keyClick(d.ok_button, Qt.Key.Key_Space)
        assert d.result() == QDialog.DialogCode.Accepted
    finally:
        d.deleteLater()


# ------------------------------------------------------------------ keyboard / accessibility

def test_initial_focus_is_the_text_and_tab_order_is_text_ok_cancel(qapp):
    d = _simple()
    try:
        assert d.focusWidget() is d.text_view
        assert d.text_view.focusPolicy() != Qt.FocusPolicy.NoFocus
        # the tab chain also holds the view's internal viewport/scroll bars
        # (no TabFocus): what a Tab press can actually land on is text -> OK -> Cancel
        chain, w = [], d.text_view
        while True:
            if w.focusPolicy() & Qt.FocusPolicy.TabFocus and w.isVisibleTo(d):
                chain.append(w)
            w = w.nextInFocusChain()
            if w is d.text_view:
                break
        assert chain == [d.text_view, d.ok_button, d.cancel_button]
    finally:
        d.close()
        d.deleteLater()


def test_the_text_scrolls_with_page_keys_and_home_end(platform_fonts, locale_set, consent_texts, monkeypatch):
    _small_screen(monkeypatch, 574)
    locale_set("hi")
    d = _build(consent_texts, "hi")
    try:
        bar = d.text_view.verticalScrollBar()
        assert bar.maximum() > 0 and bar.value() == 0
        QTest.keyClick(d.text_view, Qt.Key.Key_PageDown)
        assert bar.value() > 0
        QTest.keyClick(d.text_view, Qt.Key.Key_End)
        assert bar.value() == bar.maximum()
        QTest.keyClick(d.text_view, Qt.Key.Key_Home)
        assert bar.value() == 0
        QTest.keyClick(d.text_view, Qt.Key.Key_Down)
        assert bar.value() > 0, "the arrow keys scroll too"
    finally:
        d.close()
        d.deleteLater()


def test_screen_reader_names(qapp):
    d = _simple()
    try:
        assert d.windowTitle() == "Before you record"
        assert d.text_view.accessibleName() == "Before you record"
        for b in (d.ok_button, d.cancel_button):
            assert b.text().replace("&", "").strip(), "a standard button without text has no accessible name"
    finally:
        d.close()
        d.deleteLater()


def test_the_icon_is_the_platform_warning_icon(qapp):
    d = _simple()
    try:
        pm = d.icon_label.pixmap()
        assert pm is not None and not pm.isNull()
        assert d.icon_label.focusPolicy() == Qt.FocusPolicy.NoFocus
    finally:
        d.close()
        d.deleteLater()


# ------------------------------------------------------------------ RTL

def test_ltr_layout_icon_left_ok_before_cancel(qapp):
    d = _simple()
    try:
        assert d.layoutDirection() == Qt.LayoutDirection.LeftToRight
        assert d.icon_label.x() < d.text_view.x()
        assert d.ok_button.x() < d.cancel_button.x()
        assert d.text_view.document().defaultTextOption().textDirection() == Qt.LayoutDirection.LeftToRight
    finally:
        d.close()
        d.deleteLater()


def test_arabic_mirrors_icon_text_and_buttons(platform_fonts, locale_set, consent_texts, monkeypatch):
    _small_screen(monkeypatch, 574)
    locale_set("ar")
    d = _build(consent_texts, "ar")
    try:
        assert d.layoutDirection() == Qt.LayoutDirection.RightToLeft
        assert d.icon_label.x() > d.text_view.x(), "the icon sits on the right in RTL"
        assert d.ok_button.x() > d.cancel_button.x(), "Qt mirrors the button order in RTL"
        assert d.text_view.document().defaultTextOption().textDirection() == Qt.LayoutDirection.RightToLeft
        # the folder (wrapped in bidi isolates in the catalog) is still there, in one piece
        assert task_tab.LIVE_RECORDINGS_TEMP_DIR in d.text_view.toPlainText() or SHORT_FOLDER in d.text_view.toPlainText()
    finally:
        d.close()
        d.deleteLater()


# ------------------------------------------------------------------ theme

@pytest.mark.parametrize("dark", [True, False])
def test_colours_come_from_the_theme_tokens(qapp, dark):
    import theme as th
    tok = th.tokens(dark)
    d = _simple(dark=dark)
    try:
        qss = d.styleSheet()
        for key in ("bg", "fg", "btn", "btnLine", "btnHi", "acc"):
            assert tok[key] in qss, key
        assert tok["line"] in d.footer_line.styleSheet()
    finally:
        d.close()
        d.deleteLater()


def test_apply_theme_switches_the_palette(qapp):
    d = _simple(dark=True)
    try:
        dark_qss = d.styleSheet()
        d.apply_theme(False)
        assert d.styleSheet() != dark_qss
    finally:
        d.close()
        d.deleteLater()


def test_no_minimum_width_is_set_on_the_text_or_buttons(qapp):
    """CLAUDE.md "Window size": never add an explicit minimum width. The
    dialog's own width is fixed (it is a dialog, 500 px as the old message
    box), but no child gets a setMinimumWidth."""
    d = _simple()
    try:
        for w in (d.text_view, d.ok_button, d.cancel_button, d.icon_label):
            assert w.minimumWidth() in (0, ConsentDialog.ICON_SIZE if w is d.icon_label else 0)
    finally:
        d.close()
        d.deleteLater()


# ------------------------------------------------------------------ wiring in TaskTab

def test_taskab_builds_the_dialog_with_title_text_theme_and_parent(main_window, monkeypatch):
    tt = main_window.task_tab
    built = []
    monkeypatch.setattr(ConsentDialog, "exec",
                        lambda self: built.append(self) or QDialog.DialogCode.Rejected)
    assert tt._show_live_consent_dialog() is False
    (d,) = built
    assert d.parentWidget() is tt
    assert d.windowTitle() == tt._live_consent_title()
    assert d.cancel_button.isDefault()
    assert d._tok["bg"] == __import__("theme").tokens(tt.dark)["bg"]


def test_the_consent_module_has_no_user_facing_literals():
    """Every consent string stays a literal self.tr() in TaskTab; the dialog
    itself must not add an untranslated one (the OK/Cancel text is Qt's)."""
    import ast
    src = open(consent_dialog.__file__, encoding="utf-8").read()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("setText", "setWindowTitle", "setToolTip"):
            for arg in node.args:
                assert not (isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.strip()), (
                    f"user-facing literal at line {node.lineno}")
