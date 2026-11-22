# coding: utf-8
"""Unit-level tests for summarize.py's own functions -- no GUI, no real
llama_cpp/GPU, no real network. summarize.py has zero GUI imports (see its
module docstring) so it's exercised directly, the same "test the engine, not
the shell" split this codebase already uses for transcribe_with_speakers.py
(see the top-level tests/ suite).

huggingface_hub and llama_cpp are both *installed* in this venv (venv_gui --
see requirements-gui.txt), so `import summarize` itself is safe; every test below still
mocks the actual network/GPU calls (huggingface_hub.hf_hub_download/
scan_cache_dir, llama_cpp.Llama) rather than hitting them for real -- a
`@pytest.mark.slow`-real-model test is deliberately NOT added here: this
project's `slow` marker (see gui_pyside/pytest.ini) is reserved for the
existing system_scan.py subprocess round trip, and a real
multi-GB GGUF download/load has no fast, deterministic place to run in this
suite. If one is wanted later it belongs behind its own marker, not this
one.

FakeLlama below stands in for llama_cpp.Llama: tokenize() counts *words*
(space-split), which is a coarse but fully deterministic proxy for a real
tokenizer -- good enough to reason about chunk-packing behavior without
needing the real BPE tokenizer's exact counts anywhere in this file.
"""
import errno
from pathlib import Path

import pytest

import summarize


class FakeLlama:
    """`on_call` (if given) is invoked with (call_index, system_prompt,
    user_content) right when create_chat_completion() is invoked, IN THE
    MIDDLE of the (fake) "generation" -- tests that need to prove something
    is true *during* an in-flight call (not just before/after it) hook here.
    `response_for` maps a substring of the system prompt to the content the
    fake completion should return for that call; defaults to a fixed marker
    string tagged with the call index so tests can tell calls apart without
    hand-counting words.
    """

    def __init__(self, response_for=None, on_call=None):
        self.closed = False
        self.calls = []  # list of (system_prompt, user_content)
        self._response_for = response_for or {}
        self._on_call = on_call

    def tokenize(self, data: bytes, add_bos=False):
        text = data.decode("utf-8")
        return list(range(len(text.split()))) or [0]

    def create_chat_completion(self, messages, max_tokens=None, temperature=None):
        system_prompt = messages[0]["content"]
        user_content = messages[1]["content"]
        self.calls.append((system_prompt, user_content))
        if self._on_call is not None:
            self._on_call(len(self.calls), system_prompt, user_content)
        content = f"fake-summary-{len(self.calls)}"
        for marker, text in self._response_for.items():
            if marker in system_prompt:
                content = text
                break
        return {
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": 20},
        }

    def close(self):
        self.closed = True


def _spec(**overrides):
    base = dict(summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY].__dict__)
    base.update(overrides)
    return summarize.SummaryModelSpec(**base)


ROWS = [
    {"time": "00:00:01", "speaker_idx": 0, "text": "Hello, how are you?"},
    {"time": "00:00:04", "speaker_idx": 1, "text": "Doing fine, thanks."},
]


# ---------------------------------------------------------------- language detection

@pytest.mark.parametrize("text,expected", [
    ("Привет, как дела?", "ru"),
    ("Hello, how are you today?", "en"),
    ("", "ru"),  # no letters at all -- 0 cyrillic >= 0 latin is True, see the tie-break test below
])
def test_detect_dominant_language_clear_cases(text, expected):
    assert summarize._detect_dominant_language(text) == expected


def test_detect_dominant_language_tie_favors_russian():
    """cyrillic >= latin -- an exact tie (e.g. mixed technical speech with
    equal counts of each alphabet) is documented to resolve to Russian, not
    English. Pinning this exact tie-break rule since it's a real, deliberate
    choice (see the function's own docstring) and a future refactor could
    easily flip the comparison operator without anyone noticing in review."""
    text = "аб cd"  # 2 cyrillic letters, 2 latin letters
    assert summarize._detect_dominant_language(text) == "ru"


def test_language_instruction_names_the_language_explicitly():
    instr = summarize._language_instruction("Привет мир")
    assert "Russian" in instr
    assert "IMPORTANT" in instr


# ---------------------------------------------------------------- fits_in_vram_gb

def test_fits_in_vram_gb_none_fails_open():
    spec = _spec(approx_vram_gb=999.0)
    assert summarize.fits_in_vram_gb(spec, None) is True


def test_fits_in_vram_gb_comfortably_under_budget():
    spec = _spec(approx_vram_gb=3.0)
    assert summarize.fits_in_vram_gb(spec, 12.0) is True


def test_fits_in_vram_gb_over_budget():
    spec = _spec(approx_vram_gb=11.0)
    assert summarize.fits_in_vram_gb(spec, 12.0) is False


def test_fits_in_vram_gb_boundary_uses_85_percent_margin():
    spec = _spec(approx_vram_gb=8.5)
    assert summarize.fits_in_vram_gb(spec, 10.0) is True  # 8.5 <= 10*0.85 == 8.5
    spec2 = _spec(approx_vram_gb=8.51)
    assert summarize.fits_in_vram_gb(spec2, 10.0) is False


# ---------------------------------------------------------------- _format_rows

def test_format_rows_labels_speakers_and_drops_timestamps():
    # See _format_rows()'s own docstring for why timestamps are dropped.
    text = summarize._format_rows(ROWS)
    assert text == "Speaker 1: Hello, how are you?\nSpeaker 2: Doing fine, thanks."


def test_format_rows_skips_blank_text_lines():
    rows = ROWS + [{"time": "00:00:09", "speaker_idx": 0, "text": "   "}]
    text = summarize._format_rows(rows)
    assert text.count("\n") == 1  # the blank-text row contributed nothing


def test_format_rows_unknown_speaker_idx_none():
    rows = [{"time": "00:00:01", "speaker_idx": None, "text": "unattributed"}]
    assert summarize._format_rows(rows) == "Unknown: unattributed"


def test_format_rows_empty_list_is_empty_string():
    assert summarize._format_rows([]) == ""


# ---------------------------------------------------------------- _chunk_lines

def test_chunk_lines_packs_under_budget():
    llm = FakeLlama()
    lines = ["one two three", "four five six", "seven eight nine"]
    chunks = summarize._chunk_lines(lines, llm, budget_tokens=6)
    # each line is 3 "tokens" (word count) -- budget 6 allows exactly 2 lines/chunk
    assert chunks == ["one two three\nfour five six", "seven eight nine"]


def test_chunk_lines_splits_an_over_long_single_line_into_budget_sized_chunks():
    """Regression (defect E): a single line longer than the whole budget used
    to be kept as ONE oversized chunk -- and the live-summary path sends the
    whole live transcript as exactly one row, so a long live session
    overflowed the context. It must be split, losing nothing."""
    llm = FakeLlama()
    words = [f"w{i}" for i in range(50)]
    chunks = summarize._chunk_lines([" ".join(words)], llm, budget_tokens=5)
    assert len(chunks) == 10
    assert all(len(c.split()) <= 5 for c in chunks)
    assert " ".join(chunks).split() == words


class CharLlama(FakeLlama):
    """One "token" per character -- stands in for text with no spaces at all
    (e.g. Chinese), where a word-boundary split alone can't help."""

    def tokenize(self, data: bytes, add_bos=False):
        return list(range(len(data.decode("utf-8")))) or [0]


def test_chunk_lines_splits_an_over_long_line_that_has_no_spaces():
    llm = CharLlama()
    line = "字" * 100
    chunks = summarize._chunk_lines([line], llm, budget_tokens=30)
    assert all(len(c) <= 30 for c in chunks)
    assert "".join(chunks) == line


def test_chunk_lines_keeps_short_lines_intact_around_a_split_one():
    llm = FakeLlama()
    lines = ["a b", " ".join(["x"] * 12), "c d"]
    chunks = summarize._chunk_lines(lines, llm, budget_tokens=5)
    assert all(len(c.split()) <= 5 for c in chunks)
    assert " ".join(chunks).split() == "a b".split() + ["x"] * 12 + "c d".split()


def test_chunk_lines_empty_input_returns_no_chunks():
    llm = FakeLlama()
    assert summarize._chunk_lines([], llm, budget_tokens=100) == []


# ---------------------------------------------------------------- _map_reduce_summarize: sizing branches

def test_short_transcript_uses_a_single_call_no_map_reduce():
    """A transcript that already fits in one call (item 6: "shorter than one
    chunk, no map-reduce needed") must go through exactly one *content*
    completion call using SUMMARY_SYSTEM_PROMPT, not the chunk/reduce
    machinery."""
    llm = FakeLlama()
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    result = summarize._map_reduce_summarize(llm, "Speaker 1: hi there", spec, None)

    # one overhead-measurement call (max_tokens=1, empty user content) plus
    # one real completion call -- both against SUMMARY_SYSTEM_PROMPT.
    real_calls = [c for c in llm.calls if c[1] != ""]
    assert len(real_calls) == 1
    assert "writes concise summaries of speaker-labelled" in real_calls[0][0]
    assert result == "fake-summary-2"


def test_single_line_transcript_summarized_directly():
    llm = FakeLlama()
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    result = summarize._map_reduce_summarize(llm, "Speaker 1: only one line", spec, None)
    assert result.startswith("fake-summary-")


def test_long_transcript_forces_map_reduce_with_multiple_chunks():
    """Sizes each transcript line to just over half of the real chunk budget
    (chunk_budget = N_CTX - chunk_overhead - MAX_TOKENS_CHUNK -
    SAFETY_MARGIN_TOKENS, all real, unmodified constants -- overhead is
    measured via FakeLlama's fixed usage.prompt_tokens=20) so two lines never
    fit together but one always does -- three transcript lines therefore
    deterministically become three separate chunks, without resorting to a
    degenerate/negative budget that would also break the reduce phase below
    it (see test_map_reduce_needs_multiple_reduce_passes for why that matters)."""
    llm = FakeLlama()
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    # chunk_budget = 8192 - 20 - 300 - 150 = 7722; each line is ~4002 "words"
    # (just over half) so 2 lines (~8004) overflow it but 1 (~4002) fits.
    line_text = " ".join(["w"] * 4000)
    transcript = "\n".join(f"Speaker {i % 2 + 1}: {line_text}" for i in range(3))

    result = summarize._map_reduce_summarize(llm, transcript, spec, None)

    chunk_calls = [c for c in llm.calls if "one excerpt from a longer" in c[0] and c[1]]
    assert len(chunk_calls) == 3, "expected one chunk-summary call per transcript line"
    assert isinstance(result, str) and result


class SmallContextLlama(FakeLlama):
    """A model loaded with load_model()'s smaller fallback context (4096
    instead of N_CTX=8192 -- what weak GPUs end up with)."""

    def __init__(self, n_ctx=4096, **kwargs):
        super().__init__(**kwargs)
        self._n_ctx = n_ctx
        self.max_tokens_seen = []

    def n_ctx(self):
        return self._n_ctx

    def create_chat_completion(self, messages, max_tokens=None, temperature=None):
        self.max_tokens_seen.append(max_tokens)
        return super().create_chat_completion(messages, max_tokens=max_tokens, temperature=temperature)


def _assert_every_call_fits(llm):
    for (system_prompt, user_content), max_tokens in zip(llm.calls, llm.max_tokens_seen):
        if user_content:
            assert len(user_content.split()) + max_tokens <= llm.n_ctx(), (
                f"a {len(user_content.split())}-token prompt + {max_tokens} output tokens "
                f"overflows the model's {llm.n_ctx()}-token context"
            )


def test_budget_follows_the_n_ctx_the_model_was_actually_loaded_with():
    """Regression (defect E): budgets assumed N_CTX=8192 even when the model
    was loaded with the 4096 fallback context -- this ~6000-token transcript
    was sent as one single call into a 4096-token window."""
    llm = SmallContextLlama(n_ctx=4096)
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    line = " ".join(["w"] * 3000)
    transcript = f"Speaker 1: {line}\nSpeaker 2: {line}"

    summarize._map_reduce_summarize(llm, transcript, spec, None)

    chunk_calls = [c for c in llm.calls if "one excerpt from a longer" in c[0] and c[1]]
    assert len(chunk_calls) == 2
    _assert_every_call_fits(llm)


def test_one_huge_live_transcript_row_is_split_to_fit_a_small_context():
    """The live-summary path: the whole live transcript arrives as a single
    row, i.e. a single line."""
    llm = SmallContextLlama(n_ctx=4096)
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    transcript = summarize._format_rows([{"time": "", "speaker_idx": None, "text": " ".join(["w"] * 10000)}])

    result = summarize._map_reduce_summarize(llm, transcript, spec, None)

    chunk_calls = [c for c in llm.calls if "one excerpt from a longer" in c[0] and c[1]]
    assert len(chunk_calls) >= 3
    assert sum(len(c[1].split()) for c in chunk_calls) >= 10000
    _assert_every_call_fits(llm)
    assert result


def test_prompt_too_big_for_the_context_raises_a_clear_error_instead_of_overflowing():
    llm = SmallContextLlama(n_ctx=400)
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    with pytest.raises(summarize.SummarizationError) as ei:
        summarize._map_reduce_summarize(llm, " ".join(["w"] * 1000), spec, None)
    assert "400" in str(ei.value)
    assert not [c for c in llm.calls if c[1]], "no generation call may be attempted"


class _RunawayLoop(BaseException):
    pass


def test_reduce_that_makes_no_progress_fails_cleanly_instead_of_looping_forever(monkeypatch):
    """With a small context the reduce budget can be smaller than what one
    reduce call itself returns -- every level would then produce as much
    text as it consumed, forever."""
    monkeypatch.setattr(summarize, "_prompt_overhead_tokens", lambda llm, tmpl: 0)
    wordy = " ".join(["s"] * 60)

    class Wordy(SmallContextLlama):
        def create_chat_completion(self, messages, max_tokens=None, temperature=None):
            if len(self.calls) > 200:
                raise _RunawayLoop()
            out = super().create_chat_completion(messages, max_tokens=max_tokens, temperature=temperature)
            out["choices"][0]["message"]["content"] = wordy
            return out

    llm = Wordy(n_ctx=1000)  # reduce_budget = 1000 - 800 - 150 = 50 < one 60-word summary
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    transcript = "\n".join(f"Speaker 1: {' '.join(['x'] * 400)}" for _ in range(3))

    with pytest.raises(summarize.SummarizationError):
        summarize._map_reduce_summarize(llm, transcript, spec, None)


def test_map_reduce_needs_multiple_reduce_passes(monkeypatch):
    """Item 6: "a transcript that needs multiple reduce passes" -- engineers
    a case where even the *partial* (chunk) summaries don't all fit in one
    final reduce call, forcing _map_reduce_summarize's while-loop to run a
    second reduce level before it can return.

    _prompt_overhead_tokens is pinned to 0 here so every budget is exact
    arithmetic on the real, unmodified MAX_TOKENS_CHUNK/MAX_TOKENS_FINAL/
    SAFETY_MARGIN_TOKENS constants instead of depending on the fake
    tokenizer's word-count approximation of a real prompt's overhead --
    with N_CTX=1000: chunk_budget=550 (packs the 4 lines below into exactly
    2 chunks), reduce_budget=50 (too small to combine 2 ~42-"word"
    chunk-summaries in one pass, forcing an intermediate reduce level before
    the two resulting short summaries finally fit together).

    Verified by counting REDUCE_SYSTEM_PROMPT-tagged calls with non-empty
    user content: 1 would mean "reduced directly in one pass", >=2 proves at
    least one intermediate level ran before the final call."""
    monkeypatch.setattr(summarize, "_prompt_overhead_tokens", lambda llm, tmpl: 0)
    monkeypatch.setattr(summarize, "N_CTX", 1000)
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]

    # Chunk-summary responses are deliberately non-trivial (40 words) so that
    # joining even two of them together overflows the tiny reduce_budget
    # above -- but short enough that once *those* get reduced down to plain
    # "fake-summary-N" markers, the second pass finally fits.
    partial = " ".join(["w"] * 40)
    llm = FakeLlama(response_for={"one excerpt from a longer": partial})

    line = " ".join(["x"] * 200)
    transcript = "\n".join(f"Speaker {i % 2 + 1}: {line}" for i in range(4))

    result = summarize._map_reduce_summarize(llm, transcript, spec, None)

    reduce_calls = [c for c in llm.calls if "combines several partial summaries" in c[0] and c[1]]
    assert len(reduce_calls) >= 2, (
        f"expected at least one intermediate reduce level plus a final call, "
        f"got {len(reduce_calls)} non-empty REDUCE_SYSTEM_PROMPT calls"
    )
    assert isinstance(result, str) and result


# ---------------------------------------------------------------- cancellation semantics
#
# See summarize.SummarizationCancelled's own docstring: cancellation is only
# checked *between* whole chunk/reduce-batch calls, never woven into a single
# blocking llama_cpp.create_chat_completion() call. The tests below pin down
# exactly what that means in practice, per the task's priority #1.

def test_cancellation_is_honored_between_chunks_not_mid_chunk(monkeypatch):
    """cancel_check() is False for the check before chunk 0, then True for
    the check before chunk 1 -- chunk 0 must be fully processed (its
    completion call actually happened and returned) before the cancellation
    is honored; chunk 1 and beyond must never be attempted."""
    # chunk_budget = 475 - 20 - 300 - 150 = 5 "tokens": one 4-word line per chunk
    monkeypatch.setattr(summarize, "N_CTX", 475)
    llm = FakeLlama()
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    transcript = "Speaker 1: line one\nSpeaker 2: line two\nSpeaker 1: line three"

    calls_made = {"n": 0}

    def cancel_check():
        calls_made["n"] += 1
        return calls_made["n"] > 1  # False the first time, True from then on

    with pytest.raises(summarize.SummarizationCancelled):
        summarize._map_reduce_summarize(llm, transcript, spec, None, cancel_check=cancel_check)

    chunk_calls = [c for c in llm.calls if "one excerpt from a longer" in c[0] and c[1]]
    assert len(chunk_calls) == 1, (
        "exactly chunk 0's completion should have run before cancellation was honored"
    )


def test_cancellation_never_interrupts_a_single_in_flight_call():
    """The flip side of the test above, from the *in-flight call's*
    perspective: even if something flips the cancel flag to True while
    create_chat_completion() is "running" (simulated via on_call, since
    FakeLlama's own call is synchronous), that one call still runs to
    completion and its result is used -- there is no cooperative
    interruption point inside a single call. This is what
    SummarizeWorker.stop()'s docstring means by "best-effort, not a true
    mid-generation abort", proven here at the engine level rather than only
    asserted in a docstring.

    Uses a transcript that fits in a single call (the plain, non-map-reduce
    branch) so there is exactly one cancellation check point in the whole
    call (immediately before the one completion call) and none after it --
    the cleanest possible demonstration that a flag flipped *during* that
    one call has nowhere left to be honored before the function returns."""
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    transcript = "Speaker 1: only line"

    cancel_flag = {"set": False}

    def on_call(_idx, _sys, user_content):
        if user_content:  # ignore the empty-content overhead-measurement call
            cancel_flag["set"] = True  # flips mid-"call", simulating a Stop click during generation

    llm = FakeLlama(on_call=on_call)
    result = summarize._map_reduce_summarize(
        llm, transcript, spec, None, cancel_check=lambda: cancel_flag["set"])

    # The single in-flight call was allowed to finish and its result used --
    # cancellation only takes effect on the *next* check point, and this
    # branch has none after the one real call, so it completes clean.
    assert isinstance(result, str) and result.startswith("fake-summary-")
    assert cancel_flag["set"] is True, "sanity check: the flag really did flip during the call"


def test_cancel_before_download_is_honored_before_load_model(monkeypatch, tmp_path):
    """summarize_transcript()'s own sequencing: cancellation is checked right
    after download_model() returns and BEFORE load_model() is ever called --
    proving download itself always runs to completion once started (no
    cancellation point inside download_model), but a cancellation requested
    before/during it is honored before the (potentially large) GPU load
    starts."""
    spec_key = summarize.DEFAULT_MODEL_KEY
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "fake.gguf")
    load_called = []
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: load_called.append(1))

    with pytest.raises(summarize.SummarizationCancelled):
        summarize.summarize_transcript(
            ROWS, spec_key, tmp_path / "out.txt", cancel_check=lambda: True)

    assert not load_called, "load_model() must never be called once cancellation is honored"


# ---------------------------------------------------------------- summarize_transcript: edge-case inputs

def test_empty_transcript_raises_before_ever_downloading(monkeypatch, tmp_path):
    def fail_if_called(*a, **k):
        raise AssertionError("download_model must not be called for an empty transcript")

    monkeypatch.setattr(summarize, "download_model", fail_if_called)
    with pytest.raises(summarize.SummarizationError, match="empty"):
        summarize.summarize_transcript([], summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")


def test_transcript_with_only_blank_text_rows_is_treated_as_empty(monkeypatch, tmp_path):
    rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "   "}]
    monkeypatch.setattr(summarize, "download_model", lambda *a, **k: pytest.fail("must not download"))
    with pytest.raises(summarize.SummarizationError, match="empty"):
        summarize.summarize_transcript(rows, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")


def test_unknown_model_key_raises_before_touching_rows(tmp_path):
    with pytest.raises(summarize.SummarizationError, match="Unknown summary model"):
        summarize.summarize_transcript(ROWS, "not-a-real-model-key", tmp_path / "out.txt")


# ---------------------------------------------------------------- summarize_transcript: end-to-end (mocked)

def test_summarize_transcript_writes_output_and_returns_text(monkeypatch, tmp_path):
    llm = FakeLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    out_path = tmp_path / "nested" / "out.summary.txt"
    result = summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, out_path)

    assert result
    assert out_path.read_text(encoding="utf-8") == result + "\n"
    assert llm.closed, "the loaded model must be closed after use to free VRAM promptly"


def test_generation_failure_during_the_overhead_probe_closes_model_and_is_wrapped(monkeypatch, tmp_path):
    """Former FINDING (P3): every real completion call goes through
    _complete(), which wraps a create_chat_completion() failure in a
    SummarizationError ("Summary generation failed: ..."), but the
    max_tokens=1 overhead probe in _prompt_overhead_tokens() -- called
    unconditionally before any real content call -- had no try/except of its
    own, so a native failure there reached the UI as a raw exception
    ("Unexpected error during summarization"). It is wrapped the same way
    now.

    The resource-cleanup half is pinned too: summarize_transcript()'s
    `finally: close()` around the whole map/reduce call still closes the
    loaded model on this path."""
    class RaisingLlama(FakeLlama):
        def create_chat_completion(self, *a, **k):
            raise RuntimeError("simulated native failure")

    llm = RaisingLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    with pytest.raises(summarize.SummarizationError, match="Summary generation failed: simulated native failure"):
        summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")

    assert llm.closed, "model must still be closed on the failure path (finally block)"


class ContextCheckingLlama(SmallContextLlama):
    """Mirrors llama-cpp-python's own guard in Llama._create_completion: a
    prompt that alone fills the context raises ValueError("Requested tokens
    (N) exceed context window of M") before anything is generated -- here
    on the overhead probe itself, the first call of every run."""

    def create_chat_completion(self, messages, max_tokens=None, temperature=None):
        prompt_tokens = sum(len(m["content"].split()) for m in messages)
        if prompt_tokens >= self._n_ctx:
            raise ValueError(f"Requested tokens ({prompt_tokens}) exceed context window of {self._n_ctx}")
        return super().create_chat_completion(messages, max_tokens=max_tokens, temperature=temperature)


def test_summary_prompt_alone_larger_than_the_context_raises_the_no_room_error():
    """A large template with the 4096 fallback context: the overhead probe
    overflowed and the UI showed a generic "Unexpected error"."""
    llm = ContextCheckingLlama(n_ctx=4096)
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    huge_prompt = summarize.SUMMARY_SYSTEM_PROMPT + " w" * 5000

    with pytest.raises(summarize.SummarizationError) as ei:
        summarize._map_reduce_summarize(llm, "Speaker 1: hi", spec, None, summary_prompt=huge_prompt)

    assert str(ei.value) == summarize._no_room_message(4096)
    assert isinstance(ei.value.__cause__, ValueError)
    assert not [c for c in llm.calls if c[1]], "no generation call may be attempted"


def test_summary_prompt_too_large_reaches_the_worker_as_a_clear_message(monkeypatch, tmp_path):
    """End to end through summarize_transcript() with a large user
    template: SummarizeWorker forwards SummarizationError text verbatim,
    anything else as "Unexpected error during summarization: ...", so the
    type is what decides what the user reads."""
    llm = ContextCheckingLlama(n_ctx=4096)
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)
    monkeypatch.setattr(summarize, "_final_template_body", lambda key, rows: "## Overview\n" + " w" * 5000)

    with pytest.raises(summarize.SummarizationError, match="4096-token context window"):
        summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")
    assert llm.closed


def test_generation_failure_during_the_real_completion_call_is_wrapped_correctly(monkeypatch, tmp_path):
    """Contrast case for the finding above: a native failure on the *real*
    content-generating call (as opposed to the overhead-measurement probe)
    goes through _complete()'s own try/except and IS correctly turned into a
    clear SummarizationError -- confirming the gap is specifically in
    _prompt_overhead_tokens(), not a general "nothing is ever wrapped"
    problem."""
    class RaisingOnRealCallLlama(FakeLlama):
        def create_chat_completion(self, messages, max_tokens=None, temperature=None):
            if messages[1]["content"]:  # only the real call, not the overhead probe
                raise RuntimeError("simulated native failure")
            return super().create_chat_completion(messages, max_tokens, temperature)

    llm = RaisingOnRealCallLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    with pytest.raises(summarize.SummarizationError, match="Summary generation failed"):
        summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")

    assert llm.closed


def test_output_write_failure_wraps_as_summarization_error_not_raw_oserror(monkeypatch, tmp_path):
    llm = FakeLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    def broken_mkdir(self, *a, **k):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(Path, "mkdir", broken_mkdir)

    with pytest.raises(summarize.SummarizationError, match="couldn't be saved"):
        summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "sub" / "out.txt")


def test_repeated_runs_close_each_model_and_do_not_accumulate_state(monkeypatch, tmp_path):
    """Item 7 (engine level): 5 sequential summarize_transcript() calls, each
    getting its own fresh mocked model -- none of summarize.py's own module
    state should accumulate anything (no cache of loaded models, no growing
    list anywhere), and every loaded model must be closed exactly once."""
    loaded = []

    def fake_load(*a, **k):
        llm = FakeLlama()
        loaded.append(llm)
        return llm

    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", fake_load)

    for i in range(5):
        result = summarize.summarize_transcript(
            ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / f"out{i}.txt")
        assert result

    assert len(loaded) == 5
    assert all(llm.closed for llm in loaded), "every run's model must be closed, not just the last one"


# ---------------------------------------------------------------- download_model

def test_download_model_wraps_network_failure(monkeypatch):
    import huggingface_hub

    def raising_download(*a, **k):
        raise OSError("simulated: could not reach huggingface.co")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", raising_download)
    monkeypatch.setattr(huggingface_hub, "scan_cache_dir", lambda: (_ for _ in ()).throw(RuntimeError("no cache")))

    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    with pytest.raises(summarize.SummarizationError, match=spec.repo_id):
        summarize.download_model(spec)


def test_download_model_downloads_every_part_and_returns_first_path(monkeypatch, tmp_path):
    import huggingface_hub

    spec = summarize.MODEL_CATALOG["qwen7b"]  # the multi-part entry
    assert len(spec.filenames) == 2
    downloaded = []

    def fake_download(repo_id, filename, revision, token=None):
        assert token is False  # public repo: never the user's token (E2)
        downloaded.append(filename)
        return str(tmp_path / filename)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fake_download)
    monkeypatch.setattr(huggingface_hub, "scan_cache_dir", lambda: (_ for _ in ()).throw(RuntimeError("no cache")))

    result = summarize.download_model(spec)
    assert downloaded == list(spec.filenames)
    assert result == tmp_path / spec.filenames[0]


def test_download_model_already_cached_skips_progress_events(monkeypatch, tmp_path):
    import huggingface_hub

    class FakeFile:
        def __init__(self, name):
            self.file_name = name

    class FakeRevision:
        def __init__(self, names):
            self.files = [FakeFile(n) for n in names]

    class FakeRepo:
        def __init__(self, repo_id, names):
            self.repo_id = repo_id
            self.revisions = [FakeRevision(names)]

    class FakeCacheInfo:
        def __init__(self, repos):
            self.repos = repos

    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    monkeypatch.setattr(
        huggingface_hub, "scan_cache_dir",
        lambda: FakeCacheInfo([FakeRepo(spec.repo_id, list(spec.filenames))]))
    monkeypatch.setattr(huggingface_hub, "hf_hub_download",
                         lambda repo_id, filename, revision, token=None: str(tmp_path / filename))

    events = []
    summarize.download_model(spec, progress_callback=lambda stage, pct: events.append((stage, pct)))
    assert events == [], "an already-fully-cached model must not emit download progress events"


# ---------------------------------------------------------------- load_model fallback ladder

def test_load_model_falls_back_gpu_smaller_ctx_then_cpu(monkeypatch, tmp_path):
    import llama_cpp

    attempts = []

    class FakeLlm:
        pass

    def fake_llama(model_path, n_gpu_layers, n_ctx, verbose):
        attempts.append((n_gpu_layers, n_ctx))
        if len(attempts) < 3:
            raise RuntimeError(f"simulated failure attempt {len(attempts)}")
        return FakeLlm()

    monkeypatch.setattr(llama_cpp, "Llama", fake_llama)
    result = summarize.load_model(tmp_path / "model.gguf", n_gpu_layers=-1, n_ctx=8192)

    assert isinstance(result, FakeLlm)
    assert attempts == [(-1, 8192), (-1, 4096), (0, 4096)]


def test_load_model_all_attempts_fail_raises_clear_summarization_error(monkeypatch, tmp_path):
    import llama_cpp

    def always_fails(*a, **k):
        raise RuntimeError("simulated CUDA OOM")

    monkeypatch.setattr(llama_cpp, "Llama", always_fails)
    with pytest.raises(summarize.SummarizationError, match="GPU or CPU"):
        summarize.load_model(tmp_path / "model.gguf")


# ---------------------------------------------------------------- _render_sentinels:
# sentinel-collision fix (P2, security audit 2026-09-05). See the long
# comment above the *_SYSTEM_PROMPT constants and _render_sentinels' own
# docstring: the bug was a *chain* of sequential .replace() calls re-scanning
# the whole string (including text just spliced in from a user-authored
# template file) after each substitution. _render_sentinels() replaced that
# with one re.sub() pass over the pristine template constant, whose
# replacement text is never rescanned within the same call.

def _old_buggy_chained_replace(template: str, **values: str) -> str:
    """Reconstruction of the PRE-FIX composition this module used to use --
    a plain chain of sequential .replace() calls, each re-scanning the
    *entire* string produced by the previous one. Not imported from
    summarize.py (the buggy code no longer exists there); reconstructed here
    only so the contrast test below can prove the adversarial input actually
    distinguishes fixed-vs-broken behavior, rather than merely describing
    current behavior as correct by construction."""
    result = template
    for key, value in values.items():
        result = result.replace(key, value)
    return result


# A template body containing a literal, plain-prose occurrence of two of the
# app's own sentinel token *shapes* -- exactly the case the audit describes:
# a user template that documents this app's own placeholder scheme, or just
# coincidentally uses that exact token shape in its own instructions.
_ADVERSARIAL_TEMPLATE_BODY = (
    "## Custom Section\n"
    "Explain what __GLOSSARY__ means in your own words as an example, and "
    "note that __TEMPLATE_STRUCTURE__ is a placeholder name, not literal "
    "content.\n"
)
_TEST_GLOSSARY_TEXT = "\n\nDomain context, use this terminology correctly: Kotlin, Java."

_ANDROID_GLOSSARY_TEXT = (
    "Technical conversation of an Android developer. Terms: Kotlin, Java, "
    "Jetpack Compose, Coroutines, Flow, StateFlow, LiveData, ViewModel, "
    "Activity, Fragment, Lifecycle, Room, Retrofit, OkHttp, Dagger, Hilt, "
    "Koin, Gradle, Multiplatform, KMP, Clean Architecture, MVVM, MVI, "
    "RecyclerView, Espresso, JUnit, Mockito, Proguard, ANR, Play Console."
)


def test_render_sentinels_does_not_rescan_spliced_in_untrusted_content():
    """Direct pin on _render_sentinels(): a template body containing literal
    "__GLOSSARY__"/"__TEMPLATE_STRUCTURE__"-shaped text must survive
    unchanged in the rendered prompt -- it must NOT receive a second,
    unintended substitution just because it happens to look like a sentinel
    once spliced in."""
    rendered = summarize._render_sentinels(
        summarize.SUMMARY_SYSTEM_PROMPT,
        __TEMPLATE_STRUCTURE__=_ADVERSARIAL_TEMPLATE_BODY,
        __GLOSSARY__=_TEST_GLOSSARY_TEXT,
    )

    # The user's own sentence must come through byte-for-byte, including its
    # literal sentinel-shaped substrings -- untouched by a second pass.
    assert (
        "Explain what __GLOSSARY__ means in your own words as an example, and "
        "note that __TEMPLATE_STRUCTURE__ is a placeholder name, not literal "
        "content." in rendered
    )

    # The real glossary text must appear exactly once -- where the template
    # constant's own (single, original) __GLOSSARY__ sentinel sits -- never
    # duplicated into the middle of the user's own section.
    assert rendered.count(_TEST_GLOSSARY_TEXT) == 1

    # And it must land at the very end of the rendered prompt -- the
    # template constant's own __GLOSSARY__ sentinel is the last token in
    # SUMMARY_SYSTEM_PROMPT ("__TEMPLATE_STRUCTURE____GLOSSARY__"), so this
    # proves the substitution happened at the position the *constant*
    # specifies, not at the position embedded inside the untrusted content.
    assert rendered.endswith(_TEST_GLOSSARY_TEXT)


def test_old_chained_replace_would_have_corrupted_this_exact_adversarial_case():
    """Contrast test: runs the exact same adversarial input through the
    reconstructed PRE-FIX chained-.replace() composition and proves it
    actually reproduces the corruption the audit described -- confirming the
    test above is a real regression pin (fails on old code, passes on new),
    not one that would have passed against the old bug too."""
    buggy = _old_buggy_chained_replace(
        summarize.SUMMARY_SYSTEM_PROMPT,
        __TEMPLATE_STRUCTURE__=_ADVERSARIAL_TEMPLATE_BODY,
        __GLOSSARY__=_TEST_GLOSSARY_TEXT,
    )

    # Sanity check that the reconstruction really does reproduce the known
    # bug -- if this fails, the "old" reconstruction below doesn't match the
    # described collision and the contrast is meaningless. __GLOSSARY__ is
    # the second key in the chain (matching the real call order in
    # _render_system_prompts: __TEMPLATE_STRUCTURE__ then __GLOSSARY__), so
    # its .replace() pass is the one that rescans the just-spliced-in
    # template body and corrupts the literal "__GLOSSARY__" text inside it.
    assert "Explain what __GLOSSARY__ means" not in buggy, (
        "sanity check failed: the old-code reconstruction didn't reproduce "
        "the described sentinel collision"
    )
    # By contrast, the user's own literal "__TEMPLATE_STRUCTURE__" text
    # SURVIVES intact even in the old buggy chain -- not because that code
    # was safe, but because __TEMPLATE_STRUCTURE__'s own .replace() call
    # already ran and completed *before* the template body (containing that
    # literal text) was even spliced into the string; the chain never
    # revisits an earlier key. This asymmetry is exactly why the bug was
    # order-dependent and easy to miss in review: only a sentinel whose
    # substitution runs AFTER the one that splices in untrusted content is
    # at risk from that specific chain -- the single-pass fix protects
    # against the whole class regardless of substitution order.
    assert (
        "note that __TEMPLATE_STRUCTURE__ is a placeholder name, not literal "
        "content." in buggy
    )

    # The real glossary text ends up duplicated: once where it belongs, once
    # spliced into the middle of the user's own section (corrupting the
    # user's own sentence there).
    assert buggy.count(_TEST_GLOSSARY_TEXT) == 2

    # The CURRENT code does not have this problem for the identical input:
    fixed = summarize._render_sentinels(
        summarize.SUMMARY_SYSTEM_PROMPT,
        __TEMPLATE_STRUCTURE__=_ADVERSARIAL_TEMPLATE_BODY,
        __GLOSSARY__=_TEST_GLOSSARY_TEXT,
    )
    assert "Explain what __GLOSSARY__ means in your own words as an example" in fixed
    assert fixed.count(_TEST_GLOSSARY_TEXT) == 1


def test_render_system_prompts_end_to_end_with_a_hostile_user_template(monkeypatch, tmp_path):
    """Integration-level pin, exercising the real path a hostile/careless
    user template travels: Settings -> "Add template..." (add_user_template,
    which itself just delegates to validate_template_file -- no sentinel
    content check there, by design, since __GLOSSARY__-shaped text in a
    user's own prose is legitimate content, not something to reject) ->
    load_template_body -> _render_system_prompts -> summarize_transcript's
    actual completion calls. Proves the fix holds at the level the GUI
    actually exercises it, not just at the _render_sentinels() unit level."""
    user_templates_dir = tmp_path / "user_templates"
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    template_src = tmp_path / "hostile.md"
    template_src.write_text(_ADVERSARIAL_TEMPLATE_BODY, encoding="utf-8")
    info = summarize.add_user_template(template_src)

    llm = FakeLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    # glossary_text=_ANDROID_GLOSSARY_TEXT gives a real, non-empty
    # __GLOSSARY__ value -- the exact ingredient the collision needs to be
    # observable end-to-end. summarize.py no longer looks presets up by id
    # itself (see its module docstring) -- the caller (gui_pyside/task_tab.py
    # in the real app) is responsible for resolving the id to this text.
    summarize.summarize_transcript(
        ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt",
        template_key=info.key, glossary_text=_ANDROID_GLOSSARY_TEXT,
    )

    real_calls = [c for c in llm.calls if c[1] != ""]
    assert len(real_calls) == 1
    system_prompt = real_calls[0][0]

    # The user's own instructional sentence, sentinel-shaped substrings and
    # all, must appear byte-for-byte in what the model actually receives.
    assert (
        "Explain what __GLOSSARY__ means in your own words as an example, and "
        "note that __TEMPLATE_STRUCTURE__ is a placeholder name, not literal "
        "content." in system_prompt
    )
    android_glossary = summarize._glossary_instruction(_ANDROID_GLOSSARY_TEXT)
    assert system_prompt.count(android_glossary) == 1


def test_llama_cpp_import_failure_propagates_uncaught_not_wrapped(monkeypatch, tmp_path):
    """FINDING (P3, fix owner: local-ai-app-tech-lead): load_model()'s own
    `from llama_cpp import Llama` line sits OUTSIDE the try/except
    fallback-ladder loop right below it (GPU -> smaller context -> CPU) --
    if importing the llama_cpp package itself fails, that raw exception
    propagates straight out of load_model() (and summarize_transcript(),
    which has no try/except around its own `llm = load_model(model_path)`
    call either), completely bypassing the clear, actionable
    SummarizationError message load_model() gives for every *other* load
    failure it successfully catches ("The GPU may be out of memory... or the
    downloaded file may be corrupted...").

    Not a hypothetical: reproduced live on this exact machine/venv while
    writing this test -- `import llama_cpp` genuinely raised
    `RuntimeError: Failed to load shared library 'llama.dll':
    [WinError 1455] The paging file is too small for this operation to
    complete` under real memory pressure from other processes at the time.
    SummarizeWorker.run()'s last-resort `except Exception` still stops this
    from crashing the whole GUI (see summarize.py's own module docstring for
    the *other*, uncatchable native-abort risk that last-resort catch can't
    help with) -- but the user sees this raw, untranslated Windows error
    text verbatim instead of a clear message telling them what to actually
    do about it."""
    import builtins
    real_import = builtins.__import__

    def flaky_import(name, *args, **kwargs):
        if name == "llama_cpp":
            raise RuntimeError(
                "Failed to load shared library 'llama.dll': [WinError 1455] "
                "The paging file is too small for this operation to complete"
            )
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", flaky_import)

    with pytest.raises(RuntimeError, match="WinError 1455"):
        summarize.load_model(tmp_path / "model.gguf")


# ---------------------------------------------------------------- template file size cap
#
# MAX_TEMPLATE_FILE_BYTES (P3, security audit 2026-09-05): gates a template
# file's acceptance in two places -- validate_template_file() (the "Add
# template..." button's entry gate) and defensively again in
# load_template_body() (for a file that reached USER_TEMPLATES_DIR some
# other way, e.g. hand-copied). Both check Path.stat().st_size BEFORE
# reading any file content. Both use a strict `>` comparison against the
# limit (read directly from summarize.py, not assumed) -- so a file of
# exactly MAX_TEMPLATE_FILE_BYTES bytes is accepted, and only
# MAX_TEMPLATE_FILE_BYTES + 1 bytes and up is rejected.

def _content_of_exact_byte_size(n: int) -> str:
    """ASCII content of exactly `n` bytes when written with encoding="utf-8"
    (every character below is 1 byte), non-whitespace throughout so
    .strip() never empties it -- a heading plus filler that a real template
    could plausibly contain, not just an opaque blob."""
    heading = "## Section\n"
    filler_len = n - len(heading)
    assert filler_len >= 0
    return heading + ("a" * filler_len)


def test_validate_template_file_accepts_file_exactly_at_the_byte_limit(tmp_path):
    path = tmp_path / "exact.md"
    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES)
    path.write_bytes(content.encode("utf-8"))
    assert path.stat().st_size == summarize.MAX_TEMPLATE_FILE_BYTES

    summarize.validate_template_file(path)  # must not raise


def test_validate_template_file_rejects_file_one_byte_over_the_limit(tmp_path):
    path = tmp_path / "over.md"
    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + 1)
    path.write_bytes(content.encode("utf-8"))
    assert path.stat().st_size == summarize.MAX_TEMPLATE_FILE_BYTES + 1

    with pytest.raises(summarize.TemplateError, match=str(summarize.MAX_TEMPLATE_FILE_BYTES)):
        summarize.validate_template_file(path)


def test_validate_template_file_oversized_never_reads_file_content(tmp_path, monkeypatch):
    """Rejection must happen from stat() alone -- not silently truncated,
    not silently accepted, and not by reading the whole (potentially huge)
    file into memory first just to reject it."""
    path = tmp_path / "over.md"
    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + 1)
    path.write_bytes(content.encode("utf-8"))

    def fail_if_called(self, *a, **k):
        raise AssertionError("read_text must not be called once the size check rejects the file")

    monkeypatch.setattr(Path, "read_text", fail_if_called)

    with pytest.raises(summarize.TemplateError):
        summarize.validate_template_file(path)


def test_add_user_template_rejects_oversized_source_and_never_copies_it(tmp_path, monkeypatch):
    """End-to-end for the "Add template..." button's actual entry point:
    add_user_template() must reject an oversized source file (via
    validate_template_file()) BEFORE shutil.copyfile ever runs -- an
    oversized file must never land in USER_TEMPLATES_DIR at all, not even a
    truncated copy of it."""
    user_templates_dir = tmp_path / "user_templates"
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    source = tmp_path / "big.md"
    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + 1)
    source.write_bytes(content.encode("utf-8"))

    with pytest.raises(summarize.TemplateError, match=str(summarize.MAX_TEMPLATE_FILE_BYTES)):
        summarize.add_user_template(source)

    assert not user_templates_dir.exists() or list(user_templates_dir.glob("*.md")) == [], (
        "an oversized template must never be copied into USER_TEMPLATES_DIR, "
        "not even partially"
    )


def test_load_template_body_accepts_user_template_exactly_at_the_byte_limit(tmp_path, monkeypatch):
    user_templates_dir = tmp_path / "user_templates"
    user_templates_dir.mkdir()
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES)
    (user_templates_dir / "exact.md").write_bytes(content.encode("utf-8"))

    body = summarize.load_template_body("exact")
    assert body == content.strip()


def test_load_template_body_rejects_user_template_one_byte_over_the_limit(tmp_path, monkeypatch):
    """Defense-in-depth path: a file that reached USER_TEMPLATES_DIR some way
    OTHER than add_user_template()'s own gate (hand-copied directly into
    %APPDATA%\\Scribby\\summary_templates\\) must still be rejected here,
    not silently loaded and used to build a prompt that could then blow past
    N_CTX (see MAX_TEMPLATE_FILE_BYTES' own docstring)."""
    user_templates_dir = tmp_path / "user_templates"
    user_templates_dir.mkdir()
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + 1)
    (user_templates_dir / "over.md").write_bytes(content.encode("utf-8"))

    with pytest.raises(summarize.TemplateError, match=str(summarize.MAX_TEMPLATE_FILE_BYTES)):
        summarize.load_template_body("over")


def test_load_template_body_oversized_user_template_never_reads_file_content(tmp_path, monkeypatch):
    user_templates_dir = tmp_path / "user_templates"
    user_templates_dir.mkdir()
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + 1)
    (user_templates_dir / "over.md").write_bytes(content.encode("utf-8"))

    def fail_if_called(self, *a, **k):
        raise AssertionError("read_text must not be called once the size check rejects the file")

    monkeypatch.setattr(Path, "read_text", fail_if_called)

    with pytest.raises(summarize.TemplateError):
        summarize.load_template_body("over")


def test_load_template_body_oversized_user_template_does_not_fall_back_silently(tmp_path, monkeypatch):
    """An oversized user template must raise TemplateError outright -- it
    must NOT be treated the same as an *unresolvable* key (which falls back
    to the built-in default, logging a warning -- see load_template_body's
    own docstring). Silently substituting the default here would hide the
    oversized-file problem from the user instead of surfacing it."""
    user_templates_dir = tmp_path / "user_templates"
    user_templates_dir.mkdir()
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + 1)
    (user_templates_dir / "over.md").write_bytes(content.encode("utf-8"))

    with pytest.raises(summarize.TemplateError, match="over the"):
        summarize.load_template_body("over")


# ---------------------------------------------------------------- 2026-09-16: action-items feature removal
#
# gui_pyside/action_items.py (parsing/grounding), the "Action items" tab in
# TranscriptWindow, and the "Export action items" button were all deleted;
# _format_rows() was reverted to NOT prefix transcript lines with
# [HH:MM:SS] timestamps (that prefixing only existed to support action-item
# timestamp grounding). Adversarial concern per the task: a user's own
# custom summary template (Settings -> "Add template...", saved BEFORE this
# removal) can still contain an "## Action items" heading -- that heading is
# just a user file on disk, nothing deleted it or rewrote it. Since
# _final_template_body() only ever special-cases a section named
# "Participants" (auto-omitted for a single-speaker transcript), an
# "## Action items" section in a user template is never stripped, gated, or
# specially validated -- it flows straight into the rendered prompt like any
# other section the model is told to follow. There is no longer any
# gui_pyside code that tries to *parse* that section back out of the
# resulting summary text (see task_tab.py's TranscriptWindow._render_summary,
# which just displays the summary's markdown text verbatim) -- so the worst
# case for a leftover "## Action items" heading is "the model writes an
# Action items section like it's asked to, and it's shown as plain text",
# not a crash.

_ACTION_ITEMS_TEMPLATE_BODY = (
    "## Overview\n"
    "2-3 sentences.\n\n"
    "## Action items\n"
    "Under each item, cite the nearest [HH:MM:SS] timestamp this was "
    "discussed at.\n"
)


def test_custom_template_with_a_leftover_action_items_heading_still_summarizes_without_crashing(
    monkeypatch, tmp_path,
):
    """End-to-end (mocked LLM): a pre-existing user template that still has
    an '## Action items' section (written before the feature was removed,
    never touched by the removal since user templates are just files on
    disk) must not crash summarize_transcript() -- the now-deleted
    action_items.py module is never imported or looked up by key/heading
    name anywhere in this path."""
    user_templates_dir = tmp_path / "user_templates"
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)
    template_src = tmp_path / "old_action_items_template.md"
    template_src.write_text(_ACTION_ITEMS_TEMPLATE_BODY, encoding="utf-8")
    info = summarize.add_user_template(template_src)

    llm = FakeLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    result = summarize.summarize_transcript(
        ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt", template_key=info.key,
    )
    assert result  # completed, no exception


def test_action_items_heading_is_never_specially_stripped_or_gated(tmp_path, monkeypatch):
    """Contrast with the 'Participants' section (auto-omitted for a
    single-speaker transcript, see _final_template_body's docstring): an
    '## Action items' section is NOT special-cased at all post-removal --
    it survives into the rendered template body unconditionally, including
    for a single-speaker transcript where 'Participants' would have been
    dropped. Pins that the removal didn't leave a half-wired special case
    (stripped sometimes, kept other times) behind."""
    user_templates_dir = tmp_path / "user_templates"
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)
    body_with_both = (
        "## Action items\nSome instruction.\n\n"
        "## Participants\nSome instruction.\n"
    )
    template_src = tmp_path / "both_sections.md"
    template_src.write_text(body_with_both, encoding="utf-8")
    info = summarize.add_user_template(template_src)

    single_speaker_rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "solo"}]
    rendered = summarize._final_template_body(info.key, single_speaker_rows)

    assert "Action items" in rendered
    assert "Participants" not in rendered  # still auto-omitted, unrelated to this removal


def test_format_rows_output_has_no_timestamp_prefix_of_any_kind(monkeypatch, tmp_path):
    """Reverted behavior pin: _format_rows() must never emit a leading
    [HH:MM:SS]-shaped prefix on any line, regardless of what's in row["time"]
    -- that prefixing existed ONLY to support action-item timestamp
    grounding (deleted feature) and was explicitly reverted, not merely
    happening to still work. A regex sweep (not just the exact fixture
    string already covered by test_format_rows_labels_speakers_and_drops_timestamps)
    guards against a future change reintroducing any bracketed-time prefix
    shape."""
    import re

    rows = [
        {"time": "01:23:45", "speaker_idx": 0, "text": "first line"},
        {"time": "00:00:00", "speaker_idx": 1, "text": "second line"},
        {"time": "99:99:99", "speaker_idx": 0, "text": "third line, malformed time field"},
    ]
    text = summarize._format_rows(rows)
    assert not re.search(r"\[\d{1,3}:\d{2}:\d{2}\]", text), (
        f"a [HH:MM:SS]-shaped prefix leaked into _format_rows() output: {text!r}"
    )


def test_gui_pyside_action_items_module_no_longer_exists():
    """Structural guard against the module being silently reintroduced (or a
    stray leftover copy resurrected by a bad merge) without a deliberate
    decision -- this test documents the removal as an intentional, current
    fact rather than an unstated assumption other tests rely on implicitly."""
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("action_items")


def test_no_source_file_references_the_deleted_action_items_module():
    """Catches a leftover `import action_items` / `from action_items import
    ...` anywhere in gui_pyside's own source (as opposed to test files,
    which legitimately mention the old name in historical docstrings/
    comments like this one) -- a real leftover import would raise
    ModuleNotFoundError the moment that module got imported, but only for
    whichever code path actually exercises it; this is a static, always-on
    guard instead of depending on some test happening to hit that path."""
    import pathlib
    import re

    gui_pyside_dir = pathlib.Path(__file__).resolve().parent.parent
    offenders = []
    for py_file in gui_pyside_dir.glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        if re.search(r"^\s*(import action_items\b|from action_items\b)", text, re.MULTILINE):
            offenders.append(py_file.name)
    assert offenders == [], f"leftover action_items import(s) found in: {offenders}"
