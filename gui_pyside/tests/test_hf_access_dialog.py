# coding: utf-8
"""HfAccessDialog, the «Set up speaker identification» dialog: content per
state, links, the copied command, the D2 paste field and its overwrite
confirmation, keyboard/a11y, contrast, layout on small screens, and the
NOTICE.md licence match. The dialog is built and shown non-modally; no test
calls exec() (conftest stubs it). Checks go through a fake `start_check`, so
nothing here touches the network."""
import os
import re

import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLineEdit, QPushButton, QWidget

import hf_access
import hf_access_dialog
import i18n
import theme as th
from hf_access import AccessResult, AccessState
from hf_access_dialog import HfAccessDialog

from conftest import FAKE_HF_TOKEN

PASTED = "hf_PastedTokenCanary9876543210abcdef"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CMD = r'& "C:\Somewhere\Scribby\venv312\Scripts\hf.exe" auth login'


class Checks:
    def __init__(self):
        self.calls = []
        self.cancelled = 0

    def start(self, on_result, token=None, save=False):
        self.calls.append({"cb": on_result, "token": token, "save": save})

    def cancel(self):
        self.cancelled += 1


@pytest.fixture
def checks():
    return Checks()


@pytest.fixture
def make(qapp, checks):
    made = []

    def build(state=AccessState.NO_TOKEN, source=None, status=None, gate=True, offline=False,
              cached=False, live_hours=None, command=CMD, **kw):
        dlg = HfAccessDialog(True, gate=gate, offline=offline, cached=cached, live_hours=live_hours,
                             initial=AccessResult(state, source=source, http_status=status, **kw),
                             start_check=checks.start, cancel_check=checks.cancel, login_command=command)
        made.append(dlg)
        return dlg

    yield build
    for d in made:
        d.close()
        d.deleteLater()


def _text(dlg):
    return dlg.status_view.toPlainText()


def _all_strings(root):
    out = [repr(root)]
    for w in [root] + root.findChildren(QWidget):
        out += [w.accessibleName(), w.accessibleDescription(), w.toolTip(), w.statusTip(), w.whatsThis()]
        for getter in ("text", "toPlainText", "placeholderText", "windowTitle"):
            if hasattr(w, getter) and not isinstance(w, QLineEdit) or getter == "placeholderText":
                try:
                    out.append(str(getattr(w, getter)()))
                except Exception:
                    pass
    return "\n".join(out)


# ------------------------------------------------------------------ content per state (spec test 11)

@pytest.mark.parametrize("state,source,headline,steps", [
    (AccessState.NO_TOKEN, None, "No Hugging Face token found", ("unknown", "unknown", "unknown", "todo")),
    (AccessState.TOKEN_UNCHECKED, "env", "A token was found", ("unknown", "unknown", "unknown", "done")),
    (AccessState.INVALID_TOKEN, "file", "Hugging Face didn't accept the token", ("unknown", "unknown", "todo", "todo")),
    (AccessState.NEEDS_ACCEPT, "env", "One step left: accept the model's conditions", ("done", "todo", "done", "done")),
    (AccessState.VERIFIED, "env", "Speaker identification is ready", ("done", "done", "done", "done")),
    (AccessState.UNREACHABLE, "env", "Couldn't reach Hugging Face", None),
    (AccessState.OTHER_HTTP, "env", "Hugging Face returned an error", None),
    (AccessState.FORBIDDEN, "env", "This token can't read the speaker model", None),
])
def test_headline_and_step_states(make, state, source, headline, steps):
    dlg = make(state, source=source, status=429 if state is AccessState.OTHER_HTTP else None)
    assert _text(dlg).splitlines()[0] == headline
    assert dlg.status_view.accessibleName() == headline
    words = {"done": "✓ Done", "todo": "→ To do", "unknown": "• Not checked"}
    if steps:
        assert [r["state"].text() for r in dlg.step_rows] == [words[k] for k in steps]
    for r in dlg.step_rows:
        assert r["title"].accessibleName().startswith(f"Step {r['n']} of 4, ")


def test_source_specific_details_are_whole_sentences(make):
    assert "HF_TOKEN environment variable" in _text(make(AccessState.TOKEN_UNCHECKED, source="env"))
    assert "Hugging Face token file" in _text(make(AccessState.TOKEN_UNCHECKED, source="file"))
    assert "takes priority" in _text(make(AccessState.INVALID_TOKEN, source="env"))
    assert "takes priority" not in _text(make(AccessState.INVALID_TOKEN, source="file"))


def test_found_token_is_never_called_valid(make):
    text = _text(make(AccessState.TOKEN_UNCHECKED, source="env")).lower()
    assert "valid" not in text and "hasn't checked" in text


def test_other_http_names_the_code(make):
    assert "(code 503)" in _text(make(AccessState.OTHER_HTTP, status=503))


def test_forbidden_names_the_gated_permission_cautiously(make):
    text = _text(make(AccessState.FORBIDDEN, source="env", status=403))
    assert "(code 403)" in text and "may not be allowed to read gated repositories" in text
    assert "Try again in a few minutes" not in text


def test_gate_mode_says_nothing_started_and_offers_the_no_speakers_exit(make):
    gate = make(AccessState.NO_TOKEN, gate=True)
    assert "Nothing was started and no audio was processed." in _text(gate)
    assert gate.no_speakers_btn.isVisibleTo(gate)
    assert "Exact = 1" in gate.no_speakers_btn.toolTip() and "isn't changed" in gate.no_speakers_btn.toolTip()
    setup = make(AccessState.NO_TOKEN, gate=False)
    assert "Nothing was started" not in _text(setup)
    assert not setup.no_speakers_btn.isVisibleTo(setup)


def test_no_speakers_and_try_anyway_return_their_codes(make):
    dlg = make(AccessState.UNREACHABLE, source="env", cached=True)
    dlg.no_speakers_btn.click()
    assert dlg.result() == HfAccessDialog.RESULT_NO_SPEAKERS
    dlg = make(AccessState.UNREACHABLE, source="env", cached=True)
    dlg.try_anyway_btn.click()
    assert dlg.result() == HfAccessDialog.RESULT_TRY_ANYWAY


@pytest.mark.parametrize("state", list(AccessState))
def test_try_anyway_only_when_unreachable_and_cached(make, state):
    for cached in (False, True):
        dlg = make(state, source="env", cached=cached)
        expected = cached and state in (AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN)
        assert dlg.try_anyway_btn.isVisibleTo(dlg) is expected, (state, cached)
    assert not make(AccessState.UNREACHABLE, source="env", cached=True, gate=False).try_anyway_btn.isVisibleTo(
        make(AccessState.UNREACHABLE, source="env", cached=True, gate=False))


def test_unreachable_copy_depends_on_the_cache(make):
    assert "already on this PC" in _text(make(AccessState.UNREACHABLE, cached=True))
    assert "needs the internet" in _text(make(AccessState.UNREACHABLE, cached=False))


def test_primary_button_per_state(make):
    assert make(AccessState.NO_TOKEN).primary_btn.text() == "Check my setup"
    assert make(AccessState.VERIFIED, gate=True).primary_btn.text() == "Start transcription"
    assert make(AccessState.VERIFIED, gate=False).primary_btn.text() == "Done"
    dlg = make(AccessState.VERIFIED, gate=True)
    dlg.primary_btn.click()
    assert dlg.result() == int(QDialog.DialogCode.Accepted)


def test_needs_accept_emphasises_the_model_link(make):
    link = make(AccessState.NEEDS_ACCEPT).step_rows[1]["link"]
    assert link.font().weight() == QFont.Weight.Bold
    assert make(AccessState.NO_TOKEN).step_rows[1]["link"].font().weight() != QFont.Weight.Bold


def test_offline_mode_disables_every_network_path(make, checks):
    dlg = make(AccessState.TOKEN_UNCHECKED, source="env", offline=True)
    assert "Offline mode is on" in _text(dlg)
    assert not dlg.primary_btn.isEnabled() and not dlg.save_btn.isEnabled() and not dlg.token_edit.isEnabled()
    dlg._run_check()
    dlg.token_edit.setText(PASTED)
    dlg._on_save_clicked()
    assert checks.calls == []


def test_live_variant_carries_the_retention_paragraph(make):
    import live_capture
    hours = live_capture.LIVE_FAILED_RETENTION_HOURS
    dlg = make(AccessState.NO_TOKEN, gate=True, live_hours=hours)
    assert f"kept for {hours} hour" in _text(dlg)
    assert "kept for" not in _text(make(AccessState.NO_TOKEN, gate=True))


# ------------------------------------------------------------------ the check button

def test_check_my_setup_rescans_locally_then_checks(make, checks, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    dlg = make(AccessState.NO_TOKEN)
    dlg.primary_btn.click()
    assert checks.calls == [], "no token found locally: nothing is sent"
    monkeypatch.setenv("HF_TOKEN", FAKE_HF_TOKEN)
    dlg.primary_btn.click()
    assert len(checks.calls) == 1 and checks.calls[0]["token"] is None and checks.calls[0]["save"] is False
    assert dlg.state() is AccessState.CHECKING
    assert dlg.primary_btn.text() == "Checking…" and not dlg.primary_btn.isEnabled()
    assert dlg.progress.isVisibleTo(dlg)
    checks.calls[0]["cb"](AccessResult(AccessState.VERIFIED, source="env"))
    assert "Checked just now with Hugging Face." in _text(dlg)
    assert not dlg.progress.isVisibleTo(dlg)


def test_closing_during_a_check_cancels_and_discards(make, checks):
    dlg = make(AccessState.TOKEN_UNCHECKED, source="env")
    dlg.primary_btn.click()
    dlg.reject()
    assert checks.cancelled == 1
    checks.calls[0]["cb"](AccessResult(AccessState.VERIFIED))
    assert dlg.access_result().state is AccessState.TOKEN_UNCHECKED


# ------------------------------------------------------------------ links and the command (spec test 12)

def test_links_open_exactly_the_constant_urls(make, monkeypatch):
    opened = []

    class FakeServices:
        @staticmethod
        def openUrl(url):
            opened.append(url.toString())
            return True

    monkeypatch.setattr(hf_access_dialog, "QDesktopServices", FakeServices)
    dlg = make()
    for r in dlg.step_rows[:3]:
        r["link"].click()
    assert opened == [hf_access.SIGNUP_URL, hf_access.MODEL_URL, hf_access.TOKENS_URL]
    for url in opened:
        assert "?" not in url and "#" not in url and "token=" not in url.lower()
    for r in dlg.step_rows[:3]:
        assert r["url_label"].text() == r["url"]
        assert r["link"].accessibleDescription() == r["url"]
    assert dlg.step_rows[3]["link"] is None


def test_copy_puts_only_the_command_on_the_clipboard(make):
    dlg = make()
    assert not dlg.copied_label.isVisibleTo(dlg)
    dlg.copy_btn.click()
    clip = QGuiApplication.clipboard().text()
    assert clip == CMD and FAKE_HF_TOKEN not in clip and "--token" not in clip
    assert dlg.copied_label.isVisibleTo(dlg) and dlg.copied_label.text() == "Command copied"


def test_without_hf_exe_the_command_box_is_hidden(make):
    dlg = make(command="")
    assert not dlg.command_view.isVisibleTo(dlg) and not dlg.copy_btn.isVisibleTo(dlg)
    assert "README" in dlg.opt_cli_body.text()


def test_default_command_is_built_from_the_project_folder(monkeypatch, tmp_path):
    exe = tmp_path / "venv312" / "Scripts" / "hf.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    monkeypatch.setattr(hf_access_dialog, "BASE_DIR", str(tmp_path))
    assert hf_access_dialog.default_login_command() == f"& '{exe}' auth login"
    exe.unlink()
    assert hf_access_dialog.default_login_command() is None


def test_default_command_never_lets_powershell_expand_the_folder_name(monkeypatch, tmp_path):
    """Security review 2026-11-25: the copied command is pasted into
    PowerShell. A legal Windows folder name with `$(...)`, `$var` or a
    backtick must stay literal (single-quoted string), and a `'` in the
    name is doubled so it cannot close the string early."""
    root = tmp_path / "Scribby$(Get-Date)`$HOME'q"
    exe = root / "venv312" / "Scripts" / "hf.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    monkeypatch.setattr(hf_access_dialog, "BASE_DIR", str(root))
    cmd = hf_access_dialog.default_login_command()
    assert cmd.startswith("& '") and cmd.endswith("' auth login")
    quoted = cmd[len("& '"):-len("' auth login")]
    assert '"' not in cmd
    # Inside the single-quoted literal every ' is doubled (none closes it).
    assert quoted.replace("''", "") .count("'") == 0
    assert quoted.replace("''", "'") == str(exe)


def test_no_text_advises_a_token_on_the_command_line():
    # Same rule as tests/test_release_portability.py's command-line guard.
    src = open(hf_access_dialog.__file__, encoding="utf-8").read()
    assert not re.search(r"(?i)setx\s+\"?HF_TOKEN|\$env:HF_TOKEN\s*=|--token[\s=]", src)


# ------------------------------------------------------------------ D2: the paste field

def test_paste_field_is_masked_and_named(make):
    dlg = make()
    assert dlg.token_edit.echoMode() == QLineEdit.EchoMode.Password
    assert dlg.token_edit.accessibleName() == "Hugging Face token"
    assert dlg.token_edit.contextMenuPolicy() == Qt.ContextMenuPolicy.NoContextMenu
    assert dlg.token_edit.text() == ""  # never auto-filled


def test_implausible_paste_sends_nothing(make, checks):
    dlg = make()
    dlg.token_edit.setText("not a token, has spaces")
    dlg.save_btn.click()
    assert checks.calls == []
    assert dlg.token_edit.text() == ""
    assert "doesn't look like a Hugging Face token" in _text(dlg)


def test_save_and_check_sends_the_pasted_token_once_and_clears_the_field(make, checks):
    dlg = make()
    dlg.token_edit.setText("  " + PASTED + "\n")
    dlg.save_btn.click()
    assert [(c["token"], c["save"]) for c in checks.calls] == [(PASTED, True)]
    assert dlg.token_edit.text() == "", "cleared before the request"
    assert PASTED not in _all_strings(dlg)
    checks.calls[0]["cb"](AccessResult(AccessState.VERIFIED, source="file", saved=True))
    assert "The token was saved in the Hugging Face token file." in _text(dlg)
    assert PASTED not in _all_strings(dlg)


def test_save_notes_name_the_env_priority_and_a_failure(make, checks):
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](AccessResult(AccessState.VERIFIED, source="env", saved=True))
    assert "takes priority over the file" in _text(dlg)
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[1]["cb"](AccessResult(AccessState.VERIFIED, save_failed=True))
    assert "couldn't save it" in _text(dlg)


@pytest.mark.parametrize("result", [
    AccessResult(AccessState.VERIFIED, save_failed=True),          # accepted, but not written
    AccessResult(AccessState.VERIFIED, source="env", saved=True),  # written, but HF_TOKEN wins
])
def test_pasted_token_that_a_run_would_not_use_is_not_ready(make, checks, result):
    """Gate mode must not offer «Start transcription» for a token the engine
    won't use: the primary stays «Check my setup», which checks the token in
    use, and the headline doesn't claim "ready"."""
    dlg = make(gate=True)
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](result)
    assert not dlg.ready()
    assert dlg.primary_btn.text() == "Check my setup"
    assert _text(dlg).splitlines()[0] == "The token you pasted works"
    dlg.primary_btn.click()
    assert dlg.result() != int(QDialog.DialogCode.Accepted)
    assert len(checks.calls) == 2 and checks.calls[1]["token"] is None, "re-checks the local token"
    checks.calls[1]["cb"](AccessResult(AccessState.VERIFIED, source="env"))
    assert dlg.ready() and dlg.primary_btn.text() == "Start transcription"


def test_save_failure_leaves_step_four_to_do(make, checks):
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](AccessResult(AccessState.VERIFIED, save_failed=True))
    assert dlg.step_rows[3]["state"].text() == "→ To do"


def test_saved_pasted_token_is_ready(make, checks):
    dlg = make(gate=True)
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](AccessResult(AccessState.VERIFIED, source="file", saved=True))
    assert dlg.ready() and dlg.primary_btn.text() == "Start transcription"
    assert _text(dlg).splitlines()[0] == "Speaker identification is ready"


def test_try_anyway_needs_a_local_token(make, checks, monkeypatch):
    """An unreachable check of a PASTED token saves nothing; with no local
    token a «Try anyway» run would stop at once for the missing token."""
    monkeypatch.delenv("HF_TOKEN", raising=False)
    dlg = make(AccessState.NO_TOKEN, cached=True)
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](AccessResult(AccessState.UNREACHABLE))
    assert not dlg.try_anyway_btn.isVisibleTo(dlg)
    monkeypatch.setenv("HF_TOKEN", FAKE_HF_TOKEN)
    dlg._render_state()
    assert dlg.try_anyway_btn.isVisibleTo(dlg)


@pytest.mark.parametrize("state", [AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN])
def test_opened_after_an_unreachable_start_check_step_four_is_done(make, state):
    """Opened from a failed Start-time check, a token was found locally."""
    dlg = make(state, source="env", status=None if state is AccessState.UNREACHABLE else 403)
    assert [r["state"].text() for r in dlg.step_rows][3] == "✓ Done"


def test_rejected_paste_says_it_was_not_saved(make, checks):
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](AccessResult(AccessState.INVALID_TOKEN, http_status=401))
    assert "rejected the token you pasted, so it wasn't saved" in _text(dlg)


def test_forbidden_paste_says_it_was_not_saved(make, checks):
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    checks.calls[0]["cb"](AccessResult(AccessState.FORBIDDEN, http_status=403))
    text = _text(dlg)
    assert text.splitlines()[0] == "This token can't read the speaker model"
    assert "the token you pasted (code 403), so it wasn't saved" in text
    assert "may not be allowed to read gated repositories" in text


def test_existing_token_file_asks_before_overwriting(make, checks, monkeypatch):
    monkeypatch.setattr(hf_access, "token_file_exists", lambda *a: True)
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    assert checks.calls == [], "asked first, nothing sent yet"
    assert dlg.confirm_frame.isVisibleTo(dlg)
    assert "already exists" in dlg.confirm_label.text()
    dlg.replace_btn.click()
    assert [(c["token"], c["save"]) for c in checks.calls] == [(PASTED, True)]
    assert not dlg.confirm_frame.isVisibleTo(dlg) and dlg.token_edit.text() == ""


def test_keeping_the_existing_token_file_sends_nothing(make, checks, monkeypatch):
    monkeypatch.setattr(hf_access, "token_file_exists", lambda *a: True)
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.save_btn.click()
    dlg.keep_btn.click()
    assert checks.calls == [] and dlg.token_edit.text() == ""
    assert not dlg.confirm_frame.isVisibleTo(dlg)


def test_enter_in_the_paste_field_saves_not_the_primary(make, checks):
    dlg = make(AccessState.NO_TOKEN)
    dlg.show()
    dlg.token_edit.setFocus()
    dlg.token_edit.setText(PASTED)
    QTest.keyClick(dlg.token_edit, Qt.Key.Key_Return)
    assert [(c["token"], c["save"]) for c in checks.calls] == [(PASTED, True)]
    assert dlg.isVisible(), "Enter there must not close the dialog"


def test_closing_clears_the_paste_field(make):
    dlg = make()
    dlg.token_edit.setText(PASTED)
    dlg.reject()
    assert dlg.token_edit.text() == ""


# ------------------------------------------------------------------ keyboard / a11y (spec test 13)

def _tab_chain(dlg):
    chain, w = [], dlg.status_view
    for _ in range(200):
        if (w.isVisibleTo(dlg) and w.isEnabled() and w.focusPolicy() & Qt.FocusPolicy.TabFocus
                and w.window() is dlg and w not in chain):
            chain.append(w)
        w = w.nextInFocusChain()
        if w is dlg.status_view:
            break
    return chain


def test_initial_focus_and_tab_order(make, qapp):
    dlg = make(AccessState.UNREACHABLE, source="env", cached=True)
    dlg.show()
    qapp.processEvents()
    assert qapp.focusWidget() is dlg.status_view
    links = [r["link"] for r in dlg.step_rows[:3]]
    assert _tab_chain(dlg) == [dlg.status_view] + links + [
        dlg.token_edit, dlg.save_btn, dlg.copy_btn, dlg.primary_btn, dlg.no_speakers_btn,
        dlg.try_anyway_btn, dlg.close_btn]


def test_every_tab_stop_is_named_and_no_plain_qpushbutton(make):
    from widgets import FocusRingButton, LinkButton
    dlg = make(AccessState.UNREACHABLE, source="env", cached=True)
    for w in _tab_chain(dlg):
        assert w.accessibleName(), w
    for b in dlg.findChildren(QPushButton):
        assert isinstance(b, (FocusRingButton, LinkButton)), b


def test_enter_triggers_the_primary_and_escape_rejects(make, checks, qapp):
    dlg = make(AccessState.TOKEN_UNCHECKED, source="env")
    dlg.show()
    dlg.status_view.setFocus()
    QTest.keyClick(dlg.status_view, Qt.Key.Key_Return)
    assert len(checks.calls) == 1
    dlg2 = make(AccessState.NO_TOKEN)
    dlg2.show()
    QTest.keyClick(dlg2, Qt.Key.Key_Escape)
    assert dlg2.result() == int(QDialog.DialogCode.Rejected) and not dlg2.isVisible()


def test_focus_is_on_the_status_block_after_a_check(make, checks, qapp):
    dlg = make(AccessState.TOKEN_UNCHECKED, source="env")
    dlg.show()
    dlg.primary_btn.setFocus()
    dlg.primary_btn.click()
    qapp.processEvents()
    assert qapp.focusWidget() is dlg.status_view
    checks.calls[0]["cb"](AccessResult(AccessState.NEEDS_ACCEPT, source="env"))
    qapp.processEvents()
    assert qapp.focusWidget() is dlg.status_view
    assert dlg.status_view.accessibleName() == "One step left: accept the model's conditions"


def _luminance(hex_rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex_rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _rgb(color, under):
    m = re.fullmatch(r"rgba\((\d+), (\d+), (\d+), ([\d.]+)\)", color)
    if not m:
        return th._hex_to_rgb(color)
    r, g, b, a = (int(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4)))
    ur, ug, ub = th._hex_to_rgb(under)
    return tuple(round(c * a + u * (1 - a)) for c, u in zip((r, g, b), (ur, ug, ub)))


@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("state", list(AccessState))
def test_status_text_contrast(qapp, dark, state):
    dlg = HfAccessDialog(dark, initial=AccessResult(state, source="env"), login_command="")
    tok = th.tokens(dark)
    bg, _border = dlg.status_colors()
    fg, back = _luminance(th._hex_to_rgb(tok["fg"])), _luminance(_rgb(bg, tok["bg"]))
    hi, lo = max(fg, back), min(fg, back)
    assert (hi + 0.05) / (lo + 0.05) >= 4.5
    dlg.deleteLater()


# ------------------------------------------------------------------ layout (spec test 14)

WINDOWS_FONTS = r"C:\Windows\Fonts"
FONT_FILES = ("segoeui.ttf", "segoeuib.ttf", "Nirmala.ttc", "msyh.ttc", "msyhbd.ttc")
SCREENS = [(1092, 574), (1024, 560), (853, 440), (512, 344)]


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


@pytest.mark.parametrize("locale", ["en", "hi", "de", "ru", "fr", "ar"])
@pytest.mark.parametrize("screen", SCREENS, ids=[f"{w}x{h}" for w, h in SCREENS])
def test_buttons_stay_on_a_small_screen(qapp, platform_fonts, monkeypatch, locale, screen):
    w, h = screen
    monkeypatch.setattr(HfAccessDialog, "_screen_available_rect", lambda self: QRect(0, 0, w, h))
    translators = i18n.install_locale(qapp, locale)
    try:
        dlg = HfAccessDialog(False, gate=True, initial=AccessResult(AccessState.UNREACHABLE, source="env"),
                             cached=True, live_hours=24, login_command=CMD)
        dlg.show()
        qapp.processEvents()
        frame = HfAccessDialog.FRAME_ESTIMATE + HfAccessDialog.SCREEN_AIR
        assert dlg.height() + frame <= h
        assert dlg.width() <= min(HfAccessDialog.WIDTH, w - HfAccessDialog.FRAME_SIDES)
        for b in (dlg.primary_btn, dlg.no_speakers_btn, dlg.try_anyway_btn, dlg.close_btn):
            top_left = b.mapTo(dlg, b.rect().topLeft())
            bottom_right = b.mapTo(dlg, b.rect().bottomRight())
            assert dlg.rect().contains(top_left) and dlg.rect().contains(bottom_right), (b.text(), locale)
        assert dlg.scroll.horizontalScrollBar().maximum() == 0
        assert dlg.content.minimumSizeHint().width() <= dlg.scroll.viewport().width()
        if dlg.needs_scroll():
            assert dlg.scroll.height() < dlg._content_height()
        if locale == "ar":
            assert dlg.layoutDirection() == Qt.LayoutDirection.RightToLeft
            icon_x = dlg.icon_label.mapTo(dlg, dlg.icon_label.rect().topLeft()).x()
            text_x = dlg.status_view.mapTo(dlg, dlg.status_view.rect().topLeft()).x()
            assert icon_x > text_x, "RTL: the icon is on the right"
            assert dlg.command_view.layoutDirection() == Qt.LayoutDirection.LeftToRight
        dlg.close()
        dlg.deleteLater()
    finally:
        i18n.install_locale(qapp, "en", translators)


def test_large_screen_needs_no_scroll(qapp, monkeypatch):
    monkeypatch.setattr(HfAccessDialog, "_screen_available_rect", lambda self: QRect(0, 0, 1920, 2000))
    dlg = HfAccessDialog(True, initial=AccessResult(AccessState.NO_TOKEN), login_command=CMD)
    assert dlg.needs_scroll() is False
    dlg.deleteLater()


# ------------------------------------------------------------------ docs accuracy (spec test 16)

def test_about_text_licences_match_notice_md(make):
    notice = open(os.path.join(REPO_ROOT, "NOTICE.md"), encoding="utf-8").read()
    rows = {name: next(line for line in notice.splitlines() if line.startswith("|") and key in line)
            for name, key in (("pyannote", hf_access.DIARIZATION_REPO_ID), ("whisper", "faster-whisper-"),
                              ("qwen", "Qwen2.5-7B-Instruct-GGUF"), ("vikhr", "Vikhr-Qwen-2.5-1.5B"))}
    assert hf_access_dialog.PYANNOTE_LICENCE in rows["pyannote"]
    assert hf_access.MODEL_URL in rows["pyannote"], "attribution URL"
    assert hf_access_dialog.WHISPER_LICENCE in rows["whisper"]
    assert hf_access_dialog.SUMMARY_LICENCE in rows["qwen"] and hf_access_dialog.SUMMARY_LICENCE in rows["vikhr"]
    dlg = make()
    about = "\n".join(lbl.text() for lbl in dlg.about_labels)
    for licence in (hf_access_dialog.PYANNOTE_LICENCE, hf_access_dialog.WHISPER_LICENCE,
                    hf_access_dialog.SUMMARY_LICENCE):
        assert f"{licence} licence" in about
    assert "Scribby doesn't include or redistribute it." in about


def test_dialog_source_is_in_the_lupdate_list():
    import test_i18n
    assert "hf_access_dialog.py" in test_i18n.SOURCE_FILES
