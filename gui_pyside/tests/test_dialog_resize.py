# coding: utf-8
"""Adversarial coverage for the Settings/Security modal dialogs' resize fix
(main.py's _ScrollableModalDialog: setFixedWidth(560) -> setMinimumWidth(560),
2026-09-16) -- both dialogs are now horizontally resizable rather than
locked to exactly 560px. See qa-adversarial-findings-2026-09-14.md for this
suite's established style (FakeLlama-style structural pins, FINDING-tagged
tests for known-but-not-fixed-here issues).

Every test in this file constructs a real, offscreen MainWindow (via the
`main_window` fixture, gui_pyside/tests/conftest.py) and drives the real
SettingsDialog/SecurityDialog -- no mocked widgets, no screenshot diffing
(that's local-ai-app-ux-designer's job, not this suite's); assertions are
purely structural: does the dialog crash, does it respect its own minimum
floor, does its "Done" button stay inside the dialog's own bounds, does a
horizontal scrollbar become necessary at the floor width.
"""
import i18n
import pytest
from main import SECURITY_DIALOG_WIDTH, SETTINGS_DIALOG_WIDTH
from PySide6.QtWidgets import QScrollArea


def _first_scroll_area(dialog):
    return dialog.findChild(QScrollArea)


# ---------------------------------------------------------------- minimum-width floor

def test_resizing_settings_dialog_below_the_floor_is_clamped(main_window):
    """setMinimumWidth(560), not setFixedWidth -- Qt itself is responsible
    for refusing to shrink the top-level widget below its own minimum, but
    that's Qt machinery this codebase depends on rather than owns; pinned
    here as a real, driven assertion rather than assumed."""
    dlg = main_window.settings_dialog
    dlg.show()
    dlg.resize(1, 780)
    assert dlg.width() >= SETTINGS_DIALOG_WIDTH
    dlg.hide()


def test_resizing_security_dialog_below_the_floor_is_clamped(main_window):
    dlg = main_window.security_dialog
    dlg.show()
    dlg.resize(1, 560)
    assert dlg.width() >= SECURITY_DIALOG_WIDTH
    dlg.hide()


# ---------------------------------------------------------------- extreme widths, both directions

@pytest.mark.parametrize("width", [1, 100, SETTINGS_DIALOG_WIDTH, SETTINGS_DIALOG_WIDTH + 1, 2000, 5000])
def test_settings_dialog_survives_extreme_widths_without_crashing(main_window, width):
    """No exception, and the "Done" button never ends up outside the
    dialog's own client area (fully off-screen/unclickable) or with a
    degenerate (<=0) size, at any width from far below the floor to far
    wider than any real monitor."""
    dlg = main_window.settings_dialog
    dlg.show()
    dlg.resize(width, 780)
    geo = dlg.done_btn.geometry()
    assert geo.width() > 0
    assert geo.height() > 0
    assert geo.x() >= 0
    assert geo.right() <= dlg.width()
    dlg.hide()


@pytest.mark.parametrize("width", [1, 100, SECURITY_DIALOG_WIDTH, SECURITY_DIALOG_WIDTH + 1, 2000, 5000])
def test_security_dialog_survives_extreme_widths_without_crashing(main_window, width):
    dlg = main_window.security_dialog
    dlg.show()
    dlg.resize(width, 560)
    geo = dlg.done_btn.geometry()
    assert geo.width() > 0
    assert geo.height() > 0
    assert geo.x() >= 0
    assert geo.right() <= dlg.width()
    dlg.hide()


# ---------------------------------------------------------------- resize combined with locale switching

@pytest.mark.parametrize("locale", i18n.SUPPORTED_UI_LOCALE_CODES)
def test_settings_dialog_survives_extreme_resize_in_every_supported_locale(main_window, locale):
    """The scenario the task explicitly calls out: extreme widths (narrow
    floor, wider-than-any-screen) combined with the longer-translated
    locales and RTL Arabic. No locale may crash construction/resize, and the
    Done button must stay inside the dialog's own bounds in every one."""
    from PySide6.QtWidgets import QApplication
    qapp = QApplication.instance()
    main_window._installed_translators = i18n.install_locale(qapp, locale, main_window._installed_translators)
    main_window.settings_tab.retranslate_ui()

    dlg = main_window.settings_dialog
    dlg.show()
    for width in (SETTINGS_DIALOG_WIDTH, SETTINGS_DIALOG_WIDTH - 200, 3000):
        dlg.resize(width, 780)
        geo = dlg.done_btn.geometry()
        assert dlg.width() >= SETTINGS_DIALOG_WIDTH, (
            f"locale={locale!r} width={width}: dialog shrank below its own floor"
        )
        assert geo.width() > 0 and geo.height() > 0, f"locale={locale!r} width={width}: Done button collapsed"
        assert geo.right() <= dlg.width(), f"locale={locale!r} width={width}: Done button overflows dialog"
    dlg.hide()

    # Restore English so later tests in the same session (if any reused this
    # window) aren't left on a non-default locale.
    main_window._installed_translators = i18n.install_locale(qapp, i18n.DEFAULT_UI_LOCALE, main_window._installed_translators)


def test_switching_to_arabic_then_resizing_keeps_rtl_layout(main_window, qapp):
    """RTL is a QApplication-level layoutDirection flag (i18n.install_locale),
    independent of the dialog's own width -- resizing after switching to
    Arabic must not silently revert it back to LTR."""
    from PySide6.QtCore import Qt

    main_window._installed_translators = i18n.install_locale(qapp, "ar", main_window._installed_translators)
    try:
        assert qapp.layoutDirection() == Qt.RightToLeft
        dlg = main_window.settings_dialog
        dlg.show()
        for width in (SETTINGS_DIALOG_WIDTH, 100, 4000):
            dlg.resize(width, 780)
            assert qapp.layoutDirection() == Qt.RightToLeft, (
                f"resizing to {width}px flipped layout direction away from RTL"
            )
        dlg.hide()
    finally:
        main_window._installed_translators = i18n.install_locale(qapp, i18n.DEFAULT_UI_LOCALE, main_window._installed_translators)


# ---------------------------------------------------------------- FINDING: floor width doesn't fit its own content (fixed 2026-09-16)
#
# FINDING (P3, was: fix owner local-ai-app-tech-lead / local-ai-app-ux-designer;
# now fixed). Not caused by the setFixedWidth -> setMinimumWidth change from
# the same day -- reproduced identically with the dialog forced back to a
# fixed 560px width, so the same overflow already existed before that fix,
# just never previously driven/observed. Root cause had four independent
# contributors, all in unwrapped/uncapped content rather than in the resize
# mechanism itself:
#   1. Several rows built by SettingsTab._param_row() attach a "sub" caption
#      QLabel below the row's main control (e.g. "Output text in English
#      instead of the spoken language") without QLabel.setWordWrap(True) --
#      up to ~780px unwrapped, in English.
#   2. Some rows' main label (not just the sub caption) was also long enough
#      on its own to matter once (1) was fixed, e.g. "Recognize speakers
#      across recordings" (38 chars, ~468px unwrapped).
#   3. SectionHeader's "extra" status-text QLabel (widgets.py, shared by
#      both dialogs) was unwrapped too -- SecurityTab's own analogous
#      contributor ("Checking dependencies and environment… (may take a
#      minute)" / "<n> finding(s), <n> critical, <n> warning(s) (checked N
#      hour(s) ago)").
#   4. Two QComboBoxes size their minimumSizeHint() to their *widest item*
#      regardless of selection: the Summarization page's model-selection
#      combo (~668px, driven by the longest catalog label) and the summary
#      template combo, the latter additionally sharing one QHBoxLayout with
#      two action buttons ("Add template…"/"Export") as _param_row's single
#      "control" (~872px for that whole row) -- restructured to put the
#      buttons on their own row below, matching this file's own
#      button-row convention used elsewhere (Terminology presets/Voice
#      identification/PII masking).
# Fixed by: word-wrapping (1)-(3) (_param_row's label/sub_lbl in
# settings_tab.py, SectionHeader.extra in widgets.py) and capping (4) via
# QComboBox.setMinimumContentsLength()/AdjustToMinimumContentsLengthWithIcon
# (elided text's full value stays reachable via each combo's own tooltip).
# That closed SecurityTab's gap outright (measured minimumSizeHint() width
# ~486px, under SECURITY_DIALOG_WIDTH's 560px). SettingsTab's own
# minimumSizeHint() dropped from ~900-1300px to ~652px in English -- still
# over the *original* 560px floor because of a fifth, non-wrappable
# contributor the above content fixes can't touch: the Recognition/Privacy/
# Summarization/General page-switcher SegmentedControl (settings_seg) sizes
# each segment to its own label text (measured ~608px minimumSizeHint()),
# which design_handoff_scribby_ui/README.md's mockup predates entirely (it
# still describes Settings as one continuous scrolling page, no page
# tabs) -- so SETTINGS_DIALOG_WIDTH was widened from 560 to 680 (measured
# 652px real minimum plus a buffer for font-metric variance across Windows
# installs) rather than trying to shrink or wrap a segmented nav bar's own
# button labels, which can't reasonably word-wrap inside a pill button.
# This reproduced in EVERY locale, including the default "en" -- it was not
# specific to a long-translation language, though longer translations (de,
# fr, es, pt_BR) made the gap worse still; only English is asserted by the
# two tests below, per their own docstrings/bodies.

def test_settings_dialog_does_not_need_horizontal_scrolling_at_its_own_default_width(main_window):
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


def test_security_dialog_does_not_need_horizontal_scrolling_at_its_own_default_width(main_window):
    dlg = main_window.security_dialog
    dlg.show()
    dlg.resize(SECURITY_DIALOG_WIDTH, 560)
    scroll = _first_scroll_area(dlg)
    assert scroll is not None
    hbar = scroll.horizontalScrollBar()
    assert hbar.maximum() == 0, (
        f"Security dialog needs {hbar.maximum()}px of horizontal scrolling "
        f"at its own default width ({SECURITY_DIALOG_WIDTH}px) in English"
    )
    dlg.hide()
