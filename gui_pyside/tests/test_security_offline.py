# coding: utf-8
"""The Security tab's "Offline mode" switch (settings key `security_offline`).

Contract: ONE persisted switch for the whole security check. When on, every
security_check.py run the GUI starts -- manual "Check now", the 24 h
auto-check, the re-scan after a fix, the re-scan the flip itself triggers --
gets `--offline`, and when off the command line is exactly what it always was.
Old settings files (no key) and results cached by older builds (no "offline"
key) keep working, and an offline result never renders as "All clear".

Uses the real store.load_settings()/save_settings() against a tmp_path file
(same technique as test_persist_no_clobber.py) and a fake SecurityCheckWorker,
so no subprocess is started.
"""
import json
import os
import time

import pytest

import security_tab
import store
import workers
from security_tab import SecurityTab


@pytest.fixture
def settings_path(tmp_path, monkeypatch):
    settings_dir = tmp_path / "Scribby"
    path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(path))
    return path


def _write_settings(path, **overrides):
    """A settings.json that is "fresh" (recent security check) unless overridden,
    so constructing SecurityTab starts no check on its own."""
    settings = dict(store.DEFAULT_SETTINGS)
    settings.update({
        "first_run_done": True,
        "security_last_check": time.time(),
        "security_result": {"findings": [], "outdated_count": 0},
    })
    settings.update(overrides)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f)


class _Signal:
    def __init__(self):
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        for slot in list(self._slots):
            slot(*args)


class FakeWorker:
    """Stands in for workers.SecurityCheckWorker: records how it was started."""

    instances = []

    def __init__(self, output_dir, offline=False, parent=None):
        self.output_dir = output_dir
        self.offline = bool(offline)
        self.done = _Signal()
        self.finished = _Signal()  # QThread.finished
        self.started = False
        FakeWorker.instances.append(self)

    def start(self):
        self.started = True


@pytest.fixture
def fake_worker(monkeypatch):
    FakeWorker.instances = []
    monkeypatch.setattr(security_tab, "SecurityCheckWorker", FakeWorker)
    return FakeWorker


def _saved(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ store

def test_offline_default_is_false_and_missing_file_loads_it(settings_path):
    assert store.DEFAULT_SETTINGS["security_offline"] is False
    assert store.load_settings()["security_offline"] is False


def test_old_settings_file_without_the_key_still_loads(settings_path):
    os.makedirs(os.path.dirname(settings_path), exist_ok=True)
    with open(settings_path, "w", encoding="utf-8") as f:
        json.dump({"model": "small", "theme": "light", "security_last_check": 123.0,
                   "security_result": {"findings": []}}, f)

    loaded = store.load_settings()

    assert loaded["security_offline"] is False
    assert loaded["model"] == "small" and loaded["theme"] == "light"
    assert loaded["security_result"] == {"findings": []}


@pytest.mark.parametrize("junk", ["yes", 1, 0, None, [], {}])
def test_non_bool_offline_value_falls_back_to_false(settings_path, junk):
    _write_settings(settings_path, security_offline=junk)
    assert store.load_settings()["security_offline"] is False


def test_true_round_trips_through_the_store(settings_path):
    _write_settings(settings_path, security_offline=True)
    assert store.load_settings()["security_offline"] is True


# ------------------------------------------------------------------ command line

def test_args_have_no_offline_flag_when_off():
    args = workers.build_security_check_args("C:\\out", offline=False)
    assert args == [workers.PYTHON_EXE, workers.SECURITY_SCRIPT, "--", "C:\\out"]
    assert "--offline" not in workers.build_security_check_args("C:\\out")


def test_args_have_the_offline_flag_when_on_and_keep_the_output_dir_positional():
    # The folder stays the only positional, after `--` (C1, see
    # test_argv_injection.py); the flag goes before the separator.
    args = workers.build_security_check_args("C:\\out", offline=True)
    assert args == [workers.PYTHON_EXE, workers.SECURITY_SCRIPT, "--offline", "--", "C:\\out"]


@pytest.mark.parametrize("offline", [True, False])
def test_worker_run_passes_the_flag_to_the_subprocess_call(monkeypatch, offline):
    captured = {}

    def fake_run_json_script(args, timeout):
        captured["args"] = list(args)
        return {"findings": []}

    monkeypatch.setattr(workers, "_run_json_script", fake_run_json_script)
    worker = workers.SecurityCheckWorker("C:\\out", offline=offline)
    results = []
    worker.done.connect(results.append)

    worker.run()  # synchronously, no thread

    assert ("--offline" in captured["args"]) is offline
    assert results == [{"findings": []}]


# ------------------------------------------------------------------ the tab

def test_switch_reflects_the_saved_setting(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_offline=True)
    on = SecurityTab(lambda: "", dark=True)
    assert on.offline_switch.isChecked() is True
    on.deleteLater()

    _write_settings(settings_path, security_offline=False)
    off = SecurityTab(lambda: "", dark=True)
    assert off.offline_switch.isChecked() is False
    off.deleteLater()


def test_switch_has_a_help_tooltip_that_states_it_is_not_a_full_check(qapp, settings_path, fake_worker):
    _write_settings(settings_path)
    tab = SecurityTab(lambda: "", dark=True)

    tip = tab.offline_help.toolTip()
    assert "no network requests" in tip and "NOT a full security check" in tip
    tab.deleteLater()


def test_toggle_persists_and_restarts_the_check_in_the_new_mode(qapp, settings_path, fake_worker):
    _write_settings(settings_path, output_dir="C:\\keep-me")
    tab = SecurityTab(lambda: "C:\\out", dark=True)
    assert fake_worker.instances == []  # fresh settings: nothing auto-started

    tab.offline_switch.setChecked(True, emit=True)

    assert _saved(settings_path)["security_offline"] is True
    assert _saved(settings_path)["output_dir"] == "C:\\keep-me", "must not clobber other components' keys"
    (worker,) = fake_worker.instances
    assert worker.offline is True and worker.started and worker.output_dir == "C:\\out"

    tab.offline_switch.setChecked(False, emit=True)

    assert _saved(settings_path)["security_offline"] is False
    assert fake_worker.instances[-1].offline is False
    tab.deleteLater()


def test_a_new_tab_instance_sees_the_persisted_switch(qapp, settings_path, fake_worker):
    _write_settings(settings_path)
    tab = SecurityTab(lambda: "", dark=True)
    tab.offline_switch.setChecked(True, emit=True)
    tab.deleteLater()

    again = SecurityTab(lambda: "", dark=True)

    assert again.offline_switch.isChecked() is True
    again.deleteLater()


def test_auto_check_after_24h_respects_the_offline_setting(qapp, settings_path, fake_worker):
    stale = time.time() - security_tab.SECURITY_CHECK_INTERVAL_SEC - 60
    _write_settings(settings_path, security_offline=True, security_last_check=stale)

    tab = SecurityTab(lambda: "", dark=True)

    (worker,) = fake_worker.instances
    assert worker.offline is True and worker.started
    tab.deleteLater()


def test_auto_check_with_the_default_setting_is_online(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_last_check=None)  # never checked

    tab = SecurityTab(lambda: "", dark=True)

    (worker,) = fake_worker.instances
    assert worker.offline is False
    tab.deleteLater()


def test_manual_check_now_uses_the_current_setting(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_offline=True)
    tab = SecurityTab(lambda: "", dark=True)

    tab.hdr_security.link.click()

    (worker,) = fake_worker.instances
    assert worker.offline is True
    tab.deleteLater()


def test_a_result_from_before_the_flip_is_dropped(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_last_check=None, security_result=None)
    tab = SecurityTab(lambda: "", dark=True)
    (online_worker,) = fake_worker.instances  # auto-started, online
    tab.offline_switch.setChecked(True, emit=True)  # user flips it while that one runs
    offline_worker = fake_worker.instances[-1]
    assert offline_worker.offline is True

    online_worker.done.emit({"findings": [], "outdated_count": 0, "offline": False})
    assert store.load_settings()["security_result"] is None, "stale online result must not be saved"

    offline_worker.done.emit({"findings": [], "outdated_count": 0, "offline": True})
    assert store.load_settings()["security_result"]["offline"] is True
    tab.deleteLater()


# ------------------------------------------------------------------ rendering

def _summary(tab):
    return tab.hdr_security.extra.text()


def test_old_cached_result_without_the_offline_key_renders_as_before(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_result={
        "findings": [{"id": "currency_reminder", "severity": "info", "title": "t", "explanation": "e"}],
        "outdated_count": 0})

    tab = SecurityTab(lambda: "", dark=True)  # must not raise

    assert "All clear" in _summary(tab)
    tab.deleteLater()


def test_offline_result_never_reads_as_all_clear(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_offline=True, security_result={
        "offline": True, "outdated_count": 0,
        "findings": [{"id": "pip_audit_skipped_offline:venv312", "severity": "info",
                      "title": "Vulnerability check skipped", "explanation": "Skipped: offline mode.",
                      "venv": "venv312"}]})

    tab = SecurityTab(lambda: "", dark=True)

    assert "All clear" not in _summary(tab)
    assert "Offline" in _summary(tab)
    tab.deleteLater()


def test_offline_result_with_real_findings_still_shows_the_counts(qapp, settings_path, fake_worker):
    _write_settings(settings_path, security_offline=True, security_result={
        "offline": True, "outdated_count": 0,
        "findings": [{"id": "malicious:lightning", "severity": "critical", "title": "bad",
                      "explanation": "e"}]})

    tab = SecurityTab(lambda: "", dark=True)

    assert "All clear" not in _summary(tab)
    assert "1 finding" in _summary(tab) and "critical" in _summary(tab)
    tab.deleteLater()
