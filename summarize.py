# coding: utf-8
"""
LLM-based transcript summarization via llama.cpp (llama-cpp-python), fully
local -- parallel engine module to transcribe_with_speakers.py, same
separation of concerns: this file has zero GUI imports and can be exercised
from a plain script or a test, the GUI (gui_pyside/workers.py) only wires a
QThread around it.

Why llama.cpp / GGUF instead of another torch-based LLM stack: this
project's engine venv (venv312) already carries a large, deliberately
version-pinned torch/ctranslate2/pyannote stack (see
requirements-engine.txt) built for
faster-whisper + pyannote's specific CUDA requirements. Adding a second,
independent torch-based LLM runtime would either fight that pin (a second
torch build in the same venv) or duplicate the whole CUDA/cuDNN dance in a
new venv. llama.cpp is a separate, self-contained CUDA backend (its own
GGML/CUDA build, no torch dependency at all) -- it install alongside
PySide6 in venv_gui (see requirements-gui.txt) without touching
venv312's pin, and it's a standard, well-supported local-LLM path.

Why in-process in venv_gui, not a subprocess like transcribe_with_speakers.py:
deliberate choice, not an oversight -- summarization is only ever triggered
from the GUI's own post-transcription flow, so there is no CLI use case to
support, and running it as a second subprocess would need its own
stdout-progress protocol and its own venv (llama-cpp-python is not installed
in venv312) for no real benefit. The cost of this choice: a genuine CUDA
out-of-memory abort inside llama.cpp/ggml is not always a catchable Python
exception (ggml's CUDA allocator can call a hard C-level abort() on some
failure paths) -- unlike transcribe_with_speakers.py's subprocess boundary,
which would isolate such a crash from the GUI process entirely, a hard abort
here can take the whole GUI down with it. This module mitigates the common
case with a pre-flight VRAM estimate (see fits_in_vram_gb) so a load that's
predictably too big is never attempted in the first place, and catches every
*catchable* failure from llama_cpp with a clear message -- but it cannot
promise the GUI will survive every possible native-level OOM. Flagged here
for local-ai-app-security-auditor/local-ai-app-performance-engineer
visibility, not silently swallowed.

VRAM/sequencing contract (owned by the caller, not enforced inside this
module): transcribe_with_speakers.py runs as its own OS subprocess (see
gui_pyside/workers.py's TranscribeWorker), so all of its CUDA/VRAM usage is
released by the OS the moment that subprocess exits -- there is no
in-process "unload the whisper model" step to add here, unlike a scenario
where both stages shared one process. The GUI's worker pipeline must simply
wait for TranscribeWorker.finished_with_code before starting a
SummarizeWorker (see gui_pyside/workers.py's docstring) so the two stages'
VRAM use never overlaps within the 12GB budget.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import math
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import huggingface_hub

logger = logging.getLogger(__name__)

# (stage, percent 0-100) -- stage is one of "download", "load", "summarize".
# Coarse, not byte-level: huggingface_hub's own download progress bar has no
# simple callback hook without reaching into its internal tqdm plumbing, and
# this GUI runs via pythonw.exe (no console) where that bar isn't visible
# anyway -- see the module docstring's sequencing note and workers.py for how
# the GUI surfaces these coarse stages instead (a status message per stage,
# not a byte counter).
ProgressCallback = Optional[Callable[[str, float], None]]


class SummarizationError(RuntimeError):
    """Raised for any expected/explainable failure in this module (download,
    load, or generation) -- callers (gui_pyside/workers.py) can show
    str(exc) directly to the user instead of a raw traceback, the same
    pattern transcribe_with_speakers.py uses for its own ERROR: messages.

    str(exc) is always the English message (logs, tests, a plain script).
    Every error this module raises also carries `code` (a stable key of
    ERROR_MESSAGES) and `params` (the values filled into that message), so
    the GUI can show the same message in the UI language at display time
    (gui_pyside/summary_errors.py) -- this module itself stays Qt-free.
    `code` is None (and `params` empty) for an error raised without one,
    e.g. by a caller or a test; a display layer then shows str(exc)."""

    def __init__(self, *args, code: Optional[str] = None, params: Optional[dict] = None):
        super().__init__(*args)
        self.code = code
        self.params = dict(params or {})


class SummarizationCancelled(SummarizationError):
    """Raised when `cancel_check` reports a cancellation request. Only
    checked between whole chunk/reduce-batch calls (see _map_reduce_summarize)
    -- a single in-flight llama_cpp.create_chat_completion() call is a
    blocking native call with no cooperative interruption point exposed by
    llama-cpp-python, so a Stop click during that single call still has to
    wait for it to finish. This is a best-effort "don't start more work",
    not a true mid-generation abort."""


class TemplateError(SummarizationError):
    """Raised for any expected/explainable failure managing summary
    templates -- an invalid file handed to add_user_template(), a missing/
    unreadable/empty template file. Subclasses SummarizationError (not a
    separate hierarchy) so a caller that already catches SummarizationError
    around summarize_transcript() doesn't need a second except clause; the
    Settings UI's own template-management calls (add/export) catch this
    specifically to show a message right next to the button that triggered
    it instead of a generic summarization-failure dialog."""


# The English text of every error this module raises, by `code`
# (SummarizationError.code). gui_pyside/summary_errors.py holds the same
# English text as literal QCoreApplication.translate() sources (lupdate can
# only extract literals there, and this module must not import Qt); its
# tests check that the two stay identical. Placeholders hold plain values:
# exception texts are passed as str (so an exception never keeps a
# traceback alive through `params`), numbers as int/float so the GUI can
# format them per locale.
ERROR_MESSAGES = {
    "template_default_missing": (
        "The built-in default summary template is missing from the installation "
        "(expected at '{path}')."
    ),
    "template_unreadable": "Couldn't read summary template '{template}': {error}",
    "template_too_large": (
        "Summary template '{template}' is {size} bytes, over the "
        "{limit}-byte limit for a summary template."
    ),
    "template_empty": "Summary template '{template}' is empty.",
    "template_unknown": "Unknown summary template '{key}'.",
    "template_file_not_markdown": "'{name}' is not a .md (Markdown) file.",
    "template_file_unreadable": "Couldn't read '{path}': {error}",
    "template_file_too_large": (
        "'{name}' is {size} bytes -- summary templates are short "
        "structural instructions (section headings + brief notes), not full "
        "documents. The limit is {limit} bytes."
    ),
    "template_file_empty": "'{name}' is empty.",
    "template_copy_failed": "Couldn't copy '{name}' into the templates folder: {error}",
    "model_hash_mismatch": (
        "The downloaded summary model file '{filename}' ({model}) does not match "
        "the SHA256 Hugging Face publishes for it.\n"
        "  expected: {expected}\n"
        "  actual:   {actual}\n"
        "This means a corrupted download or a modified file in the Hugging Face cache. "
        "Delete the cached copy (for example with `hf cache delete`) and let Scribby "
        "download it again."
    ),
    "model_missing_offline": (
        "Offline mode is on, and the summary model '{model}' ({repo}) is not "
        "downloaded yet, so no summary was made. Turn off Offline mode in Settings -> General "
        "to download it (~{gb:.1f} GB) with the next summary. You can "
        "turn Offline mode back on afterwards."
    ),
    "model_download_failed": (
        "Couldn't download the summary model '{model}' from Hugging Face "
        "({repo}): {error}. Check your internet connection and try again."
    ),
    "model_download_unexpected": (
        "Couldn't download the summary model '{model}' from Hugging Face "
        "({repo}) because of an unexpected error: {error}. Try again; if it "
        "happens again, please report this message."
    ),
    "cuda_runtime_missing": (
        "Summaries need NVIDIA's CUDA 13 cuBLAS libraries (cublas64_13.dll and "
        "cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 "
        "again, or reinstall them from the Scribby folder with: "
        "{command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA "
        "Toolkit 13.x and restart Scribby. Transcription doesn't need them and "
        "still works."
    ),
    "runtime_start_failed": "Couldn't start the summary runtime (llama.cpp): {error}",
    "model_load_failed": (
        "Couldn't load the summary model on GPU or CPU: {error}. "
        "The GPU may be out of memory (close other GPU-heavy apps and try again), "
        "or the downloaded file may be corrupted (delete it from the Hugging Face "
        "cache and let it re-download)."
    ),
    "generation_failed": "Summary generation failed: {error}",
    "context_too_small": (
        "The transcript can't be summarized within this model's {tokens}-token context window: "
        "the summary instructions (template and terminology) leave too little room. "
        "Try a shorter summary template or terminology preset, or free GPU memory "
        "so the model can load with its full context."
    ),
    "model_unknown": "Unknown summary model '{model}'.",
    "transcript_empty": "The transcript is empty -- nothing to summarize.",
    "save_failed": "Summary was generated but couldn't be saved to '{path}': {error}",
}


def _error(cls, code: str, **params):
    """`cls` (SummarizationError or a subclass) with the English
    ERROR_MESSAGES[code] text plus `code`/`params` for a translated display.
    An exception passed as a param is stored as its str()."""
    params = {k: str(v) if isinstance(v, BaseException) else v for k, v in params.items()}
    return cls(ERROR_MESSAGES[code].format(**params), code=code, params=params)


@dataclass(frozen=True)
class SummaryModelSpec:
    """One entry of the fixed, hardcoded model catalog below. Not user-
    editable -- the GUI only ever offers a QComboBox over MODEL_CATALOG's
    keys, so hf_hub_download below is always called with one of these exact
    (repo_id, filename, revision) triples, never anything derived from user
    input. That's what "validate the downloaded GGUF's expected repo/
    filename rather than accepting an arbitrary path" means in practice
    here: there is no code path that accepts an arbitrary repo/filename at
    all.
    """

    key: str
    label: str
    repo_id: str
    # Ordered GGUF part filenames. Qwen's own repos split large quants into
    # multiple files (verified against the repos' actual file listings,
    # 2026-09-05) -- llama.cpp/llama-cpp-python loads a split model by being
    # pointed at the *first* part's path; it locates and reads the sibling
    # parts itself from the same directory (they must all be downloaded
    # first, which download_model() below does, but no manual reassembly is
    # needed -- huggingface_hub's cache just needs to hold every part).
    filenames: tuple
    # SHA256 of each part in `filenames` (same order) at `revision`: Hugging
    # Face's LFS sha256 for that commit, so it never changes while the pin
    # doesn't. download_model() checks every part against it (download
    # integrity, 2026-11-10); huggingface_hub itself only
    # checks the size on its HTTP path. Taken 2026-11-10 from
    # HfApi().model_info(repo, revision=<pin>, files_metadata=True,
    # token=False) and matched against this machine's cached copies. Bump
    # together with `revision`, never on its own.
    sha256s: tuple
    # Pinned to a specific commit, the same defensive reasoning
    # transcribe_with_speakers.py's DIARIZATION_PIPELINE_REVISION documents:
    # without a pin, a future compromise of the upstream repo would be
    # pulled in silently on the next fresh download. Verified directly
    # against each repo's HF API `sha` field on 2026-09-05; re-verify before
    # bumping.
    revision: str
    approx_download_gb: float
    tooltip: str
    # Vikhr's model card recommends temperature=0.3; the Qwen entry
    # uses a slightly higher, general-purpose default for summarization
    # (lower than Qwen's own chat default to reduce rambling/hallucination
    # in a task with no single "correct" creative answer).
    temperature: float
    # Rough total VRAM this model needs once fully offloaded to GPU at
    # N_CTX, weights + KV cache + compute buffers. All are set from
    # measured peaks: Vikhr 1.5B ~1.7GB at n_ctx=8192, Qwen2.5-7B ~6.6GB,
    # Qwen3.5-9B 6.1GiB and Qwen3.5-4B 4.0GiB above idle, on
    # the RTX 5070 Ti Laptop. Used only for the pre-flight fits_in_vram_gb
    # check below -- a rough "does this obviously not fit" gate, not a
    # precision budget.
    approx_vram_gb: float
    # The model's chat template starts a reasoning block unless it is told
    # not to (Qwen3.5 4B/9B); see _disable_thinking().
    disable_thinking: bool = False
    # Output limits at N_CTX; a smaller context lowers them (_output_limits).
    max_tokens_final: int = 800
    max_tokens_chunk: int = 300


MODEL_CATALOG = {
    "qwen35_9b": SummaryModelSpec(
        key="qwen35_9b",
        label="Qwen3.5-9B (best quality)",
        repo_id="bartowski/Qwen_Qwen3.5-9B-GGUF",
        filenames=("Qwen_Qwen3.5-9B-Q4_K_M.gguf",),
        sha256s=("d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43",),
        revision="182be2fd6c7bc44887d88a91cb03ff009cc9f549",
        approx_download_gb=6.2,
        tooltip=(
            "Best quality: the most complete summaries. "
            "~6.2 GB download, needs ~8 GB of graphics memory."
        ),
        temperature=0.4,
        approx_vram_gb=6.6,
        disable_thinking=True,
        max_tokens_final=1600,
        max_tokens_chunk=600,
    ),
    "qwen35_4b": SummaryModelSpec(
        key="qwen35_4b",
        label="Qwen3.5-4B (for 6 GB graphics cards)",
        repo_id="ggml-org/Qwen3.5-4B-GGUF",
        filenames=("Qwen3.5-4B-Q4_K_M.gguf",),
        sha256s=("217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14",),
        revision="8d43d974efc48399cb58957ad49c8b26bf5a109c",
        approx_download_gb=3.0,
        tooltip=(
            "Nearly as complete as Qwen3.5-9B, with more factual errors. "
            "~3.0 GB download, needs ~6 GB of graphics memory."
        ),
        temperature=0.4,
        approx_vram_gb=4.6,
        disable_thinking=True,
        max_tokens_final=1600,
        max_tokens_chunk=600,
    ),
    "qwen7b": SummaryModelSpec(
        key="qwen7b",
        label="Qwen2.5-7B-Instruct (fewer errors in Russian)",
        repo_id="Qwen/Qwen2.5-7B-Instruct-GGUF",
        filenames=(
            "qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf",
            "qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf",
        ),
        sha256s=(
            "dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db",
            "539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a",
        ),
        revision="bb5d59e06d9551d752d08b292a50eb208b07ab1f",
        approx_download_gb=4.7,
        tooltip=(
            "Shorter summaries than Qwen3.5-9B, but fewer factual errors in "
            "Russian. ~4.7 GB download, needs ~8 GB of graphics memory."
        ),
        temperature=0.4,
        approx_vram_gb=6.6,
    ),
    "vikhr1_5b": SummaryModelSpec(
        key="vikhr1_5b",
        label="Vikhr-Qwen-2.5-1.5B-Instruct (fastest, RU-tuned)",
        repo_id="Vikhrmodels/Vikhr-Qwen-2.5-1.5B-Instruct-GGUF",
        filenames=("Vikhr-Qwen-2.5-1.5b-Instruct-Q4_K_M.gguf",),
        sha256s=("d82b16244a33dbbde4742e38e42b2b3d74dd883f4b8ff4ae53eca29aabf60662",),
        revision="f3d0a36f09a910b9f50ae1bf388d147aca0b75d4",
        approx_download_gb=1.0,
        # The accuracy caveat is measured, not a guess (QA, 2026-11-07, same
        # transcripts, after the prompt rework): vs qwen7b, EN 2 vs 0 factual
        # errors, RU 4 vs 2 minor ones, and lower coverage.
        tooltip=(
            "Fastest and smallest: ~1.0 GB download, runs on almost any GPU. "
            "Fine-tuned for Russian. Less accurate than Qwen2.5-7B -- it can "
            "attribute a name or a decision to the wrong person, so check the "
            "summary before relying on it."
        ),
        temperature=0.3,
        approx_vram_gb=1.8,
    ),
}
# Every entry is Apache-2.0. Which one a user gets by default depends on the
# GPU (see recommended_model_key).
#
# DEFAULT_MODEL_KEY is the *safe fallback*: the model used when VRAM is
# unknown (no scan yet, CPU-only) or too small for the preferred ones, and
# what resolve_model_key() returns for a missing/retired/garbage key. It
# fits almost any GPU and is the cheapest first download.
DEFAULT_MODEL_KEY = "vikhr1_5b"
# Automatic choice, best first: the first one that fits the GPU wins.
PREFERRED_MODEL_KEYS = ("qwen35_9b", "qwen35_4b")

# Keys that used to be in MODEL_CATALOG, mapped to the model name the GUI
# shows in its one-time "this model was removed" note. A settings.json saved
# by an older version can still name one of them. "qwen3b"
# (Qwen2.5-3B-Instruct) was removed 2026-11-07: it is under the Qwen Research
# License (research/evaluation use only) and hf_hub_download fetched it
# without the user ever seeing or accepting those terms. Already-downloaded
# copies in the user's Hugging Face cache are left alone.
RETIRED_MODEL_KEYS = {
    "qwen3b": "Qwen2.5-3B-Instruct",
}


def resolve_model_key(key: Optional[str]) -> str:
    """`key` if it names a catalog entry, otherwise DEFAULT_MODEL_KEY -- for a
    persisted choice that is retired (RETIRED_MODEL_KEYS), unknown or empty.
    Any non-str value (None, a list/dict from a hand-edited settings.json)
    also means the default -- `in` on an unhashable value would raise."""
    return key if isinstance(key, str) and key in MODEL_CATALOG else DEFAULT_MODEL_KEY


# ---------------------------------------------------------------- templates
#
# A "summary template" is a plain .md file whose content becomes the
# structural instruction the model is told to follow (see
# SUMMARY_SYSTEM_PROMPT's __TEMPLATE_STRUCTURE__ placeholder below) --
# section headings plus, under each, instructions for what belongs there and
# when to omit it. Bundled templates ship in summary_templates/ next to this
# file; user-added templates (Settings -> "Add template...") live in
# %APPDATA%\Scribby\summary_templates\, the same APPDATA parent store.py
# uses for settings.json (duplicated here as a literal path expression, not
# a shared import -- store.py lives in gui_pyside/, and this module stays
# free of any GUI-package import so it keeps working from a plain script or
# test, per this module's own docstring; store.py itself has zero PySide6
# imports today, but importing "the GUI's settings module" from the engine
# would still invert the intended dependency direction).
BUILTIN_TEMPLATES_DIR = Path(__file__).resolve().parent / "summary_templates"
USER_TEMPLATES_DIR = (
    Path(os.environ.get("APPDATA", os.path.expanduser("~"))) / "Scribby" / "summary_templates"
)
DEFAULT_TEMPLATE_KEY = "default"

# A summary template is a short structural instruction (section headings +
# a sentence or two each) -- the bundled default.md is well under 1 KB. This
# caps how large a file "Add template..." will accept (validate_template_file
# below) and how large a template body load_template_body will actually use.
# Found by security audit (2026-09-05): with no cap, an oversized/malformed
# template file becomes part of every summarization run's *fixed* prompt
# overhead (see summarize_transcript -> _map_reduce_summarize's `overhead`
# computation), which is measured against N_CTX below but isn't itself
# bounded before that point -- a template large enough could blow past N_CTX
# entirely (a genuine crash/resource-exhaustion risk, since llama_cpp's
# reaction to a prompt that doesn't fit its context window isn't guaranteed
# to be a clean, catchable Python exception -- see this module's own
# docstring on ggml-level hard aborts). 8 KB is generous headroom over any
# legitimate template while keeping the worst case small.
MAX_TEMPLATE_FILE_BYTES = 8192


@dataclass(frozen=True)
class SummaryTemplateInfo:
    key: str            # stable id persisted in settings.json ("summary_template")
    label: str          # display label for the Settings combo
    path: Path
    is_builtin: bool


def _prettify_template_name(stem: str) -> str:
    return stem.replace("_", " ").replace("-", " ").strip().title() or stem


def list_templates() -> list:
    """Builtin templates followed by user-added ones, as one uniform list --
    callers (the Settings combo, load_template_body below) don't need two
    code paths for "builtin" vs "user", only path/is_builtin as data. Builtin
    and user directories are scanned the same way (sorted *.md glob); the
    only difference is which directory and the True/False on is_builtin."""
    infos = []
    if BUILTIN_TEMPLATES_DIR.is_dir():
        for path in sorted(BUILTIN_TEMPLATES_DIR.glob("*.md")):
            label = "Default (structured)" if path.stem == DEFAULT_TEMPLATE_KEY else _prettify_template_name(path.stem)
            infos.append(SummaryTemplateInfo(key=path.stem, label=label, path=path, is_builtin=True))
    if USER_TEMPLATES_DIR.is_dir():
        for path in sorted(USER_TEMPLATES_DIR.glob("*.md")):
            infos.append(SummaryTemplateInfo(key=path.stem, label=_prettify_template_name(path.stem), path=path, is_builtin=False))
    return infos


def get_template(key: str):
    for info in list_templates():
        if info.key == key:
            return info
    return None


def load_template_body(key: str) -> str:
    """Stripped file content for `key`, used to build the system prompts
    below. Falls back to the builtin default (logging a warning) if `key`
    doesn't resolve -- e.g. a settings.json referencing a user template the
    user has since deleted from disk -- rather than failing the whole
    summarization run over a missing template choice."""
    info = get_template(key)
    if info is None:
        logger.warning("Summary template '%s' not found -- falling back to the built-in default.", key)
        info = get_template(DEFAULT_TEMPLATE_KEY)
        if info is None:
            raise _error(TemplateError, "template_default_missing",
                         path=str(BUILTIN_TEMPLATES_DIR / (DEFAULT_TEMPLATE_KEY + ".md")))
    try:
        size = info.path.stat().st_size
    except OSError as e:
        raise _error(TemplateError, "template_unreadable", template=info.label, error=e) from e
    if size > MAX_TEMPLATE_FILE_BYTES:
        # Defense in depth for a file that reached this directory some way
        # other than add_user_template()'s own gate (hand-edited/hand-copied
        # into %APPDATA%\Scribby\summary_templates\ directly) -- see
        # MAX_TEMPLATE_FILE_BYTES' docstring for why an oversized template
        # is a real, not just theoretical, resource-exhaustion concern here.
        raise _error(TemplateError, "template_too_large",
                     template=info.label, size=size, limit=MAX_TEMPLATE_FILE_BYTES)
    try:
        content = info.path.read_text(encoding="utf-8").strip()
    except OSError as e:
        raise _error(TemplateError, "template_unreadable", template=info.label, error=e) from e
    if not content:
        raise _error(TemplateError, "template_empty", template=info.label)
    return content


def read_template_file(key: str) -> str:
    """Raw (unstripped) file content for `key` -- used by the Settings
    "Export template" button so the exported file round-trips the original
    content, unlike load_template_body()'s stripped/validated copy which is
    only meant for prompt-building."""
    info = get_template(key)
    if info is None:
        raise _error(TemplateError, "template_unknown", key=key)
    try:
        return info.path.read_text(encoding="utf-8")
    except OSError as e:
        raise _error(TemplateError, "template_unreadable", template=info.label, error=e) from e


def validate_template_file(path) -> None:
    """Raises TemplateError with a user-facing message if `path` isn't a
    usable template -- checked before accepting a file via "Add
    template...", so a non-.md or empty file is rejected with a clear
    reason instead of silently added and only failing later, mid-run."""
    path = Path(path)
    if path.suffix.lower() != ".md":
        raise _error(TemplateError, "template_file_not_markdown", name=path.name)
    try:
        size = path.stat().st_size
    except OSError as e:
        raise _error(TemplateError, "template_file_unreadable", path=str(path), error=e) from e
    # Checked via stat() before reading any content -- rejecting an
    # oversized file shouldn't itself require loading all of it into memory
    # first (a user could point "Add template..." at an arbitrarily large
    # file by mistake, or a crafted one). See MAX_TEMPLATE_FILE_BYTES.
    if size > MAX_TEMPLATE_FILE_BYTES:
        raise _error(TemplateError, "template_file_too_large",
                     name=path.name, size=size, limit=MAX_TEMPLATE_FILE_BYTES)
    try:
        content = path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError as e:
        raise _error(TemplateError, "template_file_unreadable", path=str(path), error=e) from e
    if not content:
        raise _error(TemplateError, "template_file_empty", name=path.name)


def add_user_template(source_path) -> SummaryTemplateInfo:
    """Validates `source_path` and copies it into USER_TEMPLATES_DIR,
    returning the new entry. Lives here (not in settings_tab.py) so
    validation and the dedup-naming rule below have one source of truth,
    same reasoning as this module owning list_templates()/get_template()."""
    source_path = Path(source_path)
    validate_template_file(source_path)
    USER_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    existing_keys = {info.key for info in list_templates()}
    stem = source_path.stem or "template"
    candidate = stem
    n = 2
    while candidate in existing_keys:
        candidate = f"{stem}_{n}"
        n += 1
    dest = USER_TEMPLATES_DIR / f"{candidate}.md"
    try:
        shutil.copyfile(source_path, dest)
    except OSError as e:
        raise _error(TemplateError, "template_copy_failed", name=source_path.name, error=e) from e
    return SummaryTemplateInfo(key=candidate, label=_prettify_template_name(candidate), path=dest, is_builtin=False)


# Markdown ATX headings ("## Heading") only -- every bundled/expected
# template uses this style; a template with no headings at all still works
# (treated as one unnamed section, see _split_sections), it just can't
# participate in the Participants auto-omit or the chunk prompt's section
# list below.
_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*\S)[ \t]*$", re.MULTILINE)


def _split_sections(body: str):
    """[(heading_text_or_None, section_text_including_its_heading_line), ...]
    -- section_text runs up to (not including) the next heading of any
    level, or end of string. A None heading holds any preamble text before
    the first heading (normally empty for these templates)."""
    matches = list(_HEADING_RE.finditer(body))
    if not matches:
        return [(None, body)]
    sections = []
    if matches[0].start() > 0:
        sections.append((None, body[: matches[0].start()]))
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        sections.append((m.group(2).strip(), body[start:end]))
    return sections


def _section_headings(body: str) -> list:
    return [heading for heading, _ in _split_sections(body) if heading]


def _remove_section(body: str, heading_name: str) -> str:
    sections = _split_sections(body)
    kept = [
        text for heading, text in sections
        if not (heading and heading.strip().lower() == heading_name.strip().lower())
    ]
    return "".join(kept).strip()


def _count_distinct_speakers(rows) -> int:
    """Same signal task_tab.py's TranscriptWindow uses to render speaker
    badges (parse_srt_transcript()'s speaker_idx): distinct non-None values.
    Unlabeled rows ("Unknown"/unparseable -> speaker_idx None) don't count
    as a distinguishable speaker."""
    return len({row.get("speaker_idx") for row in rows if row.get("speaker_idx") is not None})


PARTICIPANTS_HEADING = "Participants"


def _final_template_body(template_key: str, rows) -> str:
    """The selected template's body WITHOUT its "Participants" section (if
    any): that section is never model-written. With fewer than two
    distinguishable speakers it is dropped altogether; otherwise
    _participants_section() writes it in code from the speaker labels (see
    _insert_participants). Measured 2026-11-07: both catalog models listed
    "Speaker 1..3" AND the people named in the talk as separate,
    duplicated or wrongly-attributed participants. Works for the bundled
    default and any custom template alike: the check is purely "is there a
    section heading literally named Participants"."""
    return _remove_section(load_template_body(template_key), PARTICIPANTS_HEADING)


def _participants_position(template_key: str):
    """(has_participants_section, heading_that_follows_it_or_None) in the
    selected template -- where _insert_participants() puts the code-written
    section back so the template's own order is kept."""
    headings = _section_headings(load_template_body(template_key))
    lowered = [h.strip().lower() for h in headings]
    if PARTICIPANTS_HEADING.lower() not in lowered:
        return False, None
    i = lowered.index(PARTICIPANTS_HEADING.lower())
    return True, (headings[i + 1] if i + 1 < len(headings) else None)


_SPEAKER_NAME_UNSAFE_RE = re.compile(r"[\x00-\x1f\x7f  ]+")
MAX_SPEAKER_NAME_CHARS = 60


def _speaker_label(row) -> str:
    """The name shown for a labelled row: the transcript's own label
    (row["speaker_name"] -- "Speaker 2" or a name the user gave it via
    Rename speakers) when the caller supplies one, else "Speaker N" from the
    ordinal, else "Unknown". Control characters/newlines are flattened and
    the length capped: a label is spliced into the prompt and the
    Participants list."""
    name = row.get("speaker_name")
    if isinstance(name, str):
        name = _SPEAKER_NAME_UNSAFE_RE.sub(" ", name).strip()[:MAX_SPEAKER_NAME_CHARS].strip()
        if name and name != "Unknown":
            return name
    idx = row.get("speaker_idx")
    return f"Speaker {idx + 1}" if isinstance(idx, int) and not isinstance(idx, bool) else "Unknown"


def _participant_labels(rows) -> list:
    """Distinct speaker labels in order of first appearance -- the same
    speakers _count_distinct_speakers() counts (speaker_idx not None)."""
    seen = {}
    for row in rows:
        if row.get("speaker_idx") is None or not _row_is_labelled(row):
            continue
        seen.setdefault(row.get("speaker_idx"), _speaker_label(row))
    labels = []
    for label in seen.values():
        if label not in labels:
            labels.append(label)
    return labels


def _participants_section(rows) -> str:
    labels = _participant_labels(rows)
    if len(labels) < 2:
        return ""
    return f"## {PARTICIPANTS_HEADING}\n" + "\n".join(f"- {label}" for label in labels)


def _insert_participants(summary: str, template_key: str, rows) -> str:
    """Puts the code-written Participants section into the model's summary
    where the template has it (before the heading that follows it there, or
    at the end). Any Participants section the model wrote anyway is removed
    first."""
    has_section, following = _participants_position(template_key)
    section = _participants_section(rows) if has_section else ""
    summary = _remove_section(summary, PARTICIPANTS_HEADING) if has_section else summary
    if not section:
        return summary
    if following:
        m = re.search(r"^#{1,6}[ \t]+" + re.escape(following) + r"[ \t]*$", summary, re.MULTILINE | re.IGNORECASE)
        if m:
            return summary[: m.start()].rstrip() + "\n\n" + section + "\n\n" + summary[m.start():].lstrip()
    return summary.rstrip() + "\n\n" + section


def _glossary_instruction(glossary_text: Optional[str]) -> str:
    """Empty string for None/"" -- so callers can always concatenate this
    straight into a prompt without a separate "is there a glossary" branch.
    `glossary_text` is already the fully resolved preset text -- this
    module has no preset lookup of its own (glossary storage/CRUD lives
    entirely in gui_pyside/glossaries.py, GUI-side; see this module's
    top-level docstring for why the engine/summarizer side stays
    unaware of it)."""
    if not glossary_text:
        return ""
    return f"\n\nDomain context, use this terminology correctly: {glossary_text}"


# Context window for the loaded model. 8192 comfortably covers a single-shot
# summary for most real recordings without chunking (a 1-hour technical
# conversation's speaker-labelled transcript, stripped of timestamps, is
# usually a few thousand tokens) while keeping the KV cache small enough to
# fit this project's 12GB VRAM budget even for the 7B entry -- see
# SummaryModelSpec.approx_vram_gb's docstring for the measurement this was
# calibrated against. Only chunking (see _map_reduce_summarize) kicks in
# past this, never silent truncation.
N_CTX = 8192

# Fixed safety margin subtracted from N_CTX before computing how much raw
# transcript text a single call can hold -- covers the system/instruction
# prompt overhead (measured per-call via the model's own tokenizer, see
# _prompt_overhead_tokens), the small fixed _LANGUAGE_REMINDER suffix
# _complete() appends to every user message (well under 50 tokens), and a
# buffer on top so a slightly-off token count never silently overflows the
# model's own hard n_ctx limit.
SAFETY_MARGIN_TOKENS = 150

# These three templates use __UPPER_SNAKE__ sentinel tokens, substituted via
# plain str.replace()/re.sub() (see _render_sentinels/_render_system_prompts/
# _complete/_prompt_overhead_tokens below) rather than str.format(). Deliberate:
# once __TEMPLATE_STRUCTURE__ is filled in from a user-authored template file
# (or __GLOSSARY__ from transcribe_with_speakers.py's terminology text), the
# resulting string can contain arbitrary literal "{" / "}" characters (a
# template's own markdown, a code snippet in a glossary) that would break --
# or silently misparse -- a later str.format() call for
# language_instruction. .replace()/.sub() never interpret the string's
# content as a format spec, so composition order and any prior placeholder's
# content can never corrupt a later substitution *that* way.
#
# A second, more subtle hazard was found and fixed by security audit
# (2026-09-05): a *sequential chain* of .replace() calls -- e.g.
# `SUMMARY_SYSTEM_PROMPT.replace("__TEMPLATE_STRUCTURE__", template_body)
# .replace("__GLOSSARY__", glossary)` -- re-scans the *entire* string
# produced by the first call, including whatever was just spliced in from
# `template_body`. Since `template_body` comes from a user-authored .md file
# (Settings -> "Add template..."), a template that happens to contain the
# literal substring "__GLOSSARY__" (or "__SECTION_LIST__"/
# "__LANGUAGE_INSTRUCTION__") anywhere in its own prose -- plausible for a
# template that documents this app's own placeholder scheme, or just
# coincidentally uses that exact token shape -- got a *second*, unintended
# substitution applied to it, injecting glossary/language-instruction text at
# an attacker-chosen point inside a section's own instructions instead of
# only where the fixed prompt constant intends. The content substituted in is
# still always this app's own fixed, benign strings (never anything the model
# or the template author doesn't already fully control), so this was never a
# code-execution/data-exfiltration path -- but it is a real prompt-integrity
# bug: a user template can corrupt a *different* section's instructions this
# way, which this app's own map/reduce structure otherwise depends on being
# followed faithfully. Fixed via _render_sentinels() below: every sentinel
# that can appear alongside untrusted content is substituted in a *single*
# pass over the pristine, hardcoded template constant -- re.sub()'s
# replacement text (like str.replace()'s) is never rescanned for further
# matches within that same call, so doing all of a render's substitutions in
# one call, against the original constant only, guarantees untrusted content
# is inserted exactly once and is itself never treated as containing further
# sentinels. __LANGUAGE_INSTRUCTION__ is filled in later, per-call (see
# _complete/_prompt_overhead_tokens), after untrusted content is already
# spliced in -- that call now passes count=1, safe *only* because
# __LANGUAGE_INSTRUCTION__ is structurally the first token of all three
# templates below, strictly before __TEMPLATE_STRUCTURE__/__SECTION_LIST__,
# so the leftmost (and only ever count=1's target) match in the fully-rendered
# string is always the original, never one embedded in spliced-in untrusted
# text. Re-verify this ordering invariant if these template constants are
# ever restructured.
# Added 2026-11-07 after a quality run: the small default model mapped speaker
# labels onto the people NAMED in the talk (and attributed decisions to the
# wrong one). Only in the speaker-labelled prompts -- the *_UNLABELLED
# variants below strip it again (a single-speaker transcript has no labels).
_ATTRIBUTION_RULE = (
    " Speaker labels such as \"Speaker 1\" are not names: never guess which "
    "label is which person named in the conversation, and only say who does "
    "or decides something when the transcript itself says so."
)

SUMMARY_SYSTEM_PROMPT = (
    "__LANGUAGE_INSTRUCTION__ You are an assistant that writes concise "
    "summaries of speaker-labelled conversation transcripts from technical "
    "discussions. The transcript may mix Russian and English, as is common "
    "in technical speech. Preserve technical terms, product/library/"
    "framework names, and code identifiers exactly as written -- never "
    "translate or transliterate them." + _ATTRIBUTION_RULE + "\n\n"
    "Write the summary in Markdown, following this exact structure. Use "
    "each section heading verbatim, in the given order, and follow that "
    "section's own instructions -- including when to omit it "
    "entirely:\n\n__TEMPLATE_STRUCTURE____GLOSSARY__"
)

CHUNK_SYSTEM_PROMPT = (
    "__LANGUAGE_INSTRUCTION__ You are an assistant that writes concise "
    "partial summaries of one excerpt from a longer speaker-labelled "
    "conversation transcript. The transcript may mix Russian and English. "
    "Preserve technical terms, product/library/framework names, and code "
    "identifiers exactly as written -- never translate or transliterate "
    "them." + _ATTRIBUTION_RULE + " This is only one part of a longer conversation -- summarize just "
    "what's in this excerpt, in a few sentences. The final summary of the "
    "whole conversation will be organized into these sections: "
    "__SECTION_LIST__. Keep that structure loosely in mind -- note anything "
    "in this excerpt relevant to those sections -- but don't force every "
    "section into this partial summary.__GLOSSARY__"
)

REDUCE_SYSTEM_PROMPT = (
    "__LANGUAGE_INSTRUCTION__ You are an assistant that combines several "
    "partial summaries of consecutive parts of one long conversation into a "
    "single, coherent summary of the whole conversation. The source may mix "
    "Russian and English. Preserve technical terms, product/library/"
    "framework names, and code identifiers exactly as written. Merge "
    "overlapping points instead of repeating them." + _ATTRIBUTION_RULE + "\n\n"
    "Write the final summary in Markdown, following this exact structure. "
    "Use each section heading verbatim, in the given order, and follow "
    "that section's own instructions -- including when to omit it "
    "entirely:\n\n__TEMPLATE_STRUCTURE____GLOSSARY__"
)

# Variants for a transcript written WITHOUT speaker labels (a single-speaker
# recording: the GUI's rows carry "labelled": False -- see
# _rows_have_speaker_labels). Derived once, here, from the pristine
# constants above, before any untrusted content is spliced into anything --
# so this plain .replace() cannot hit the sentinel-collision class of bug
# described above. The prompt then never tells the model the transcript is
# speaker-labelled when it isn't.
_SPEAKER_LABELLED = "speaker-labelled "


def _unlabelled(prompt: str) -> str:
    return prompt.replace(_SPEAKER_LABELLED, "").replace(_ATTRIBUTION_RULE, "")


SUMMARY_SYSTEM_PROMPT_UNLABELLED = _unlabelled(SUMMARY_SYSTEM_PROMPT)
CHUNK_SYSTEM_PROMPT_UNLABELLED = _unlabelled(CHUNK_SYSTEM_PROMPT)
REDUCE_SYSTEM_PROMPT_UNLABELLED = _unlabelled(REDUCE_SYSTEM_PROMPT)


def _row_is_labelled(row) -> bool:
    """False only for a row explicitly marked "labelled": False (task_tab's
    row builders, for a transcript without speaker labels). Rows from any
    other source (no such key) keep the speaker-labelled treatment."""
    return row.get("labelled", True) is not False


def _rows_have_speaker_labels(rows) -> bool:
    return any(_row_is_labelled(row) for row in rows)


def _render_sentinels(template: str, **values: str) -> str:
    """Substitutes every `__SENTINEL__` key in `values` into `template` in a
    single re.sub() pass over `template` as given -- never a chain of
    sequential .replace() calls. This is the load-bearing property (see the
    long comment above the *_SYSTEM_PROMPT constants): re.sub(), like
    str.replace(), only scans its *input* string for matches -- it does not
    rescan the text a callback returns. Passing every sentinel that might
    collide with untrusted content (a user template's own text, in
    practice) through one call, against the pristine hardcoded constant,
    means that content is spliced in exactly once and is never itself
    re-scanned for further sentinel-shaped substrings it might happen to
    contain."""
    pattern = re.compile("|".join(re.escape(key) for key in values))
    return pattern.sub(lambda m: values[m.group(0)], template)


# Which language name to tell the model to respond in, keyed by
# _detect_dominant_language()'s return value.
_LANGUAGE_NAMES = {"ru": "Russian", "en": "English"}


def _detect_dominant_language(text: str) -> str:
    """Deterministic, dependency-free heuristic: which alphabet has more
    letters in `text`, Cyrillic or Latin -- "ru" or "en". Not a general
    language detector (doesn't need to be: this catalog's own model cards
    and this feature's stated scope are specifically mixed Russian/English
    technical speech, see summarize.py's module docstring).

    Replaces an earlier approach that just *asked* the model to "respond in
    whichever language dominates the transcript" -- manual end-to-end
    testing found this catalog's smaller models (observed
    with Qwen2.5-3B) sometimes ignore that instruction and answer in Russian
    regardless of the transcript's actual language, even when the
    instruction is repeated right next to the content. Naming the exact
    target language explicitly, decided deterministically here rather than
    left to the model's own judgment, is what actually worked."""
    cyrillic = sum(1 for ch in text if "Ѐ" <= ch <= "ӿ")
    latin = sum(1 for ch in text if ("a" <= ch.lower() <= "z"))
    return "ru" if cyrillic >= latin else "en"


def _language_instruction(text: str) -> str:
    lang = _LANGUAGE_NAMES[_detect_dominant_language(text)]
    return (
        f"IMPORTANT: the text you are given is in {lang}. Write your entire "
        f"response in {lang} too. Never translate it into a different language."
    )


# Appended to the *user* message (not just the system prompt) for every
# completion call below -- restating the same instruction right next to the
# actual content measurably improved language adherence further during
# manual testing on top of naming the language explicitly in the system
# prompt (see _language_instruction's docstring). {language_instruction} is
# filled in per-call from the actual content being summarized, not a static
# string, since each map/reduce call can in principle see different content.
_LANGUAGE_REMINDER_TEMPLATE = "\n\n---\n({language_instruction})"
# Same reminder with the structure/identifier notes (_structure_reminder) in
# front of the language line -- used when a call has such notes.
_FULL_REMINDER_TEMPLATE = "\n\n---\n{notes}\n({language_instruction})"

# A template body up to this size is restated in full next to the content
# (its per-section instructions -- "2-3 sentences", "with a short
# explanation" -- were ignored by the small default model when they were
# only in the system prompt); a longer one is restated as its headings only,
# so a large user template can't eat the transcript's budget twice.
MAX_RESTATED_TEMPLATE_CHARS = 1500
MAX_VERBATIM_TERMS = 30

_LATIN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[_.\-+/][A-Za-z0-9]+)*")
_NOT_TERMS = {"Speaker", "Unknown"}


def _verbatim_terms(text: str) -> list:
    """Identifier-like tokens in the transcript, in order of first
    appearance, to be spelled exactly in the summary. Measured 2026-11-07:
    Vikhr-1.5B wrote "pgTrgm" for pg_trgm and "pgPGBouncer" for pgbouncer.
    A token counts if it has an underscore, an internal capital (camelCase
    such as pgBackRest/RxJava), letters and digits mixed (R8), or is an
    all-caps acronym (JDBC); in a mostly-Cyrillic transcript every Latin
    word of 3+ letters counts (it is a name or term by construction).
    Deterministic, capped at MAX_VERBATIM_TERMS."""
    russian = _detect_dominant_language(text) == "ru"
    terms = []
    for token in _LATIN_TOKEN_RE.findall(text):
        token = token.strip(".-+/")
        if not token or token in _NOT_TERMS or token in terms:
            continue
        letters = [c for c in token if c.isalpha()]
        is_term = (
            "_" in token
            or re.search(r"[a-z][A-Z]", token) is not None
            or (any(c.isdigit() for c in token) and len(letters) >= 1 and len(token) >= 2)
            or (len(letters) >= 2 and all(c.isupper() for c in letters))
            or (russian and len(letters) >= 3)
        )
        if is_term:
            terms.append(token)
            if len(terms) >= MAX_VERBATIM_TERMS:
                break
    return terms


def _heading_lines(template_body: str) -> list:
    """The template's heading lines exactly as written ("## Overview")."""
    return [m.group(0).strip() for m in _HEADING_RE.finditer(template_body)]


def _structure_reminder(template_body: str, transcript_text: str, final: bool = True) -> str:
    """Notes repeated at the END of the user message, next to the content
    (like the language reminder, which is what made language adherence
    work): for the final/reduce calls the template structure (in full when
    short, else its headings), "headings verbatim, never translated", the
    omit-empty-section rule; for every call the identifiers to keep as
    written. Measured 2026-11-07 with these only in the system prompt:
    Vikhr-1.5B translated the headings of a Russian summary, wrote
    "No concrete decisions..." instead of omitting the section, and
    mangled identifiers."""
    notes = []
    headings = _heading_lines(template_body) if final else []
    if headings and len(template_body) <= MAX_RESTATED_TEMPLATE_CHARS:
        notes.append("- Follow this structure:\n" + template_body.strip())
    if headings:
        lang = _LANGUAGE_NAMES[_detect_dominant_language(transcript_text)]
        notes.append(
            "- Copy these headings character for character, in this order: "
            + "; ".join(headings) + f". Do not translate them, even though the rest of your "
            f"answer is in {lang}.")
        notes.append(
            "- If a section that may be omitted has nothing in the conversation, leave out "
            "the whole section including its heading. Never write that there is nothing.")
    terms = _verbatim_terms(transcript_text)
    if terms:
        notes.append("- Spell these names and identifiers exactly as in the transcript: "
                     + ", ".join(terms) + ".")
    if not notes:
        return ""
    return "Instructions for your answer (follow them; do not repeat them):\n" + "\n".join(notes)


def _emit(progress_callback: ProgressCallback, stage: str, percent: float) -> None:
    if progress_callback is not None:
        try:
            progress_callback(stage, max(0.0, min(100.0, float(percent))))
        except Exception:
            logger.exception("Summary progress callback raised -- ignoring")


def _is_fully_cached(spec: SummaryModelSpec) -> bool:
    try:
        cache_info = huggingface_hub.scan_cache_dir()
    except Exception:
        return False
    for repo in cache_info.repos:
        if repo.repo_id != spec.repo_id:
            continue
        cached_files = {
            f.file_name for rev in repo.revisions for f in rev.files
        }
        if all(name in cached_files for name in spec.filenames):
            return True
    return False


def fits_in_vram_gb(spec: SummaryModelSpec, vram_gb: Optional[float]) -> bool:
    """Rough pre-flight check, same spirit as params.estimate_memory_gb's use
    in the Task tab's hardware-warning banner: compares against *total*
    VRAM, not live-free VRAM (this project has no live VRAM-polling
    dependency, and adding one just for this would be new machinery for a
    single coarse check). `vram_gb=None` (couldn't be detected) fails open
    -- returns True -- since refusing to even try on an undetectable GPU
    would block a run that might well have worked."""
    if vram_gb is None:
        return True
    return spec.approx_vram_gb <= vram_gb * 0.85  # same 85% comfort margin as TaskTab._revalidate


def recommended_model_key(vram_gb) -> str:
    """The summary model to use when the user hasn't picked one: the first of
    PREFERRED_MODEL_KEYS that fits_in_vram_gb() says fits in `vram_gb` (total
    VRAM >= ~7.76 GB for qwen35_9b, >= ~5.41 GB for qwen35_4b), else
    DEFAULT_MODEL_KEY.

    `vram_gb` is system_scan.py's "vram_gb" (total VRAM of GPU 0, read via
    torch). Anything that isn't a positive finite number -- None (no CUDA
    device seen, or no scan yet), 0, negative, NaN/inf, a bool or a string
    from a hand-edited settings.json -- means "unknown" and gets the small
    model. Deliberately NOT fits_in_vram_gb's fail-open None handling: that
    one decides whether to *attempt* a model the user already chose; here an
    unknown GPU must not cost a 6.2 GB download of a model that then falls
    back to CPU (load_model's last rung) and takes minutes per summary.

    Only "vram_gb" is consulted, not system["cuda_available"], for the same
    reason summarize_transcript's pre-flight check ignores it: that flag is
    torch's own matmul probe in venv312, while llama.cpp in venv_gui ships its
    own CUDA kernels, so a torch-side failure says nothing reliable about
    whether llama.cpp can use the GPU. Pure: no I/O, no network."""
    if isinstance(vram_gb, bool) or not isinstance(vram_gb, (int, float)):
        return DEFAULT_MODEL_KEY
    if not math.isfinite(vram_gb) or vram_gb <= 0:
        return DEFAULT_MODEL_KEY
    for key in PREFERRED_MODEL_KEYS:
        if fits_in_vram_gb(MODEL_CATALOG[key], vram_gb):
            return key
    return DEFAULT_MODEL_KEY


def is_model_cached(spec: SummaryModelSpec) -> bool:
    """True when every GGUF part of `spec` at its pinned revision is already
    in the local Hugging Face cache, i.e. a summary would not download
    anything. Local file lookups only (huggingface_hub.try_to_load_from_cache
    never touches the network), cheap enough for the Task tab's banner
    revalidation -- unlike _is_fully_cached's scan_cache_dir(), which walks
    the whole cache and ignores the revision."""
    for filename in spec.filenames:
        try:
            path = huggingface_hub.try_to_load_from_cache(
                repo_id=spec.repo_id, filename=filename, revision=spec.revision)
        except Exception:
            return False
        if not isinstance(path, str) or not os.path.isfile(path):
            return False
    return True


# Record of GGUF parts that already verified clean against
# SummaryModelSpec.sha256s, so a multi-GB part is hashed once per change, not
# before every summary. Same idea and shape as the engine's
# MODEL_HASH_STAMPS_PATH (transcribe_with_speakers.py), but a separate file:
# the engine subprocess and this in-process code can run at the same time
# (a Live summary during a batch transcription) and must not overwrite each
# other's record. Same %APPDATA% expression as USER_TEMPLATES_DIR.
SUMMARY_HASH_STAMPS_PATH = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "Scribby", "verified_summary_models.json"
)


def _sha256_of_file(path, chunk_size: int = 4 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_hash_stamps() -> dict:
    """{"<repo_id>@<revision>": {"<filename>": {"sha256", "path", "size",
    "mtime_ns"}}}. Missing/unreadable/malformed -> {} (= verify again)."""
    try:
        with open(SUMMARY_HASH_STAMPS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_hash_stamps(stamps: dict) -> None:
    """Best-effort; a torn write only reads back as malformed (= verify again)."""
    try:
        os.makedirs(os.path.dirname(SUMMARY_HASH_STAMPS_PATH), exist_ok=True)
        with open(SUMMARY_HASH_STAMPS_PATH, "w", encoding="utf-8") as f:
            json.dump(stamps, f, indent=2)
    except OSError:
        pass


def _verify_parts(spec: SummaryModelSpec, paths) -> None:
    """Checks each downloaded part against spec.sha256s (E1). Raises
    SummarizationError on a real mismatch (fail closed: llama.cpp's native
    GGUF parser must not see a file that isn't the pinned one). Can't stat or
    read a part -> skipped (fail open, like the engine's
    verify_download_hash_or_explain(): not being able to check is not
    evidence of tampering, and loading will fail on its own if the file is
    really unusable). A part whose path/size/mtime match a stamp recorded
    for the same expected hash is not hashed again. Honest limit (same as
    the engine's): a same-user rewrite that keeps size and mtime, or an edit
    of the stamp file, is not caught."""
    stamp_key = f"{spec.repo_id}@{spec.revision}"
    stamps = _load_hash_stamps()
    recorded = stamps.get(stamp_key)
    recorded = recorded if isinstance(recorded, dict) else {}
    new_record = {}
    for filename, expected, path in zip(spec.filenames, spec.sha256s, paths):
        try:
            st = os.stat(path)
        except (OSError, TypeError, ValueError):
            continue
        fingerprint = {"path": str(path), "size": st.st_size, "mtime_ns": st.st_mtime_ns}
        previous = recorded.get(filename)
        if (isinstance(previous, dict) and previous.get("sha256") == expected
                and all(previous.get(k) == v for k, v in fingerprint.items())):
            new_record[filename] = previous
            continue
        try:
            actual = _sha256_of_file(path)
        except OSError as e:
            logger.warning("Could not verify summary model file %s: %s", filename, e.__class__.__name__)
            continue
        if actual != expected:
            raise _error(SummarizationError, "model_hash_mismatch",
                         filename=filename, model=spec.label, expected=expected, actual=actual)
        new_record[filename] = {"sha256": expected, **fingerprint}
    if new_record and new_record != recorded:
        stamps[stamp_key] = new_record
        _save_hash_stamps(stamps)


def _offline_missing_model_params(spec: SummaryModelSpec) -> dict:
    return {"model": spec.label, "repo": spec.repo_id, "gb": spec.approx_download_gb}


def offline_missing_model_message(spec: SummaryModelSpec) -> str:
    return ERROR_MESSAGES["model_missing_offline"].format(**_offline_missing_model_params(spec))


def _is_network_error(exc: BaseException) -> bool:
    """True if a summary model download failed for a connection reason, so
    "check your internet connection" is the right advice (T16 finding #13:
    it used to be given for every failure, an AttributeError included).

    What huggingface_hub 1.30.0 raises (checked 2026-12-08, re-check when it
    changes): it talks HTTP through httpx, so a dropped/refused/timed-out
    connection is an httpx.TransportError (ConnectError, TimeoutException,
    NetworkError, ProxyError, RemoteProtocolError); when the metadata
    request fails that way and the file is not cached, hf_hub_download turns
    it into LocalEntryNotFoundError ("check your connection"). An HTTP error
    status is HfHubHTTPError: 5xx (Hub down) and 429 (rate limit) are
    network-side, any other status (404 missing file/revision, 401/403) is
    not. ConnectionError/TimeoutError/socket.gaierror cover the stdlib
    socket layer. Everything else -- including other OSErrors such as a full
    disk or a denied cache folder -- is not a connection problem."""
    from huggingface_hub import errors as hf_errors

    if isinstance(exc, hf_errors.HfHubHTTPError):
        status = getattr(getattr(exc, "response", None), "status_code", None)
        return isinstance(status, int) and (status >= 500 or status == 429)
    network = [hf_errors.LocalEntryNotFoundError, ConnectionError, TimeoutError]
    # httpx and socket are only used for isinstance here, taken from
    # sys.modules (huggingface_hub has imported both by now): this module
    # must not import a raw HTTP client (test_public_docs_accuracy's
    # "only reaches Hugging Face" guard).
    httpx_mod = sys.modules.get("httpx")
    if httpx_mod is not None:
        network.append(httpx_mod.TransportError)
    socket_mod = sys.modules.get("socket")
    if socket_mod is not None:
        network.append(socket_mod.gaierror)
    return isinstance(exc, tuple(network))


def download_model(spec: SummaryModelSpec, progress_callback: ProgressCallback = None,
                   offline: bool = False) -> Path:
    """Downloads (or reuses the cached copy of) every GGUF part for `spec`,
    verifies each against its pinned SHA256 (_verify_parts) and returns the
    local path to the first part -- the path llama_cpp.Llama should be
    pointed at (see SummaryModelSpec.filenames' docstring for why only the
    first part's path is needed).

    token=False: the GGUF repos are public, so the user's Hugging Face token
    is never sent there (sending it to a repo that doesn't need it is
    pure exposure).
    With the default token=None huggingface_hub sends the implicit token and
    may run get_token(), i.e. an OAuth refresh request.

    offline=True (Settings -> General -> Offline mode): cache only, and
    hf_hub_download is NOT called at all. Two reasons. (1) huggingface_hub
    reads HF_HUB_OFFLINE once, at import, and this module runs in the GUI
    process, imported long before the setting can change, so that variable
    can't be used here. (2) hf_hub_download(local_files_only=True) is not
    enough on its own: in huggingface_hub 1.30.0 it builds its request
    headers first, and the User-Agent's agent detection fetches
    https://huggingface.co/api/agent-harnesses (at most once per 24 h,
    cached on disk) unless HF_HUB_OFFLINE/HF_HUB_DISABLE_TELEMETRY was set
    at import (found 2026-11-22 by test_offline_mode.py's no-network
    guard). So each part is resolved with try_to_load_from_cache(), a pure
    file lookup (the same one is_model_cached() uses). A part that is not
    cached raises SummarizationError with offline_missing_model_message().
    Verification is unchanged and needs no network either: spec.sha256s are
    pinned in code, and the verified_summary_models.json stamp only skips
    re-hashing an unchanged part."""
    if offline:
        paths = []
        for filename in spec.filenames:
            try:
                path = huggingface_hub.try_to_load_from_cache(
                    repo_id=spec.repo_id, filename=filename, revision=spec.revision)
            except Exception:  # noqa: BLE001 -- an unreadable cache counts as "not cached"
                path = None
            if not isinstance(path, str) or not os.path.isfile(path):
                raise _error(SummarizationError, "model_missing_offline", **_offline_missing_model_params(spec))
            paths.append(path)
        _verify_parts(spec, paths)
        return Path(paths[0])
    already_cached = _is_fully_cached(spec)
    if not already_cached:
        _emit(progress_callback, "download", 0.0)
        logger.info(
            "Downloading summary model %s (~%.1f GB) from %s",
            spec.label, spec.approx_download_gb, spec.repo_id,
        )
    # The GUI shows download progress through _emit; hf_hub_download's own
    # tqdm bar would write to sys.stderr, which is None in the installed app
    # (pythonw.exe, no console) -- T16 finding #13.
    from huggingface_hub.utils import disable_progress_bars

    disable_progress_bars()
    paths = []
    try:
        for filename in spec.filenames:
            paths.append(huggingface_hub.hf_hub_download(
                repo_id=spec.repo_id, filename=filename, revision=spec.revision, token=False,
            ))
    except Exception as e:
        if _is_network_error(e):
            raise _error(SummarizationError, "model_download_failed",
                         model=spec.label, repo=spec.repo_id, error=e) from e
        logger.warning("Summary model download failed with an unexpected %s", type(e).__name__)
        raise _error(SummarizationError, "model_download_unexpected",
                     model=spec.label, repo=spec.repo_id,
                     error=f"{type(e).__name__}: {e}" if str(e) else type(e).__name__) from e
    _verify_parts(spec, paths)
    if not already_cached:
        _emit(progress_callback, "download", 100.0)
    return Path(paths[0])


# CUDA libraries the installed llama.cpp build links against, in load order
# (cublas64_13.dll imports cublasLt64_13.dll). Read from the PE import tables
# of the v0.3.35-cu132 wheel on 2026-11-12: ggml-cuda.dll imports
# cublas64_13.dll; the CUDA runtime is linked statically and the driver's
# nvcuda.dll comes with the NVIDIA driver. ggml.dll imports ggml-cuda.dll
# directly, so without these two DLLs llama.dll does not load at all: there
# is no CPU fallback with this wheel. Re-check both facts when the wheel
# changes.
LLAMA_CUDA_DLLS = ("cublasLt64_13.dll", "cublas64_13.dll")

# NVIDIA's pip wheels that put LLAMA_CUDA_DLLS into venv_gui (the first
# folder _cuda_dll_candidate_dirs tries). Quoted in ensure_llama_runtime's
# error; must equal the pins in requirements-gui.txt (pinned by
# test_wheel_pins_in_the_message_match_requirements_gui).
LLAMA_CUDA_WHEEL_PINS = ("nvidia-cublas==13.2.2.2", "nvidia-cuda-nvrtc==13.2.86")

# Set once ensure_llama_runtime() has succeeded in this process.
_llama_runtime_ready = False


def _llama_lib_dir() -> Optional[Path]:
    """llama_cpp's native lib folder, found without importing llama_cpp
    (importing it is what fails when a DLL is missing)."""
    spec = importlib.util.find_spec("llama_cpp")
    if spec is None or not spec.origin:
        return None
    return Path(spec.origin).parent / "lib"


def _cuda_dll_candidate_dirs(lib_dir: Path) -> list:
    """Folders that may hold LLAMA_CUDA_DLLS, best first: NVIDIA's pip wheel
    in this venv (`nvidia-cublas`, CUDA 13 layout nvidia/cu13/bin/x86_64),
    then the CUDA Toolkit named by CUDA_PATH (13.x keeps its DLLs in
    bin\\x64; llama_cpp itself only adds CUDA_PATH\\bin)."""
    dirs = [lib_dir.parent.parent / "nvidia" / "cu13" / "bin" / "x86_64"]
    cuda_path = os.environ.get("CUDA_PATH")
    if cuda_path:
        dirs += [Path(cuda_path) / "bin" / "x64", Path(cuda_path) / "bin"]
    return dirs


def _preload_dll(path: Path) -> None:
    import ctypes

    ctypes.WinDLL(str(path))


def _can_load_dll(name: str) -> bool:
    """Whether `name` loads the way llama_cpp loads its DLLs (winmode=0: the
    standard search order, including PATH)."""
    import ctypes

    try:
        ctypes.WinDLL(name, winmode=0)
    except OSError:
        return False
    return True


def ensure_llama_runtime() -> None:
    """Makes the CUDA 13 cuBLAS DLLs the bundled llama.cpp build needs
    loadable, or raises SummarizationError saying what is missing. Runs
    before the model download, so nobody downloads gigabytes the runtime
    can't load.

    The DLLs are preloaded by FULL PATH: llama.dll's import of
    "cublas64_13.dll" then binds to the module already in the process.
    os.add_dll_directory() does not work here (llama_cpp loads with
    winmode=0, which ignores those folders), and PATH is not changed, so
    child processes (the engine) are unaffected."""
    global _llama_runtime_ready
    if _llama_runtime_ready or sys.platform != "win32":
        return
    lib_dir = _llama_lib_dir()
    if lib_dir is None or not (lib_dir / "ggml-cuda.dll").is_file():
        # Not installed, or a CPU-only build: nothing CUDA to prepare. A
        # missing package is reported by load_model's import.
        _llama_runtime_ready = True
        return
    for folder in _cuda_dll_candidate_dirs(lib_dir):
        if not all((folder / name).is_file() for name in LLAMA_CUDA_DLLS):
            continue
        try:
            for name in LLAMA_CUDA_DLLS:
                _preload_dll(folder / name)
        except OSError as e:
            logger.warning("Couldn't preload the CUDA libraries from %s: %s", folder, e)
            continue
        _llama_runtime_ready = True
        return
    if all(_can_load_dll(name) for name in LLAMA_CUDA_DLLS):
        _llama_runtime_ready = True
        return
    raise _error(SummarizationError, "cuda_runtime_missing",
                 command="venv_gui\\Scripts\\python.exe -m pip install " + " ".join(LLAMA_CUDA_WHEEL_PINS))


def load_model(model_path: Path, n_gpu_layers: int = -1, n_ctx: int = N_CTX):
    """Loads a GGUF model fully offloaded to GPU by default. Falls back to a
    smaller context, then to CPU, on a *catchable* load failure -- see the
    module docstring for the honest limit on what this can catch (a hard
    ggml-level CUDA abort is not a Python exception and cannot be caught
    here or anywhere else in this process)."""
    ensure_llama_runtime()
    try:
        from llama_cpp import Llama
    except Exception as e:  # noqa: BLE001 -- llama_cpp raises RuntimeError/OSError for a DLL it can't load
        raise _error(SummarizationError, "runtime_start_failed", error=e) from e

    attempts = [
        (n_gpu_layers, n_ctx),
        (n_gpu_layers, max(2048, n_ctx // 2)),
        (0, max(2048, n_ctx // 2)),  # CPU fallback, smaller context
    ]
    last_error = None
    for gpu_layers, ctx in attempts:
        try:
            return Llama(
                model_path=str(model_path), n_gpu_layers=gpu_layers, n_ctx=ctx, verbose=False,
            )
        except Exception as e:  # noqa: BLE001 -- see module docstring: not every failure is catchable
            last_error = e
            logger.warning(
                "Failed to load summary model with n_gpu_layers=%s n_ctx=%s: %s",
                gpu_layers, ctx, e,
            )
    raise _error(SummarizationError, "model_load_failed", error=str(last_error))


def _disable_thinking(llm) -> None:
    """Makes every chat call on `llm` render the GGUF's own template with
    enable_thinking=False. llama-cpp-python 0.3.35 has no parameter for it: a
    chat_handler is the only way to pass a template variable. A model without
    a template is an error, because its summary would hold the reasoning."""
    # Unit tests replace llama_chat_format: after changing the llama-cpp-python
    # wheel or a model revision, check real output for <think> (limits_run.py on the stand).
    template =llm.metadata.get("tokenizer.chat_template")
    if not template:
        raise _error(SummarizationError, "model_load_failed", error="the model file has no chat template")
    from llama_cpp import llama_chat_format

    eos = llm.token_eos()
    formatter = llama_chat_format.Jinja2ChatFormatter(
        template=template, eos_token=llm._model.token_get_text(eos), bos_token="", stop_token_ids=[eos])
    llm.chat_handler = llama_chat_format.chat_formatter_to_chat_completion_handler(
        lambda **kwargs: formatter(**{**kwargs, "enable_thinking": False}))


def _prompt_overhead_tokens(llm, system_prompt_template: str) -> int:
    """Real token count of the fixed parts of a chat prompt (system message
    plus chat-template scaffolding), measured with the model's own loaded
    tokenizer/template rather than guessed -- the tokenizer and chat
    template differ per model, so a hardcoded constant here would silently
    drift from reality on a different catalog entry. `system_prompt_template`
    already has __TEMPLATE_STRUCTURE__/__SECTION_LIST__/__GLOSSARY__ filled
    in by the caller (see _render_system_prompts) -- only
    __LANGUAGE_INSTRUCTION__ is substituted here, with a representative
    (English) instruction for this measurement; the Russian variant differs
    by at most a couple of tokens, well within SAFETY_MARGIN_TOKENS."""
    # count=1: see the long comment above the *_SYSTEM_PROMPT constants --
    # __LANGUAGE_INSTRUCTION__ is always the leftmost sentinel in these
    # templates, strictly before any untrusted content is spliced in by
    # _render_sentinels(), so restricting to the first match only ever
    # targets the original, never a collision embedded in a user template.
    system_prompt = system_prompt_template.replace(
        "__LANGUAGE_INSTRUCTION__", _language_instruction("placeholder english text"), 1
    )
    try:
        rendered = llm.create_chat_completion(
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": ""}],
            max_tokens=1,
        )
    except Exception as e:  # noqa: BLE001 -- same wrapping as _complete()
        # The probe is the first call of every run, so a prompt that alone
        # doesn't fit (a large template on the 4096 fallback context) fails
        # HERE: llama-cpp-python raises ValueError("Requested tokens (N)
        # exceed context window of M") before generating anything. That is
        # the same situation _no_room_message() describes; anything else is
        # a generation failure, worded like _complete()'s.
        if isinstance(e, ValueError) and "context window" in str(e):
            raise _no_room_error(_context_size(llm)) from e
        raise _error(SummarizationError, "generation_failed", error=e) from e
    return rendered["usage"]["prompt_tokens"]


def _format_rows(rows) -> str:
    """Speaker-labelled plain text, one line per row, e.g.
    "Speaker 1: some text" -- timestamps (row["time"]) are deliberately
    dropped: the summary only needs who-said-what, and dropping the time
    prefix measurably saves context budget (a few tokens per line), which
    matters for N_CTX=8192 comfortably covering a single-shot summary
    without chunking on longer recordings (see N_CTX's own docstring)."""
    lines = []
    for row in rows:
        text = (row.get("text") or "").strip()
        if not text:
            continue
        if not _row_is_labelled(row):
            # Single-speaker transcript: plain text, no "Speaker"/"Unknown"
            # prefix for the model to invent participants from.
            lines.append(text)
            continue
        lines.append(f"{_speaker_label(row)}: {text}")
    return "\n".join(lines)


def _count_tokens(llm, text: str) -> int:
    return len(llm.tokenize(text.encode("utf-8"), add_bos=False))


def _context_size(llm) -> int:
    """The context window the model was ACTUALLY loaded with -- load_model()
    may have fallen back to a smaller one than N_CTX (weak GPU), and every
    prompt budget must follow that, not the requested size. Falls back to
    N_CTX for an object that doesn't expose it."""
    n_ctx = getattr(llm, "n_ctx", None)
    try:
        value = int(n_ctx() if callable(n_ctx) else n_ctx)
    except (TypeError, ValueError):
        return N_CTX
    return value if value > 0 else N_CTX


def _output_limits(spec: SummaryModelSpec, n_ctx: int) -> tuple:
    """(final, chunk) output token limits for the context really loaded. They
    shrink with the context to leave room for the text next to a large
    template, but never below the class defaults. A 4096 context
    (load_model()'s fallback) still gives chunks 600 tokens: at 341,
    Qwen3.5-4B's chunk summaries were cut off."""
    final = min(spec.max_tokens_final, max(SummaryModelSpec.max_tokens_final, n_ctx // 4))
    chunk = min(spec.max_tokens_chunk, max(SummaryModelSpec.max_tokens_chunk, n_ctx // 6))
    return final, chunk


def _split_long_line(line: str, llm, budget_tokens: int):
    """Splits one line that alone exceeds `budget_tokens` into consecutive
    pieces that each fit, nothing dropped. Each piece is the longest prefix
    (binary search on characters, per the model's own tokenizer) that fits,
    moved back to the last space inside it when there is one -- text with no
    spaces at all (e.g. Chinese) is still split, just mid-run. A prefix is
    capped at budget_tokens * 32 characters (no real tokenizer packs more
    per token) to bound the work per piece."""
    pieces = []
    rest = line.strip()
    while rest:
        if _count_tokens(llm, rest) <= budget_tokens:
            pieces.append(rest)
            break
        lo, hi = 1, min(len(rest), max(1, budget_tokens) * 32)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if _count_tokens(llm, rest[:mid]) <= budget_tokens:
                lo = mid
            else:
                hi = mid - 1
        cut = lo
        space = rest.rfind(" ", 0, cut + 1)
        if space > 0:
            cut = space
        piece = rest[:cut].strip()
        if piece:
            pieces.append(piece)
        rest = rest[cut:].strip()
    return pieces


def _chunk_lines(lines, llm, budget_tokens: int):
    """Greedily packs transcript lines into chunks whose token count (per
    the model's own tokenizer) stays under `budget_tokens`. A single line
    longer than the whole budget on its own is split into several pieces
    first (_split_long_line) -- it used to be kept as one oversized chunk,
    which overflowed the context: the live-summary path sends the whole live
    transcript as one single row/line."""
    chunks = []
    current: list[str] = []
    current_tokens = 0
    for line in lines:
        line_tokens = _count_tokens(llm, line)
        if line_tokens <= budget_tokens:
            parts = [(line, line_tokens)]
        else:
            parts = [(p, _count_tokens(llm, p)) for p in _split_long_line(line, llm, budget_tokens)]
        for part, part_tokens in parts:
            if current and current_tokens + part_tokens > budget_tokens:
                chunks.append("\n".join(current))
                current, current_tokens = [], 0
            current.append(part)
            current_tokens += part_tokens
    if current:
        chunks.append("\n".join(current))
    return chunks


def _complete(llm, system_prompt_template: str, user_content: str, max_tokens: int, temperature: float,
              notes: str = "") -> str:
    """`system_prompt_template` is one of the *_SYSTEM_PROMPT templates
    above, already rendered by _render_system_prompts() except for its
    remaining `__LANGUAGE_INSTRUCTION__` token -- filled in here from
    `user_content` itself (the actual text this call is responding to), via
    _detect_dominant_language(). The same instruction is also restated next
    to the content in the user message -- see _LANGUAGE_REMINDER_TEMPLATE's
    docstring for why both places matter."""
    instruction = _language_instruction(user_content)
    # count=1: see _prompt_overhead_tokens above and the comment above the
    # *_SYSTEM_PROMPT constants -- same leftmost-sentinel-is-always-the-
    # original-one reasoning.
    system_prompt = system_prompt_template.replace("__LANGUAGE_INSTRUCTION__", instruction, 1)
    # `notes` (_structure_reminder) is plain text spliced in with str.format
    # as a VALUE, never re-parsed as a format string -- braces in a user
    # template or a transcript term are safe here.
    if notes:
        reminder = _FULL_REMINDER_TEMPLATE.format(notes=notes, language_instruction=instruction)
    else:
        reminder = _LANGUAGE_REMINDER_TEMPLATE.format(language_instruction=instruction)
    try:
        out = llm.create_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content + reminder},
            ],
            max_tokens=max_tokens,
            temperature=temperature,
        )
    except Exception as e:  # noqa: BLE001 -- see module docstring
        raise _error(SummarizationError, "generation_failed", error=e) from e
    return out["choices"][0]["message"]["content"].strip()


def _check_cancelled(cancel_check) -> None:
    if cancel_check is not None and cancel_check():
        raise SummarizationCancelled("Summarization was cancelled.")


def _render_system_prompts(template_key: str, rows, glossary_text: Optional[str]):
    """Builds the three system prompts for this run, all still carrying an
    unfilled __LANGUAGE_INSTRUCTION__ token (filled in per-call by
    _complete/_prompt_overhead_tokens, since each map/reduce call can in
    principle see different-language content). template_body/glossary/
    section_list are computed once here so the chunk and reduce prompts stay
    consistent with the final template actually selected for this run (see
    this module's docstring for why that consistency matters)."""
    template_body = _final_template_body(template_key, rows)
    glossary = _glossary_instruction(glossary_text)
    section_list = ", ".join(_section_headings(template_body)) or "the sections below"
    if _rows_have_speaker_labels(rows):
        summary_base, chunk_base, reduce_base = SUMMARY_SYSTEM_PROMPT, CHUNK_SYSTEM_PROMPT, REDUCE_SYSTEM_PROMPT
    else:
        summary_base, chunk_base, reduce_base = (
            SUMMARY_SYSTEM_PROMPT_UNLABELLED, CHUNK_SYSTEM_PROMPT_UNLABELLED, REDUCE_SYSTEM_PROMPT_UNLABELLED)
    # Each call below is a single _render_sentinels() pass, not a chain of
    # sequential .replace() calls -- see the long comment above the
    # *_SYSTEM_PROMPT constants for why that distinction is what actually
    # closes the sentinel-collision class of bug (a user template's own text
    # containing a literal "__GLOSSARY__"-shaped substring getting a second,
    # unintended substitution applied to it).
    summary_prompt = _render_sentinels(
        summary_base,
        __TEMPLATE_STRUCTURE__=template_body,
        __GLOSSARY__=glossary,
    )
    chunk_prompt = _render_sentinels(
        chunk_base,
        __SECTION_LIST__=section_list,
        __GLOSSARY__=glossary,
    )
    reduce_prompt = _render_sentinels(
        reduce_base,
        __TEMPLATE_STRUCTURE__=template_body,
        __GLOSSARY__=glossary,
    )
    return summary_prompt, chunk_prompt, reduce_prompt


def _drop_empty_sections(summary: str) -> str:
    """Removes Markdown sections the model left with no content at all (a
    heading directly followed by another heading or the end) -- the
    deterministic half of "omit a section that has nothing in it". A
    section that SAYS there is nothing is not detected here (no reliable
    rule across languages); the prompt asks the model not to write those."""
    matches = list(_HEADING_RE.finditer(summary))
    if not matches:
        return summary
    pieces = [summary[: matches[0].start()]]
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(summary)
        body = summary[m.end():end]
        # A heading whose only content is deeper sub-headings is not empty.
        has_children = i + 1 < len(matches) and len(matches[i + 1].group(1)) > len(m.group(1))
        if body.strip() or has_children:
            pieces.append(summary[m.start():end])
    return "".join(pieces).strip()


def _restore_template_headings(summary: str, template_body: str) -> str:
    """Puts the template's own heading text back when the model translated
    the headings (measured 2026-11-07: Vikhr-1.5B wrote "## Обзор" etc. for a
    Russian transcript under every prompt wording tried). Only when the
    mapping is unambiguous: the summary has exactly as many headings as the
    template (Participants excluded -- code-written), at the same levels,
    in the same order. If the model dropped or added a section, nothing is
    changed rather than risk putting a heading over the wrong content."""
    wanted = list(_HEADING_RE.finditer(template_body))
    found = list(_HEADING_RE.finditer(summary))
    if not wanted or len(found) != len(wanted):
        return summary
    if any(len(f.group(1)) != len(w.group(1)) for f, w in zip(found, wanted)):
        return summary
    out, last = [], 0
    for f, w in zip(found, wanted):
        out.append(summary[last:f.start()])
        out.append(f"{w.group(1)} {w.group(2).strip()}")
        last = f.end()
    out.append(summary[last:])
    return "".join(out)


def _no_room_message(n_ctx: int) -> str:
    return ERROR_MESSAGES["context_too_small"].format(tokens=n_ctx)


def _no_room_error(n_ctx: int) -> SummarizationError:
    return _error(SummarizationError, "context_too_small", tokens=n_ctx)


def _map_reduce_summarize(
    llm, transcript_text: str, spec: SummaryModelSpec,
    progress_callback: ProgressCallback, cancel_check=None,
    summary_prompt: Optional[str] = None, chunk_prompt: Optional[str] = None, reduce_prompt: Optional[str] = None,
    final_notes: str = "", chunk_notes: str = "",
) -> str:
    # final_notes/chunk_notes: _structure_reminder() text appended to the
    # user message of the final/reduce and the chunk calls respectively.
    # Not part of the probe-measured overhead (the probe sends an empty user
    # message), so their real token count is subtracted from each budget
    # here; SAFETY_MARGIN_TOKENS still covers the short language line.
    # summary_prompt/chunk_prompt/reduce_prompt default to the raw,
    # unrendered *_SYSTEM_PROMPT templates (still carrying their
    # __TEMPLATE_STRUCTURE__/__SECTION_LIST__/__GLOSSARY__ tokens verbatim)
    # so this function keeps working standalone -- summarize_transcript()
    # below always passes fully-rendered prompts explicitly (see
    # _render_system_prompts).
    summary_prompt = SUMMARY_SYSTEM_PROMPT if summary_prompt is None else summary_prompt
    chunk_prompt = CHUNK_SYSTEM_PROMPT if chunk_prompt is None else chunk_prompt
    reduce_prompt = REDUCE_SYSTEM_PROMPT if reduce_prompt is None else reduce_prompt

    n_ctx = _context_size(llm)
    if n_ctx != N_CTX:
        logger.info("Summary model runs with a %s-token context (requested %s); budgets follow it.", n_ctx, N_CTX)
    max_final, max_chunk = _output_limits(spec, n_ctx)
    final_notes_tokens = _count_tokens(llm, final_notes) if final_notes else 0
    chunk_notes_tokens = _count_tokens(llm, chunk_notes) if chunk_notes else 0
    overhead = _prompt_overhead_tokens(llm, summary_prompt)
    budget = n_ctx - overhead - final_notes_tokens - max_final - SAFETY_MARGIN_TOKENS
    full_tokens = _count_tokens(llm, transcript_text)

    if full_tokens <= budget:
        _emit(progress_callback, "summarize", 50.0)
        _check_cancelled(cancel_check)
        result = _complete(llm, summary_prompt, transcript_text, max_final, spec.temperature,
                           notes=final_notes)
        _emit(progress_callback, "summarize", 100.0)
        return result

    # Doesn't fit in one call -- map (summarize each chunk), then reduce
    # (summarize the summaries), repeating the reduce step if even the
    # partial summaries don't all fit in one final call.
    chunk_overhead = _prompt_overhead_tokens(llm, chunk_prompt)
    chunk_budget = n_ctx - chunk_overhead - chunk_notes_tokens - max_chunk - SAFETY_MARGIN_TOKENS
    if chunk_budget <= 0:
        raise _no_room_error(n_ctx)
    chunks = _chunk_lines(transcript_text.split("\n"), llm, chunk_budget)

    summaries = []
    for i, chunk in enumerate(chunks):
        _check_cancelled(cancel_check)  # only *between* chunks -- see SummarizationCancelled's docstring
        _emit(progress_callback, "summarize", 5.0 + 65.0 * i / max(1, len(chunks)))
        summaries.append(_complete(llm, chunk_prompt, chunk, max_chunk, spec.temperature,
                                   notes=chunk_notes))
    _emit(progress_callback, "summarize", 70.0)

    reduce_overhead = _prompt_overhead_tokens(llm, reduce_prompt)
    reduce_budget = n_ctx - reduce_overhead - final_notes_tokens - max_final - SAFETY_MARGIN_TOKENS
    level = 0
    previous_joined_tokens = None
    while True:
        joined = "\n\n".join(f"Part {i + 1}:\n{s}" for i, s in enumerate(summaries))
        joined_tokens = _count_tokens(llm, joined)
        _check_cancelled(cancel_check)
        if joined_tokens <= reduce_budget or len(summaries) == 1:
            _emit(progress_callback, "summarize", 90.0)
            final = _complete(llm, reduce_prompt, joined, max_final, spec.temperature, notes=final_notes)
            _emit(progress_callback, "summarize", 100.0)
            return final
        # A level that didn't shrink the text means the reduce budget is
        # smaller than what one reduce call itself returns (a small context,
        # a large template) -- another level would loop forever.
        if reduce_budget <= 0 or (previous_joined_tokens is not None and joined_tokens >= previous_joined_tokens):
            raise _no_room_error(n_ctx)
        previous_joined_tokens = joined_tokens
        # Still too big -- reduce one level: group summaries into batches
        # that fit reduce_budget and summarize each batch down, then loop.
        level += 1
        batches = _chunk_lines(
            [f"Part {i + 1}:\n{s}" for i, s in enumerate(summaries)], llm, reduce_budget,
        )
        summaries = [_complete(llm, reduce_prompt, b, max_final, spec.temperature, notes=final_notes)
                     for b in batches]
        _emit(progress_callback, "summarize", min(89.0, 70.0 + 10.0 * level))


def summarize_transcript(
    rows,
    model_key: str,
    output_path,
    system=None,
    template_key: Optional[str] = None,
    glossary_text: Optional[str] = None,
    progress_callback: ProgressCallback = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    offline: bool = False,
    format_file: Optional[Callable[[str], str]] = None,
) -> str:
    """Main entry point. `rows` is the same list[dict] shape
    gui_pyside/task_tab.py's parse_srt_transcript() already produces
    ({"time", "speaker_idx", "text"}) -- this module never parses an .srt
    file itself, so it stays independent of that GUI module's import (which
    pulls in PySide6 at module scope) while still reusing its parsing logic
    via whatever the caller passes in, per this project's engine/GUI
    separation.

    `system` is the optional hardware-detection dict (system_scan.py's
    shape, same one settings_tab.py/params.py already use) -- used only for
    the pre-flight fits_in_vram_gb check; pass None to skip that check.

    `template_key` selects a summary template (see list_templates()); None
    or an unresolvable key falls back to DEFAULT_TEMPLATE_KEY (see
    load_template_body). `glossary_text` is the already-resolved text of
    whichever terminology preset the caller selected (see
    gui_pyside/glossaries.py) -- injected into the system prompt so the LLM
    is told about the same domain terms the transcription stage was. Pass
    None/"" for no terminology hint.

    `offline` (Settings -> General -> Offline mode): the model must already
    be cached; nothing is downloaded and no network request is made (see
    download_model).

    Writes the summary to `output_path` (mirrors transcribe_with_speakers.py
    writing its own .txt/.srt outputs) and returns the summary text, which is
    Markdown. `format_file` converts it for the file only.
    Raises SummarizationError with a user-facing message on any expected
    failure (download, load, generation, or write)."""
    spec = MODEL_CATALOG.get(model_key)
    if spec is None:
        raise _error(SummarizationError, "model_unknown", model=model_key)

    vram_gb = (system or {}).get("vram_gb")
    if not fits_in_vram_gb(spec, vram_gb):
        logger.warning(
            "Summary model %s (~%.1f GB VRAM) may not fit in %.1f GB VRAM -- attempting anyway "
            "with the built-in load-time fallback ladder (see load_model).",
            spec.label, spec.approx_vram_gb, vram_gb,
        )

    transcript_text = _format_rows(rows)
    if not transcript_text.strip():
        raise _error(SummarizationError, "transcript_empty")

    template_key = template_key or DEFAULT_TEMPLATE_KEY
    summary_prompt, chunk_prompt, reduce_prompt = _render_system_prompts(template_key, rows, glossary_text)
    template_body = _final_template_body(template_key, rows)
    final_notes = _structure_reminder(template_body, transcript_text, final=True)
    chunk_notes = _structure_reminder(template_body, transcript_text, final=False)

    ensure_llama_runtime()  # before the download: no point fetching a model we can't load
    model_path = download_model(spec, progress_callback, offline=offline)
    _check_cancelled(cancel_check)

    _emit(progress_callback, "load", 0.0)
    llm = load_model(model_path)
    _emit(progress_callback, "load", 100.0)

    try:
        if spec.disable_thinking:
            _disable_thinking(llm)
        summary = _map_reduce_summarize(
            llm, transcript_text, spec, progress_callback, cancel_check=cancel_check,
            summary_prompt=summary_prompt, chunk_prompt=chunk_prompt, reduce_prompt=reduce_prompt,
            final_notes=final_notes, chunk_notes=chunk_notes,
        )
        summary = _restore_template_headings(_drop_empty_sections(summary), template_body)
        summary = _insert_participants(summary, template_key, rows)
    finally:
        # Explicit close (llama-cpp-python's own __del__ would eventually
        # free the CUDA context anyway, but not necessarily right when this
        # function returns) -- this process keeps running as the GUI, so
        # freeing VRAM promptly here matters if the user runs summarization
        # again on a different file in the same session.
        close = getattr(llm, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                logger.exception("Error while closing the summary model -- ignoring")

    try:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        file_text = format_file(summary) if format_file else summary
        output_path.write_text(file_text + "\n", encoding="utf-8")
    except OSError as e:
        raise _error(SummarizationError, "save_failed", path=str(output_path), error=e) from e

    return summary
