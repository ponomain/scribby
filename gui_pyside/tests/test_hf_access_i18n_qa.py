# coding: utf-8
"""HfAccessDialog in all 9 UI locales (design first-run-token-flow-design.md
§13 items 14-15, QA 2026-11-25): it builds in every state and variant,
every string it shows or exposes to assistive tech is fully substituted (no
leftover `%n`/`%1`/`{code}`-style placeholder), the non-English catalogs are
actually used, and in Arabic every bidi isolate opened in a string is closed
in that string, with `HF_TOKEN` and the HTTP code kept inside an LTR isolate.

Layout at small screens per locale is test_hf_access_dialog.py's
test_buttons_stay_on_a_small_screen; catalog completeness/placeholder parity
is test_i18n.py. This file checks what is RENDERED."""
import re

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractButton, QLabel, QLineEdit, QTextEdit, QWidget

import i18n
from hf_access import AccessResult, AccessState
from hf_access_dialog import HfAccessDialog

LOCALES = list(i18n.SUPPORTED_UI_LOCALE_CODES)
LEFTOVER = re.compile(r"%(?:n|L?\d)|\{[A-Za-z_][A-Za-z0-9_]*\}")
LRI, RLI, FSI, PDI = "\u2066", "\u2067", "\u2068", "\u2069"
CMD = "& 'C:\\Scribby\\venv312\\Scripts\\hf.exe' auth login"


def _noop_check(cb, token=None, save=False):
    pass


def _variants():
    """(label, kwargs, post) for every state the dialog can show."""
    out = []
    for state in AccessState:
        for source in ((None,) if state in (AccessState.NO_TOKEN, AccessState.NOT_NEEDED) else ("env", "file")):
            statuses = (429, None) if state is AccessState.OTHER_HTTP else (None,)
            for status in statuses:
                for gate, offline, cached, live in ((True, False, True, 24), (False, False, False, None),
                                                    (True, True, False, 1)):
                    out.append((f"{state.value}/{source}/{status}/gate={gate}/offline={offline}",
                                dict(gate=gate, offline=offline, cached=cached, live_hours=live,
                                     initial=AccessResult(state, source=source, http_status=status)), None))
    out.append(("checking", dict(gate=True, initial=AccessResult(AccessState.TOKEN_UNCHECKED, source="env")),
                lambda d: d._begin_checking()))
    out.append(("verified-now", dict(gate=True, initial=AccessResult(AccessState.TOKEN_UNCHECKED, source="env")),
                lambda d: d._on_check_result(AccessResult(AccessState.VERIFIED, source="env"))))
    out.append(("confirm+copied", dict(gate=True, initial=AccessResult(AccessState.NO_TOKEN)),
                lambda d: (d.confirm_frame.setVisible(True), d.copy_btn.click())))
    out.append(("rejected-paste", dict(gate=False, initial=AccessResult(AccessState.NO_TOKEN)),
                lambda d: (d.token_edit.setText("not a token"), d.save_btn.click())))
    for saved, failed, source in ((True, False, "env"), (False, True, None), (True, False, "file")):
        def post(d, saved=saved, failed=failed, source=source):
            d._last_check_was_paste = True
            d._on_check_result(AccessResult(AccessState.VERIFIED, source=source, saved=saved, save_failed=failed))
        out.append((f"paste saved={saved} failed={failed} {source}",
                    dict(gate=True, initial=AccessResult(AccessState.NO_TOKEN)), post))
    return out


VARIANTS = _variants()


def _strings(dlg):
    out = [dlg.windowTitle(), dlg.status_view.toPlainText()]
    for w in [dlg] + dlg.findChildren(QWidget):
        out += [w.accessibleName(), w.accessibleDescription(), w.toolTip()]
        if isinstance(w, (QLabel, QAbstractButton)):
            out.append(w.text())
        elif isinstance(w, QTextEdit):
            out.append(w.toPlainText())
        elif isinstance(w, QLineEdit):
            out.append(w.placeholderText())
    return [s for s in out if s]


def _isolates_balanced(text):
    depth = 0
    for ch in text:
        if ch in (LRI, RLI, FSI):
            depth += 1
        elif ch == PDI:
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


@pytest.fixture
def english_headlines(qapp):
    heads = {}
    for label, kw, post in VARIANTS:
        dlg = HfAccessDialog(True, start_check=_noop_check, cancel_check=lambda: None, login_command=CMD, **kw)
        if post:
            post(dlg)
        heads[label] = (dlg.status_view.accessibleName(), dlg.close_btn.text())
        dlg.deleteLater()
    return heads


@pytest.mark.parametrize("locale", LOCALES)
def test_dialog_renders_fully_substituted_in_every_locale(qapp, locale, english_headlines):
    translators = i18n.install_locale(qapp, locale)
    try:
        for label, kw, post in VARIANTS:
            dlg = HfAccessDialog(True, start_check=_noop_check, cancel_check=lambda: None, login_command=CMD, **kw)
            try:
                if post:
                    post(dlg)
                strings = _strings(dlg)
                for s in strings:
                    assert not LEFTOVER.search(s), (locale, label, s)
                if locale != "en":
                    head, close = dlg.status_view.accessibleName(), dlg.close_btn.text()
                    assert (head, close) != english_headlines[label], (locale, label, "untranslated")
                    assert close != english_headlines[label][1], (locale, "Close button untranslated")
                http_429 = label.startswith("other_http/") and "/429/" in label and not kw.get("offline")
                if http_429:
                    assert "429" in dlg.status_view.toPlainText(), (locale, label)
                if kw.get("live_hours") == 24 and kw.get("gate"):
                    # %n substituted (the 1-hour variant may use a word form, so only 24 is checked).
                    assert "24" in dlg.status_view.toPlainText(), (locale, label)
                if locale == "ar":
                    assert dlg.layoutDirection() == Qt.LayoutDirection.RightToLeft
                    assert dlg.command_view.layoutDirection() == Qt.LayoutDirection.LeftToRight
                    assert dlg.token_edit.layoutDirection() == Qt.LayoutDirection.LeftToRight
                    for s in strings:
                        assert _isolates_balanced(s), (label, ascii(s))
                        for m in re.finditer("HF_TOKEN", s):
                            if s == CMD:
                                continue
                            assert s[max(0, m.start() - 1):m.start()] == LRI and \
                                s[m.end():m.end() + 1] == PDI, (label, ascii(s))
                    if http_429:
                        assert LRI + "429" + PDI in dlg.status_view.toPlainText(), ascii(dlg.status_view.toPlainText())
                else:
                    assert dlg.layoutDirection() == Qt.LayoutDirection.LeftToRight
                    for s in strings:
                        assert not any(c in s for c in (LRI, RLI, FSI, PDI)), (locale, label, ascii(s))
            finally:
                dlg.deleteLater()
    finally:
        i18n.install_locale(qapp, "en", translators)


@pytest.mark.parametrize("locale", LOCALES)
def test_retranslate_after_a_live_language_switch_leaves_no_placeholder(qapp, locale):
    """The dialog open while the UI language changes (retranslate_ui)."""
    dlg = HfAccessDialog(True, gate=True, cached=True, live_hours=24, start_check=_noop_check,
                         cancel_check=lambda: None, login_command=CMD,
                         initial=AccessResult(AccessState.OTHER_HTTP, source="file", http_status=503))
    translators = i18n.install_locale(qapp, locale)
    try:
        dlg.retranslate_ui()
        for s in _strings(dlg):
            assert not LEFTOVER.search(s), (locale, s)
        assert "503" in dlg.status_view.toPlainText()
    finally:
        translators = i18n.install_locale(qapp, "en", translators)
        dlg.retranslate_ui()
        dlg.deleteLater()
    assert "503" in dlg.status_view.toPlainText()
