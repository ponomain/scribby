# coding: utf-8
"""UpdateCheckWorker (workers.py): runs update_check.check_latest() off the
UI thread and emits its CheckResult once. conftest's autouse
`_update_check_never_networks` makes every real request in the GUI suite
fail fast instead of reaching GitHub."""
import update_check
from update_check import CheckResult, Outcome
from workers import UpdateCheckWorker


def test_worker_emits_result_once(qapp, monkeypatch):
    # pytest-qt is not installed in venv_gui: a real thread, wait(), then
    # processEvents() to deliver the queued cross-thread signal.
    calls = []

    def fake_check_latest():
        calls.append(1)
        return CheckResult(Outcome.NEWER, "0.2.0")
    monkeypatch.setattr(update_check, "check_latest", fake_check_latest)

    worker = UpdateCheckWorker(auto=True)
    assert worker.auto is True
    received = []
    worker.result_ready.connect(received.append)
    worker.start()
    assert worker.wait(5000)
    for _ in range(5):
        qapp.processEvents()

    assert calls == [1]
    assert received == [CheckResult(Outcome.NEWER, "0.2.0")]
    worker.deleteLater()


def test_worker_auto_flag_is_kept():
    worker = UpdateCheckWorker(auto=False)
    assert worker.auto is False
    worker.deleteLater()


def test_conftest_blocks_network(_update_check_never_networks):
    calls = _update_check_never_networks
    assert update_check.check_latest() == CheckResult(Outcome.FAILED, None)
    assert len(calls) == 1
