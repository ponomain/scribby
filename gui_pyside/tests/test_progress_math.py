# coding: utf-8
"""Ported from gui_pyside/logic_check_task.py's "progress math" section --
_update_progress() maps a (stage, percent-within-stage) pair from the
engine's `[PROGRESS] stage|percent` stdout lines onto STAGE_WEIGHTS'
overall 0-100 scale."""
import pytest

import task_tab
from task_tab import STAGE_WEIGHTS


def test_stage_weights_cover_0_to_100_contiguously():
    assert STAGE_WEIGHTS[0][1] == 0.0
    assert STAGE_WEIGHTS[-1][2] == 100.0
    for i in range(len(STAGE_WEIGHTS) - 1):
        assert STAGE_WEIGHTS[i][2] == STAGE_WEIGHTS[i + 1][1], "stage ranges must be contiguous"


def test_transcribe_50_percent_maps_into_its_slice(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("transcribe", 50.0)
    # transcribe spans 0-60 -> 0 + (60-0)*0.5 = 30
    assert tt.percent_label.text() == "30%"


def test_diarize_50_percent_maps_into_its_slice(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("transcribe", 100.0)
    tt._update_progress("diarize", 50.0)
    # diarize spans 60-95 -> 60 + 35*0.5 = 77.5 -> rounds to 78
    assert tt.percent_label.text() == "78%"


def test_merge_100_percent_reaches_full_bar(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("transcribe", 100.0)
    tt._update_progress("diarize", 100.0)
    tt._update_progress("merge", 100.0)
    assert tt.percent_label.text() == "100%"
    assert tt.progress_bar.value() == 100


def test_progress_bar_value_is_clamped_and_rounded(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("transcribe", 0.0)
    assert tt.progress_bar.value() == 0


def test_unknown_stage_name_uses_raw_percent_as_overall(main_window):
    """base_stage not found in STAGE_WEIGHTS -> `overall = percent` (the
    initial value), i.e. falls through unchanged rather than crashing."""
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("some-future-stage", 42.0)
    assert tt.percent_label.text() == "42%"


def test_status_label_includes_stage_title_and_percent(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("transcribe", 33.0)
    assert "Speech recognition" in tt.status_label.text()
    assert "33%" in tt.status_label.text()


def test_status_label_includes_substage_after_colon(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._update_progress("diarize:embedding", 10.0)
    assert "embedding" in tt.status_label.text()


# ---------------------------------------------------------------- _handle_line: malformed [PROGRESS] payloads
#
# _update_progress() above is only reached with an already-parsed, valid
# float -- these go through the real _handle_line() entry point (what a
# TranscribeWorker.line_received signal actually delivers) with a subprocess
# free to send anything on stdout: wrong format, out-of-range or non-finite
# percent, an unknown stage name. None of this may raise (the whole engine
# stdout stream flows through this method line by line), and -- the actual
# QA finding here -- an out-of-range or non-finite percent must not leak an
# ugly value like "599999%"/"nan%"/"inf%" into percent_label; the progress
# *bar* was already clamped via _set_progress()'s own min/max, but the label
# text was built from the raw, unclamped `overall` value.

def test_handle_line_out_of_range_percent_is_clamped_not_shown_raw(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._handle_line("[PROGRESS] transcribe|999999")
    assert tt.percent_label.text() == "60%"  # clamped to 100 within transcribe's 0-60 slice
    tt._handle_line("[PROGRESS] transcribe|-500")
    assert tt.percent_label.text() == "0%"


def test_handle_line_nan_and_infinity_percent_are_dropped_not_displayed(main_window):
    """float("nan")/float("inf") don't raise in Python -- must be treated
    like any other malformed line (dropped, no state change) rather than
    showing "nan%"/"inf%"."""
    tt = main_window.task_tab
    tt._start_time = None
    tt._handle_line("[PROGRESS] transcribe|40")
    before = tt.percent_label.text()
    for bad in ("nan", "inf", "-inf", "Infinity", "-Infinity", "NaN"):
        tt._handle_line(f"[PROGRESS] transcribe|{bad}")
        assert tt.percent_label.text() == before, f"{bad!r} must not change the displayed percent"
        assert "nan" not in tt.percent_label.text().lower()
        assert "inf" not in tt.percent_label.text().lower()


def test_handle_line_malformed_progress_payloads_do_not_raise(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    for line in (
        "[PROGRESS]notpipeformat", "[PROGRESS] a|b|c", "[PROGRESS] |",
        "[PROGRESS] transcribe|abc", "[PROGRESS]", "[PROGRESS] ",
        "[PROGRESS]" + "|" * 200,
    ):
        tt._handle_line(line)  # must not raise


def test_handle_line_unknown_stage_name_does_not_raise(main_window):
    tt = main_window.task_tab
    tt._start_time = None
    tt._handle_line("[PROGRESS] some-future-stage-name|50")
    assert tt.percent_label.text() == "50%"


def test_handle_line_high_volume_stays_bounded_and_fast(main_window):
    """A runaway/misbehaving subprocess printing a huge burst of stdout --
    the log panel must stay bounded (last 7 lines, per _append_log_line)
    rather than growing without limit, and processing a large burst must not
    hang."""
    import time as _time
    tt = main_window.task_tab
    t0 = _time.time()
    for i in range(20000):
        tt._handle_line(f"log line {i} " + "x" * 80)
    elapsed = _time.time() - t0
    assert len(tt._log_lines) == 7
    assert elapsed < 10, f"20000 lines took {elapsed:.2f}s -- unexpectedly slow"


# ---------------------------------------------------------------- _track_stage_timing / _estimate_remaining
#
# New this session: _track_stage_timing() records real wall-clock duration
# per stage as [PROGRESS] lines arrive; _estimate_remaining() uses that data
# (falling back to the old whole-job linear formula for the first few
# seconds of a run or an unrecognized stage name) to project remaining time.
# _update_progress()'s own overall-% bar mapping, covered above, is
# completely unchanged by any of this -- these tests only exercise the new
# timing/ETA state, driving _track_stage_timing/_estimate_remaining directly
# (as _update_progress itself does) rather than through the GUI-facing
# _handle_line/_update_progress entry points.
#
# Every test below resets the same run-state fields _on_run_clicked() resets
# at the start of a real run (_start_time, _current_stage,
# _current_stage_percent, _stage_start_wall, _stage_completed_seconds) so
# each test starts from a clean, deterministic slate regardless of
# main_window fixture reuse/ordering.

class _FakeClock:
    """A controllable stand-in for time.time(): advance() moves it forward
    by an exact amount so stage-duration math can be asserted exactly
    instead of tolerating real wall-clock jitter (a flaky sleep-based test
    would be worse than no test here)."""

    def __init__(self, start=1_000_000.0):
        self._t = start

    def time(self):
        return self._t

    def advance(self, seconds):
        self._t += seconds
        return self._t


@pytest.fixture
def fake_clock(monkeypatch):
    clock = _FakeClock()
    monkeypatch.setattr(task_tab.time, "time", clock.time)
    return clock


def _reset_run_state(tt, start_time):
    tt._start_time = start_time
    tt._current_stage = None
    tt._current_stage_percent = 0.0
    tt._stage_start_wall = {}
    tt._stage_completed_seconds = {}


def test_first_stage_anchors_to_job_start_not_first_progress_line(main_window, fake_clock):
    """There's always a real gap between subprocess launch (_start_time) and
    the first [PROGRESS] line (model loading) -- that gap must be folded
    into the first stage's measured duration by anchoring its start to
    _start_time, not to "whenever the first line happened to arrive". This
    is the exact subtlety the implementation's docstring calls out as
    load-bearing for _estimate_remaining()'s rate not quietly running fast."""
    tt = main_window.task_tab
    job_start = fake_clock.time()
    _reset_run_state(tt, job_start)

    fake_clock.advance(12.0)  # model-loading lag before the engine prints anything
    tt._track_stage_timing("transcribe", 0.0)

    assert tt._stage_start_wall["transcribe"] == job_start
    assert tt._stage_start_wall["transcribe"] != job_start + 12.0


def test_stage_transition_banks_completed_duration_and_anchors_next_stage_to_now(main_window, fake_clock):
    """On a transition to a different stage, the outgoing stage's real
    elapsed wall time is banked into _stage_completed_seconds, and the
    incoming stage (not being the run's first) is anchored to "now" (the
    transition instant) -- unlike the first stage, there's no unaccounted-for
    gap to fold in here."""
    tt = main_window.task_tab
    job_start = fake_clock.time()
    _reset_run_state(tt, job_start)

    tt._track_stage_timing("transcribe", 0.0)
    fake_clock.advance(90.0)
    tt._track_stage_timing("transcribe", 100.0)  # still transcribe -- no transition yet
    transition_time = fake_clock.time()
    tt._track_stage_timing("diarize", 0.0)  # transition

    assert tt._stage_completed_seconds["transcribe"] == pytest.approx(90.0)
    assert tt._stage_start_wall["diarize"] == pytest.approx(transition_time)
    assert tt._stage_start_wall["diarize"] != job_start


def test_estimate_remaining_falls_back_to_linear_below_overall_3_percent(main_window, fake_clock):
    tt = main_window.task_tab
    _reset_run_state(tt, fake_clock.time())
    fake_clock.advance(5.0)
    assert tt._estimate_remaining(2.0) is None


def test_estimate_remaining_falls_back_to_linear_for_unrecognized_stage(main_window, fake_clock):
    """A stage name outside STAGE_WEIGHTS (future engine version, malformed
    line) must not raise, and must fall back to the plain linear formula --
    there is by construction no STAGE_WEIGHTS slice to calibrate against."""
    tt = main_window.task_tab
    job_start = fake_clock.time()
    _reset_run_state(tt, job_start)

    tt._track_stage_timing("some-future-stage", 50.0)
    fake_clock.advance(20.0)
    elapsed = fake_clock.time() - job_start
    overall = 10.0

    result = tt._estimate_remaining(overall)

    expected = elapsed / overall * (100 - overall)
    assert result == pytest.approx(expected)


def test_estimate_remaining_calibrates_from_real_per_stage_data(main_window, fake_clock):
    """Once a completed stage's real measured duration diverges from what
    its static STAGE_WEIGHTS share alone would imply, the calibrated
    estimate must differ materially from the naive whole-job-linear formula
    -- proving the new per-stage rate is actually driving the answer, not
    just coincidentally reproducing it. transcribe (weight 0.6) is made to
    take much longer, in real seconds, than its weight share of a
    "typical" job would suggest."""
    tt = main_window.task_tab
    job_start = fake_clock.time()
    _reset_run_state(tt, job_start)

    tt._track_stage_timing("transcribe", 0.0)  # anchors to job_start
    fake_clock.advance(900.0)  # transcribe actually takes 900s
    tt._track_stage_timing("diarize", 0.0)  # transition: banks 900s for transcribe

    fake_clock.advance(90.0)  # 90s into diarize
    tt._track_stage_timing("diarize", 10.0)  # 10% within diarize

    overall = 60.0 + 35.0 * 0.10  # diarize slice, 10% in -> 63.5
    elapsed = fake_clock.time() - job_start
    naive = elapsed / overall * (100 - overall)

    calibrated = tt._estimate_remaining(overall)

    assert calibrated is not None
    # rate = (900 + 900_projected) / (0.6 + 0.35) = 1894.7368...; remaining =
    # (900 - 90) + 0.05 * rate
    assert calibrated == pytest.approx(904.7368421, abs=0.01)
    assert abs(calibrated - naive) > 100, (
        "calibrated estimate should diverge materially from the naive linear "
        "formula once real per-stage data disagrees with STAGE_WEIGHTS' static split "
        f"(calibrated={calibrated!r}, naive={naive!r})"
    )


def test_estimate_remaining_ignores_unrecognized_stage_seconds_in_rate_calc(main_window, fake_clock):
    """Regression for a bug found while writing this suite: an unrecognized
    stage name that appeared before a real one used to contribute its
    measured seconds to the rate's numerator (sum of known_seconds' values)
    while contributing 0 to the denominator (known_weight, since it has no
    STAGE_WEIGHTS slice) -- silently inflating the seconds-per-weight-unit
    rate, and therefore every later stage's projected remaining time,
    whenever a stray/future stage name showed up first. Pins the corrected
    value (~156.67s) so it can't silently regress to the previously-observed
    buggy value (190.0s, confirmed via a standalone repro before the fix)."""
    tt = main_window.task_tab
    job_start = fake_clock.time()
    _reset_run_state(tt, job_start)

    tt._track_stage_timing("strange", 50.0)  # unrecognized stage, anchors to job_start
    fake_clock.advance(50.0)
    tt._track_stage_timing("transcribe", 10.0)  # transition: banks 50s for "strange"
    fake_clock.advance(10.0)

    overall = 60.0 * 0.10  # transcribe slice, 10% in -> 6.0

    result = tt._estimate_remaining(overall)

    assert result == pytest.approx(156.6666667, abs=0.01)
    assert result != pytest.approx(190.0, abs=0.01), (
        "if this equals 190.0, the unrecognized-stage rate-pollution bug has regressed"
    )


def test_eta_stays_non_negative_and_trends_down_within_a_stage(main_window, fake_clock):
    """As a synthetic run progresses through one stage at a perfectly
    constant rate, the derived ETA must never go negative and must trend
    downward between adjacent progress lines rather than oscillating --
    a wildly jumping "time remaining" is a real usability regression even
    when every individual number is technically non-crashing."""
    tt = main_window.task_tab
    job_start = fake_clock.time()
    _reset_run_state(tt, job_start)

    tt._track_stage_timing("transcribe", 0.0)
    estimates = []
    for pct in range(10, 100, 10):
        fake_clock.advance(10.0)  # 10s per 10% -> perfectly linear within the stage
        tt._track_stage_timing("transcribe", float(pct))
        overall = 60.0 * pct / 100.0
        remaining = tt._estimate_remaining(overall)
        assert remaining is not None
        assert remaining >= 0.0, f"ETA went negative at {pct}%: {remaining!r}"
        estimates.append(remaining)

    for a, b in zip(estimates, estimates[1:]):
        assert b <= a + 0.5, f"ETA jumped up unexpectedly between adjacent lines: {estimates}"
