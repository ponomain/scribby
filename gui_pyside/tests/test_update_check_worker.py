# coding: utf-8
"""conftest's autouse `_update_check_never_networks` makes every real update
request in the GUI suite fail fast instead of reaching GitHub. UpdateCheckWorker
itself runs in test_settings_updates_section.py."""
import update_check
from update_check import CheckResult, Outcome


def test_conftest_blocks_network(_update_check_never_networks):
    calls = _update_check_never_networks
    assert update_check.check_latest() == CheckResult(Outcome.FAILED, None)
    assert len(calls) == 1
