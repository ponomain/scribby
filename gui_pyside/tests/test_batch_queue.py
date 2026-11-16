# coding: utf-8
"""Tests for feature-roadmap.md Phase A #6 (batch queue) -- the last item in
Phase A.

Covers:
- DropZone's multi-file filtering + `filesDropped(list)` signal
  (task_tab.DropZone.dropEvent) -- valid files kept, invalid ones filtered,
  a mixed drop still flashes the existing error style without dropping the
  valid files.
- TaskTab's queue bookkeeping (_on_files_chosen/_browse_audio/
  _remove_from_queue/_clear_batch_queue): first arrival becomes the current
  file only when nothing is staged yet, every other arrival (idle-with-a-
  file-already-picked, or mid-run) is appended to the queue instead.
- The auto-advance gate (_maybe_advance_queue, called from _on_finished and
  all three _on_summary_* terminal handlers) -- only advances once BOTH
  transcription and summarization (if enabled) have reached a terminal
  state; all four terminal summarization outcomes (disabled/ok/error/
  cancelled) must allow it.
- Stop clears the remaining queue and does not auto-advance.
- The queue-visibility card is hidden for the 0/1-file case and shown once
  2+ files are involved.
- qa-adversarial-findings-2026-09-14.md finding #5, fixed: each queued file
  freezes a Settings snapshot at the moment it joins the queue
  (_on_files_chosen -> QueuedFile), and _maybe_advance_queue() feeds that
  snapshot into _build_args() instead of letting it re-read
  self.settings_tab.collect() live when the file actually starts -- a
  toggle changed after a file was queued no longer changes that file's
  engine args, while a file queued AFTER the toggle change still picks up
  the new value (per-file-at-enqueue, not per-batch-at-launch).

TranscribeWorker/SummarizeWorker are both faked at the task_tab.py
module-level names, the same granularity test_summarize_pipeline_gating.py
already established for SummarizeWorker alone -- a real batch run needs a
live subprocess and a live llama.cpp model load this suite doesn't want to
spin up. _on_finished()/_on_summary_finished_ok()/_on_summary_finished_error()/
_on_summary_cancelled() are the real code paths that decide whether/when to
advance, so driving them directly (the same convention test_result_panel.py
and test_summarize_pipeline_gating.py already use) exercises the exact same
logic a live run would, without any timing non-determinism.
"""
import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QFileDialog

import task_tab
import theme as th
from task_tab import DropZone, QueuedFile

FAKE_ROWS = [{"time": "00:00:01", "speaker_idx": 0, "text": "hello"}]


# ---------------------------------------------------------------- fakes

class _NullSignal:
    """A connect() that does nothing -- these fakes never actually emit
    their signals in these tests, only wire them up the same way the real
    _on_run_clicked()/_start_summarization() do."""

    def connect(self, _slot):
        pass


class FakeTranscribeWorker:
    """Stand-in for workers.TranscribeWorker -- records construction/start
    without spinning up a real subprocess. One level up the pipeline from
    test_summarize_pipeline_gating.py's FakeSummarizeWorker, same role.
    Needs isRunning() (unlike that class's original) because the
    `main_window` fixture's own teardown (`win.close()`) dispatches a real
    closeEvent() that calls it on whatever is left in `tt._worker`."""

    instances = []

    def __init__(self, args, parent=None):
        self.args = args
        self.started = False
        self.stopped = False
        self.line_received = _NullSignal()
        self.finished_with_code = _NullSignal()
        self.finished = _NullSignal()  # QThread.finished
        FakeTranscribeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started

    def stop(self):
        self.stopped = True


class FakeSummarizeWorker:
    """Same shape as test_summarize_pipeline_gating.py's own copy -- kept as
    a local duplicate rather than imported from that test module, matching
    this suite's existing convention of each test file owning its fakes."""

    instances = []

    def __init__(self, rows, model_key, output_path, system, parent=None, **kwargs):
        self.rows = rows
        self.model_key = model_key
        self.output_path = output_path
        self.system = system
        self.kwargs = kwargs
        self.started = False
        self.stopped = False
        self.progress = _NullSignal()
        self.finished_ok = _NullSignal()
        self.finished_error = _NullSignal()
        self.cancelled = _NullSignal()
        self.finished = _NullSignal()  # QThread.finished
        FakeSummarizeWorker.instances.append(self)

    def start(self):
        self.started = True

    def isRunning(self):
        return self.started

    def stop(self):
        self.stopped = True


@pytest.fixture(autouse=True)
def fake_workers(monkeypatch):
    FakeTranscribeWorker.instances = []
    FakeSummarizeWorker.instances = []
    monkeypatch.setattr(task_tab, "TranscribeWorker", FakeTranscribeWorker)
    monkeypatch.setattr(task_tab, "SummarizeWorker", FakeSummarizeWorker)
    return FakeTranscribeWorker, FakeSummarizeWorker


# ---------------------------------------------------------------- helpers

def _make_audio(tmp_path, name):
    p = tmp_path / name
    p.write_bytes(b"")
    return str(p)


def _set_generate_summary(tt, enabled):
    tt.settings_tab.summary_switch.setChecked(enabled)


def _prep_finished_run(tt, monkeypatch, rows=FAKE_ROWS):
    """Same convention as test_summarize_pipeline_gating.py's own helper:
    _start_time=None (skips elapsed-time math) and parse_srt_transcript()
    mocked so _on_finished() gets rows without touching the filesystem
    (there's no real _result.json/.srt for these synthetic audio paths)."""
    tt._start_time = None
    monkeypatch.setattr(task_tab, "parse_srt_transcript", lambda path: rows)


def _queue_paths(tt):
    """Plain list of paths from tt._batch_queue -- since finding #5's fix
    (qa-adversarial-findings-2026-09-14.md), each entry is a QueuedFile
    (path + the Settings snapshot captured when it was queued), not a bare
    path string; most assertions in this file only care about ordering/
    membership, not the attached snapshot."""
    return [item.path for item in tt._batch_queue]


def _drop_event(paths):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
    ev = QDropEvent(
        QPointF(10, 10), Qt.DropAction.CopyAction, mime,
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
    )
    # PySide6 gotcha, reproduced empirically (an unguarded version of this
    # helper made dropEvent()'s own e.mimeData().urls() call blow up with
    # "'QObject' object has no attribute 'urls'", and under pytest's normal
    # traceback formatting that corruption escalated to a native access
    # violation instead of a clean Python exception): QDropEvent does not
    # take ownership of the QMimeData it's constructed with, so the local
    # `mime` above gets garbage-collected as soon as this function returns,
    # leaving the event holding a dangling pointer. Stashing it as a plain
    # Python attribute on the event keeps a live reference for as long as
    # the event itself is referenced by the caller.
    ev._mime_data_keepalive = mime
    return ev


# ---------------------------------------------------------------- DropZone: multi-file filtering

def _real_files(tmp_path, *names):
    """Creates empty real files and returns their paths in the form
    QUrl.toLocalFile() hands back to DropZone.dropEvent() (forward slashes):
    dropEvent() rejects paths that are not existing regular files."""
    out = []
    for name in names:
        f = tmp_path / name
        f.write_bytes(b"")
        out.append(f.as_posix())
    return out


def test_dropzone_emits_only_valid_files_from_a_mixed_drop(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(lambda paths: received.append(paths))
    one, notes, two = _real_files(tmp_path, "one.wav", "notes.txt", "two.mp3")

    zone.dropEvent(_drop_event([one, notes, two]))

    assert received == [[one, two]]
    assert zone._error_active is True, "the rejected file should still flash the error style"


def test_dropzone_all_valid_drop_does_not_flash_error(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(lambda paths: received.append(paths))
    one, two = _real_files(tmp_path, "one.wav", "two.mp3")

    zone.dropEvent(_drop_event([one, two]))

    assert received == [[one, two]]
    assert zone._error_active is False


def test_dropzone_all_invalid_drop_emits_nothing(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(lambda paths: received.append(paths))
    (notes,) = _real_files(tmp_path, "notes.txt")

    zone.dropEvent(_drop_event([notes]))

    assert received == []
    assert zone._error_active is True


# ---------------------------------------------------------------- TaskTab: queueing

def test_multi_file_drop_first_becomes_active_rest_queued(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2, f3 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav"))

    tt._on_files_chosen([f1, f2, f3])

    assert tt.audio_path == f1
    assert _queue_paths(tt) == [f2, f3]
    assert tt.queue_card.isVisibleTo(tt) is True


def test_multi_file_browse_selection_same_behavior(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([f1, f2], "Audio"))

    tt._browse_audio()

    assert tt.audio_path == f1
    assert _queue_paths(tt) == [f2]


def test_browse_dialog_cancelled_returns_empty_list_and_changes_nothing(main_window, monkeypatch):
    tt = main_window.task_tab
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([], ""))

    tt._browse_audio()

    assert tt.audio_path is None
    assert tt._batch_queue == []


def test_single_file_drop_leaves_queue_empty_and_card_hidden(main_window, tmp_path):
    tt = main_window.task_tab
    f1 = _make_audio(tmp_path, "a.wav")

    tt._on_files_chosen([f1])

    assert tt.audio_path == f1
    assert tt._batch_queue == []
    assert tt.queue_card.isVisibleTo(tt) is False


def test_files_arriving_while_running_are_appended_not_replacing_current(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    tt._on_file_chosen(f1)
    tt._worker = object()  # any truthy stand-in for a running QThread

    tt._on_files_chosen([f2])

    assert tt.audio_path == f1
    assert _queue_paths(tt) == [f2]
    tt._worker = None  # avoid leaking a fake "running" worker past the test


def test_files_arriving_while_idle_with_a_file_already_picked_are_appended(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    tt._on_file_chosen(f1)

    tt._on_files_chosen([f2])

    assert tt.audio_path == f1
    assert _queue_paths(tt) == [f2]


# ---------------------------------------------------------------- remove-from-queue

def test_remove_from_queue_before_start_does_not_affect_current_file(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2, f3 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav"))
    tt._on_files_chosen([f1, f2, f3])

    tt._remove_from_queue(f2)

    assert tt.audio_path == f1
    assert _queue_paths(tt) == [f3]
    assert tt.queue_card.isVisibleTo(tt) is True


def test_removing_the_only_queued_item_hides_the_queue_card(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    tt._on_files_chosen([f1, f2])

    tt._remove_from_queue(f2)

    assert tt._batch_queue == []
    assert tt.queue_card.isVisibleTo(tt) is False


def test_remove_from_queue_with_unqueued_path_is_a_no_op(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    tt._on_files_chosen([f1, f2])

    tt._remove_from_queue("C:/never/queued.wav")

    assert _queue_paths(tt) == [f2]


# ---------------------------------------------------------------- Stop clears the queue

def test_stop_clears_queue_and_does_not_auto_advance(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    f1, f2, f3 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav"))
    tt._on_files_chosen([f1, f2, f3])
    fake_worker = FakeTranscribeWorker([])
    tt._worker = fake_worker

    tt._on_run_clicked()  # Stop path, since self._worker is not None

    assert fake_worker.stopped is True
    assert tt._batch_queue == [], "Stop must drop every not-yet-started queued file"

    # The terminated worker's finished_with_code still arrives after Stop --
    # must not advance into a file that no longer exists in the (now empty)
    # queue.
    _prep_finished_run(tt, monkeypatch)
    FakeTranscribeWorker.instances = []
    tt._on_finished(-1)

    assert tt.audio_path == f1, "the current file must not change after a Stop"
    assert FakeTranscribeWorker.instances == [], "no next file should start after Stop"


def test_stop_during_summarization_also_clears_the_queue(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    tt._on_files_chosen([f1, f2])
    fake_summarizer = FakeSummarizeWorker(FAKE_ROWS, "vikhr1_5b", "out.txt", None)
    tt._summarize_worker = fake_summarizer

    tt._on_run_clicked()  # Stop-summary path, since self._summarize_worker is not None

    assert fake_summarizer.stopped is True
    assert tt._batch_queue == []


# ---------------------------------------------------------------- auto-advance gate

def _queue_two_more(tt, tmp_path):
    """Mirrors what _on_files_chosen() itself now does when files join the
    queue (qa-adversarial-findings-2026-09-14.md finding #5): each entry is
    a QueuedFile carrying a real Settings snapshot taken at "queue time",
    not a bare path string -- tests that need to control what that
    snapshot says (e.g. the toggle-mid-batch regression test below) grab
    tt.settings_tab.collect() at the point they call this helper, same as
    the real code would."""
    f2 = _make_audio(tmp_path, "b.wav")
    f3 = _make_audio(tmp_path, "c.wav")
    sc = tt.settings_tab.collect()
    tt._batch_queue = [QueuedFile(f2, dict(sc)), QueuedFile(f3, dict(sc))]
    tt._batch_active = True
    return f2, f3


def test_auto_advance_fires_immediately_when_summary_is_disabled(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    f2, f3 = _queue_two_more(tt, tmp_path)
    _set_generate_summary(tt, False)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(0)

    assert tt._summarize_worker is None
    assert tt.audio_path == f2
    assert _queue_paths(tt) == [f3]
    assert len(FakeTranscribeWorker.instances) == 1
    assert FakeTranscribeWorker.instances[0].started is True


def test_auto_advance_waits_for_summary_ok_before_advancing(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    f2, f3 = _queue_two_more(tt, tmp_path)
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(0)
    assert tt._summarize_worker is not None, "summarization must start before the batch advances"
    assert tt.audio_path != f2, "must not advance while summarization is still running"
    assert FakeTranscribeWorker.instances == []

    tt._on_summary_finished_ok("a summary")

    assert tt.audio_path == f2
    assert _queue_paths(tt) == [f3]
    assert len(FakeTranscribeWorker.instances) == 1


def test_auto_advance_after_summary_error(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    f2, f3 = _queue_two_more(tt, tmp_path)
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch)
    tt._on_finished(0)
    assert tt._summarize_worker is not None

    tt._on_summary_finished_error("boom")

    assert tt.audio_path == f2
    assert _queue_paths(tt) == [f3]


def test_auto_advance_after_summary_cancelled(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    f2, f3 = _queue_two_more(tt, tmp_path)
    _set_generate_summary(tt, True)
    _prep_finished_run(tt, monkeypatch)
    tt._on_finished(0)
    assert tt._summarize_worker is not None

    tt._on_summary_cancelled()

    assert tt.audio_path == f2
    assert _queue_paths(tt) == [f3]


def test_auto_advance_does_not_fire_when_queue_is_empty(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    original = _make_audio(tmp_path, "a.wav")
    tt.audio_path = original
    _set_generate_summary(tt, False)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(0)

    assert FakeTranscribeWorker.instances == []
    assert tt.audio_path == original


def test_failed_transcription_still_advances_the_batch(main_window, monkeypatch, tmp_path):
    """A single file's transcription failing (non-zero exit, NOT a Stop --
    see test_stop_clears_queue_and_does_not_auto_advance for that case)
    advances to the next queued file rather than stalling the whole batch:
    these are independent per-file runs, only an explicit Stop should end
    the batch early."""
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    f2, f3 = _queue_two_more(tt, tmp_path)
    _prep_finished_run(tt, monkeypatch)

    tt._on_finished(1)

    assert tt.audio_path == f2
    assert _queue_paths(tt) == [f3]


# ---------------------------------------------------------------- queue-visibility UI

def test_queue_card_hidden_on_a_fresh_tab(main_window):
    tt = main_window.task_tab
    assert tt.queue_card.isVisibleTo(tt) is False


def test_queue_card_hidden_for_a_single_file(main_window, tmp_path):
    tt = main_window.task_tab
    tt._on_files_chosen([_make_audio(tmp_path, "a.wav")])
    assert tt.queue_card.isVisibleTo(tt) is False


def test_queue_card_shown_once_two_or_more_files_are_involved(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav"))
    tt._on_files_chosen([f1, f2])
    assert tt.queue_card.isVisibleTo(tt) is True
    assert tt.queue_list_lay.count() == 1
    assert "1 more file queued" in tt.queue_label.text()


# ---------------------------------------------------------------- QA 2026-09-14: adversarial findings


def test_settings_toggle_changed_mid_batch_does_not_affect_an_already_queued_file(
    main_window, monkeypatch, tmp_path,
):
    """qa-adversarial-findings-2026-09-14.md finding #5, fixed: each file
    joining self._batch_queue (_on_files_chosen) now captures its own
    Settings snapshot at that moment (QueuedFile.settings), and
    _maybe_advance_queue() feeds that snapshot into _build_args() via
    self._active_run_settings instead of letting it re-read
    self.settings_tab.collect() live when the file actually starts. Design
    chosen: snapshot per file at enqueue time (not once for the whole
    batch at launch) -- see feature-roadmap.md's Phase A #6 write-up and
    this test module's docstring. Confirmed here: toggling "Recognize
    speakers across recordings" between file 1 finishing and file 2
    auto-starting no longer changes file 2's actual engine args, since
    file 2 was already queued (with the toggle off) before the flip."""
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    f2, _f3 = _queue_two_more(tt, tmp_path)  # snapshots speaker_id_enabled=False
    _set_generate_summary(tt, False)
    _prep_finished_run(tt, monkeypatch)

    assert tt.settings_tab.speaker_id_switch.isChecked() is False
    args_file1 = tt._build_args()
    assert "--speaker-embeddings" not in args_file1

    # Simulate the user opening Settings and flipping the toggle while file
    # 1 is still transcribing/finishing -- a plausible real sequence (the
    # Settings dialog is modeless-reachable at any time, not blocked while
    # a run is in progress).
    tt.settings_tab.speaker_id_switch.setChecked(True)

    tt._on_finished(0)  # file 1 done -> auto-advances to file 2 and starts it

    assert tt.audio_path == f2
    assert len(FakeTranscribeWorker.instances) == 1
    args_file2 = FakeTranscribeWorker.instances[0].args
    assert "--speaker-embeddings" not in args_file2, (
        "file 2 must keep the setting that was in effect when IT was queued, "
        "not one flipped afterwards -- see qa-adversarial-findings-2026-09-14.md finding #5"
    )


def test_a_file_queued_after_the_toggle_flip_picks_up_the_new_setting(
    main_window, monkeypatch, tmp_path,
):
    """The flip side of the fix above: a file that joins the queue AFTER a
    toggle change (e.g. dropped in mid-batch, feature-roadmap.md Phase A
    #6's "add more files to the batch" behavior) captures the setting as
    it was AT THAT MOMENT, not whatever was true when the batch first
    started -- per-file-at-enqueue, not per-batch-at-launch. No special-
    casing needed for "was this queued before or after other files"."""
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    _set_generate_summary(tt, False)
    _prep_finished_run(tt, monkeypatch)

    assert tt.settings_tab.speaker_id_switch.isChecked() is False
    tt.settings_tab.speaker_id_switch.setChecked(True)

    # Dropped in only now, after the toggle was already flipped on.
    f2 = _make_audio(tmp_path, "b.wav")
    tt._on_files_chosen([f2])
    assert _queue_paths(tt) == [f2]

    tt._on_finished(0)  # file 1 done -> auto-advances to the newly-queued f2

    assert tt.audio_path == f2
    assert len(FakeTranscribeWorker.instances) == 1
    args_file2 = FakeTranscribeWorker.instances[0].args
    assert "--speaker-embeddings" in args_file2, (
        "a file queued AFTER the toggle flip should reflect the setting in "
        "effect when it was queued, per the per-file-at-enqueue design"
    )


def test_queue_card_label_pluralizes_for_multiple_queued_files(main_window, tmp_path):
    tt = main_window.task_tab
    f1, f2, f3 = (_make_audio(tmp_path, n) for n in ("a.wav", "b.wav", "c.wav"))
    tt._on_files_chosen([f1, f2, f3])
    assert "2 more files queued" in tt.queue_label.text()


def test_turning_speaker_id_off_applies_to_already_queued_files(
    main_window, monkeypatch, tmp_path,
):
    """2026-11-05 (SECURITY-TRUST-BOUNDARY.md §5, batch 4 VOICEPRINTS):
    the per-file-at-enqueue snapshot (finding #5) must not keep writing
    voiceprints after the user turned "Recognize speakers across
    recordings" OFF. Withdrawing opt-in for biometric data applies at once,
    to files already queued; turning it ON still only affects files queued
    afterwards (see the finding #5 test above)."""
    tt = main_window.task_tab
    tt.audio_path = _make_audio(tmp_path, "a.wav")
    tt.settings_tab.speaker_id_switch.setChecked(True)
    f2, _f3 = _queue_two_more(tt, tmp_path)  # snapshots speaker_id_enabled=True
    _set_generate_summary(tt, False)
    _prep_finished_run(tt, monkeypatch)

    tt.settings_tab.speaker_id_switch.setChecked(False)
    tt._on_finished(0)  # file 1 done -> auto-advances to file 2 and starts it

    assert tt.audio_path == f2
    assert len(FakeTranscribeWorker.instances) == 1
    assert "--speaker-embeddings" not in FakeTranscribeWorker.instances[0].args
