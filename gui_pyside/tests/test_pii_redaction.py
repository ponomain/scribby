# coding: utf-8
"""Tests for gui_pyside/pii_redaction.py -- the regex-only first pass for
feature-roadmap.md C2. Mostly pure-Python, no Qt involved -- covers each
built-in pattern's true-positive shape and at least one of its documented
known false-positive/false-negative tendencies (see pii_redaction.py's own
BUILT_IN_PATTERNS comments), custom-pattern application, and the
redact_results()/export_redacted_txt() entry points task_tab.py calls. The
QA-2026-09-14 section at the bottom also covers workers.RedactionWorker
(the GUI-facing fix for finding #2's ReDoS hang), which does need Qt/qapp
since it's a QThread.
"""
import time

import pii_redaction
from pii_patterns import PIIPatternInfo


# ---------------------------------------------------------------- EMAIL

def test_redacts_a_plain_email_address():
    assert pii_redaction.redact_text("Reach me at john.doe@example.com please.") == \
        "Reach me at [EMAIL] please."


def test_email_with_digits_in_local_part_is_still_one_email_match():
    # Guards against a later digit-run rule reinterpreting the email's own
    # digits -- EMAIL is applied first specifically so this can't happen.
    assert pii_redaction.redact_text("user2024@example.com signed up.") == \
        "[EMAIL] signed up."


# ---------------------------------------------------------------- PHONE

def test_redacts_a_formatted_us_style_phone_number():
    assert pii_redaction.redact_text("Call +1 (555) 123-4567 now.") == "Call [PHONE] now."


def test_redacts_an_unformatted_contiguous_phone_number():
    assert pii_redaction.redact_text("Call 5551234567 now.") == "Call [PHONE] now."


def test_redacts_a_russian_style_grouped_phone_number():
    assert pii_redaction.redact_text("Phone +7 999 123-45-67 for contact.") == \
        "Phone [PHONE] for contact."


def test_known_false_positive_a_date_shaped_like_a_grouped_number_is_flagged():
    # Documented known FP (see pii_redaction.py's PHONE rule comment) --
    # asserted here so the limitation is pinned, not just claimed in prose.
    assert pii_redaction.redact_text("Meeting on 2024-01-15 at ten.") == \
        "Meeting on [PHONE] at ten."


def test_known_false_negative_a_lone_short_case_number_is_not_flagged():
    # A single 2-4 digit chunk with nothing else to group with doesn't
    # satisfy PHONE_RE's "at least two chunks" shape -- documented in
    # pii_redaction.py, pinned here.
    assert pii_redaction.redact_text("Case number 4729 was opened.") == \
        "Case number 4729 was opened."


# ---------------------------------------------------------------- CARD

LUHN_VALID_VISA = "4111 1111 1111 1111"  # well-known test card number, passes Luhn


def test_redacts_a_luhn_valid_grouped_card_number():
    assert pii_redaction.redact_text(f"My card is {LUHN_VALID_VISA}, exp 12/29.") == \
        "My card is [CARD], exp 12/29."


def test_known_false_negative_a_non_luhn_valid_long_number_is_not_flagged_as_card():
    # 16 sequential digits, deliberately not Luhn-valid.
    text = "Invalid card 1234567890123456 fails luhn."
    result = pii_redaction.redact_text(text)
    assert "[CARD]" not in result


# ---------------------------------------------------------------- SSN / PASSPORT

def test_redacts_a_us_ssn_shaped_number():
    assert pii_redaction.redact_text("SSN: 123-45-6789 on file.") == "SSN: [SSN] on file."


def test_ssn_pattern_takes_priority_over_the_broader_phone_pattern():
    # Regression guard for the ordering rationale documented at the top of
    # BUILT_IN_PATTERNS -- if PHONE ran first it would consume this 9-digit
    # run before the SSN rule ever saw it.
    result = pii_redaction.redact_text("SSN: 123-45-6789 on file.")
    assert "[SSN]" in result
    assert "[PHONE]" not in result


def test_redacts_a_ru_passport_shaped_number():
    assert pii_redaction.redact_text("Passport 4503 123456 issued in Moscow.") == \
        "Passport [PASSPORT] issued in Moscow."


# ---------------------------------------------------------------- ordering / composition

def test_multiple_pii_types_in_one_string_are_all_redacted():
    text = "Email john@example.com, card 4111 1111 1111 1111, SSN 123-45-6789."
    result = pii_redaction.redact_text(text)
    assert "[EMAIL]" in result
    assert "[CARD]" in result
    assert "[SSN]" in result
    assert "john@example.com" not in result


def test_text_with_no_pii_is_returned_unchanged():
    text = "Just an ordinary sentence with no sensitive content."
    assert pii_redaction.redact_text(text) == text


def test_none_and_empty_text_return_empty_string():
    assert pii_redaction.redact_text(None) == ""
    assert pii_redaction.redact_text("") == ""


# ---------------------------------------------------------------- custom patterns

def test_custom_pattern_is_applied_and_labeled_from_its_own_label():
    custom = [PIIPatternInfo(id="case-number", label="Case number", pattern=r"CASE-\d+")]
    result = pii_redaction.redact_text("Reference CASE-4729 for details.", custom)
    assert result == "Reference [CASE NUMBER] for details."


def test_custom_pattern_is_applied_after_built_ins():
    custom = [PIIPatternInfo(id="case-number", label="Case number", pattern=r"CASE-\d+")]
    result = pii_redaction.redact_text(
        "Email john@example.com, ref CASE-4729.", custom)
    assert "[EMAIL]" in result
    assert "[CASE NUMBER]" in result


def test_custom_pattern_that_fails_to_compile_is_skipped_not_raised():
    # Simulates a pattern hand-edited on disk into something broken between
    # pii_patterns.py's own save-time validation and this call.
    custom = [PIIPatternInfo(id="broken", label="Broken", pattern="(unclosed")]
    result = pii_redaction.redact_text("Some text with CASE-4729 in it.", custom)
    assert result == "Some text with CASE-4729 in it."  # unchanged, no raise


def test_custom_patterns_do_not_mutate_the_shared_built_in_tuple():
    custom = [PIIPatternInfo(id="case-number", label="Case number", pattern=r"CASE-\d+")]
    before = len(pii_redaction.BUILT_IN_PATTERNS)
    pii_redaction.redact_text("CASE-4729", custom)
    assert len(pii_redaction.BUILT_IN_PATTERNS) == before


# ---------------------------------------------------------------- redact_results

RESULTS = [
    {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "Call me at 5551234567.", "words": []},
    {"start": 1.0, "end": 2.0, "speaker": "Speaker 2", "text": "Sure, my email is a@b.com.", "words": []},
]


def test_redact_results_returns_new_list_and_preserves_other_keys():
    redacted = pii_redaction.redact_results(RESULTS)

    assert redacted is not RESULTS
    assert redacted[0]["text"] == "Call me at [PHONE]."
    assert redacted[0]["speaker"] == "Speaker 1"
    assert redacted[0]["start"] == 0.0
    assert redacted[1]["text"] == "Sure, my email is [EMAIL]."
    # Original untouched.
    assert RESULTS[0]["text"] == "Call me at 5551234567."


def test_redact_results_degrades_missing_text_to_empty_string():
    redacted = pii_redaction.redact_results([{"speaker": "Speaker 1"}])
    assert redacted[0]["text"] == ""


def test_redact_results_handles_empty_and_none_input():
    assert pii_redaction.redact_results([]) == []
    assert pii_redaction.redact_results(None) == []


# ---------------------------------------------------------------- export_redacted_txt

def test_export_redacted_txt_writes_one_line_per_entry_with_placeholders(tmp_path):
    out_path = tmp_path / "out.redacted.txt"
    pii_redaction.export_redacted_txt(RESULTS, str(out_path))

    lines = out_path.read_text(encoding="utf-8").splitlines()
    assert lines == [
        "Speaker 1: Call me at [PHONE].",
        "Speaker 2: Sure, my email is [EMAIL].",
    ]


def test_export_redacted_txt_never_contains_the_original_pii_value(tmp_path):
    out_path = tmp_path / "out.redacted.txt"
    pii_redaction.export_redacted_txt(RESULTS, str(out_path))

    content = out_path.read_text(encoding="utf-8")
    assert "5551234567" not in content
    assert "a@b.com" not in content


def test_export_redacted_txt_overwrites_existing_file_silently(tmp_path):
    out_path = tmp_path / "out.redacted.txt"
    pii_redaction.export_redacted_txt(RESULTS, str(out_path))
    pii_redaction.export_redacted_txt(RESULTS[:1], str(out_path))

    lines = out_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_export_redacted_txt_malformed_entry_degrades_instead_of_raising(tmp_path):
    out_path = tmp_path / "out.redacted.txt"
    malformed = [{"text": "no speaker field, phone 5551234567"}]
    pii_redaction.export_redacted_txt(malformed, str(out_path))

    lines = out_path.read_text(encoding="utf-8").splitlines()
    assert lines == ["Unknown: no speaker field, phone [PHONE]"]


def test_export_redacted_txt_on_disk_output_contains_no_bidi_override_characters(tmp_path):
    """qa-adversarial-findings-2026-09-14.md Finding 9, on-disk check (the
    exact surface QA originally flagged): the real file export_redacted_txt()
    writes must not contain any of the nine bidi-override/embedding/isolate
    control characters, even when the source transcript wraps a redacted SSN
    in them."""
    out_path = tmp_path / "out.redacted.txt"
    results = [
        {"start": 0.0, "end": 1.0, "speaker": "Speaker 1", "text": "SSN ‮123-45-6789‬ on file.", "words": []},
    ]
    pii_redaction.export_redacted_txt(results, str(out_path))

    content = out_path.read_text(encoding="utf-8")
    assert "‮" not in content and "‬" not in content
    assert "[SSN]" in content
    assert content.strip() == "Speaker 1: SSN [SSN] on file."


def test_export_redacted_txt_applies_custom_patterns(tmp_path):
    out_path = tmp_path / "out.redacted.txt"
    custom = [PIIPatternInfo(id="case-number", label="Case number", pattern=r"CASE-\d+")]
    results = [{"speaker": "Speaker 1", "text": "Reference CASE-4729."}]
    pii_redaction.export_redacted_txt(results, str(out_path), custom)

    lines = out_path.read_text(encoding="utf-8").splitlines()
    assert lines == ["Speaker 1: Reference [CASE NUMBER]."]


# ---------------------------------------------------------------- QA 2026-09-14: adversarial findings


def test_already_present_placeholder_tokens_are_not_double_wrapped():
    """qa-adversarial-findings-2026-09-14.md: transcript text that already
    contains a literal placeholder token (e.g. the user pasted an earlier
    redacted export back in, or a speaker literally said "redacted") must
    not be re-wrapped -- none of the built-in patterns match bracketed
    uppercase words, so this is really confirming "nothing broke", not a
    fix."""
    text = "Already redacted: [PHONE] and [EMAIL]."
    assert pii_redaction.redact_text(text) == text


def test_fullwidth_unicode_digits_in_a_phone_shaped_run_are_redacted():
    """qa-adversarial-findings-2026-09-14.md: Python's `\\d` in a str
    pattern (no re.ASCII flag) matches any Unicode decimal-digit character,
    including CJK fullwidth digits (U+FF10-FF19) -- confirms this actually
    works rather than silently leaving fullwidth-digit PII unredacted."""
    fullwidth_phone = "５５５１２３４５６７"  # "5551234567"
    result = pii_redaction.redact_text(f"Call me: {fullwidth_phone}")
    assert "[PHONE]" in result
    assert fullwidth_phone not in result


def test_rtl_override_control_characters_are_stripped_around_a_redacted_value():
    """qa-adversarial-findings-2026-09-14.md Finding 9 (fixed 2026-09-14): a
    Unicode bidi-override control character (U+202E RIGHT-TO-LEFT OVERRIDE /
    U+202C POP DIRECTIONAL FORMATTING) wrapped around PII-shaped digits does
    not prevent detection -- the SSN-shaped digits inside it are still found
    and redacted, exactly as before this fix. What changed: the control
    characters themselves no longer survive into the "redacted" output --
    redact_text() now strips them (via transcript_export.strip_bidi_controls(),
    called before any PII pattern runs -- see redact_text()'s own docstring),
    closing the display-spoofing risk this test used to only document."""
    text = "Phone ‮123-45-6789‬ end"
    result = pii_redaction.redact_text(text)
    assert "[SSN]" in result
    assert "123-45-6789" not in result
    assert "‮" not in result and "‬" not in result


def test_redact_text_preserves_arabic_and_hebrew_text_unaffected_by_bidi_stripping():
    """Critical constraint on Finding 9's fix: strip_bidi_controls() must
    never touch genuine RTL script text (feature-roadmap.md Phase C4(c)
    already verified real Arabic round-trips through this app elsewhere --
    glossaries.py/the engine's --prompt pipeline). Neither language matches
    any built-in PII pattern, so redact_text() must return each unchanged."""
    ar = "مصطلحات تقنية بالعربية: الذكاء الاصطناعي"
    he = "מונחים טכניים בעברית: בינה מלאכותית"
    assert pii_redaction.redact_text(ar) == ar
    assert pii_redaction.redact_text(he) == he


def test_redact_text_itself_still_hangs_on_a_catastrophic_pattern_by_design():
    """Documents WHY the fix for qa-adversarial-findings-2026-09-14.md
    finding #2 lives one layer up (gui_pyside/workers.py's RedactionWorker),
    not inside redact_text() itself: Python's `re` engine has no built-in
    step budget, so a classic catastrophic-backtracking pattern like
    `(a+)+$` against a short non-matching input still hangs a direct,
    in-process redact_text() call -- confirmed here with a bounded outer
    subprocess.run(timeout=...) so this assertion itself can never hang the
    suite (the TimeoutExpired IS the expected, documented behavior of this
    low-level function; it is deliberately NOT xfail, because "redact_text()
    alone has no timeout" is not a bug to flag as expected-to-fail, it is
    the accepted shape of the fix -- the timeout belongs to the caller that
    can actually enforce one from outside the C-level regex engine, see
    test_redaction_worker_times_out_instead_of_hanging_the_gui below for
    that layer)."""
    import subprocess
    import sys
    import textwrap

    script = textwrap.dedent(
        """
        import sys
        sys.path.insert(0, r"%s")
        import pii_redaction
        from pii_patterns import PIIPatternInfo

        custom = [PIIPatternInfo(id="evil", label="evil", pattern=r"(a+)+$")]
        text = "a" * 35 + "!"  # no trailing match -> forces full backtracking search
        pii_redaction.redact_text(text, custom)
        print("finished")
        """
        % __import__("os").path.dirname(__import__("os").path.abspath(pii_redaction.__file__))
    )
    try:
        subprocess.run(
            [sys.executable, "-c", script], timeout=5,
            capture_output=True, text=True,
        )
        finished_in_time = True
    except subprocess.TimeoutExpired:
        finished_in_time = False

    assert not finished_in_time, (
        "redact_text() finished quickly on a catastrophic-backtracking pattern -- "
        "either Python's re engine behavior changed, or this pattern stopped being "
        "a valid adversarial example; re-derive one or drop this documentation test"
    )


def _pump(seconds):
    """Same shape as test_transcribe_worker_hang.py's own pump() helper --
    a QThread's Signal.emit() from a background thread is a QUEUED
    connection to a slot living on the main thread; it is only actually
    delivered when the main thread's Qt event loop runs. worker.wait(ms)
    alone blocks this thread without running that event loop, so a test
    that only calls wait() and then checks a signal-appended list will
    always see it empty regardless of whether the worker actually finished
    -- the event loop has to be pumped for the queued call to happen."""
    from PySide6.QtCore import QEventLoop, QTimer

    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def test_redaction_worker_times_out_instead_of_hanging_the_gui(qapp):
    """THE regression test for qa-adversarial-findings-2026-09-14.md finding
    #2, now that a fix exists: the GUI-facing entry point for redaction
    (workers.RedactionWorker, wired into task_tab.py's _export_redacted())
    must never actually freeze, even when handed the exact catastrophic-
    backtracking custom pattern the previous (documentation) test above
    proved hangs redact_text() itself.

    Uses a REAL RedactionWorker (real QThread, real child process spawned
    via venv_gui's own interpreter -- not mocked, per this project's
    live-verification standard) with a short `timeout=` override so the
    test doesn't need to wait out the full production
    REDACTION_TIMEOUT_SECONDS to prove the point. Bounded so this test
    itself can never hang the suite even if a future regression
    reintroduces the freeze: the polling loop below gives up after a fixed
    deadline, and the `finally` block force-stops the worker regardless of
    whether the primary assertion passed."""
    from workers import RedactionWorker

    results = [{"speaker": "Speaker 1", "text": "a" * 35 + "!"}]
    custom = [PIIPatternInfo(id="evil", label="evil", pattern=r"(a+)+$")]

    worker = RedactionWorker(results, custom, "unused.redacted.txt", timeout=1)
    outcomes = []
    worker.finished_ok.connect(lambda path: outcomes.append(("ok", path)))
    worker.finished_timeout.connect(lambda: outcomes.append(("timeout",)))
    worker.finished_error.connect(lambda msg: outcomes.append(("error", msg)))

    try:
        start = time.time()
        worker.start()
        deadline = start + 15  # generous bound; the internal timeout=1 should hit in ~1s
        while not outcomes and time.time() < deadline:
            _pump(0.1)
        elapsed = time.time() - start

        assert outcomes, (
            "RedactionWorker never reported back within 15s even with timeout=1 -- "
            "see qa-adversarial-findings-2026-09-14.md finding #2, the GUI-facing "
            "fix has regressed (this IS the hang the finding describes)"
        )
        assert elapsed < 10, f"RedactionWorker took {elapsed:.1f}s to report a 1s timeout"
        assert outcomes == [("timeout",)], (
            f"expected exactly one finished_timeout signal, got {outcomes!r}"
        )
    finally:
        worker.stop()
        worker.wait(5000)


def test_redaction_worker_succeeds_on_ordinary_patterns(qapp, tmp_path):
    """Happy-path companion to the timeout test above -- confirms the new
    subprocess-based path (gui_pyside/pii_redaction.py's
    _run_as_subprocess(), invoked by RedactionWorker) still produces the
    same output an in-process export_redacted_txt() call would, for
    ordinary, well-behaved patterns."""
    from workers import RedactionWorker

    results = [
        {"speaker": "Speaker 1", "text": "Call me at 5551234567."},
        {"speaker": "Speaker 2", "text": "Sure, ref CASE-4729."},
    ]
    custom = [PIIPatternInfo(id="case-number", label="Case number", pattern=r"CASE-\d+")]
    out_path = tmp_path / "out.redacted.txt"

    worker = RedactionWorker(results, custom, str(out_path))
    outcomes = []
    worker.finished_ok.connect(lambda path: outcomes.append(("ok", path)))
    worker.finished_timeout.connect(lambda: outcomes.append(("timeout",)))
    worker.finished_error.connect(lambda msg: outcomes.append(("error", msg)))

    try:
        worker.start()
        deadline = time.time() + 15
        while not outcomes and time.time() < deadline:
            _pump(0.1)
        assert outcomes, "RedactionWorker never reported back on ordinary, well-behaved patterns"
        assert outcomes == [("ok", str(out_path))], outcomes
        lines = out_path.read_text(encoding="utf-8").splitlines()
        assert lines == [
            "Speaker 1: Call me at [PHONE].",
            "Speaker 2: Sure, ref [CASE NUMBER].",
        ]
    finally:
        worker.stop()
        worker.wait(5000)
