# coding: utf-8
"""The Settings dialog (main.py's _ScrollableModalDialog) is resizable with a
minimum width (setMinimumWidth, not setFixedWidth). A real offscreen
MainWindow and SettingsDialog; structural asserts only."""
import i18n
import pytest
from main import SETTINGS_DIALOG_WIDTH
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea


def _first_scroll_area(dialog):
    return dialog.findChild(QScrollArea)


@pytest.mark.parametrize("locale", i18n.SUPPORTED_UI_LOCALE_CODES)
def test_settings_dialog_survives_extreme_resize_in_every_supported_locale(main_window, qapp, locale):
    """From far below the floor to wider than any screen, in every locale
    including RTL Arabic: the dialog keeps its floor, the Done button stays
    inside it, and resizing does not change the layout direction."""
    main_window._installed_translators = i18n.install_locale(qapp, locale, main_window._installed_translators)
    main_window.settings_tab.retranslate_ui()
    direction = Qt.RightToLeft if locale == "ar" else Qt.LeftToRight
    try:
        dlg = main_window.settings_dialog
        dlg.show()
        for width in (1, 100, SETTINGS_DIALOG_WIDTH - 200, SETTINGS_DIALOG_WIDTH, SETTINGS_DIALOG_WIDTH + 1,
                      2000, 3000, 5000):
            dlg.resize(width, 780)
            geo = dlg.done_btn.geometry()
            assert dlg.width() >= SETTINGS_DIALOG_WIDTH, (
                f"locale={locale!r} width={width}: dialog shrank below its own floor"
            )
            assert geo.width() > 0 and geo.height() > 0, f"locale={locale!r} width={width}: Done button collapsed"
            assert geo.x() >= 0 and geo.right() <= dlg.width(), (
                f"locale={locale!r} width={width}: Done button outside the dialog"
            )
            assert qapp.layoutDirection() == direction, f"resizing to {width}px changed the layout direction"
        dlg.hide()
    finally:
        main_window._installed_translators = i18n.install_locale(
            qapp, i18n.DEFAULT_UI_LOCALE, main_window._installed_translators)


def test_settings_dialog_does_not_need_horizontal_scrolling_at_its_own_default_width(main_window):
    """SETTINGS_DIALOG_WIDTH is 680, not 560: the page-switcher
    SegmentedControl cannot wrap and needs about 652 px in English."""
    dlg = main_window.settings_dialog
    dlg.show()
    dlg.resize(SETTINGS_DIALOG_WIDTH, 780)
    scroll = _first_scroll_area(dlg)
    assert scroll is not None
    hbar = scroll.horizontalScrollBar()
    assert hbar.maximum() == 0, (
        f"Settings dialog needs {hbar.maximum()}px of horizontal scrolling "
        f"at its own default width ({SETTINGS_DIALOG_WIDTH}px) in English"
    )
    dlg.hide()
