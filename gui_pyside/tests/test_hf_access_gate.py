# coding: utf-8
"""TaskTab's side of the first-run token flow: the Start gate (NO_TOKEN opens
the setup dialog instead of «Run anyway?»), the Start-time access check
(user decision D1), the batch pause, the Live finalisation gate, the
«Transcribe without speaker labels» one-run Exact = 1 override (D3), session
memory, and "no network from construction/revalidation/banner/dialog".

TranscribeWorker and HfAccessCheckWorker are faked at task_tab's module
level; HfAccessDialog.exec() is patched per test (conftest's default:
Rejected). Nothing here reaches the network."""
import os

import pytest
from PySide6.QtWidgets import QDialog, QMessageBox

import hf_access
import hf_token
import live_capture
import task_tab
from conftest import FAKE_HF_TOKEN
from hf_access import AccessResult, AccessState
from hf_access_dialog import HfAccessDialog
from task_tab import QueuedFile


class _Signal:
    def __init__(self):
        self.slots = []

    def connect(self, slot):
        self.slots.append(slot)

    def emit(self, *a):
        for s in list(self.slots):
            s(*a)


class FakeTranscribeWorker:
    instances = []

    def __init__(self, args, parent=None, offline=False):
        self.args = args
        self.line_received = _Signal()
        self.finished_with_code = _Signal()
        self.finished = _Signal()
        FakeTranscribeWorker.instances.append(self)

    def start(self):
        pass

    def isRunning(self):
        return False

    def isFinished(self):
        return True

    def wait(self, *a):
        return True

    def stop(self):
        pass


class FakeCheckWorker:
    instances = []

    def __init__(self, *, offline, token=None, save=False, parent=None):
        self.offline, self.token, self.save = offline, token, save
        self.result_ready = _Signal()
        self.save_rollback_failed = _Signal()
        self.finished = _Signal()
        self.started = False
        self.stopped = False
        self.checked_fingerprint = hf_access.token_fingerprint(token or hf_token.resolve_hf_token()[0])
        FakeCheckWorker.instances.append(self)

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def isRunning(self):
        return False

    def isFinished(self):
        return True

    def wait(self, *a):
        return True

    def finish(self, result):
        self.result_ready.emit(result)
        self.finished.emit()


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    FakeTranscribeWorker.instances = []
    FakeCheckWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)
    monkeypatch.setattr(task_tab, "HfAccessCheckWorker", FakeCheckWorker)


@pytest.fixture
def dialogs(monkeypatch):
    """Records every HfAccessDialog that would open and answers with the
    codes in `dialogs.answers` (default Rejected)."""
    class Rec:
        opened = []
        answers = []

    def fake_exec(self):
        Rec.opened.append(self)
        return Rec.answers.pop(0) if Rec.answers else int(QDialog.DialogCode.Rejected)

    monkeypatch.setattr(HfAccessDialog, "exec", fake_exec)
    return Rec


def _audio(tmp_path, name="clip.wav"):
    p = tmp_path / name
    p.write_bytes(b"RIFF")
    return str(p)


def _ready(tt, tmp_path, monkeypatch, mode=("auto", 2)):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt.speakers_control.set_state(*mode)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    tt._on_file_chosen(_audio(tmp_path))


GPU_WARNING = "⛔ GPU is selected, but no working CUDA was detected (test)."


def _plant_gpu_warning(monkeypatch, tt):
    """A critical warning that survives every _revalidate() (the dialog
    re-validates after it closes)."""
    original = task_tab.TaskTab._revalidate

    def revalidate(self):
        original(self)
        self._hw_warnings.append(GPU_WARNING)

    monkeypatch.setattr(task_tab.TaskTab, "_revalidate", revalidate)
    tt._revalidate()


def _no_token(monkeypatch, tt):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt._revalidate()


# ------------------------------------------------------------------ Tier 1 gate (spec test 6)

def test_start_without_token_opens_the_dialog_and_starts_nothing(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    _no_token(monkeypatch, tt)
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: asked.append(a[2]) or QMessageBox.StandardButton.Yes)
    tt._on_run_clicked()
    assert len(dialogs.opened) == 1
    dlg = dialogs.opened[0]
    assert dlg._gate and dlg.access_result().state is AccessState.NO_TOKEN
    assert FakeTranscribeWorker.instances == [] and FakeCheckWorker.instances == []
    assert asked == [], "the «Run anyway?» box is not shown for the token"
    assert tt._token_warning in tt.hw_warnings
    assert tt.hf_setup_link.isVisibleTo(tt)


def test_token_line_is_not_in_the_run_anyway_box(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    _no_token(monkeypatch, tt)
    gpu = GPU_WARNING
    _plant_gpu_warning(monkeypatch, tt)
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: asked.append(a[2]) or QMessageBox.StandardButton.No)
    dialogs.answers = [int(QDialog.DialogCode.Accepted)]
    tt._on_run_clicked()
    assert len(asked) == 1 and gpu in asked[0] and tt._token_warning not in asked[0]


@pytest.mark.parametrize("how", ["exact_one", "offline"])
def test_exact_one_or_offline_opens_nothing(main_window, tmp_path, monkeypatch, dialogs, how):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch, mode=("exact", 1) if how == "exact_one" else ("auto", 2))
    _no_token(monkeypatch, tt)
    if how == "offline":
        monkeypatch.setattr(tt.settings_tab, "offline_mode", lambda: True)
    tt._on_run_clicked()
    assert dialogs.opened == [] and FakeCheckWorker.instances == []
    assert len(FakeTranscribeWorker.instances) == 1


def test_banner_link_opens_the_setup_mode(main_window, monkeypatch, dialogs):
    tt = main_window.task_tab
    _no_token(monkeypatch, tt)
    tt.hf_setup_link.click()
    assert len(dialogs.opened) == 1 and not dialogs.opened[0]._gate
    assert FakeTranscribeWorker.instances == []


def test_banner_link_hidden_with_a_token(main_window):
    tt = main_window.task_tab
    tt._revalidate()
    assert tt._token_warning is None and not tt.hf_setup_link.isVisibleTo(tt)


# ------------------------------------------------------------------ D3: one-run Exact = 1

def test_no_speakers_button_runs_once_with_exact_one_and_keeps_the_setting(main_window, tmp_path, monkeypatch,
                                                                           dialogs, no_live_workers):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch, mode=("exact", 3))
    _no_token(monkeypatch, tt)
    dialogs.answers = [HfAccessDialog.RESULT_NO_SPEAKERS]
    tt._on_run_clicked()
    (run,) = FakeTranscribeWorker.instances
    i = run.args.index("--speakers")
    assert run.args[i:i + 2] == ["--speakers", "1"]
    assert (tt.speakers_control.mode(), tt.speakers_control.value()) == ("exact", 3)
    assert no_live_workers.get("speakers") == "3", "the saved Speakers setting is unchanged"
    assert tt._single_speaker_once is False
    assert tt._run_diarized is False

    # The next run is back to the saved setting (and gated again).
    tt._worker = None
    dialogs.answers = [int(QDialog.DialogCode.Accepted)]
    tt._on_run_clicked()
    assert FakeTranscribeWorker.instances[-1].args[i:i + 2] == ["--speakers", "3"]


def test_override_never_leaks_into_a_declined_start(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    _no_token(monkeypatch, tt)
    _plant_gpu_warning(monkeypatch, tt)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    dialogs.answers = [HfAccessDialog.RESULT_NO_SPEAKERS]
    tt._on_run_clicked()
    assert FakeTranscribeWorker.instances == []
    assert tt._single_speaker_once is False
    assert "--speakers" not in tt._speaker_args()


def test_speaker_args_override_only_while_set(main_window):
    tt = main_window.task_tab
    tt.speakers_control.set_state("range", 2)
    assert tt._speaker_args() == ["--min-speakers", "2", "--max-speakers", "4"]
    tt._single_speaker_once = True
    try:
        assert tt._speaker_args() == ["--speakers", "1"]
    finally:
        tt._single_speaker_once = False


def test_try_anyway_and_accepted_start_the_run(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    _no_token(monkeypatch, tt)
    for code in (HfAccessDialog.RESULT_TRY_ANYWAY, int(QDialog.DialogCode.Accepted)):
        tt._worker = None
        dialogs.answers = [code]
        tt._on_run_clicked()
    assert len(FakeTranscribeWorker.instances) == 2
    assert all("--speakers" not in w.args for w in FakeTranscribeWorker.instances)


# ------------------------------------------------------------------ Tier 3: the Start-time check (spec test 7)

@pytest.fixture
def uncached(monkeypatch):
    monkeypatch.setattr(hf_access, "pipeline_cached", lambda: False)


def test_unchecked_token_checks_on_start_with_stop_shown(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    (check,) = FakeCheckWorker.instances
    assert check.started and check.token is None and check.offline is False
    assert FakeTranscribeWorker.instances == []
    assert tt._is_busy() and tt.run_btn.text() == "❚❚  Stop"
    assert tt.status_label.text() == "Checking access to the speaker model…"
    check.finish(AccessResult(AccessState.VERIFIED, source="env"))
    assert len(FakeTranscribeWorker.instances) == 1 and dialogs.opened == []
    assert tt._hf_verified_fp == hf_access.token_fingerprint(FAKE_HF_TOKEN)
    assert tt._access_check_worker is None


def test_verified_this_session_skips_the_request(main_window, tmp_path, monkeypatch, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._hf_verified_fp = hf_access.token_fingerprint(FAKE_HF_TOKEN)
    tt._on_run_clicked()
    assert FakeCheckWorker.instances == [] and len(FakeTranscribeWorker.instances) == 1


def test_a_different_token_is_checked_again(main_window, tmp_path, monkeypatch, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._hf_verified_fp = hf_access.token_fingerprint("hf_someOtherToken123")
    tt._on_run_clicked()
    assert len(FakeCheckWorker.instances) == 1


@pytest.mark.parametrize("state", [AccessState.NEEDS_ACCEPT, AccessState.INVALID_TOKEN,
                                   AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN])
def test_failed_check_opens_the_dialog_in_that_state(main_window, tmp_path, monkeypatch, dialogs, uncached, state):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(state, source="env", http_status=500))
    assert len(dialogs.opened) == 1 and dialogs.opened[0].access_result().state is state
    assert FakeTranscribeWorker.instances == []
    assert not tt._is_busy()


def test_failed_check_closed_dialog_leaves_no_checking_status(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    assert tt.status_label.text() == "Checking access to the speaker model…"
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.INVALID_TOKEN, source="env", http_status=401))
    assert len(dialogs.opened) == 1  # closed: Rejected
    assert tt.status_label.text() == NOT_STARTED
    assert FakeTranscribeWorker.instances == []


NOT_STARTED = "Not started: speaker identification isn't ready."


@pytest.mark.parametrize("state", [AccessState.NEEDS_ACCEPT, AccessState.INVALID_TOKEN,
                                   AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN])
def test_failed_check_closed_dialog_says_not_started(main_window, tmp_path, monkeypatch, dialogs, uncached, state):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(state, source="env", http_status=500))
    assert tt.status_label.text() == NOT_STARTED
    tt._refresh_status_idle()  # any later idle refresh (e.g. a settings change) keeps it
    assert tt.status_label.text() == NOT_STARTED


def test_no_token_closed_dialog_says_not_started(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    _no_token(monkeypatch, tt)
    tt._on_run_clicked()
    assert len(dialogs.opened) == 1 and FakeTranscribeWorker.instances == []
    assert tt.status_label.text() == NOT_STARTED


def test_failed_rerun_after_done_does_not_say_done(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    monkeypatch.setattr(tt, "_log_done", True)
    monkeypatch.setattr(tt, "_run_snapshot", type("S", (), {"audio_path": tt.audio_path})())
    tt._refresh_status_idle()
    assert tt.status_label.text() == "Done"
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.INVALID_TOKEN, source="env", http_status=401))
    assert tt.status_label.text() == NOT_STARTED


def test_not_started_clears_when_speakers_no_longer_need_a_token(main_window, tmp_path, monkeypatch, dialogs,
                                                                 uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.NEEDS_ACCEPT, source="env", http_status=403))
    assert tt.status_label.text() == NOT_STARTED
    tt.speakers_control.set_state("exact", 1)
    tt._on_speakers_changed()
    assert tt._hf_gate_failure is None
    assert tt.status_label.text() == "Ready to start"


def test_not_started_clears_when_the_setup_dialog_verifies(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.INVALID_TOKEN, source="env", http_status=401))
    assert tt.status_label.text() == NOT_STARTED

    def verify_in_dialog(dlg):
        tt._hf_verified_fp = hf_access.token_fingerprint(FAKE_HF_TOKEN)
        return int(QDialog.DialogCode.Rejected)

    monkeypatch.setattr(HfAccessDialog, "exec", verify_in_dialog)
    tt.hf_setup_link.click()
    assert tt._hf_gate_failure is None
    assert tt.status_label.text() == "Ready to start"


def test_gate_verified_dialog_closed_reads_ready(main_window, tmp_path, monkeypatch, dialogs, uncached):
    """Verified inside the gate dialog, then closed without Start: the
    failure is cleared, so the ordinary idle line."""
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)

    def verify_in_dialog(dlg):
        tt._hf_verified_fp = hf_access.token_fingerprint(FAKE_HF_TOKEN)
        return int(QDialog.DialogCode.Rejected)

    monkeypatch.setattr(HfAccessDialog, "exec", verify_in_dialog)
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.INVALID_TOKEN, source="env", http_status=401))
    assert tt._hf_gate_failure is None and FakeTranscribeWorker.instances == []
    assert tt.status_label.text() == "Ready to start"


def test_cached_pipeline_skips_the_check_entirely(main_window, tmp_path, monkeypatch, _hf_access_never_networks):
    tt = main_window.task_tab  # conftest: pipeline_cached() -> True
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    assert FakeCheckWorker.instances == [] and len(FakeTranscribeWorker.instances) == 1
    assert _hf_access_never_networks["auth_check"] == 0


def test_stop_cancels_the_check_and_returns_to_idle(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    check = FakeCheckWorker.instances[0]
    tt._on_run_clicked()  # the button reads Stop now
    assert check.stopped and tt._access_check_worker is None and not tt._is_busy()
    assert tt.run_btn.text() == "▶  Start"
    assert tt.status_label.text() == "Check cancelled. Nothing was started."
    check.finish(AccessResult(AccessState.VERIFIED))  # a late result is discarded
    assert FakeTranscribeWorker.instances == [] and dialogs.opened == []


def test_failed_diarizing_run_forgets_the_verification(main_window, tmp_path, monkeypatch, uncached):
    tt = main_window.task_tab
    _ready(tt, tmp_path, monkeypatch)
    tt._on_run_clicked()
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.VERIFIED, source="env"))
    assert tt._hf_verified_fp is not None
    tt._on_finished(1)
    assert tt._hf_verified_fp is None


def test_dialog_check_goes_through_tasktab_and_is_cancelled_on_close(main_window, monkeypatch):
    tt = main_window.task_tab
    got = []
    tt._dialog_start_check(got.append, token="hf_pastedToken1234", save=True)
    (check,) = FakeCheckWorker.instances
    assert (check.token, check.save) == ("hf_pastedToken1234", True)
    assert tt._is_busy()
    tt._cancel_access_check()
    assert check.stopped and not tt._is_busy()
    check.finish(AccessResult(AccessState.VERIFIED))
    assert got == []


def test_offline_never_starts_a_check(main_window, monkeypatch):
    tt = main_window.task_tab
    monkeypatch.setattr(tt.settings_tab, "offline_mode", lambda: True)
    got = []
    tt._start_access_check(got.append)
    assert FakeCheckWorker.instances == [] and got[0].state is AccessState.UNREACHABLE


def test_main_window_tracks_the_check_thread(main_window):
    import inspect
    import main
    src = inspect.getsource(main.MainWindow._running_background_threads)
    assert "_access_check_worker" in src
    assert "_cancel_access_check" in inspect.getsource(main.MainWindow.closeEvent)


# ------------------------------------------------------------------ batch (spec test 8)

def test_auto_advance_pauses_the_batch_without_a_modal(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    first, second = _audio(tmp_path, "first.wav"), _audio(tmp_path, "second.wav")
    sc = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(first, sc), QueuedFile(second, sc)]
    tt._batch_active = True
    _no_token(monkeypatch, tt)
    tt._maybe_advance_queue()
    assert dialogs.opened == [], "no modal in an unattended batch"
    assert FakeTranscribeWorker.instances == []
    assert [q.path for q in tt._batch_queue] == [second], "the rest stays queued"
    assert tt.audio_path == first
    assert tt._active_run_settings is None, "no staged snapshot leaks"
    assert tt.status_label.text() == ("Batch paused: speaker identification isn't set up. "
                                      "Fix it, then press Start.")


def test_auto_advance_failed_check_pauses_too(main_window, tmp_path, monkeypatch, dialogs, uncached):
    tt = main_window.task_tab
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    first, second = _audio(tmp_path, "first.wav"), _audio(tmp_path, "second.wav")
    sc = dict(tt.settings_tab.collect())
    tt._batch_queue = [QueuedFile(first, sc), QueuedFile(second, sc)]
    tt._maybe_advance_queue()
    assert tt._active_run_settings is not None, "staged while the check runs"
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.INVALID_TOKEN, source="env"))
    assert dialogs.opened == [] and FakeTranscribeWorker.instances == []
    assert tt._active_run_settings is None and [q.path for q in tt._batch_queue] == [second]


def test_auto_advance_with_access_runs_each_file_with_its_snapshot(main_window, tmp_path, monkeypatch, uncached):
    tt = main_window.task_tab
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    tt.output_dir_edit.setText(str(tmp_path / "out"))
    only = _audio(tmp_path, "only.wav")
    sc = dict(tt.settings_tab.collect())
    sc["translate"] = True
    tt._batch_queue = [QueuedFile(only, sc)]
    tt._maybe_advance_queue()
    FakeCheckWorker.instances[0].finish(AccessResult(AccessState.VERIFIED, source="env"))
    (run,) = FakeTranscribeWorker.instances
    assert "--task" in run.args and run.args[run.args.index("--task") + 1] == "translate"
    assert tt._active_run_settings is None


# ------------------------------------------------------------------ Live finalisation (spec test 9)

def test_live_finalisation_without_token_keeps_the_wav(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "LIVE_RECORDINGS_TEMP_DIR", str(tmp_path))
    wav = tmp_path / "live_recording_2026-11-24_10-00-00.wav"
    wav.write_bytes(b"RIFF")
    tt.speakers_control.set_state("auto", 2)
    _no_token(monkeypatch, tt)
    tt._on_live_session_finished(str(wav))
    assert FakeTranscribeWorker.instances == [] and FakeCheckWorker.instances == []
    assert wav.exists()
    (dlg,) = dialogs.opened
    hours = live_capture.LIVE_FAILED_RETENTION_HOURS
    assert dlg._gate and dlg._live_hours == hours
    assert f"kept for {hours} hour" in dlg.status_view.toPlainText()
    assert tt.audio_path == str(wav)


def test_live_finalisation_no_speakers_runs_exact_one(main_window, tmp_path, monkeypatch, dialogs):
    tt = main_window.task_tab
    wav = tmp_path / "live_recording_2026-11-24_10-00-01.wav"
    wav.write_bytes(b"RIFF")
    tt.speakers_control.set_state("auto", 2)
    _no_token(monkeypatch, tt)
    dialogs.answers = [HfAccessDialog.RESULT_NO_SPEAKERS]
    tt._on_live_session_finished(str(wav))
    (run,) = FakeTranscribeWorker.instances
    assert run.args[run.args.index("--speakers"):][:2] == ["--speakers", "1"]
    assert tt.speakers_control.mode() == "auto"


@pytest.mark.parametrize("answer", [int(QDialog.DialogCode.Accepted), HfAccessDialog.RESULT_TRY_ANYWAY])
def test_live_finalisation_verified_or_try_anyway_starts_the_run(main_window, tmp_path, monkeypatch, dialogs, answer):
    tt = main_window.task_tab
    wav = tmp_path / "live_recording_2026-11-24_10-00-03.wav"
    wav.write_bytes(b"RIFF")
    tt.speakers_control.set_state("auto", 2)
    _no_token(monkeypatch, tt)
    dialogs.answers = [answer]
    tt._on_live_session_finished(str(wav))
    (run,) = FakeTranscribeWorker.instances
    pairs = list(zip(run.args, run.args[1:]))
    assert ("--speakers", "1") not in pairs, "a normal diarizing run, not the D3 override"


def test_live_finalisation_with_token_never_checks_the_network(main_window, tmp_path, monkeypatch, uncached):
    tt = main_window.task_tab
    wav = tmp_path / "live_recording_2026-11-24_10-00-02.wav"
    wav.write_bytes(b"RIFF")
    tt._on_live_session_finished(str(wav))
    assert FakeCheckWorker.instances == [] and len(FakeTranscribeWorker.instances) == 1


# ------------------------------------------------------------------ no network without a user action (spec test 10)

def test_no_network_from_construction_revalidation_banner_or_dialog(qapp, no_live_workers, monkeypatch,
                                                                     _hf_access_never_networks):
    lookups = []
    monkeypatch.setattr(hf_token, "get_hf_token_for_request", lambda: lookups.append(1))
    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "HfApi", lambda *a, **k: pytest.fail("HfApi constructed"))
    monkeypatch.delenv("HF_TOKEN", raising=False)
    from main import MainWindow
    win = MainWindow()
    try:
        tt = win.task_tab
        tt._revalidate()
        tt._render_warning_banner()
        tt.retranslate_ui()
        dlg = HfAccessDialog(True, initial=hf_access.local_state(False, False), login_command="")
        dlg.retranslate_ui()
        dlg.deleteLater()
        assert lookups == []
        assert _hf_access_never_networks == {"auth_check": 0, "login": 0}
        assert FakeCheckWorker.instances == []
    finally:
        win.close()
        win.deleteLater()


def test_no_check_worker_in_revalidate_source():
    import inspect
    src = inspect.getsource(task_tab.TaskTab._revalidate)
    assert "check_remote" not in src and "_start_access_check" not in src
    assert "get_hf_token_for_request" not in src
