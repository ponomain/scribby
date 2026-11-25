# coding: utf-8
"""Tests for the C4a UI-language mechanism (i18n.py + translations/scribby_*.ts).

Four things this file is responsible for verifying:

1. Catalog completeness/parity -- every string pyside6-lupdate can find in
   gui_pyside's source right now has a real (non-empty, "finished")
   translation in translations/scribby_ru.ts. Runs the real lupdate binary
   against the real source files and merges into a COPY of the committed
   .ts (never overwrites the real file) -- catches "a new self.tr(...) call
   was added but never translated" as a hard test failure, not a silent
   English fallback discovered only by a human clicking through the UI.
2. Placeholder-token parity -- every {name} token in a <source> appears in
   its <translation> (and every numerusform), for every locale. Catches the
   exact "en.json's {filename} silently dropped from ru.json" class of bug,
   adapted to the .ts/.qm
   shape instead of a JSON dict shape.
3. Plural-form completeness -- every numerus="yes" message has exactly the
   number of forms its locale's CLDR rule requires (ru: 3, en: 2), each
   non-empty.
4. A genuine runtime language switch changes real, already-on-screen widget
   text to real Russian strings (not just that a signal fired) -- the same
   "live-verify" standard the rest of this project's history already holds
   itself to, encoded as a permanent regression test.

Does NOT re-verify Qt's own %n plural-selection engine itself (that's
Qt/PySide6's own tested behavior, confirmed empirically once during this
task's own investigation: with no translator installed, %n is substituted
verbatim) -- this
file only verifies THIS project's catalog content and wiring.
"""
import os
import re
import subprocess
import xml.etree.ElementTree as ET

import pytest

GUI_PYSIDE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRANSLATIONS_DIR = os.path.join(GUI_PYSIDE_DIR, "translations")
# The lupdate file list: every gui_pyside module with a tr()/translate()
# call. workers.py, glossaries.py, pii_patterns.py and speaker_profiles.py
# joined on 2026-11-23 (their user-visible error messages are translated);
# summary_errors.py (summarize.py's error messages, context SummarizeErrors)
# on 2026-11-24; hf_access_dialog.py (the first-run token dialog, context
# HfAccessDialog) also on 2026-11-24.
SOURCE_FILES = [
    "main.py", "settings_tab.py", "task_tab.py", "params.py",
    "workers.py", "glossaries.py", "pii_patterns.py", "speaker_profiles.py",
    "summary_errors.py", "hf_access_dialog.py",
]

# The real lupdate binary this task's own extraction pass used (see
# the extraction pass) -- PySide6's actual compiled tool,
# under site-packages/PySide6/, not the Scripts/pyside6-lupdate.exe wrapper
# (found, during this task's own investigation, to fail silently in this
# environment, so calling the real binary directly is what makes this
# check trustworthy).
import PySide6  # noqa: E402

_LUPDATE = os.path.join(os.path.dirname(os.path.abspath(PySide6.__file__)), "lupdate.exe")
_LRELEASE = os.path.join(os.path.dirname(os.path.abspath(PySide6.__file__)), "lrelease.exe")

_PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)(?:[!:][^{}]*)?\}")

pytestmark = pytest.mark.skipif(
    not os.path.isfile(_LUPDATE), reason="pyside6-lupdate binary not found in this venv's PySide6 install")


def _parse_ts(path):
    tree = ET.parse(path)
    entries = []  # (context_name, source, numerus, translation_element)
    for ctx in tree.getroot().findall("context"):
        name = ctx.find("name").text
        for msg in ctx.findall("message"):
            src = msg.find("source").text
            numerus = msg.get("numerus") == "yes"
            entries.append((name, src, numerus, msg.find("translation")))
    return entries


def _placeholder_names(text):
    return set(_PLACEHOLDER_RE.findall(text or ""))


@pytest.fixture(scope="module")
def freshly_extracted_ru_ts(tmp_path_factory):
    """Runs the real lupdate against the real, current gui_pyside source
    files, merging into a temp COPY seeded from the committed
    translations/scribby_ru.ts (so "already translated" entries stay
    translated and lupdate only flags genuinely new/changed source text as
    unfinished -- exactly its normal incremental workflow). Never touches
    the real .ts file in the repo."""
    committed = os.path.join(TRANSLATIONS_DIR, "scribby_ru.ts")
    tmp_dir = tmp_path_factory.mktemp("i18n_extract")
    tmp_ts = str(tmp_dir / "scribby_ru.ts")
    with open(committed, "r", encoding="utf-8") as f:
        seed = f.read()
    with open(tmp_ts, "w", encoding="utf-8") as f:
        f.write(seed)

    result = subprocess.run(
        [_LUPDATE] + SOURCE_FILES + ["-ts", tmp_ts, "-source-language", "en", "-no-obsolete"],
        cwd=GUI_PYSIDE_DIR, capture_output=True, text=True,
    )
    assert result.returncode == 0, f"lupdate failed: {result.stderr}"
    return tmp_ts


def test_every_current_source_string_has_a_finished_ru_translation(freshly_extracted_ru_ts):
    """If this fails, a self.tr("...") call was added to gui_pyside's
    source (new UI copy, or an edited existing string -- lupdate treats a
    changed source string as a new/unfinished entry, not silently keeping
    the old translation) without updating translations/scribby_ru.ts to
    match -- exactly the "Incomplete" severity class: a key exists in source
    but is missing from a
    translated locale, silently falling back instead of erroring. This
    test is the mechanical enforcement of that rule."""
    unfinished = []
    for name, src, _numerus, translation_el in _parse_ts(freshly_extracted_ru_ts):
        if translation_el.get("type") == "unfinished":
            unfinished.append((name, src))
        elif translation_el.get("type") == "vanished":
            continue  # a since-removed source string; not this test's concern
    assert not unfinished, (
        f"{len(unfinished)} source string(s) have no finished Russian translation "
        f"in translations/scribby_ru.ts -- run pyside6-lupdate to regenerate, translate, "
        f"and recompile:\n" + "\n".join(f"  [{ctx}] {src!r}" for ctx, src in unfinished)
    )


def test_ru_qm_is_not_stale_relative_to_ru_ts():
    """Catches "translations/scribby_ru.ts was hand-edited but nobody
    reran lrelease" -- a real, non-hypothetical failure mode for a
    compiled-artifact-plus-source-file pair like this one (the .qm files are
    committed because this project has no packaging step that would build
    them)."""
    ts_path = os.path.join(TRANSLATIONS_DIR, "scribby_ru.ts")
    committed_qm_path = os.path.join(TRANSLATIONS_DIR, "scribby_ru.qm")
    with open(committed_qm_path, "rb") as f:
        committed_qm = f.read()

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        fresh_qm_path = os.path.join(tmp, "fresh.qm")
        result = subprocess.run(
            [_LRELEASE, ts_path, "-qm", fresh_qm_path], capture_output=True, text=True)
        assert result.returncode == 0, f"lrelease failed: {result.stderr}"
        with open(fresh_qm_path, "rb") as f:
            fresh_qm = f.read()

    assert committed_qm == fresh_qm, (
        "translations/scribby_ru.qm is stale relative to scribby_ru.ts -- "
        "recompile it: run lrelease.exe from venv_gui\\Lib\\site-packages\\PySide6 on "
        "scribby_ru.ts (-qm scribby_ru.qm), then commit both files together."
    )


@pytest.mark.parametrize("ts_filename", ["scribby_ru.ts", "scribby_en.ts"])
def test_placeholder_tokens_match_between_source_and_translation(ts_filename):
    """A {name} token present in <source> but missing from a <translation>/
    <numerusform> is a runtime KeyError waiting to happen the moment
    .format(**kwargs) is called against that translated string with the
    caller's original kwargs (a "Blocking"-severity bug). scribby_en.ts is
    included even though most
    of its entries are deliberately left untranslated (falls back to
    source, see i18n.py's docstring) -- the ones that ARE translated (the
    six %n-plural messages) still need checking."""
    path = os.path.join(TRANSLATIONS_DIR, ts_filename)
    mismatches = []
    for name, src, numerus, translation_el in _parse_ts(path):
        src_tokens = _placeholder_names(src)
        if numerus:
            forms = [nf.text for nf in translation_el.findall("numerusform")]
        else:
            if translation_el.get("type") == "unfinished":
                continue  # untranslated -- falls back to source verbatim, tokens trivially match
            forms = [translation_el.text]
        for form_text in forms:
            if form_text is None:
                continue
            form_tokens = _placeholder_names(form_text)
            if form_tokens != src_tokens:
                mismatches.append((name, src, form_text, src_tokens, form_tokens))
    assert not mismatches, "\n".join(
        f"[{ctx}] source {src!r} has placeholders {src_have}, translation {tr!r} has {tr_have}"
        for ctx, src, tr, src_have, tr_have in mismatches
    )


def test_ru_numerus_messages_have_all_three_required_forms():
    """Russian needs one/few/many (3 forms), not English's one/other (2) --
    never a naive count==1 ternary. Verifies the actual shipped
    scribby_ru.ts, not the freshly-extracted copy, so this also catches a
    hand-edit that accidentally dropped a numerusform."""
    path = os.path.join(TRANSLATIONS_DIR, "scribby_ru.ts")
    checked = 0
    for name, src, numerus, translation_el in _parse_ts(path):
        if not numerus:
            continue
        checked += 1
        forms = translation_el.findall("numerusform")
        assert len(forms) == 3, f"[{name}] {src!r}: expected 3 ru numerusforms (one/few/many), got {len(forms)}"
        assert all(f.text for f in forms), f"[{name}] {src!r}: has an empty numerusform"
    assert checked > 0, "expected at least one numerus=\"yes\" message in scribby_ru.ts"


def test_en_numerus_messages_have_both_required_forms():
    """English needs one/other (2 forms). scribby_en.ts intentionally only
    translates the %n-plural messages (see i18n.py's module docstring for
    why plain strings don't need a real English translation but plurals
    do) -- this only checks the entries that ARE translated."""
    path = os.path.join(TRANSLATIONS_DIR, "scribby_en.ts")
    checked = 0
    for name, src, numerus, translation_el in _parse_ts(path):
        if not numerus:
            continue
        forms = translation_el.findall("numerusform")
        if not forms:
            continue  # left unfinished is fine for en -- falls back to the %n-literal source text
        checked += 1
        assert len(forms) == 2, f"[{name}] {src!r}: expected 2 en numerusforms (one/other), got {len(forms)}"
        assert all(f.text for f in forms), f"[{name}] {src!r}: has an empty numerusform"
    assert checked > 0, "expected the six %n-plural messages to be translated in scribby_en.ts"


# ------------------------------------------------------------------ runtime switching


def _reset_to_english(win):
    """QTranslator objects installed via QApplication.installTranslator()
    are a session-wide resource (this suite's `qapp` fixture -- conftest.py
    -- is session-scoped, one QApplication for the whole pytest process),
    while `main_window` is function-scoped and torn down per test *before*
    it ever removes its own translators (MainWindow.closeEvent()/__del__
    don't call i18n.install_locale(..., "en", ...) on the way out). Without
    an explicit reset, a test in this file that switches to "ru" would leak
    Russian-translated widget text into every OTHER test file's assertions
    that happen to run afterward in the same process -- not a hypothetical,
    this is exactly what happened the first time this test file was written
    (test_warnings_summary.py and others started failing with Russian
    text). Every test below that switches language calls this explicitly,
    before the `main_window` fixture's own teardown runs, rather than via a
    separate autouse fixture -- teardown ordering between two independent
    function-scoped fixtures isn't guaranteed to run this after
    main_window's, so "explicit call at the end of the test body itself"
    is the reliable option here, not a fixture."""
    en_index = win.settings_tab.ui_lang_combo.findData("en")
    win.settings_tab.ui_lang_combo.setCurrentIndex(en_index)


def test_ui_language_switch_changes_real_widget_text(main_window):
    """Live verification, encoded as a permanent regression test rather
    than a one-off manual check: real offscreen-Qt MainWindow, switch the
    language at runtime via the actual Settings-tab combo (not a direct
    i18n.install_locale() call -- goes through the exact signal chain a
    real user's click would), confirm actual on-screen widget text changes
    to real Russian strings, not just that a signal fired."""
    win = main_window
    tt = win.task_tab
    st = win.settings_tab
    try:
        assert tt.page_title.text() == "Transcription"
        assert tt.run_btn.text() == "▶  Start"
        assert st.title_lbl.text() == "Settings"

        ru_index = st.ui_lang_combo.findData("ru")
        assert ru_index >= 0
        st.ui_lang_combo.setCurrentIndex(ru_index)

        assert tt.page_title.text() == "Транскрибация"
        assert tt.run_btn.text() == "▶  Запустить"
        assert st.title_lbl.text() == "Настройки"
        assert st.hdr_recognition.title.text() == "РАСПОЗНАВАНИЕ"

        # Switching back to English must be just as real -- not "en" as a
        # degenerate no-op the ru switch never actually exercised.
        en_index = st.ui_lang_combo.findData("en")
        st.ui_lang_combo.setCurrentIndex(en_index)
        assert tt.page_title.text() == "Transcription"
        assert st.title_lbl.text() == "Settings"
    finally:
        _reset_to_english(win)


def _set_queue_length(tt, n):
    """The visible %n-plural label used for these checks: the batch queue's
    "%n more file(s) queued" (the earlier probe, a hidden warning-count
    badge, was removed together with the security check on 2026-11-22)."""
    from task_tab import QueuedFile
    tt._batch_queue = [QueuedFile(rf"C:\fake\q{i}.wav", {}) for i in range(n)]
    tt._update_queue_ui()


def _assert_ru_queue_plural_forms(tt):
    """ru one/few/many: 1 / 2 / 5."""
    _set_queue_length(tt, 1)
    assert tt.queue_label.text() == "1 файл в очереди"
    _set_queue_length(tt, 2)
    assert tt.queue_label.text() == "2 файла в очереди"
    _set_queue_length(tt, 5)
    assert tt.queue_label.text() == "5 файлов в очереди"


def test_ui_language_switch_translates_plural_text(main_window):
    """The %n-plural mechanism specifically -- switching to Russian must
    select a genuinely different grammatical form depending on count, not
    just swap "file(s)" for a Russian word with the English "(s)"
    hedge still baked in (the bug this test would have caught, see
    i18n.py's module docstring for why English itself needed a real
    scribby_en.qm for its OWN plural forms to resolve correctly, not only
    Russian's)."""
    win = main_window
    tt = win.task_tab
    st = win.settings_tab
    try:
        _set_queue_length(tt, 1)
        assert tt.queue_label.text() == "1 more file queued"

        _set_queue_length(tt, 2)
        assert tt.queue_label.text() == "2 more files queued"

        ru_index = st.ui_lang_combo.findData("ru")
        st.ui_lang_combo.setCurrentIndex(ru_index)

        _assert_ru_queue_plural_forms(tt)
    finally:
        tt._batch_queue = []
        tt._update_queue_ui()
        _reset_to_english(win)


# ------------------------------------------------------------------ settings persistence


def test_settings_json_without_ui_language_key_loads_default_en(monkeypatch, tmp_path):
    """Regression test for the exact scenario the task called out:
    settings.json written before this feature existed (no "ui_language"
    key at all) must still load with a sane, non-crashing default -- and
    that default must be "en" (i18n.DEFAULT_UI_LOCALE), matching every
    literal actually written in gui_pyside's own source, so an upgrade
    never silently flips an existing installation's displayed language."""
    import json
    import store
    import i18n

    settings_path = tmp_path / "settings.json"
    old_settings = {k: v for k, v in store.DEFAULT_SETTINGS.items() if k != "ui_language"}
    settings_path.write_text(json.dumps(old_settings), encoding="utf-8")

    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_path))
    loaded = store.load_settings()
    assert "ui_language" in loaded
    assert loaded["ui_language"] == "en" == i18n.DEFAULT_UI_LOCALE


def test_main_window_starts_in_russian_when_settings_say_so(qapp, no_live_workers, monkeypatch):
    """Covers the OTHER half of language application this file's runtime-
    switch tests don't: a settings.json that already says "ru" (saved from
    a previous session) must produce a MainWindow that's in Russian from
    its very first constructed frame -- not just correctly switchable
    after the fact. Exercises MainWindow.__init__'s own
    i18n.install_locale() call, which runs before any tab is constructed,
    separately from SettingsTab.uiLanguageChanged (this test never touches
    the combo at all)."""
    import store
    import i18n
    from main import MainWindow
    from conftest import make_fake_settings

    monkeypatch.setattr(store, "load_settings", lambda: make_fake_settings(ui_language="ru"))
    win = MainWindow()
    try:
        assert win.task_tab.page_title.text() == "Транскрибация"
        assert win.settings_tab.title_lbl.text() == "Настройки"
    finally:
        _reset_to_english(win)
        win.close()
        win.deleteLater()


def test_settings_json_with_unsupported_ui_language_falls_back_gracefully(tmp_path):
    """A hand-edited or future-version settings.json carrying a locale code
    this build doesn't ship a catalog for must not crash -- install_locale()
    falls back to installing the default "en" locale's catalog (same as
    passing "en" directly) rather than raising or leaving a half-installed
    state."""
    import i18n
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(["scribby-tests"])
    for t in i18n.install_locale(app, "xx-not-a-real-locale"):
        app.removeTranslator(t)  # cleanup before the next assertion re-installs
    installed_unsupported = i18n.install_locale(app, "xx-not-a-real-locale")
    for t in installed_unsupported:
        app.removeTranslator(t)
    installed_default = i18n.install_locale(app, i18n.DEFAULT_UI_LOCALE)
    for t in installed_default:
        app.removeTranslator(t)
    assert len(installed_unsupported) == len(installed_default)


# ------------------------------------------------------------------ QA 2026-09-14: adversarial findings


def test_install_locale_survives_a_corrupted_app_qm_file(tmp_path, monkeypatch):
    """Adversarial-QA finding (2026-09-14): a truncated/corrupted
    translations/scribby_<locale>.qm on disk (a bad install, a disk error
    mid-write, hand-tampering) must degrade to "app-level translator not
    installed, falls back to English source text" -- never raise. Confirmed
    live: QTranslator.load() already returns False for garbage bytes, so
    install_locale() was already safe here; this pins that down as a
    permanent regression test rather than relying on it having been true
    only by inspection."""
    import i18n
    from PySide6.QtWidgets import QApplication

    fake_translations_dir = tmp_path / "translations"
    fake_translations_dir.mkdir()
    (fake_translations_dir / "scribby_ru.qm").write_bytes(b"not a real qm file" * 5)
    monkeypatch.setattr(i18n, "TRANSLATIONS_DIR", str(fake_translations_dir))

    app = QApplication.instance() or QApplication(["scribby-tests"])
    installed = i18n.install_locale(app, "ru")  # must not raise
    try:
        # The corrupted app-level catalog must not have been installed --
        # at most qtbase_ru.qm (a real file bundled with PySide6, untouched
        # by this test) may still have loaded alongside it.
        assert len(installed) <= 1
    finally:
        for t in installed:
            app.removeTranslator(t)
            t.deleteLater()


def test_install_locale_survives_a_missing_translations_directory(tmp_path, monkeypatch):
    """Adversarial-QA finding (2026-09-14): the whole translations/
    directory missing (a broken/partial install) must not raise either --
    same degrade as the corrupted-file case above, just one level up."""
    import i18n
    from PySide6.QtWidgets import QApplication

    monkeypatch.setattr(i18n, "TRANSLATIONS_DIR", str(tmp_path / "does_not_exist_at_all"))

    app = QApplication.instance() or QApplication(["scribby-tests"])
    installed = i18n.install_locale(app, "ru")  # must not raise
    try:
        assert isinstance(installed, list)
    finally:
        for t in installed:
            app.removeTranslator(t)
            t.deleteLater()


def test_repeated_language_switching_does_not_leak_qtranslator_objects(qapp):
    """Regression test for adversarial-QA finding #3 (2026-09-14):
    each QTranslator install_locale() creates is parented to `app` (which
    lives for the whole process); removeTranslator() only unregisters it
    from translation lookup, it does not destroy the C++ object. Before the
    fix, 100 rapid language switches left +200 retained QTranslator
    children of `app` (confirmed live) -- deleteLater() on the outgoing
    translators (now called by install_locale() itself) schedules real
    destruction on the next event-loop pass instead. This test forces that
    pass explicitly (QCoreApplication.sendPostedEvents(None, DeferredDelete))
    since the offscreen test process never runs a real app.exec() loop the
    way the shipped GUI does."""
    import i18n
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    before = len(app.children())
    prev = []
    for i in range(100):
        locale = "ru" if i % 2 == 0 else "en"
        prev = i18n.install_locale(app, locale, prev)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()
    after = len(app.children())

    for t in prev:
        app.removeTranslator(t)
        t.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()

    assert after - before <= 4, (
        f"app gained {after - before} retained children after 100 language "
        f"switches (expected roughly 0, allowing a small margin) -- "
        f"QTranslator objects are leaking instead of being deleted "
        f"(adversarial-QA finding #3, 2026-09-14)"
    )


# ------------------------------------------------------------------ 2026-09-16: 7-locale expansion (RTL)


def test_switching_to_arabic_flips_layout_direction_and_back(qapp):
    """i18n.py's module docstring / RTL_LOCALES note: QTranslator only
    supplies text substitution + numerus rules, it does NOT flip widget
    layout direction on its own -- install_locale() has its own explicit
    QApplication.setLayoutDirection() call for this. Not a full visual RTL
    audit (icon mirroring, custom-painted widget alignment) -- just pins
    down that the one Qt-level flag this mechanism is responsible for
    actually flips on "ar" and restores on switching to any other locale,
    the same live-verify standard the rest of this file already holds
    itself to."""
    import i18n
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(["scribby-tests"])
    assert app.layoutDirection() != Qt.RightToLeft, "test assumes LTR before it starts"

    installed = i18n.install_locale(app, "ar")
    try:
        assert app.layoutDirection() == Qt.RightToLeft
    finally:
        installed = i18n.install_locale(app, "en", installed)
        for t in installed:
            app.removeTranslator(t)
            t.deleteLater()

    assert app.layoutDirection() == Qt.LeftToRight


def test_all_nine_locales_are_selectable_and_load_a_real_app_catalog(qapp):
    """Every code in SUPPORTED_UI_LOCALES must actually resolve to an
    installable app-level scribby_<locale>.qm -- catches a locale added to
    the picker (settings_tab.py iterates SUPPORTED_UI_LOCALES generically)
    without ever shipping/committing its compiled catalog."""
    import i18n
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(["scribby-tests"])
    assert len(i18n.SUPPORTED_UI_LOCALE_CODES) == 9

    installed = []
    for code in i18n.SUPPORTED_UI_LOCALE_CODES:
        installed = i18n.install_locale(app, code, installed)
        assert len(installed) >= 1, f"locale {code!r} installed no app-level translator at all"
    for t in installed:
        app.removeTranslator(t)
        t.deleteLater()
    i18n.install_locale(app, i18n.DEFAULT_UI_LOCALE)


# ------------------------------------------------------------------ 2026-09-16: adversarial QA pass


def test_hindi_has_no_upstream_qtbase_catalog_and_degrades_to_app_translator_only(qapp):
    """Known, flagged gap (task write-up for the 7-locale expansion): PySide6
    6.11.2 does not ship a qtbase_hi.qm (confirmed directly against the
    installed venv_gui/Lib/site-packages/PySide6/translations/ directory --
    every other 8 locales in SUPPORTED_UI_LOCALES DO have one). This pins
    that "hi" degrades cleanly rather than silently expecting two
    translators like every other locale: exactly one (this app's own
    scribby_hi.qm) gets installed, install_locale() doesn't raise or return
    a padded/fake second entry, and native QMessageBox button text simply
    stays English for this one locale -- documented, not a crash."""
    import i18n
    import PySide6

    qtbase_dir = os.path.join(os.path.dirname(os.path.abspath(PySide6.__file__)), "translations")
    assert not os.path.isfile(os.path.join(qtbase_dir, "qtbase_hi.qm")), (
        "this test's premise (no upstream qtbase_hi.qm) no longer holds -- "
        "if PySide6 now ships one, install_locale() should install 2 "
        "translators for 'hi' like every other locale; update this test "
        "accordingly instead of leaving it silently passing for the wrong reason"
    )

    installed = i18n.install_locale(qapp, "hi")
    try:
        assert len(installed) == 1, (
            f"expected exactly 1 translator for 'hi' (app-level only, no "
            f"qtbase), got {len(installed)}"
        )
    finally:
        installed = i18n.install_locale(qapp, i18n.DEFAULT_UI_LOCALE, installed)
        for t in installed:
            qapp.removeTranslator(t)
            t.deleteLater()


def test_switching_to_hi_repeatedly_does_not_leak_the_missing_qtbase_translator(qapp):
    """Performance-audit finding, 2026-09-17: install_locale() constructed
    `qtbase_translator = QTranslator(app)` -- parenting it to `app` -- BEFORE
    checking whether .load() actually succeeded. For "hi" (the one locale
    with no qtbase_hi.qm, see
    test_hindi_has_no_upstream_qtbase_catalog_and_degrades_to_app_translator_only
    above), that load always fails, so the translator was never appended to
    `installed` -- never handed back to the caller, and therefore never
    reached ANY future call's removeTranslator()/deleteLater() cleanup loop
    either. Each switch TO "hi" permanently orphaned one QTranslator C++
    object for the remaining lifetime of the process. Measured live: 5
    switches to "hi" leaked exactly 5 QTranslator objects (confirmed via
    QApplication.children() filtered to QTranslator instances, flushed with
    QCoreApplication.sendPostedEvents(None, DeferredDelete) so a merely-
    scheduled-not-yet-destroyed deleteLater() doesn't read as "still
    leaked"). This is the same leak class test_rapid_switching_through_
    all_nine_locales_does_not_leak_or_crash (below/above in this file) was
    ALREADY meant to catch -- it cycles through all 9 locales including
    "hi" -- but that test's assert threshold (<=4) happened to pass in a
    full suite run only because an earlier test in the same session-scoped
    qapp already absorbed some of the leak into its own "before" snapshot;
    run in isolation (`pytest -k test_rapid_switching_through_all_nine...`)
    it failed with "app gained 8 retained children" before this fix. This
    test isolates the "hi"-specific mechanism directly and doesn't depend on
    test execution order to catch a regression."""
    import i18n
    from PySide6.QtCore import QCoreApplication, QEvent, QTranslator

    def flush_and_count_translators():
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QCoreApplication.processEvents()
        return sum(1 for c in qapp.children() if isinstance(c, QTranslator))

    before = flush_and_count_translators()
    prev = []
    for i in range(10):
        locale = "hi" if i % 2 == 0 else "en"
        prev = i18n.install_locale(qapp, locale, prev)
    after = flush_and_count_translators()

    for t in prev:
        qapp.removeTranslator(t)
        t.deleteLater()
    flush_and_count_translators()

    assert after - before <= 2, (
        f"switching to 'hi' 5 times (alternated with 'en') left "
        f"{after - before} more QTranslator objects parented to the "
        f"QApplication than before (expected <=2, the final locale's own "
        f"steady-state translator(s)) -- the missing-qtbase_hi.qm load "
        f"failure is leaking an orphaned QTranslator per switch instead of "
        f"being cleaned up, see this test's docstring"
    )


def test_rapid_switching_through_all_nine_locales_does_not_leak_or_crash(qapp):
    """Extends finding #3's regression test (which only alternated ru/en) to
    the full, current 9-locale set, including the one with no qtbase
    counterpart (hi) and the one that also flips layoutDirection (ar) --
    both are exactly the cases most likely to behave differently from the
    ru/en pair the original leak fix was verified against."""
    import i18n
    from PySide6.QtCore import QCoreApplication, QEvent

    before = len(qapp.children())
    prev = []
    locales = i18n.SUPPORTED_UI_LOCALE_CODES
    for i in range(50):
        locale = locales[i % len(locales)]
        prev = i18n.install_locale(qapp, locale, prev)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()
    after = len(qapp.children())

    for t in prev:
        qapp.removeTranslator(t)
        t.deleteLater()
    prev = i18n.install_locale(qapp, i18n.DEFAULT_UI_LOCALE, prev)
    for t in prev:
        qapp.removeTranslator(t)
        t.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()

    assert after - before <= 4, (
        f"app gained {after - before} retained children after 50 switches "
        f"cycling through all 9 supported locales (expected roughly 0)"
    )
    # Layout direction must have settled back to LTR, not stuck RTL from
    # whichever cycle landed on "ar" last before the final reset above.
    from PySide6.QtCore import Qt
    assert qapp.layoutDirection() != Qt.RightToLeft


def test_switching_through_every_locale_and_back_to_ru_still_resolves_the_correct_plural_form(main_window):
    """State-leak probe: cycle the real Settings-tab combo through every one
    of the 9 supported locales (not just a ru<->en toggle) and land back on
    "ru" -- the %n-plural queue count must still resolve to ru's genuine
    one/few/many forms, not a stale form left behind by whichever locale
    (e.g. "ar", which has its own distinct plural-category system) was
    installed immediately before it."""
    import i18n

    win = main_window
    tt = win.task_tab
    st = win.settings_tab
    try:
        for code in i18n.SUPPORTED_UI_LOCALE_CODES:
            idx = st.ui_lang_combo.findData(code)
            assert idx >= 0, f"locale {code!r} missing from the real Settings combo"
            st.ui_lang_combo.setCurrentIndex(idx)

        ru_index = st.ui_lang_combo.findData("ru")
        st.ui_lang_combo.setCurrentIndex(ru_index)

        _assert_ru_queue_plural_forms(tt)
    finally:
        tt._batch_queue = []
        tt._update_queue_ui()
        _reset_to_english(win)


# ------------------------------------------------------------------ 2026-11-07: all-locale catalog checks + consent dialog

ALL_LOCALES = ["en", "ru", "zh_CN", "hi", "es", "fr", "ar", "pt_BR", "de"]
TRANSLATED_LOCALES = [loc for loc in ALL_LOCALES if loc != "en"]
# Qt numerus-form counts per locale (CLDR plural categories as Qt's lupdate
# lays them out): ru one/few/many, ar zero/one/two/few/many/other, zh_CN one
# form, everything else (incl. fr/pt_BR/hi/de/es/en) two.
NUMERUS_FORM_COUNT = {"en": 2, "ru": 3, "ar": 6, "zh_CN": 1, "hi": 2, "es": 2, "fr": 2, "pt_BR": 2, "de": 2}


def test_the_nine_locales_here_match_the_app_locale_list():
    import i18n
    assert sorted(ALL_LOCALES) == sorted(i18n.SUPPORTED_UI_LOCALE_CODES)


@pytest.mark.parametrize("locale", TRANSLATED_LOCALES)
def test_no_unfinished_entries_in_a_translated_locale(locale):
    """Every non-en catalog is a full translation: no entry may be left
    `unfinished` (it would silently fall back to English)."""
    path = os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.ts")
    unfinished = [(n, s) for n, s, _num, tr in _parse_ts(path) if tr.get("type") == "unfinished"]
    assert not unfinished, f"{locale}: {len(unfinished)} unfinished, e.g. {unfinished[:3]!r}"


@pytest.mark.parametrize("locale", ALL_LOCALES)
def test_numerus_messages_have_the_locales_form_count(locale):
    path = os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.ts")
    checked = 0
    for name, src, numerus, tr in _parse_ts(path):
        if not numerus:
            continue
        forms = tr.findall("numerusform")
        if not forms:
            assert locale == "en", f"{locale} [{name}] {src!r}: numerus message without forms"
            continue
        checked += 1
        assert len(forms) == NUMERUS_FORM_COUNT[locale], (
            f"{locale} [{name}] {src!r}: {len(forms)} forms, need {NUMERUS_FORM_COUNT[locale]}")
        assert all((f.text or "").strip() for f in forms), f"{locale} [{name}] {src!r}: empty form"
    assert checked > 0


@pytest.mark.parametrize("locale", ALL_LOCALES)
def test_qm_is_not_stale_relative_to_ts_for_every_locale(locale, tmp_path):
    ts_path = os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.ts")
    qm_path = os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.qm")
    fresh = str(tmp_path / "fresh.qm")
    result = subprocess.run([_LRELEASE, ts_path, "-qm", fresh], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    with open(qm_path, "rb") as a, open(fresh, "rb") as b:
        assert a.read() == b.read(), f"scribby_{locale}.qm is stale: re-run lrelease on scribby_{locale}.ts"


@pytest.mark.parametrize("locale", TRANSLATED_LOCALES)
def test_placeholder_tokens_match_in_every_translated_locale(locale):
    """test_placeholder_tokens_match_between_source_and_translation covers
    ru and en only; the same {name} parity must hold in all 9 catalogs."""
    test_placeholder_tokens_match_between_source_and_translation(f"scribby_{locale}.ts")


def test_live_consent_strings_are_extractable_by_lupdate(freshly_extracted_ru_ts):
    """The consent dialog used to pass module constants to self.tr(variable),
    which lupdate cannot extract, so it was English-only in every locale.
    The title and both body paragraphs must be literal tr() calls."""
    sources = {src for _n, src, _num, _tr in _parse_ts(freshly_extracted_ru_ts)}
    # 2026-11-07: title fixed (shown BEFORE recording), body is 3 messages.
    assert "Before you record" in sources
    assert "Recording in progress" not in sources
    assert any(s.startswith("Live mode records new audio from your microphone") for s in sources)
    storage = [s for s in sources if s.startswith("Preview clips in the temp folder")]
    assert len(storage) == 1 and "{folder}" in storage[0]
    retention = [s for s in sources if s.startswith("The raw recording is deleted once")]
    assert len(retention) == 1
    # hours go through the numerus mechanism, the check interval is a placeholder
    assert "%n hour(s)" in retention[0] and "{minutes}" in retention[0]


@pytest.mark.parametrize("locale", TRANSLATED_LOCALES)
def test_live_consent_dialog_text_is_translated_in_every_locale(main_window, locale):
    import live_capture
    import task_tab
    win = main_window
    tt = win.task_tab
    st = win.settings_tab
    try:
        english_title, english_text = tt._live_consent_title(), tt._live_consent_text()
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData(locale))
        title, text = tt._live_consent_title(), tt._live_consent_text()
        assert title != english_title and text != english_text
        # the dialog is built from literal tr() calls, so nothing English is left
        assert "Live mode records" not in text and "Preview clips in the temp folder" not in text
        assert "The raw recording is deleted" not in text
        assert task_tab.LIVE_RECORDINGS_TEMP_DIR in text
        assert "{folder}" not in text and "{minutes}" not in text and "%n" not in text
        assert str(live_capture.LIVE_FAILED_RETENTION_HOURS) in text
        assert text.count("\n\n") == 2
    finally:
        _reset_to_english(win)


# The retention paragraph's "... or %n hour(s) after recording ended" clause, as each
# locale phrases it (2026-11-07 wording). The substring includes the noun and the
# word after it so that e.g. "1 час" cannot be satisfied by "1 часа".
CONSENT_HOURS_PHRASES = {
    "en": {1: "or 1 hour after recording ended", 2: "or 2 hours after recording ended",
           21: "or 21 hours after recording ended", 24: "or 24 hours after recording ended"},
    # ru: one 1/21, few 2-4/22-24, many 0/5-20
    "ru": {1: "пока не пройдёт 1 час после", 2: "пока не пройдёт 2 часа после",
           5: "пока не пройдёт 5 часов после", 21: "пока не пройдёт 21 час после",
           24: "пока не пройдёт 24 часа после"},
    # ar: one/two spell the number out, 3-10 plural noun, 11+ singular noun
    "ar": {1: "إلى حين مرور ساعة واحدة على", 2: "إلى حين مرور ساعتين على",
           3: "إلى حين مرور 3 ساعات على", 11: "إلى حين مرور 11 ساعة على",
           24: "إلى حين مرور 24 ساعة على"},
    "de": {1: "bis 1 Stunde nach dem Ende", 24: "bis 24 Stunden nach dem Ende"},
    "es": {1: "hasta que transcurra 1 hora desde", 24: "hasta que transcurran 24 horas desde"},
    "fr": {1: "jusqu’à 1 heure après la fin", 24: "jusqu’à 24 heures après la fin"},
    "pt_BR": {1: "até 1 hora após o fim", 24: "até 24 horas após o fim"},
    "hi": {1: "के 1 घंटे बाद तक", 24: "के 24 घंटे बाद तक"},
    "zh_CN": {1: "直到录音结束 1 小时后", 24: "直到录音结束 24 小时后"},
}


@pytest.mark.parametrize("locale", sorted(CONSENT_HOURS_PHRASES))
def test_live_consent_hours_use_the_locales_plural_form(main_window, monkeypatch, locale):
    """24 h today. In ru, 1 h and 21 h must pick the one-form, 2 h/24 h the few-form, 5 h the
    many-form; ar has its own dual and 3-10 forms; en reads "1 hour"/"24 hours"."""
    import live_capture
    win = main_window
    tt = win.task_tab
    st = win.settings_tab
    try:
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData(locale))
        for hours, expected in CONSENT_HOURS_PHRASES[locale].items():
            monkeypatch.setattr(live_capture, "LIVE_FAILED_RETENTION_HOURS", hours)
            assert expected in tt._live_consent_text(), (locale, hours)
    finally:
        _reset_to_english(win)


# ------------------------------------------------------------------ 2026-11-07 pass 2: new numerus messages, label parity

PLURAL_PROBE_COUNTS = (0, 1, 2, 3, 5, 11, 21, 24)


@pytest.mark.parametrize("locale", ALL_LOCALES)
def test_every_numerus_message_resolves_for_the_probe_counts(qapp, locale):
    """Every %n message in every catalog resolves through the real runtime numerus rules for
    n = 0, 1, 2, 3, 5, 11, 21, 24: no raw "%n", no leftover "(s)" source spelling, and for
    n >= 3 the count itself appears (the one/two forms may deliberately omit it: English
    "Discard live recording?" for 1, ar's spelled-out "ساعتين")."""
    import i18n
    from PySide6.QtCore import QCoreApplication
    ru_path = os.path.join(TRANSLATIONS_DIR, "scribby_ru.ts")
    messages = [(n, s) for n, s, numerus, _tr in _parse_ts(ru_path) if numerus]
    # Exactly the 10 %n messages the catalog has now (15 before 2026-11-22:
    # the security check's four and the warning badge's "%n warning(s)" left
    # with it). A floor, so a new plural message never needs this edited --
    # it only guards against the extraction silently finding fewer.
    assert len(messages) >= 10
    # Isolate this param: Qt consults the most recently installed translator
    # first and falls through to older ones for a message the newer one lacks.
    # A translator left over from an earlier test or param (typically "en",
    # whose catalog has every %n message) would therefore answer for an
    # UNTRANSLATED message in `locale` and hide it. Start from a clean slate.
    _remove_all_app_translators(qapp)
    installed = i18n.install_locale(qapp, locale)
    try:
        for ctx, src in messages:
            for n in PLURAL_PROBE_COUNTS:
                text = QCoreApplication.translate(ctx, src, "", n)
                assert "%n" not in text and "(s)" not in text, (locale, ctx, n, text)
                if n >= 3:
                    assert str(n) in text, (locale, ctx, n, text)
    finally:
        # install_locale() swaps `installed` out for the default locale's
        # translators and RETURNS those; they must be removed too, or the next
        # param starts with "en" still installed (the original bug here).
        leftovers = i18n.install_locale(qapp, i18n.DEFAULT_UI_LOCALE, installed)
        for t in leftovers:
            qapp.removeTranslator(t)
            t.deleteLater()


def _remove_all_app_translators(app):
    """Unregister every QTranslator parented to `app` (all of this app's own
    translators are created as QTranslator(app)); removing one that is not
    installed is a harmless no-op."""
    from PySide6.QtCore import QTranslator
    for t in app.findChildren(QTranslator):
        app.removeTranslator(t)


def test_english_numerus_forms_read_naturally_for_one_and_many(qapp):
    """scribby_en.qm is a real numerus catalog: the "(s)" source spelling must never reach the
    screen, and n = 1 must read as a singular sentence."""
    import i18n
    from PySide6.QtCore import QCoreApplication
    installed = i18n.install_locale(qapp, "en")
    try:
        tr = QCoreApplication.translate
        title = "Discard %n live recording(s)?"
        body = ("%n live recording(s) haven't been transcribed yet and aren't saved anywhere else. "
                "Discarding deletes them permanently.\n\nDiscard?")
        assert tr("TaskTab", title, "", 1) == "Discard live recording?"
        assert tr("TaskTab", title, "", 2) == "Discard 2 live recordings?"
        assert tr("TaskTab", title, "", 0) == "Discard 0 live recordings?"
        assert tr("TaskTab", body, "", 1) == (
            "Your live recording hasn't been transcribed yet and isn't saved anywhere else. "
            "Discarding deletes it permanently.\n\nDiscard?")
        assert tr("TaskTab", body, "", 3).startswith("3 live recordings haven't been transcribed yet")
        mw = ("Scribby is still recording from your microphone. Closing Scribby stops the recording. "
              "What was recorded so far is not transcribed: it stays in the temp folder and is deleted "
              "automatically after %n hour(s).\n\nStop recording and close Scribby?")
        assert "automatically after 1 hour.\n\n" in tr("MainWindow", mw, "", 1)
        assert "automatically after 24 hours.\n\n" in tr("MainWindow", mw, "", 24)
    finally:
        i18n.install_locale(qapp, i18n.DEFAULT_UI_LOCALE, installed)


@pytest.mark.parametrize("locale", TRANSLATED_LOCALES)
def test_consent_storage_paragraph_quotes_the_locales_own_ui_labels(locale):
    """The storage paragraph names two on-screen labels ("Save to" on the Task tab, "Recognize
    speakers across recordings" in Settings). The user has to be able to find them, so the
    translated paragraph must contain this locale's own translation of each label."""
    path = os.path.join(TRANSLATIONS_DIR, f"scribby_{locale}.ts")
    translations = {}
    for name, src, numerus, tr in _parse_ts(path):
        if not numerus:
            translations[(name, src)] = tr.text or ""
    paragraph = next(v for (n, s), v in translations.items()
                     if n == "TaskTab" and s.startswith("Preview clips in the temp folder"))
    save_to = translations[("TaskTab", "Save to")]
    recognize = translations[("SettingsTab", "Recognize speakers across recordings")]
    # fr writes the quotes with no-break spaces; compare on the bare label
    assert save_to in paragraph, (locale, save_to)
    assert recognize in paragraph, (locale, recognize)
