# coding: utf-8
"""Settings -> General -> Updates.

The block shows the installed version, a "Check for updates" button with a
result line, the newer version a check found (also after a restart, with no
request) plus a button that opens the fixed release page, and the weekly
start-up check switch. Offline mode and the switch mean zero requests.

Runs against the REAL store.load_settings()/save_settings() on a
settings.json in tmp_path (never the real %APPDATA%). No test reaches GitHub:
update_check.check_latest is replaced, and conftest's autouse
_update_check_never_networks makes any real request fail fast and records it.
venv_gui has no pytest-qt: a worker is waited for with QThread.wait(), then
processEvents() delivers its queued signals."""
import json
import threading
from datetime import datetime, timedelta, timezone

import pytest
from PySide6.QtCore import QUrl, QThread

import scribby_version
import settings_tab as settings_tab_module
import store
import update_check
from settings_tab import SettingsTab
from update_check import CheckResult, Outcome

_REAL_LOAD = store.load_settings
_REAL_SAVE = store.save_settings


@pytest.fixture
def real_store(monkeypatch, tmp_path, no_live_workers):
    """settings.json in tmp_path through the real load/save. Seeded so that
    construction starts no system scan."""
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


def _seed(path, **values):
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(values)
    path.write_text(json.dumps(data), encoding="utf-8")


def _on_disk(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def make_tab(qapp, real_store):
    tabs = []

    def make():
        tab = SettingsTab(lambda: "", dark=True)
        tabs.append(tab)
        return tab

    yield make
    for tab in tabs:
        _settle(tab, qapp)
        tab.deleteLater()


def _settle(tab, qapp):
    """Lets a started update check finish and its queued signals arrive."""
    worker = tab._update_worker
    if worker is not None:
        assert worker.wait(5000)
    for _ in range(10):
        qapp.processEvents()


@pytest.fixture
def fake_check(monkeypatch):
    """Replaces check_latest; `state["result"]` is what it answers, every
    call is counted, `state["gate"]` (if set) blocks it until released."""
    state = {"result": CheckResult(Outcome.CURRENT), "calls": 0, "gate": None}

    def fake_check_latest():
        state["calls"] += 1
        if state["gate"] is not None:
            state["gate"].wait(5)
        return state["result"]
    monkeypatch.setattr(update_check, "check_latest", fake_check_latest)
    return state


@pytest.fixture
def pinned_version(monkeypatch):
    """This build is 0.1.0, whatever scribby_version says today, so a stored
    "0.3.0" finding is always newer (newer_seen()'s default argument was
    bound at import: pin it too)."""
    monkeypatch.setattr(scribby_version, "__version__", "0.1.0")
    monkeypatch.setattr(update_check, "newer_seen",
                        lambda s, current="0.1.0", _real=update_check.newer_seen: _real(s, current))


def _shown(widget):
    return not widget.isHidden()


# ------------------------------------------------------------------ display

def test_block_shows_current_version(make_tab):
    tab = make_tab()
    assert scribby_version.__version__ in tab.update_version_label.text()


@pytest.mark.parametrize("result, latest_seen", [
    (CheckResult(Outcome.NEWER, "0.2.0"), "0.2.0"),
    (CheckResult(Outcome.CURRENT), ""),
    (CheckResult(Outcome.NO_RELEASES), ""),
    (CheckResult(Outcome.FAILED), "0.3.0"),
])
def test_manual_check_rows(pinned_version, make_tab, real_store, fake_check, qapp, result, latest_seen):
    _seed(real_store, update_latest_seen="0.3.0", update_next_check="")
    tab = make_tab()
    fake_check["result"] = result
    before = datetime.now(timezone.utc)

    assert tab.start_update_check() is True
    _settle(tab, qapp)

    text = tab.update_result_label.text()
    assert text.strip()
    assert _shown(tab.update_result_label)
    on_disk = _on_disk(real_store)
    assert on_disk["update_latest_seen"] == latest_seen
    if result.outcome is Outcome.NEWER:
        assert "0.2.0" in text
        assert _shown(tab.update_open_button)
    else:
        assert "0.2.0" not in text
    if result.outcome is Outcome.FAILED:
        # A failed manual check keeps the older finding and the due date.
        assert on_disk["update_next_check"] == ""
        assert _shown(tab.update_open_button)
    else:
        due = datetime.fromisoformat(on_disk["update_next_check"])
        assert due.utcoffset() == timedelta(0)
        assert before + timedelta(days=7) - timedelta(minutes=1) <= due <= before + timedelta(days=7, minutes=1)
    if result.outcome in (Outcome.CURRENT, Outcome.NO_RELEASES):
        assert not _shown(tab.update_open_button)
    assert tab.update_check_button.isEnabled()


def test_each_outcome_has_its_own_text(make_tab, fake_check, qapp):
    tab = make_tab()
    texts = set()
    for result in (CheckResult(Outcome.NEWER, "0.2.0"), CheckResult(Outcome.CURRENT),
                   CheckResult(Outcome.NO_RELEASES), CheckResult(Outcome.FAILED)):
        fake_check["result"] = result
        assert tab.start_update_check() is True
        _settle(tab, qapp)
        texts.add(tab.update_result_label.text())
    assert len(texts) == 4


@pytest.mark.parametrize("seen, shown", [
    ("0.2.0", True),
    ("0.1.0", False),
    ("9.9.9 <b>x</b>", False),
    ("v0.2.0", False),
])
def test_latest_seen_shown_after_restart_without_request(make_tab, real_store, _update_check_never_networks,
                                                         monkeypatch, seen, shown):
    monkeypatch.setattr(scribby_version, "__version__", "0.1.0")
    # newer_seen()'s default argument was bound at import: pin it too.
    monkeypatch.setattr(update_check, "newer_seen",
                        lambda s, current="0.1.0", _real=update_check.newer_seen: _real(s, current))
    _seed(real_store, update_latest_seen=seen)
    tab = make_tab()
    assert _shown(tab.update_open_button) is shown
    text = tab.update_result_label.text()
    assert "<b>" not in text and "9.9.9" not in text
    if shown:
        assert "0.2.0" in text
    else:
        assert not _shown(tab.update_result_label) or not text.strip()
    assert _update_check_never_networks == []


# ------------------------------------------------------------------ offline

def test_offline_disables_button_and_no_request(make_tab, real_store, fake_check, _update_check_never_networks):
    _seed(real_store, offline_mode=True)
    tab = make_tab()
    assert not tab.update_check_button.isEnabled()
    assert tab.update_check_caption.text().strip()
    assert tab.start_update_check() is False
    assert tab.start_update_check(auto=True) is False
    assert fake_check["calls"] == 0
    assert _update_check_never_networks == []

    tab.offline_switch.setChecked(False, emit=True)
    assert tab.update_check_button.isEnabled()


def test_offline_toggle_disables_button_live(make_tab, fake_check, qapp):
    tab = make_tab()
    fake_check["gate"] = threading.Event()
    fake_check["result"] = CheckResult(Outcome.CURRENT)
    assert tab.start_update_check() is True
    assert not tab.update_check_button.isEnabled()  # running

    tab.offline_switch.setChecked(True, emit=True)
    assert not tab.update_check_button.isEnabled()
    fake_check["gate"].set()
    _settle(tab, qapp)

    assert tab.update_result_label.text().strip()  # the result is still shown
    assert not tab.update_check_button.isEnabled()
    assert tab.start_update_check() is False
    assert fake_check["calls"] == 1


# ------------------------------------------------------------------ auto check

def test_auto_check_respects_switch_and_due_date(make_tab, real_store, fake_check, qapp):
    soon = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(timespec="seconds")
    for values in ({"update_check_auto": False},
                   {"offline_mode": True},
                   {"update_next_check": soon}):
        _seed(real_store, update_check_auto=True, offline_mode=False, update_next_check="")
        _seed(real_store, **values)
        tab = make_tab()
        assert tab.start_update_check(auto=True) is False, values
        assert fake_check["calls"] == 0, values

    _seed(real_store, update_check_auto=True, offline_mode=False, update_next_check="")
    tab = make_tab()
    assert tab.start_update_check(auto=True) is True
    _settle(tab, qapp)
    assert fake_check["calls"] == 1


def test_switch_writes_setting_at_once(make_tab, real_store):
    tab = make_tab()
    assert tab.update_auto_switch.isChecked() is True
    tab.update_auto_switch.setChecked(False, emit=True)
    assert _on_disk(real_store)["update_check_auto"] is False
    assert "update_check_auto" not in tab.collect()


def test_auto_failure_is_silent(make_tab, real_store, fake_check, qapp):
    tab = make_tab()
    fake_check["result"] = CheckResult(Outcome.FAILED)
    emitted = []
    tab.updateAvailable.connect(emitted.append)
    text_before = tab.update_result_label.text()
    hidden_before = tab.update_result_label.isHidden()
    before = datetime.now(timezone.utc)

    assert tab.start_update_check(auto=True) is True
    _settle(tab, qapp)

    assert emitted == []
    assert tab.update_result_label.text() == text_before
    assert tab.update_result_label.isHidden() == hidden_before
    due = datetime.fromisoformat(_on_disk(real_store)["update_next_check"])
    assert before + timedelta(days=1) - timedelta(minutes=1) <= due <= before + timedelta(days=1, minutes=1)


def test_auto_newer_emits_signal_once(make_tab, real_store, fake_check, qapp):
    tab = make_tab()
    fake_check["result"] = CheckResult(Outcome.NEWER, "0.2.0")
    emitted = []
    tab.updateAvailable.connect(emitted.append)

    assert tab.start_update_check(auto=True) is True
    _settle(tab, qapp)

    assert emitted == ["0.2.0"]
    assert _on_disk(real_store)["update_latest_seen"] == "0.2.0"
    assert _shown(tab.update_open_button)


def test_auto_check_shows_checking_while_it_runs(make_tab, fake_check, qapp):
    """Review 2026-12-12: the button is disabled during ANY check, so the
    start-up check explains it too, with the existing "Checking…" text."""
    tab = make_tab()
    fake_check["gate"] = threading.Event()
    fake_check["result"] = CheckResult(Outcome.FAILED)
    text_before = tab.update_result_label.text()
    hidden_before = tab.update_result_label.isHidden()
    try:
        assert tab.start_update_check(auto=True) is True
        assert not tab.update_check_button.isEnabled()
        assert tab.update_result_label.text() == tab.tr("Checking for updates…")
        assert _shown(tab.update_result_label)
    finally:
        fake_check["gate"].set()
    _settle(tab, qapp)
    # The failure stays silent: the line is what it was before the check.
    assert tab.update_result_label.text() == text_before
    assert tab.update_result_label.isHidden() == hidden_before
    assert tab.update_check_button.isEnabled()


def test_auto_failure_keeps_an_earlier_line(pinned_version, make_tab, real_store, fake_check, qapp):
    _seed(real_store, update_latest_seen="0.3.0")
    tab = make_tab()
    text_before = tab.update_result_label.text()
    assert "0.3.0" in text_before
    fake_check["result"] = CheckResult(Outcome.FAILED)
    assert tab.start_update_check(auto=True) is True
    _settle(tab, qapp)
    assert tab.update_result_label.text() == text_before
    assert _shown(tab.update_open_button)


def test_auto_newer_after_offline_switched_on_shows_no_bar(make_tab, real_store, fake_check, qapp):
    """Review 2026-12-12: Offline mode turned on while the start-up check
    ran -- no notice bar. The answer (already received) is still stored."""
    tab = make_tab()
    fake_check["gate"] = threading.Event()
    fake_check["result"] = CheckResult(Outcome.NEWER, "0.2.0")
    emitted = []
    tab.updateAvailable.connect(emitted.append)
    try:
        assert tab.start_update_check(auto=True) is True
        tab.offline_switch.setChecked(True, emit=True)
    finally:
        fake_check["gate"].set()
    _settle(tab, qapp)
    assert emitted == []
    assert _on_disk(real_store)["update_latest_seen"] == "0.2.0"
    assert "0.2.0" in tab.update_result_label.text()


def test_manual_newer_does_not_emit_signal(make_tab, fake_check, qapp):
    tab = make_tab()
    fake_check["result"] = CheckResult(Outcome.NEWER, "0.2.0")
    emitted = []
    tab.updateAvailable.connect(emitted.append)
    assert tab.start_update_check() is True
    _settle(tab, qapp)
    assert emitted == []


# ------------------------------------------------------------------ threads

def test_second_click_while_running_is_ignored(make_tab, fake_check, qapp):
    tab = make_tab()
    fake_check["gate"] = threading.Event()
    assert tab.start_update_check() is True
    assert tab.start_update_check() is False
    assert tab.start_update_check(auto=True) is False
    tab.update_check_button.click()
    fake_check["gate"].set()
    _settle(tab, qapp)
    assert fake_check["calls"] == 1
    assert tab._update_worker is None
    assert not any(isinstance(w, QThread) and w.isRunning() for w in tab._workers)


def test_update_worker_is_counted_as_running(qapp, real_store, fake_check):
    from main import MainWindow

    win = MainWindow()
    try:
        fake_check["gate"] = threading.Event()
        assert win.settings_tab.start_update_check() is True
        worker = win.settings_tab._update_worker
        assert worker in win._running_background_threads()
        fake_check["gate"].set()
        _settle(win.settings_tab, qapp)
        assert worker not in win._running_background_threads()
    finally:
        if fake_check["gate"] is not None:
            fake_check["gate"].set()
        _settle(win.settings_tab, qapp)
        win.close()
        win.deleteLater()


def test_close_while_update_check_runs_defers_until_it_finishes(qapp, real_store, fake_check):
    """Plan, review focus 2: closing the window mid-check must not destroy
    the running QThread -- the window hides, the close is deferred, and the
    app quits once the worker has finished."""
    import time
    from PySide6.QtGui import QCloseEvent
    from main import MainWindow

    win = MainWindow()
    quits = []
    win._quit_application = lambda: quits.append(1)
    fake_check["gate"] = threading.Event()
    try:
        assert win.settings_tab.start_update_check() is True
        worker = win.settings_tab._update_worker
        event = QCloseEvent()
        win.closeEvent(event)
        assert not event.isAccepted(), "must not exit while the update thread runs"
        assert win._deferred_close_timer is not None
        assert win.isHidden()
        assert quits == []

        fake_check["gate"].set()
        deadline = time.time() + 10
        while not quits and time.time() < deadline:
            qapp.processEvents()
            time.sleep(0.02)
        assert quits == [1], "the app must quit once the update thread has finished"
        assert not worker.isRunning()
    finally:
        fake_check["gate"].set()
        _settle(win.settings_tab, qapp)
        if win._deferred_close_timer is not None:
            win._deferred_close_timer.stop()
        win.deleteLater()


def test_window_construction_makes_no_request(qapp, real_store, _update_check_never_networks, fake_check):
    from main import MainWindow

    win = MainWindow()  # the check is due ("" next check) and switched on
    try:
        for _ in range(10):
            qapp.processEvents()
        assert _update_check_never_networks == []
        assert fake_check["calls"] == 0
        assert win.settings_tab._update_worker is None
    finally:
        win.close()
        win.deleteLater()


# ------------------------------------------------------------------ link, a11y

def test_open_release_page_uses_constant(make_tab, monkeypatch):
    opened = []

    class FakeServices:
        @staticmethod
        def openUrl(url):
            opened.append(url)
            return True

    monkeypatch.setattr(settings_tab_module, "QDesktopServices", FakeServices)
    tab = make_tab()
    tab.open_release_page()
    tab.update_open_button.click()
    assert opened == [QUrl(update_check.RELEASES_PAGE_URL)] * 2


def test_updates_section_a11y(make_tab):
    tab = make_tab()
    for widget in (tab.update_check_button, tab.update_open_button, tab.update_auto_switch):
        assert widget.accessibleName().strip(), widget


def test_block_retranslates_result(make_tab, fake_check, qapp, monkeypatch):
    """The result is kept as a CheckResult and re-rendered by
    retranslate_ui() (no stale text after a language switch)."""
    tab = make_tab()
    fake_check["result"] = CheckResult(Outcome.NEWER, "0.2.0")
    assert tab.start_update_check() is True
    _settle(tab, qapp)
    monkeypatch.setattr(SettingsTab, "tr", lambda self, text, *a: "XX " + text)
    tab.retranslate_ui()
    assert tab.update_result_label.text().startswith("XX ")
    assert "0.2.0" in tab.update_result_label.text()


def test_failed_check_names_the_earlier_finding(pinned_version, make_tab, real_store, fake_check, qapp):
    """UX review (task 5): after a failed check the kept "Open release page"
    link must not stand next to the failure alone -- the line also says which
    version it is about."""
    _seed(real_store, update_latest_seen="0.3.0")
    tab = make_tab()
    fake_check["result"] = CheckResult(Outcome.FAILED)
    assert tab.start_update_check() is True
    _settle(tab, qapp)
    failed, found = tab.update_result_label.text().split("\n")
    assert failed == tab._update_result_text(CheckResult(Outcome.FAILED))
    assert "0.3.0" in found
    assert _shown(tab.update_open_button)


def test_installed_version_line_does_not_wrap(make_tab):
    tab = make_tab()
    assert not tab.update_version_label.wordWrap()
