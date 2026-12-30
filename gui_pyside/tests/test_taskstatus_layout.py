# coding: utf-8
"""TaskTab first-run status line, busy bar and setup action (UX/RTL review
of 2026-11-25, findings L5-L7; design first-run-token-flow-design.md §4-§5).

Regressions pinned here:
- L5: the status line middle-elided long messages: at the default 932 px
  window the ru «Batch paused: speaker identification isn't set up...» read
  «определение гов…настроено», dropping the negation. It now word-wraps
  (WrappingStatusLabel): <= 2 lines at the default width -- inside the
  Start button's row height, so nothing moves -- and <= 3 at the window's
  minimum width, never elided, in all 9 locales.
- L6: the Start-time access check showed no busy indicator. The page's
  IndeterminateProgressBar replaces the idle bar while it runs and is gone
  after every exit path.
- L7: after a failed gate (invalid token etc.) «Fix it, then press Start»
  offered no control; «Set up speaker identification…» only existed for
  NO_TOKEN."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontMetricsF
from PySide6.QtWidgets import QLabel, QMessageBox

import i18n
from hf_access import AccessResult, AccessState
from hf_access_dialog import HfAccessDialog
from task_tab import ElidingLabel, QueuedFile, WrappingStatusLabel
from test_hf_access_gate import (  # noqa: F401 -- fixtures are used by name
    NOT_STARTED, FakeCheckWorker, FakeTranscribeWorker, _audio, _ready, dialogs, fakes, uncached,
)

LOCALES = list(i18n.SUPPORTED_UI_LOCALE_CODES)
DEFAULT_WIDTH = 932
FIRST_RUN_MESSAGES = (
    "Batch paused: speaker identification isn't set up. Fix it, then press Start.",
    "Check cancelled. Nothing was started.",
    "Checking access to the speaker model…",
    "Not started: speaker identification isn't ready.",
)
FAILED_STATES = (AccessState.INVALID_TOKEN, AccessState.NEEDS_ACCEPT,
                 AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN)


def _settle(qapp):
    for _ in range(3):
        qapp.processEvents()


def _squash(text):
    return "".join(text.split())


# ------------------------------------------------------------------ L5

@pytest.mark.parametrize("locale", LOCALES)
def test_first_run_messages_wrap_and_are_never_elided(main_window, qapp, platform_fonts, locale):
    win, tt = main_window, main_window.task_tab
    translators = i18n.install_locale(qapp, locale)
    try:
        win.settings_tab.retranslate_ui()
        tt.retranslate_ui()
        win.show()
        for width, max_lines in ((DEFAULT_WIDTH, 2), (0, WrappingStatusLabel.MAX_LINES)):
            win.resize(width or win.minimumWidth(), 800)
            _settle(qapp)
            min_before = win.minimumWidth()
            for source in FIRST_RUN_MESSAGES:
                text = tt.tr(source)
                lbl = tt.status_label
                lbl.setText(text)
                _settle(qapp)
                shown = QLabel.text(lbl)
                where = (locale, win.width(), source[:20])
                assert _squash(shown) == _squash(text), (where, "elided", shown)
                lines = shown.split("\n")
                assert len(lines) <= max_lines, (where, lines)
                assert all(lbl.fontMetrics().horizontalAdvance(ln) <= lbl.contentsRect().width() for ln in lines), where
                assert lbl.sizeHint().height() <= lbl.height(), (where, "clipped vertically")
                assert lbl.toolTip() == text and lbl.accessibleName() == text and lbl.text() == text
                assert win.minimumWidth() == min_before, (where, "the status line raised the window minimum")
                if width == DEFAULT_WIDTH:
                    assert lbl.height() <= tt.run_btn.height(), (where, "wrapping grew the action row")
    finally:
        i18n.install_locale(qapp, "en", translators)


@pytest.mark.parametrize("label_class", [ElidingLabel, WrappingStatusLabel])
def test_label_at_its_size_hint_shows_the_whole_text_on_one_line(qapp, label_class):
    text = "Ready to start"
    lbl = label_class()
    # Offscreen glyphs are whole pixels wide; the spacing adds the fraction
    # that a scaled display gives.
    font = lbl.font()
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.02)
    lbl.setFont(font)
    advance = QFontMetricsF(lbl.font()).horizontalAdvance(text)
    assert 0 < advance % 1 < 0.5, "precondition: rounding the width would cut it"
    lbl.setText(text)
    lbl.resize(lbl.sizeHint())
    lbl.show()
    _settle(qapp)
    assert QLabel.text(lbl) == text


def test_status_label_is_plain_text(main_window):
    assert main_window.task_tab.status_label.textFormat() is Qt.TextFormat.PlainText


# ------------------------------------------------------------------ L6

def _busy(tt):
    return tt.check_busy_bar.isVisibleTo(tt) and not tt.progress_bar.isVisibleTo(tt)


def _idle(tt):
    # The progress bar itself is only on the page once a run has started.
    return (not tt.check_busy_bar.isVisibleTo(tt) and tt.progress_bar.isVisibleTo(tt) == (tt._worker is not None)
            and not tt.check_busy_bar.isStarted())


def _start_check(tt, tmp_path, monkeypatch):
    _ready(tt, tmp_path, monkeypatch)
    assert _idle(tt)
    tt._on_run_clicked()
    assert _busy(tt) and tt.check_busy_bar.isStarted()
    return FakeCheckWorker.instances[-1]


@pytest.mark.parametrize("state", (AccessState.VERIFIED,) + FAILED_STATES)
def test_busy_bar_during_check_gone_after_result(main_window, tmp_path, monkeypatch, dialogs, uncached, state):
    tt = main_window.task_tab
    check = _start_check(tt, tmp_path, monkeypatch)
    assert tt.check_busy_bar.accessibleName() == "Checking access to the speaker model…"
    check.finish(AccessResult(state, source="env", http_status=500))
    assert _idle(tt)


def test_busy_bar_gone_after_stop(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    _start_check(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()  # Stop
    assert _idle(tt) and tt.status_label.text() == "Check cancelled. Nothing was started."


def test_busy_bar_gone_after_window_close(main_window, tmp_path, monkeypatch, dialogs, uncached, qapp):
    tt = main_window.task_tab
    _start_check(tt, tmp_path, monkeypatch)
    main_window.show()
    main_window.close()
    _settle(qapp)
    assert tt._access_check_worker is None
    assert not tt._start_check_busy and not tt.check_busy_bar.isStarted()


def test_dialog_check_does_not_show_the_page_busy_bar(main_window):
    tt = main_window.task_tab
    tt._dialog_start_check(lambda r: None, token="hf_pastedToken1234", save=False)
    assert _idle(tt)
    tt._cancel_access_check()


# ------------------------------------------------------------------ L7

def _setup_reachable(tt):
    link = tt.hf_setup_link
    return (link.isVisibleTo(tt) and tt.warning_frame.isVisibleTo(tt)
            and link.focusPolicy() & Qt.FocusPolicy.TabFocus)


def _pause_batch_on(tt, tmp_path, monkeypatch, state):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    sc = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(_audio(tmp_path, "a.wav"), sc), QueuedFile(_audio(tmp_path, "b.wav"), sc)]
    tt._maybe_advance_queue()
    FakeCheckWorker.instances[-1].finish(AccessResult(state, source="env", http_status=500))


@pytest.mark.parametrize("state", FAILED_STATES)
def test_setup_action_after_a_batch_pause(main_window, tmp_path, monkeypatch, dialogs, uncached, state):
    tt = main_window.task_tab
    assert not tt.hf_setup_link.isVisibleTo(tt), "precondition: a token is found"
    _pause_batch_on(tt, tmp_path, monkeypatch, state)
    assert tt.status_label.text().startswith("Batch paused")
    assert _setup_reachable(tt)
    assert tt.hf_setup_link.accessibleName() == "Set up speaker identification…"
    tt._revalidate()  # any settings change re-renders the banner: still there
    assert _setup_reachable(tt)
    tt.hf_setup_link.click()
    assert len(dialogs.opened) == 1 and dialogs.opened[0]._gate is False


@pytest.mark.parametrize("state", FAILED_STATES)
def test_setup_action_after_a_closed_gate_dialog(main_window, tmp_path, monkeypatch, dialogs, uncached, state):
    tt = main_window.task_tab
    check = _start_check(tt, tmp_path, monkeypatch)
    check.finish(AccessResult(state, source="env", http_status=500))
    assert len(dialogs.opened) == 1  # closed: Rejected
    assert tt.status_label.text() == NOT_STARTED
    assert _setup_reachable(tt)
    tt._refresh_status_idle()  # any later idle refresh (e.g. a settings change) keeps it
    assert tt.status_label.text() == NOT_STARTED


def _fail_access(route, tt, tmp_path, monkeypatch, state):
    """A failed access check, from a closed Start gate dialog or a batch pause."""
    if route == "gate":
        _start_check(tt, tmp_path, monkeypatch).finish(AccessResult(state, source="env", http_status=500))
        assert tt.status_label.text() == NOT_STARTED
    else:
        _pause_batch_on(tt, tmp_path, monkeypatch, state)
        assert tt.status_label.text().startswith("Batch paused")
    assert _setup_reachable(tt)


@pytest.mark.parametrize("route, state", [("gate", AccessState.NEEDS_ACCEPT), ("batch", AccessState.INVALID_TOKEN)])
def test_setup_action_hidden_once_speakers_no_longer_need_a_token(main_window, tmp_path, monkeypatch, dialogs,
                                                                   uncached, route, state):
    tt = main_window.task_tab
    _fail_access(route, tt, tmp_path, monkeypatch, state)
    tt.speakers_control.set_state("exact", 1)
    tt._on_speakers_changed()
    assert tt._hf_gate_failure is None
    assert not tt.hf_setup_link.isVisibleTo(tt)
    assert not tt.warning_frame.isVisibleTo(tt) or tt.warning_label.text()
    if route == "gate":
        assert tt.status_label.text() == "Ready to start"


def test_setup_action_hidden_once_the_gate_passes(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    check = _start_check(tt, tmp_path, monkeypatch)
    check.finish(AccessResult(AccessState.INVALID_TOKEN, source="env", http_status=401))
    assert _setup_reachable(tt)
    tt._on_run_clicked()
    FakeCheckWorker.instances[-1].finish(AccessResult(AccessState.VERIFIED, source="env"))
    assert len(FakeTranscribeWorker.instances) == 1
    assert not tt.hf_setup_link.isVisibleTo(tt)


@pytest.mark.parametrize("route, state", [("gate", AccessState.INVALID_TOKEN), ("batch", AccessState.NEEDS_ACCEPT)])
def test_setup_action_hidden_after_setup_dialog_verifies(main_window, tmp_path, monkeypatch, dialogs, uncached,
                                                         route, state):
    tt = main_window.task_tab
    _fail_access(route, tt, tmp_path, monkeypatch, state)

    def verify_in_dialog(dlg):
        tt._hf_verified_fp = FakeCheckWorker.instances[-1].checked_fingerprint
        return int(dialogs.answers.pop(0)) if dialogs.answers else 0

    monkeypatch.setattr(HfAccessDialog, "exec", verify_in_dialog)
    tt.hf_setup_link.click()
    assert tt._hf_gate_failure is None
    assert not tt.hf_setup_link.isVisibleTo(tt)
    if route == "gate":
        assert tt.status_label.text() == "Ready to start"
