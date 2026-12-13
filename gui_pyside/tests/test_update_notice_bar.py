# coding: utf-8
"""The update notice bar at the top of the main window and the start-up
update check.

SettingsTab.updateAvailable (emitted only by the automatic check) shows a
non-blocking bar above the page: "Scribby X.Y.Z is available", "Open release
page" (the fixed RELEASES_PAGE_URL) and "Close". Closing it writes nothing;
the bar never appears from a stored finding at start-up (it comes back with
the next automatic check). main() -- not MainWindow() -- starts that check,
so constructing a window in a test makes no request.

No test reaches GitHub: conftest's autouse _update_check_never_networks."""
import ast
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from PySide6.QtCore import QTranslator, QUrl
from PySide6.QtWidgets import QApplication, QWidget

import settings_tab as settings_tab_module
import store
import update_check

_REAL_LOAD = store.load_settings
_REAL_SAVE = store.save_settings
MAIN_PY = Path(__file__).resolve().parent.parent / "main.py"


@pytest.fixture
def real_store(monkeypatch, tmp_path, no_live_workers):
    from conftest import FAKE_SYSTEM

    settings_dir = tmp_path / "appdata" / "Scribby"
    settings_dir.mkdir(parents=True)
    path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    monkeypatch.setattr(store, "load_settings", lambda: _REAL_LOAD())
    monkeypatch.setattr(store, "save_settings", lambda s: _REAL_SAVE(s))
    path.write_text(json.dumps({"first_run_done": True, "system": dict(FAKE_SYSTEM)}), encoding="utf-8")
    return path


@pytest.fixture
def window(qapp, real_store):
    from main import MainWindow

    windows = []

    def make():
        win = MainWindow()
        windows.append(win)
        return win

    yield make
    for win in windows:
        win._on_ui_language_changed("en")  # don't leak an installed locale into later tests
        win.close()
        win.deleteLater()


def _settle(qapp):
    for _ in range(5):
        qapp.processEvents()


def test_bar_hidden_by_default_and_shown_on_signal(window, qapp):
    win = window()
    assert win.update_bar.isHidden()
    win.settings_tab.updateAvailable.emit("0.2.0")
    assert not win.update_bar.isHidden()
    assert "0.2.0" in win.update_bar.text_label.text()


def test_bar_ignores_a_value_that_is_not_a_version(window):
    win = window()
    win.update_bar.show_version("9.9.9 <b>x</b>")
    assert win.update_bar.isHidden()
    assert "<b>" not in win.update_bar.text_label.text()


def test_bar_close_hides_and_persists_nothing(window, real_store, qapp):
    win = window()
    before = real_store.read_bytes()
    win.settings_tab.updateAvailable.emit("0.2.0")
    win.update_bar.close_button.click()
    _settle(qapp)
    assert win.update_bar.isHidden()
    assert real_store.read_bytes() == before


def test_bar_not_shown_at_start_from_latest_seen(window, real_store, _update_check_never_networks):
    data = json.loads(real_store.read_text(encoding="utf-8"))
    data["update_latest_seen"] = "0.2.0"
    data["update_next_check"] = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(timespec="seconds")
    real_store.write_text(json.dumps(data), encoding="utf-8")
    win = window()
    assert win.update_bar.isHidden()
    assert _update_check_never_networks == []


def test_bar_open_button_opens_constant_url(window, monkeypatch):
    opened = []

    class FakeServices:
        @staticmethod
        def openUrl(url):
            opened.append(url)
            return True

    monkeypatch.setattr(settings_tab_module, "QDesktopServices", FakeServices)
    win = window()
    win.settings_tab.updateAvailable.emit("0.2.0")
    win.update_bar.open_button.click()
    assert opened == [QUrl(update_check.RELEASES_PAGE_URL)]


def test_bar_does_not_take_focus(window, qapp):
    from PySide6.QtCore import Qt

    win = window()
    win.show()
    win.activateWindow()
    _settle(qapp)
    # A real focus owner first: with focusWidget() None before and after,
    # the "focus did not move" check below would pass vacuously.
    target = next(w for w in win.task_tab.findChildren(QWidget)
                  if w.isVisible() and w.isEnabled() and w.focusPolicy() & Qt.FocusPolicy.TabFocus
                  and not win.update_bar.isAncestorOf(w))
    target.setFocus(Qt.FocusReason.OtherFocusReason)
    _settle(qapp)
    focus_before = QApplication.focusWidget()
    active_before = QApplication.activeWindow()
    assert focus_before is target
    assert active_before is win

    win.update_bar.show_version("0.2.0")
    _settle(qapp)

    assert QApplication.focusWidget() is target
    assert QApplication.activeWindow() is active_before
    assert not win.update_bar.isAncestorOf(QApplication.focusWidget())


def test_bar_buttons_are_named_focus_ring_buttons(window):
    from widgets import FocusRingButton

    win = window()
    win.update_bar.show_version("0.2.0")
    for button in (win.update_bar.open_button, win.update_bar.close_button):
        assert isinstance(button, FocusRingButton)
        assert button.accessibleName().strip()
    assert win.update_bar.text_label.wordWrap()


def test_bar_announces_itself_to_screen_readers_without_focus(window, qapp, monkeypatch):
    """Proposed after the task-5 UX check: the bar carries its message as its
    accessible name and sends an Alert event when shown, so a screen reader
    learns it appeared -- without the bar taking keyboard focus."""
    import main as main_module
    from PySide6.QtGui import QAccessible

    sent = []
    monkeypatch.setattr(main_module.QAccessible, "updateAccessibility",
                        lambda event: sent.append((event.type(), event.object())))
    win = window()
    win.show()
    win.task_tab.setFocus()
    _settle(qapp)
    focus_before = QApplication.focusWidget()

    win.update_bar.show_version("0.2.0")
    _settle(qapp)

    bar = win.update_bar
    assert bar.accessibleName() == bar.text_label.text()
    assert "0.2.0" in bar.accessibleName()
    assert (QAccessible.Event.Alert, bar) in sent
    assert QApplication.focusWidget() is focus_before

    # A value that is not a version neither shows the bar nor alerts.
    sent.clear()
    bar.hide()
    bar.show_version("not a version")
    assert not [e for e in sent if e[0] == QAccessible.Event.Alert]


def test_bar_accessible_name_follows_language(window, monkeypatch):
    from main import UpdateNoticeBar

    win = window()
    win.update_bar.show_version("0.2.0")
    monkeypatch.setattr(UpdateNoticeBar, "tr", lambda self, text, *a: "XX " + text)
    win._on_ui_language_changed("ru")
    assert win.update_bar.accessibleName().startswith("XX ")
    assert win.update_bar.accessibleName() == win.update_bar.text_label.text()


class _LengtheningTranslator(QTranslator):
    def translate(self, context, source, disambiguation=None, n=-1):
        return "XXXXXXXXXXXXXXXXXXXXXXXX " + source

    def isEmpty(self):
        return False


@pytest.mark.parametrize("locale", ["de", "hi", "long"])
def test_notice_bar_does_not_widen_window(window, qapp, locale):
    win = window()
    win.show()
    translator = None
    if locale == "long":
        translator = _LengtheningTranslator()
        qapp.installTranslator(translator)
        win.settings_tab.retranslate_ui()
        win.task_tab.retranslate_ui()
        win.update_bar.retranslate_ui()
    else:
        win._on_ui_language_changed(locale)
    try:
        _settle(qapp)
        without_bar = win.minimumSizeHint().width()
        win.update_bar.show_version("0.2.0")
        _settle(qapp)
        assert not win.update_bar.isHidden()
        assert win.minimumSizeHint().width() <= without_bar, (win.minimumSizeHint().width(), without_bar)
        # The bar's own minimum fits inside the page's.
        assert win.update_bar.minimumSizeHint().width() <= win.page_scroll.minimumSizeHint().width()
    finally:
        if translator is not None:
            qapp.removeTranslator(translator)


def test_bar_retranslates(window, qapp, monkeypatch):
    from main import UpdateNoticeBar

    win = window()
    win.settings_tab.updateAvailable.emit("0.2.0")
    before = win.update_bar.text_label.text()
    monkeypatch.setattr(UpdateNoticeBar, "tr", lambda self, text, *a: "XX " + text)
    win._on_ui_language_changed("ru")
    after = win.update_bar.text_label.text()
    assert after != before
    assert after.startswith("XX ")
    assert "0.2.0" in after
    assert win.update_bar.open_button.text().startswith("XX ")


def test_bar_accent_stripe_is_on_the_text_side(window, qapp):
    """UX review (task 5): QSS sides are physical, so the accent stripe moves
    to the right in an RTL locale (ar) and back."""
    win = window()
    assert "border-left: 3px" in win.update_bar.styleSheet()
    win._on_ui_language_changed("ar")
    _settle(qapp)
    assert "border-right: 3px" in win.update_bar.styleSheet()
    win._on_ui_language_changed("en")
    _settle(qapp)
    assert "border-left: 3px" in win.update_bar.styleSheet()


def test_bar_follows_the_theme(window):
    win = window()
    win.settings_tab.updateAvailable.emit("0.2.0")
    dark_style = win.update_bar.styleSheet()
    win._on_theme_toggled(not win.dark)
    assert win.update_bar.styleSheet() != dark_style


def _function(tree, name, cls=None):
    nodes = tree.body
    if cls is not None:
        nodes = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls).body
    return next(n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == name)


def _is_auto_check_call(node):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "start_update_check"
            and any(k.arg == "auto" and isinstance(k.value, ast.Constant) and k.value.value is True
                    for k in node.keywords))


def test_main_starts_auto_check_after_window():
    tree = ast.parse(MAIN_PY.read_text(encoding="utf-8"))
    main_fn = _function(tree, "main")
    auto_calls = [n for n in ast.walk(main_fn) if _is_auto_check_call(n)]
    assert len(auto_calls) == 1
    window_lines = [n.lineno for n in ast.walk(main_fn)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "MainWindow"]
    assert window_lines and auto_calls[0].lineno > max(window_lines)
    place_lines = [n.lineno for n in ast.walk(main_fn)
                   if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "place_on_screen"]
    assert len(place_lines) == 2 and auto_calls[0].lineno > max(place_lines)

    init_fn = _function(tree, "__init__", cls="MainWindow")
    assert not [n for n in ast.walk(init_fn)
                if isinstance(n, ast.Attribute) and n.attr == "start_update_check"]
