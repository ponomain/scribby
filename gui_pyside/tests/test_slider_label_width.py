# coding: utf-8
"""Settings -> Recognition: the Model / Precision / Beam size labels must fit
their shared label column in every UI language (the fixed 96 px column cut
"Taille du faisceau (beam size)" and five other translations mid-glyph)."""
import pytest

import i18n
from settings_tab import SettingsTab


@pytest.mark.parametrize("locale", i18n.SUPPORTED_UI_LOCALE_CODES)
def test_slider_labels_fit_after_language_switch(qapp, no_live_workers, platform_fonts, locale):
    translators = i18n.install_locale(qapp, "en")
    tab = SettingsTab(lambda: "")
    try:
        translators = i18n.install_locale(qapp, locale, translators)
        tab.retranslate_ui()
        tab.resize(1000, 800)
        tab.show()
        qapp.processEvents()
        sliders = (tab.model_slider, tab.compute_slider, tab.beam_slider)
        for s in sliders:
            if s.label.wordWrap():  # past the width cap the label wraps instead
                assert s.label.heightForWidth(s.label.width()) <= s.label.height(), s.label.text()
            else:
                assert s.label.sizeHint().width() <= s.label.width(), s.label.text()
            for i in range(len(s.display_values)):
                s.slider.setValue(i)
                assert s.value_label.sizeHint().width() <= s.value_label.width(), s.value_label.text()
        assert len({s.slider.x() for s in sliders}) == 1
    finally:
        tab.hide()
        tab.deleteLater()
        i18n.install_locale(qapp, "en", translators)
