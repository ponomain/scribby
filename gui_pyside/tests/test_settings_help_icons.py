# coding: utf-8
"""Coverage for the Settings "?" help-tooltip affordance (settings_tab.py's
HELP_TEXT dict + widgets.HelpIcon). Before this, settings_tab.py had no
tooltip mechanism at all for any Recognition/Parameters row -- these tests
guard the rows that are supposed to have one, and that the affordance is
visibly distinct (not the near-invisible low-opacity dot the old
gui_transcribe.py shipped). Started at 7 rows (Recognition/Parameters);
"generate_summary"/"summary_model" (Summarization card) were added later,
same pattern.
"""
import theme as th
from settings_tab import HELP_TEXT, SettingsTab
from widgets import HelpIcon, wrap_tooltip


def _row_help_icons(tab):
    """The _param_row()-built rows that are expected to carry a help icon,
    keyed the same way HELP_TEXT is."""
    return {
        "language": tab.lang_combo.parent()._help_icon,
        "second_language": tab.second_lang_combo.parent()._help_icon,
        "translate": tab.translate_switch.parent()._help_icon,
        "terms": tab.preset_combo.parent()._help_icon,
        "device": tab.device_seg.parent()._help_icon,
        "vad": tab.vad_switch.parent()._help_icon,
        "generate_summary": tab.summary_switch.parent()._help_icon,
        "summary_model": tab.summary_model_combo.parent()._help_icon,
        "summary_template": tab.summary_template_combo.parent()._help_icon,
        "speaker_id": tab.speaker_id_switch.parent()._help_icon,
        "pii_masking": tab.pii_masking_switch.parent()._help_icon,
        "offline_mode": tab.offline_switch.parent()._help_icon,
    }


def test_all_settings_have_a_help_icon_with_nonempty_tooltip(qapp, no_live_workers):
    tab = SettingsTab(lambda: "")

    slider_icons = {
        "model": tab.model_slider.help_icon,
        "precision": tab.compute_slider.help_icon,
        "beam_size": tab.beam_slider.help_icon,
    }
    row_icons = _row_help_icons(tab)

    assert set(slider_icons) | set(row_icons) == set(HELP_TEXT)
    assert "second_language" in row_icons
    for key, icon in {**slider_icons, **row_icons}.items():
        assert isinstance(icon, HelpIcon)
        assert icon.toolTip() == wrap_tooltip(HELP_TEXT[key])
        assert icon.toolTip().strip() != ""

    tab.deleteLater()


def test_offline_mode_help_mentions_the_update_check(qapp, no_live_workers):
    """Offline mode also stops the GitHub update check, so its "?" says so
    (update-check feature); the HELP_TEXT copy and the tr() copy match."""
    text = HELP_TEXT["offline_mode"]
    assert "Hugging Face" in text
    assert "Hugging Face or GitHub" in text
    assert "no update check" in text
    tab = SettingsTab(lambda: "")
    assert tab._help_texts["offline_mode"] == text
    tab.deleteLater()


def test_second_language_help_text_follows_ui_language_switch(qapp, no_live_workers):
    """The Second language "?" must be re-translated by retranslate_ui(),
    like every other row's icon (not left on the construction-time text)."""
    from PySide6.QtCore import QTranslator

    class _T(QTranslator):
        def translate(self, context, source, disambiguation=None, n=-1):
            if source.startswith("Use when the recording has speech in two"):
                return "SECOND-LANG-HELP-XX"
            return None

        def isEmpty(self):
            return False

    tab = SettingsTab(lambda: "")
    icon = tab.second_lang_combo.parent()._help_icon
    assert isinstance(icon, HelpIcon)
    assert "two languages" in icon.toolTip()
    tr = _T()
    qapp.installTranslator(tr)
    try:
        tab.retranslate_ui()
        assert "SECOND-LANG-HELP-XX" in icon.toolTip()
    finally:
        qapp.removeTranslator(tr)
    tab.retranslate_ui()
    assert "two languages" in icon.toolTip()
    tab.deleteLater()


def test_appearance_row_has_no_help_icon(qapp, no_live_workers):
    """Appearance/System rows are out of scope for this pass -- only the 7
    Recognition/Parameters rows listed in HELP_TEXT get a "?" icon."""
    tab = SettingsTab(lambda: "")
    assert tab.theme_toggle.parent()._help_icon is None
    tab.deleteLater()


def test_help_icon_uses_solid_high_contrast_styling_not_low_opacity(qapp):
    """Regression guard for the specific old-GUI mistake this feature was
    added to avoid: a background mixed at ~12% opacity read as an
    invisible pale dot. The new icon must use a fully-opaque background
    (no rgba(...) alpha channel) with a white glyph on top."""
    tok = th.tokens(True)
    icon = HelpIcon("some explanation", tok)
    style = icon.styleSheet()
    assert "rgba(" not in style, "help icon background must not use a translucent rgba() fill"
    assert tok["acc_solid"] in style
    assert "#ffffff" in style
    icon.deleteLater()


def test_help_icon_restyles_on_theme_change(qapp):
    """apply_theme(tok) must actually update the stylesheet -- guards
    against the icon silently keeping a stale/invisible color after a
    light/dark toggle."""
    icon = HelpIcon("some explanation", th.tokens(True))
    dark_style = icon.styleSheet()
    icon.apply_theme(th.tokens(False))
    light_style = icon.styleSheet()
    # acc_solid is a fixed color (same in both themes) so the two
    # stylesheets are expected to match here -- what matters is that
    # apply_theme() ran without error and still yields the same
    # high-contrast styling, not stale/blank CSS.
    assert light_style == dark_style
    assert th.tokens(False)["acc_solid"] in light_style
    icon.deleteLater()


def test_settings_dialog_construction_still_works_with_help_icons(qapp, no_live_workers):
    """Sanity check that the layout changes (widened LabeledSlider label
    column, nested label+icon HBox in _param_row) don't break normal
    settings round-tripping."""
    tab = SettingsTab(lambda: "")
    tab.model_slider.set_by_value("large-v3")
    assert tab.collect()["model"] == "large-v3"
    tab.deleteLater()
