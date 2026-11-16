# coding: utf-8
"""Ported from gui_pyside/logic_check.py -- the one part of the old ad-hoc
scripts that does real, live subprocess calls (system_scan.py and
security_check.py, both run under venv312's python via
gui_pyside/workers.py) with timeouts up to 240s. Per the migration
follow-ups plan (gui-migration-followups-plan.md, item 1), this stays out of
the fast default run: marked @pytest.mark.slow, excluded by pytest.ini's
`addopts = -m "not slow"`.

This is closer to a documented manual/integration case than a unit test --
it depends on venv312 existing and being importable (CUDA/torch stack), and
on system_scan.py/security_check.py actually working on the machine running
it. Run explicitly with:

    cd gui_pyside
    ..\\venv_gui\\Scripts\\python.exe -m pytest -m slow tests/test_live_subprocess_checks.py -v
"""
import time

import pytest
from PySide6.QtCore import QEventLoop, QTimer


def pump(app, seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


@pytest.fixture
def isolated_real_store(tmp_path, monkeypatch):
    """Real store.load_settings()/save_settings() logic, but pointed at a
    tmp_path settings.json instead of the real %APPDATA%/Scribby/
    settings.json -- this test still does everything else "for real"
    (subprocess calls, QThreads), it just shouldn't overwrite the user's
    actual persisted settings as a side effect of running the test suite.
    """
    import store

    settings_dir = tmp_path / "Scribby"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_dir / "settings.json"))


@pytest.mark.slow
def test_system_scan_real_round_trip(qapp, isolated_real_store):
    from settings_tab import SettingsTab

    tab = SettingsTab(lambda: None, dark=True)

    # Fresh tmp settings.json -> no first_run_done/system yet -> constructor
    # already kicked off a real SystemScanWorker. Wait for it.
    deadline = time.time() + 60
    while tab._workers and time.time() < deadline:
        pump(qapp, 0.5)
    assert not tab._workers, "system scan worker did not finish within 60s"
    assert tab.system is not None

    tab.deleteLater()


@pytest.mark.slow
def test_security_check_real_round_trip(qapp, isolated_real_store):
    """"Security & updates" was split out of SettingsTab into its own
    SecurityTab (see security_tab.py's docstring) -- this is the same
    real-subprocess round trip test_system_scan_real_round_trip above
    exercises for SettingsTab's system scan, ported to SecurityTab's
    security check."""
    from security_tab import SecurityTab

    tab = SecurityTab(lambda: None, dark=True)

    # Fresh tmp settings.json -> no security_last_check yet -> constructor
    # already kicked off a real SecurityCheckWorker. Wait for it.
    deadline = time.time() + 120
    while tab._workers and time.time() < deadline:
        pump(qapp, 0.5)
    assert not tab._workers, "security check worker did not finish within 120s"

    result = tab.settings.get("security_result")
    assert result is not None
    assert "findings" in result

    tab.deleteLater()
