# coding: utf-8
"""Unit-level tests for summarize.py's own functions -- no GUI, no real
llama_cpp/GPU, no real network. summarize.py has zero GUI imports (see its
module docstring) so it's exercised directly, the same "test the engine, not
the shell" split this codebase already uses for transcribe_with_speakers.py
(see the top-level tests/ suite).

Every test below mocks the network/GPU calls (huggingface_hub.hf_hub_download/
scan_cache_dir) and replaces the llama_cpp module, whose CUDA build cannot be
imported on a machine without the CUDA libraries -- a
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
import sys
from pathlib import Path
from types import SimpleNamespace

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
    ("", "ru"),  # no letters at all: 0 cyrillic >= 0 latin
    ("аб cd", "ru"),  # an exact tie is documented to resolve to Russian (cyrillic >= latin)
])
def test_detect_dominant_language_clear_cases(text, expected):
    assert summarize._detect_dominant_language(text) == expected


def test_language_instruction_names_the_language_explicitly():
    instr = summarize._language_instruction("Привет мир")
    assert "Russian" in instr
    assert "IMPORTANT" in instr


# ---------------------------------------------------------------- fits_in_vram_gb

@pytest.mark.parametrize("model_gb,vram_gb,fits", [
    (999.0, None, True),  # unknown VRAM fails open
    (3.0, 12.0, True),
    (11.0, 12.0, False),
    (8.5, 10.0, True),  # boundary: 8.5 <= 10 * 0.85
    (8.51, 10.0, False),
])
def test_fits_in_vram_gb_uses_an_85_percent_margin(model_gb, vram_gb, fits):
    assert summarize.fits_in_vram_gb(_spec(approx_vram_gb=model_gb), vram_gb) is fits


# ---------------------------------------------------------------- _format_rows

@pytest.mark.parametrize("rows,expected", [
    # Timestamps are dropped, see _format_rows()'s docstring.
    (ROWS, "Speaker 1: Hello, how are you?\nSpeaker 2: Doing fine, thanks."),
    (ROWS + [{"time": "00:00:09", "speaker_idx": 0, "text": "   "}],
     "Speaker 1: Hello, how are you?\nSpeaker 2: Doing fine, thanks."),
    ([{"time": "00:00:01", "speaker_idx": None, "text": "unattributed"}], "Unknown: unattributed"),
    ([], ""),
])
def test_format_rows_labels_speakers_and_skips_blank_lines(rows, expected):
    assert summarize._format_rows(rows) == expected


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


def test_raised_output_limits_leave_room_for_the_text_in_the_fallback_context(monkeypatch):
    """The full 1600 tokens next to a 2400-token prompt would make the reduce
    budget negative in a 4096 context, and the run would fail. The chunk limit
    stays at 600: Qwen3.5-4B's chunk summaries were cut off at 341."""
    monkeypatch.setattr(summarize, "_prompt_overhead_tokens", lambda llm, tmpl: 2400)
    llm = SmallContextLlama(n_ctx=4096)
    transcript = "\n".join(f"Speaker 1: {' '.join(['w'] * 900)}" for _ in range(3))

    assert summarize._map_reduce_summarize(llm, transcript, _spec(max_tokens_final=1600, max_tokens_chunk=600), None)

    assert all(2400 + len(user.split()) + limit <= 4096
               for (_, user), limit in zip(llm.calls, llm.max_tokens_seen))
    assert llm.max_tokens_seen[0] == 600, "the first call summarizes a chunk"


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

@pytest.mark.parametrize("rows", [[], [{"time": "00:00:01", "speaker_idx": 0, "text": "   "}]])
def test_empty_transcript_raises_before_ever_downloading(monkeypatch, tmp_path, rows):
    monkeypatch.setattr(summarize, "download_model", lambda *a, **k: pytest.fail("must not download"))
    with pytest.raises(summarize.SummarizationError, match="empty"):
        summarize.summarize_transcript(rows, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")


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


class ThinkingLlama(FakeLlama):
    """The parts of llama_cpp.Llama that _disable_thinking() reads."""

    chat_handler = None
    _model = SimpleNamespace(token_get_text=lambda token: "<eos>")

    def __init__(self, metadata):
        super().__init__()
        self.metadata = metadata

    def token_eos(self):
        return 7


@pytest.fixture
def summarize_with(monkeypatch, tmp_path):
    """Runs summarize_transcript() on `llm`; llama_cpp's formatter echoes what it is called with."""
    formats = SimpleNamespace(
        Jinja2ChatFormatter=lambda template, **_: lambda **kwargs: (template, kwargs),
        chat_formatter_to_chat_completion_handler=lambda formatter: formatter)
    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(llama_chat_format=formats))
    monkeypatch.setattr(summarize, "ensure_llama_runtime", lambda: None)
    monkeypatch.setattr(summarize, "download_model", lambda *a, **k: tmp_path / "model.gguf")

    def run(llm, model_key):
        monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)
        return summarize.summarize_transcript(ROWS, model_key, tmp_path / "out.txt")

    return run


@pytest.mark.parametrize("model_key,switched_off", [
    ("qwen35_9b", True), ("qwen35_4b", True), ("qwen7b", False), ("vikhr1_5b", False),
])
def test_thinking_is_switched_off_only_for_models_that_think(summarize_with, model_key, switched_off):
    llm = ThinkingLlama({"tokenizer.chat_template": "TEMPLATE"})
    summarize_with(llm, model_key)
    if switched_off:
        assert llm.chat_handler(messages=[]) == ("TEMPLATE", {"messages": [], "enable_thinking": False})
    else:
        assert llm.chat_handler is None


def test_thinking_model_without_a_chat_template_is_an_error(summarize_with):
    llm = ThinkingLlama({})
    with pytest.raises(summarize.SummarizationError, match="no chat template"):
        summarize_with(llm, "qwen35_9b")
    assert llm.calls == [] and llm.closed


@pytest.mark.parametrize("failing_call", ["overhead_probe", "real_completion"])
def test_generation_failure_closes_the_model_and_is_wrapped(monkeypatch, tmp_path, failing_call):
    """The max_tokens=1 overhead probe (empty user content, first call of
    every run) had no wrapping of its own once (a P3 finding): a native
    failure there reached the UI as "Unexpected error during summarization"."""
    class RaisingLlama(FakeLlama):
        def create_chat_completion(self, messages, max_tokens=None, temperature=None):
            if failing_call == "overhead_probe" or messages[1]["content"]:
                raise RuntimeError("simulated native failure")
            return super().create_chat_completion(messages, max_tokens, temperature)

    llm = RaisingLlama()
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)

    with pytest.raises(summarize.SummarizationError, match="Summary generation failed: simulated native failure"):
        summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")

    assert llm.closed, "model must still be closed on the failure path (finally block)"
    # Only calls that returned are recorded: the probe (empty user content) succeeded or not.
    assert [bool(user) for _, user in llm.calls] == ([] if failing_call == "overhead_probe" else [False])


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


def test_summary_prompt_too_large_reaches_the_worker_as_a_clear_message(monkeypatch, tmp_path):
    """A large user template with the 4096 fallback context: the overhead
    probe overflowed and the UI showed a generic "Unexpected error".
    SummarizeWorker forwards SummarizationError text verbatim, anything else
    as "Unexpected error during summarization: ...", so the type decides
    what the user reads."""
    llm = ContextCheckingLlama(n_ctx=4096)
    monkeypatch.setattr(summarize, "download_model", lambda spec, progress_callback=None, offline=False: tmp_path / "model.gguf")
    monkeypatch.setattr(summarize, "load_model", lambda *a, **k: llm)
    monkeypatch.setattr(summarize, "_final_template_body", lambda key, rows: "## Overview\n" + " w" * 5000)

    with pytest.raises(summarize.SummarizationError) as ei:
        summarize.summarize_transcript(ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt")
    assert str(ei.value) == summarize._no_room_message(4096)
    assert "this model's 4096-token context window" in str(ei.value)
    assert ei.value.code == "context_too_small" and ei.value.params == {"tokens": 4096}
    assert isinstance(ei.value.__cause__, ValueError)
    assert not [c for c in llm.calls if c[1]], "no generation call may be attempted"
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
    # An unreadable HF cache counts as "not cached".
    monkeypatch.setattr(huggingface_hub, "scan_cache_dir", lambda: (_ for _ in ()).throw(RuntimeError("no cache")))

    result = summarize.download_model(spec)
    assert downloaded == list(spec.filenames)
    assert result == tmp_path / spec.filenames[0]


# ---------------------------------------------------------------- load_model fallback ladder

def test_load_model_falls_back_gpu_smaller_ctx_then_cpu(monkeypatch, tmp_path):
    attempts = []

    class FakeLlm:
        pass

    def fake_llama(model_path, n_gpu_layers, n_ctx, verbose):
        attempts.append((n_gpu_layers, n_ctx))
        if len(attempts) < 3:
            raise RuntimeError(f"simulated failure attempt {len(attempts)}")
        return FakeLlm()

    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(Llama=fake_llama))
    result = summarize.load_model(tmp_path / "model.gguf", n_gpu_layers=-1, n_ctx=8192)

    assert isinstance(result, FakeLlm)
    assert attempts == [(-1, 8192), (-1, 4096), (0, 4096)]


def test_load_model_all_attempts_fail_raises_clear_summarization_error(monkeypatch, tmp_path):
    def always_fails(*a, **k):
        raise RuntimeError("simulated CUDA OOM")

    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(Llama=always_fails))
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

_SAMPLE_GLOSSARY_TEXT = (
    "Technical conversation of a platform team. Terms: PostgreSQL, Redis, "
    "Kubernetes, gRPC, Terraform, Prometheus, Grafana, OpenTelemetry."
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

    # glossary_text=_SAMPLE_GLOSSARY_TEXT gives a real, non-empty
    # __GLOSSARY__ value -- the exact ingredient the collision needs to be
    # observable end-to-end. summarize.py no longer looks presets up by id
    # itself (see its module docstring) -- the caller (gui_pyside/task_tab.py
    # in the real app) is responsible for resolving the id to this text.
    summarize.summarize_transcript(
        ROWS, summarize.DEFAULT_MODEL_KEY, tmp_path / "out.txt",
        template_key=info.key, glossary_text=_SAMPLE_GLOSSARY_TEXT,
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
    sample_glossary = summarize._glossary_instruction(_SAMPLE_GLOSSARY_TEXT)
    assert system_prompt.count(sample_glossary) == 1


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


@pytest.mark.parametrize("gate", ["validate_template_file", "load_template_body"])
@pytest.mark.parametrize("extra_bytes", [0, 1])
def test_template_size_limit_is_inclusive_and_checked_before_reading(tmp_path, monkeypatch, gate, extra_bytes):
    """load_template_body() checks again for a file that reached the user
    templates folder another way (hand-copied); an oversized file raises there
    instead of falling back to the default template."""
    user_templates_dir = tmp_path / "user_templates"
    user_templates_dir.mkdir()
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)
    path = user_templates_dir / "t.md"
    content = _content_of_exact_byte_size(summarize.MAX_TEMPLATE_FILE_BYTES + extra_bytes)
    path.write_bytes(content.encode("utf-8"))
    assert path.stat().st_size == summarize.MAX_TEMPLATE_FILE_BYTES + extra_bytes
    check = (lambda: summarize.validate_template_file(path)) if gate == "validate_template_file" \
        else (lambda: summarize.load_template_body("t"))

    if not extra_bytes:
        body = check()
        if gate == "load_template_body":
            assert body == content.strip()
        return

    def fail_if_called(self, *a, **k):
        raise AssertionError("read_text must not be called once the size check rejects the file")

    monkeypatch.setattr(Path, "read_text", fail_if_called)
    # load_template_body's own wording ("over the") proves it raised instead of falling back.
    message = str(summarize.MAX_TEMPLATE_FILE_BYTES) if gate == "validate_template_file" \
        else f"over the {summarize.MAX_TEMPLATE_FILE_BYTES}"
    with pytest.raises(summarize.TemplateError, match=message):
        check()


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


# ---------------------------------------------------------------- user template sections

def test_only_the_participants_section_is_dropped_for_a_single_speaker(tmp_path, monkeypatch):
    """Only a "Participants" section is special: dropped for a single speaker.
    Any other section, a leftover "Action items" one included, stays."""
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
    assert "Participants" not in rendered
