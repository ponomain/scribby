# coding: utf-8
"""
Qt-native UI-language mechanism for gui_pyside (roadmap item C4a).

Mechanism, chosen over a hand-rolled JSON string catalog: PySide6/Qt's own
QTranslator + .ts/.qm toolchain (pyside6-lupdate/-lrelease -- verified
installed and working in venv_gui, see the plan doc's section 1). Every
user-facing literal in gui_pyside's widget modules is wrapped in
`self.tr("...")` (a QObject method every QWidget/QDialog already inherits)
instead of a bare string; `self.tr()` returns the literal itself when no
translator is installed, or when the installed translator has no entry for
that literal. Concretely: every string actually written in this codebase's
source is English (verified by reading gui_pyside's own modules -- despite
the *user* working mostly in Russian across this project's docs/plans, the
PySide6 GUI itself was deliberately rewritten in English strings when it
replaced the old Tkinter build, see settings_tab.py's/main.py's module
docstrings), so English needs no *content* translation work for ordinary
strings -- an "en" QTranslator with no entry for a given source string just
falls back to that source string unchanged.

IMPORTANT correction, found by live-verifying rather than assuming: this
"no translator needed for English" reasoning does NOT extend to %n-plural
strings (self.tr("%n warning(s)", "", n)). Confirmed empirically: with NO QTranslator installed at all,
Qt has no numerus rule to consult, so tr() just substitutes %n into the
literal source text verbatim -- "2 warning(s)", not "2 warnings". Plural
resolution, even for English itself, only happens once an actual QTranslator
(with real one/other numerusform entries) is installed for that locale. So
"en" is NOT special-cased as "no translator" here -- translations/scribby_en.qm
is a real, always-installed catalog too, it's just deliberately SMALL: it
only needs an entry for each %n-plural message (so those resolve correctly),
not for the ~200 other plain strings (which fall back to source text
identically whether or not en.qm has an entry for them).

Two translators get installed for every locale (including "en"), not one:
  1. This app's own translations/scribby_<locale>.qm -- every self.tr()
     call across gui_pyside's own widgets (only %n-plural entries for
     "en", the full catalog for any other locale).
  2. Qt's own bundled qtbase_<locale>.qm, which ships inside the PySide6
     wheel itself (venv_gui/Lib/site-packages/PySide6/translations/) --
     translates standard QMessageBox button text ("Yes"/"No"/"OK"/
     "Cancel"/...), which this codebase never sets itself
     (QMessageBox.StandardButton.Yes is a Qt-owned enum, not a literal this
     app can wrap in tr()) and could not localize any other way. Confirmed
     empirically (not assumed) that qtbase_ru.qm ships in this project's
     installed PySide6 6.11.2 and that installing it actually flips
     QMessageBox.question()'s Yes/No button text to "Да"/"Нет" -- see the
     plan doc. qtbase_en.qm is installed too for "en", for the same
     plural-correctness reason as scribby_en.qm above.

Runtime switching has no free lunch: unlike Qt Designer's .ui-file-generated
code (which gets an auto-generated retranslateUi() that Qt's own
changeEvent(LanguageChange) machinery calls automatically), every widget in
this hand-written-Python codebase evaluates self.tr("...") exactly once, at
construction time. Swapping the installed translator alone changes nothing
already on screen -- every module that wraps strings in tr() also defines
its own retranslate_ui() method that re-runs every setText(self.tr(...))
call, and MainWindow.retranslate_ui() calls all of them (its own dialogs'
and every tab's) after a locale switch. This module owns only the
translator load/install/swap step; each widget module owns retranslating
itself -- see main.py's MainWindow._on_ui_language_changed().
"""
import os

from PySide6.QtCore import Qt, QTranslator

TRANSLATIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "translations")

# (locale code, that language's own endonym). Shown verbatim in the
# Settings language picker -- a language's name is conventionally shown in
# its OWN script regardless of the *current* UI language (you don't
# translate "Русский" to "Russian" just because the UI happens to be in
# English right now), so these two strings are deliberately never wrapped
# in self.tr() anywhere this list is consumed.
#
# Locale codes match SUPPORTED_UI_LOCALE_CODES elsewhere in this file 1:1,
# and each one is also the exact suffix on the matching
# translations/scribby_<code>.ts/.qm AND on Qt's own bundled
# qtbase_<code>.qm (see install_locale() below) -- verified empirically
# against the real lupdate/lrelease binaries and the qtbase_*.qm files
# actually shipped in this venv's PySide6 install, not assumed. Bare
# language subtags ("en", "ru", "es", "fr", "ar", "de", "hi") are used
# except where the region genuinely disambiguates a real, deliberate
# script/dialect choice this project made: "zh_CN" (Simplified, not
# Traditional "zh_TW") and "pt_BR" (Brazilian, not European "pt_PT")  --
# both chosen for a realistic target of well-educated, active-internet-user
# recipients, not
# population-weighted "most spoken". "ar" ships Modern Standard Arabic
# (MSA), the standard software-localization register, not a spoken dialect.
SUPPORTED_UI_LOCALES = [
    ("en", "English"),
    ("ru", "Русский"),
    ("zh_CN", "简体中文"),
    ("hi", "हिन्दी"),
    ("es", "Español"),
    ("fr", "Français"),
    ("ar", "العربية"),
    ("pt_BR", "Português (Brasil)"),
    ("de", "Deutsch"),
]
SUPPORTED_UI_LOCALE_CODES = [code for code, _name in SUPPORTED_UI_LOCALES]

# This batch's only RTL locale. install_locale() below flips
# QApplication.layoutDirection() accordingly on every switch -- Qt does NOT
# do this automatically just because a QTranslator is installed (loading a
# translation only supplies text substitution + numerus rules; the actual
# LTR/RTL widget layout direction is a separate, explicit QApplication-level
# setting). Note this only covers the Qt-level layout-direction flag itself
# (which flips standard widget alignment/reading order automatically) --
# full RTL visual correctness for gui_pyside's own custom-painted widgets
# (icon mirroring, bespoke alignment) is unverified beyond that and would
# need a follow-up visual QA pass.
RTL_LOCALES = {"ar"}

# Matches every literal actually written in this codebase's source (see
# module docstring) -- also the default for a settings.json written before
# this feature existed (store.DEFAULT_SETTINGS["ui_language"]), so an
# upgrade never silently changes a pre-existing installation's displayed
# language.
DEFAULT_UI_LOCALE = "en"

# The locale install_locale() last installed (a SUPPORTED_UI_LOCALE_CODES
# entry). Read by code that needs the UI locale itself and not just
# translated text -- e.g. the QCollator that orders the spoken-language
# combos (params.sorted_language_codes) -- since Qt has no "current
# translator locale" getter.
_current_locale = DEFAULT_UI_LOCALE


def current_locale():
    """UI locale code last passed to install_locale() (DEFAULT_UI_LOCALE
    before the first call)."""
    return _current_locale


def format_decimal(value, decimals=1):
    """`value` as text for the CURRENT UI locale (current_locale(), what
    install_locale() last installed -- not the OS locale): "4,7" in ru/de/
    es/fr/pt_BR, "4.7" in en/zh_CN/hi. For tr() placeholders such as "~{gb}
    GB", so translations always receive a str.

    Digits stay Latin everywhere, like every other number this app shows
    (plain %n plurals, percentages, codes are Latin in "ar" too): a locale
    whose own digits are not Latin (Qt's "ar" = ar_EG, "٤٫٧") falls back to
    the C locale, "4.7". No group separator. An int keeps no decimals; a
    non-number (a hand-edited settings.json value) is shown as str(value)."""
    from PySide6.QtCore import QLocale

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    locale = QLocale(current_locale())
    if locale.zeroDigit() != "0":
        locale = QLocale.c()
    locale.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
    if isinstance(value, int):
        return locale.toString(value)
    return locale.toString(float(value), "f", decimals)


def _qtbase_translations_dir():
    import PySide6
    return os.path.join(os.path.dirname(os.path.abspath(PySide6.__file__)), "translations")


def install_locale(app, locale, previous_translators=None):
    """Remove `previous_translators` (an iterable of QTranslator instances
    this function previously installed on `app`, or None/empty on first
    call) and install the translator(s) for `locale` -- including "en",
    see module docstring for why English isn't a "no translator" special
    case despite needing no real translation content. Returns the new list
    of installed QTranslator instances so the caller can pass it straight
    back in on the next switch.

    Falls back to `locale`'s bare language subtag (e.g. "en" if
    "en_US"/"en-GB" were ever passed) before giving up -- not exercised by
    this app's own UI today (SUPPORTED_UI_LOCALE_CODES only ever contains
    bare codes), kept simple/defensive rather than exercised.

    Never raises on a missing/uncompiled .qm: QTranslator.load() already
    returns False rather than raising when a file is absent or malformed;
    this function just doesn't install a translator that failed to load,
    which leaves self.tr() falling back to the raw English source text (and
    %n-plural strings falling back to their un-pluralized "%n word(s)"
    literal -- see module docstring) for whatever that translator would
    have covered. A visibly-still-English or visibly-unpluralized label
    beats a crash.

    Adversarial-QA finding (2026-09-14): each
    QTranslator is parented to `app`, which lives for the whole process --
    removeTranslator() only unregisters it from translation lookup, it does
    NOT destroy the C++ object, so repeated language switching without an
    explicit deleteLater() here leaked one retained QTranslator child of
    `app` per swapped-out translator (confirmed: 100 switches -> +200
    children). deleteLater() schedules real destruction on the next event
    loop pass (the real app's own app.exec() loop, not a concern only for
    this function's own tests)."""
    for t in (previous_translators or []):
        app.removeTranslator(t)
        t.deleteLater()

    if locale not in SUPPORTED_UI_LOCALE_CODES:
        locale = DEFAULT_UI_LOCALE
    global _current_locale
    _current_locale = locale

    installed = []

    # QTranslator(app) parents each translator to `app` at construction time,
    # before its own .load() call is even attempted -- a translator whose
    # load() fails (a missing/corrupted .qm, or -- the routine, not just
    # theoretical, case since the 2026-09-16 7-locale expansion -- "hi",
    # which ships no qtbase_hi.qm at all, see test_i18n.py's
    # test_hindi_has_no_upstream_qtbase_catalog_and_degrades_to_app_translator_only)
    # is never appended to `installed`, so it's never handed back to the
    # caller and never reaches the removeTranslator()/deleteLater() cleanup
    # loop above on any FUTURE call either -- an orphaned QTranslator C++
    # object, still parented to the process-lifetime `app`, retained forever.
    # Measured live (not assumed): 5 switches to "hi" in an otherwise-clean
    # session left 5 such orphans (i18n.py's own perf audit, 2026-09-17) --
    # confirmed as the reason test_rapid_switching_through_all_nine_locales_
    # does_not_leak_or_crash fails when run in isolation (passes only when
    # an earlier test in the same session happens to have already absorbed
    # the leak into its own "before" baseline). explicit deleteLater() on
    # the failed-load branch closes this the same way the 2026-09-14 adversarial-QA
    # fix closed the analogous "previous_translators"
    # leak above -- a translator this function isn't keeping must not be
    # left parented and un-destroyed.
    app_translator = QTranslator(app)
    app_qm = os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.qm")
    if app_translator.load(app_qm):
        app.installTranslator(app_translator)
        installed.append(app_translator)
    else:
        app_translator.deleteLater()

    qtbase_translator = QTranslator(app)
    if qtbase_translator.load(f"qtbase_{locale}", _qtbase_translations_dir()):
        app.installTranslator(qtbase_translator)
        installed.append(qtbase_translator)
    else:
        qtbase_translator.deleteLater()

    # QTranslator only supplies text substitution + numerus rules -- it does
    # NOT flip widget layout direction on its own, so RTL_LOCALES gets its
    # own explicit QApplication-level toggle here. Every locale (including
    # non-RTL ones) goes through this on every switch, not just "ar", so
    # switching AWAY from Arabic correctly restores LTR rather than leaving
    # the app stuck RTL.
    app.setLayoutDirection(Qt.RightToLeft if locale in RTL_LOCALES else Qt.LeftToRight)

    return installed
