# coding: utf-8
"""Settings -> Recognition: the Beam size label must fit
its label column in every UI language (the fixed 96 px column cut
"Taille du faisceau (beam size)" and five other translations mid-glyph)."""
import pytest

import i18n
from settings_tab import SettingsTab


@pytest.mark.parametrize("locale", i18n.SUPPORTED_UI_LOCALE_CODES)
def test_slider_label_fits_after_language_switch(qapp, no_live_workers, platform_fonts, locale):
    translators = i18n.install_locale(qapp, "en")
    tab = SettingsTab(lambda: "")
    try:
        translators = i18n.install_locale(qapp, locale, translators)
        tab.retranslate_ui()
        tab.resize(1000, 800)
        tab.show()
        qapp.processEvents()
        s = tab.beam_slider
        if s.label.wordWrap():  # past the width cap the label wraps instead
            assert s.label.heightForWidth(s.label.width()) <= s.label.height(), s.label.text()
        else:
            assert s.label.sizeHint().width() <= s.label.width(), s.label.text()
    finally:
        tab.hide()
        tab.deleteLater()
        i18n.install_locale(qapp, "en", translators)
