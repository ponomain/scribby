"""
Audio transcription with speaker identification (diarization) via faster-whisper + pyannote.audio.

Before the first run:
    1. Get a token at https://huggingface.co/settings/tokens
    2. Accept the terms of use on the model page:
       - https://huggingface.co/pyannote/speaker-diarization-community-1
    3. Make the token available, either way works (the env var wins if both are set):
       - sign in once with `hf auth login` (huggingface_hub's CLI, in venv312\\Scripts);
         it saves the token to the standard Hugging Face token file
         (%HF_TOKEN_PATH%, else %HF_HOME%\\token, else ~\\.cache\\huggingface\\token);
       - or add an HF_TOKEN user environment variable in Windows Settings
         ("Edit environment variables for your account"); new terminals and
         a restarted Scribby pick it up.
         Do not paste the token into a command line (it stays in shell history).
    Steps 1-3 are not needed for a single-speaker recording run with
    --speakers 1: speaker identification is skipped entirely (no pyannote
    download, no token) and the transcript has no speaker labels.

    Privacy: the audio itself is never sent anywhere. The network is only used
    to download model weights from Hugging Face on first run (after that they
    are cached in ~/.cache/huggingface) and to look up their hashes once. To
    guarantee no network requests, set the HF_HUB_OFFLINE=1 environment
    variable (the GUI's Settings -> General -> Offline mode does that for
    every engine run), after the models have been downloaded at least once.
    A model that is not in the cache then stops the run with an explicit
    message instead of being downloaded.

Usage:
    python transcribe_with_speakers.py "path_to_file.mp3"
"""

import sys
import os
import argparse
import bisect
import collections
import hashlib
import itertools
import json
import re
import shutil
import wave
import contextlib
import dataclasses

# The single version source (project root, no imports of its own).
from scribby_version import version_text
# Result names, shared with the GUI (project root, stdlib only).
import output_naming
import onnx_recognizer
from speaker_embeddings import use_fast_cpu_embeddings

# `transcribe_with_speakers.py --version` on its own answers here, before the
# torch/faster-whisper/pyannote imports below (several seconds, and a CUDA
# initialisation, just to print a number). Only the exact one-argument form
# takes this path; `--version` mixed with other arguments still works, through
# argparse's action="version" in parse_args(), after the full import. Both
# print the same version_text() (pinned by tests/test_version.py).
if __name__ == "__main__" and sys.argv[1:] == ["--version"]:
    print(version_text())
    sys.exit(0)

# pyannote.audio's OpenTelemetry usage metrics are ON by default:
# pyannote/audio/telemetry/metrics.py fills PYANNOTE_METRICS_ENABLED in from
# its own config.yaml (`metrics_enabled: true`) when the variable is unset,
# and then reports every pipeline run (recording duration, speaker count, a
# session id) to otel.pyannote.ai. Scribby is an offline app, so this is
# forced off unconditionally -- overriding even an explicit "true" in the
# user's environment -- and BEFORE any third-party import below, so pyannote
# never sees any other value (pinned by tests/test_pyannote_telemetry.py).
# The GUI also passes the same value to every child process it spawns
# (gui_pyside/workers.py), as a second layer.
os.environ["PYANNOTE_METRICS_ENABLED"] = "0"

# huggingface_hub's optional usage telemetry: unless HF_HUB_DISABLE_TELEMETRY
# (or HF_HUB_OFFLINE) is set when it is imported, every request header it
# builds runs detect_agent(), which fetches
# https://huggingface.co/api/agent-harnesses (at most once per 24 h) and adds
# the torch version to the user agent. Read ONCE at import, so it is set here,
# before the import below; this covers the command line (run_transcribe.ps1,
# a direct `python transcribe_with_speakers.py`). The GUI sets it for every
# child too (gui_pyside/workers.py). setdefault: a value the user set
# explicitly is kept (pinned by tests/test_hf_telemetry.py).
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import huggingface_hub
import huggingface_hub.constants
import huggingface_hub.errors

# The user's HF token: HF_TOKEN env var first, then the token file
# `hf auth login` writes (local module, imports huggingface_hub lazily --
# kept below the PYANNOTE_METRICS_ENABLED line like every other import).
import hf_token as hf_token_source

# When launched by the GUI, PYTHONIOENCODING=utf-8/PYTHONUTF8=1 are already
# set in the subprocess env -- but run_transcribe.ps1 and any direct
# `python transcribe_with_speakers.py ...` invocation set neither. On a
# non-English-locale Windows machine (this project's own default --language
# is "ru"), Python then falls back to the system ANSI codepage (e.g. cp1251)
# for stdout/stderr whenever they aren't a real console (piped to a file, a
# terminal that redirects, etc.) or even in a plain console lacking a UTF-8
# active code page. A transcribed segment containing a character outside that
# codepage (curly quotes, an ellipsis character, mixed-script text -- not
# exotic for real speech) then crashes with UnicodeEncodeError partway
# through printing/writing results -- confirmed empirically (reproduced via
# a bare launcher-style invocation (as the since-deleted .bat did), no PYTHONIOENCODING
# set; local-ai-app-performance-engineer, 2026-08-27 CPU/weak-hardware
# audit). reconfigure() makes stdout/stderr UTF-8 unconditionally, and
# errors="replace" means an even-more-exotic character degrades to a
# placeholder glyph instead of aborting the run.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Offline mode is the HF_HUB_OFFLINE=1 environment variable (the GUI sets it,
# plus TRANSFORMERS_OFFLINE=1, in the child's env when Settings -> General ->
# Offline mode is on). huggingface_hub reads it ONCE, at import time (above),
# so it must be in the environment before this process starts; setting
# os.environ here would be too late. See hub_offline_mode().

# Fix for ctranslate2 (the faster-whisper engine) on Windows: the cuBLAS/cuDNN
# DLLs from the nvidia-*-cu12 packages live in a bin/ subfolder and ctranslate2
# loads them lazily (not on import, but on the first real GPU computation), so
# both os.add_dll_directory and an explicit PATH addition are needed.
#
# IMPORTANT: this fix is applied only around the faster-whisper call and
# rolled back right after — otherwise it conflicts with the different cuDNN
# version that torch uses for pyannote.audio, causing
# CUDNN_STATUS_SUBLIBRARY_VERSION_MISMATCH.
import importlib.util
import logging

# The [dll-fix] details are for debugging only: on stdout they landed in the
# GUI's log on every run (T16 #10), including CPU runs that never use them.
_dll_fix_logger = logging.getLogger("scribby.dll_fix")

_original_path = os.environ.get("PATH", "")
_dll_directory_handles = []


def _enable_ctranslate2_dll_fix():
    for package_name in ("nvidia.cublas", "nvidia.cudnn", "nvidia.cuda_runtime"):
        spec = importlib.util.find_spec(package_name)
        if spec is None or not spec.submodule_search_locations:
            continue
        package_dir = spec.submodule_search_locations[0]
        for subdir in ("bin", "lib"):
            candidate = os.path.join(package_dir, subdir)
            if os.path.isdir(candidate):
                _dll_directory_handles.append(os.add_dll_directory(candidate))
                os.environ["PATH"] = candidate + os.pathsep + os.environ.get("PATH", "")
                _dll_fix_logger.debug("[dll-fix] path enabled (faster-whisper only): %s", candidate)


def _disable_ctranslate2_dll_fix():
    while _dll_directory_handles:
        _dll_directory_handles.pop().close()
    os.environ["PATH"] = _original_path
    _dll_fix_logger.debug("[dll-fix] path disabled, PATH restored to original (for pyannote/torch)")


def _speech_model_loading_line(device):
    """'(GPU)' was printed whatever --device said (T16 #10)."""
    return f"Loading speech recognition model ({'GPU' if device == 'cuda' else 'CPU'})..."


def _enable_ctranslate2_dll_fix_for(device):
    """The fix is only for CUDA: ctranslate2 loads cuBLAS/cuDNN lazily, on
    the first GPU computation, so a CPU run never touches them (checked
    2026-12-08 in venv312: a CPU transcription with no fix loads no
    cublas/cudnn/cudart module)."""
    if device == "cuda":
        _enable_ctranslate2_dll_fix()

from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
from faster_whisper.vad import VadOptions, get_speech_timestamps

# pyannote.audio (Required-by chain: torchcodec is a hard dependency of the
# pyannote-audio package, so it's always installed) tries to import
# torchcodec at import time and, if that fails, emits a multi-line
# warnings.warn() with a full traceback for every FFmpeg version it probed
# (pyannote/audio/core/io.py). On this Windows setup torchcodec's DLLs never
# load (missing "full-shared" FFmpeg build) -- this is expected, not a
# regression, and harmless: this project never uses pyannote's built-in
# file-path decoding in the first place, it always hands pyannote an
# already-decoded waveform via decode_audio_or_explain()/av instead, so
# torchcodec is never needed. Without this filter, that
# always-triggered, always-harmless warning shows up verbatim in the GUI's
# progress log on every single run and reads like a crash. Matched on the
# specific message text (not a blanket ignore) so an unrelated future
# UserWarning from this module still surfaces normally.
import warnings

warnings.filterwarnings(
    "ignore",
    # `message` is matched with re.match against the *start* of the warning
    # text, and Python regex "." doesn't cross newlines by default -- the
    # actual message starts with a literal "\n" before "torchcodec...", so a
    # plain ".*torchcodec..." pattern silently never matches. "(?s)" (DOTALL)
    # makes "." match newlines too, so the leading "\n" doesn't break the match.
    message=r"(?s).*torchcodec is not installed correctly.*",
    category=UserWarning,
)

from pyannote.audio import Pipeline
import torch


# NOTE: format_timestamp/format_timestamp_vtt/_write_txt_line/
# _write_srt_block/_write_vtt_block/export_txt/export_srt/export_vtt below
# are DUPLICATED in gui_pyside/transcript_export.py, line-for-line, on
# purpose -- that module cannot import this one (this file pulls in
# torch/faster_whisper/pyannote.audio at module top level, none of which
# are installed in venv_gui; see gui_pyside/transcript_export.py's own
# module docstring for the full rationale). If the TXT/SRT/VTT format changes here,
# update the copies there too by hand -- tests/test_export_parity.py
# guards against silent drift between the two.
def format_timestamp(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_timestamp_vtt(seconds):
    """Same as format_timestamp, but with the '.' millisecond separator
    WebVTT requires instead of SRT's ','  -- the one timecode difference
    between the two formats (WebVTT spec:
    https://www.w3.org/TR/webvtt1/#webvtt-timestamp). format_timestamp
    always emits exactly one comma, so a single non-counting replace is
    enough; no need to duplicate the h/m/s/ms formatting logic."""
    return format_timestamp(seconds).replace(",", ".", 1)


def get_speaker_at_time(diarization_segments, time_point):
    """Finds who is speaking at a given point in time.

    Supports both formats found across different versions of
    pyannote.audio:
    - old (Annotation.itertracks(yield_label=True)) — triples
      (segment, track_id, speaker_label);
    - new (community-1, output.speaker_diarization) — pairs
      (segment, speaker_label).
    """
    for entry in diarization_segments:
        if len(entry) == 3:
            turn, _, speaker = entry
        else:
            turn, speaker = entry
        if turn.start <= time_point <= turn.end:
            return speaker
    return "Unknown"


def _speaker_finder(turns):
    """A function giving the speaker at a point in time or, in a pause, of the
    nearest turn. Where turns overlap, the one that starts first wins."""
    # Both entry formats start with the turn and end with the speaker.
    turns = sorted(turns, key=lambda e: e[0].start)
    latest_ends = list(itertools.accumulate((e[0].end for e in turns), max))

    def find(time_point):
        if not turns:
            return "Unknown"
        # Every turn before i is over; of the rest, turn i starts first.
        i = bisect.bisect_left(latest_ends, time_point)
        if i > 0 and (i == len(turns)
                      or turns[i][0].start - time_point >= time_point - latest_ends[i - 1]):
            i = bisect.bisect_left(latest_ends, latest_ends[i - 1])
        return turns[i][-1]

    return find


# Chinese, Japanese, Thai, Lao and Burmese letters and full-width punctuation.
_UNSPACED_SCRIPT = re.compile(
    "[\u0e00-\u0eff\u1000-\u109f\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uff9f\U00020000-\U0003ffff]")


def _spoken_words(words):
    """Whisper's words grouped into the words a reader sees: it returns
    "ivan@mail.ru" as " ivan", "@mail", ".ru", and only a leading space marks
    a new word. Scripts written without spaces keep Whisper's own division."""
    groups = []
    for word in words:
        if groups and not word.word.startswith(" ") and not _UNSPACED_SCRIPT.search(
                groups[-1][-1].word[-1:] + word.word[:1]):
            groups[-1].append(word)
        else:
            groups.append([word])
    return groups


def _has_digit(group):
    return any(c.isdigit() for word in group for c in word.word)


def _absorb_short_runs(speakers):
    """Gives each run of one or two words to its longer neighbour, in place,
    shortest run first: runs that short are mostly diarization noise."""
    while True:
        runs = [list(run) for _, run in itertools.groupby(range(len(speakers)), key=speakers.__getitem__)]
        shortest = min(range(len(runs)), key=lambda i: len(runs[i]))
        if len(runs) < 2 or len(runs[shortest]) > 2:
            return
        neighbours = [i for i in (shortest - 1, shortest + 1) if 0 <= i < len(runs)]
        longer = max(neighbours, key=lambda i: len(runs[i]))
        for i in runs[shortest]:
            speakers[i] = speakers[runs[longer][0]]


def _speaker_pieces(segment, diarization_segments, find_speaker, split):
    """The segment as (raw speaker, words) pairs, cut where the speaker
    changes; without ``split``, one pair with the speaker of most words."""
    if not segment.words:
        return [(get_speaker_at_time(diarization_segments, (segment.start + segment.end) / 2), [])]
    groups = _spoken_words(segment.words)
    speakers = [find_speaker((group[0].start + group[0].end) / 2) for group in groups]
    if not split:
        return [(collections.Counter(speakers).most_common(1)[0][0], segment.words)]
    # An email or a number split across two lines would slip past redaction:
    # groups are never cut, and neighbours with digits stay together.
    for i in range(1, len(groups)):
        if _has_digit(groups[i - 1]) and _has_digit(groups[i]):
            speakers[i] = speakers[i - 1]
    _absorb_short_runs(speakers)
    return [(speaker, [word for _, group in run for word in group])
            for speaker, run in itertools.groupby(zip(speakers, groups), key=lambda pair: pair[0])]


# Value of an entry's "speaker" field when the transcript carries no speaker
# labels at all: diarization was skipped (--speakers 1) or found fewer than
# two distinct speakers (see build_result_segments). The key itself always
# stays in _result.json, so the list schema every consumer reads is
# unchanged; only the label is empty, and every writer below (and its twin
# in gui_pyside/transcript_export.py) then drops the "<speaker>: " prefix.
NO_SPEAKER_LABEL = ""


def _entry_text_with_speaker(entry):
    """``"<speaker>: <text>"``, or just ``<text>`` for an entry carrying
    NO_SPEAKER_LABEL. The one place the TXT/SRT/VTT line body is built."""
    speaker = entry["speaker"]
    return f"{speaker}: {entry['text']}" if speaker else entry["text"]


def _write_txt_line(txt_file, entry):
    """Writes and flushes one TXT line (``f"{speaker}: {text}"``, same format
    as before the Step-0 refactor; plain ``text`` for an unlabelled entry).
    Shared by the live incremental writer in main() and by export_txt below,
    so the line format is defined in exactly one place."""
    txt_file.write(f"{_entry_text_with_speaker(entry)}\n")
    txt_file.flush()


def _write_srt_block(srt_file, index, entry):
    """Writes and flushes one SRT block (index / timecode / text, same
    format as before the Step-0 refactor). Shared by the live incremental
    writer in main() and by export_srt below."""
    srt_file.write(f"{index}\n")
    srt_file.write(
        f"{format_timestamp(entry['start'])} --> {format_timestamp(entry['end'])}\n"
    )
    srt_file.write(f"{_entry_text_with_speaker(entry)}\n\n")
    srt_file.flush()


def _write_vtt_block(vtt_file, index, entry):
    """Writes and flushes one WebVTT cue block. Deliberately kept as a
    near-mirror of _write_srt_block above (index / timecode / text) rather
    than a from-scratch format, since that's the whole point of WebVTT being
    "almost identical to SRT": a cue
    identifier before the timecode line isn't required by the WebVTT spec,
    but including one costs nothing and keeps this function trivially
    comparable to its SRT twin. The only real differences are the
    caller-written one-time "WEBVTT" header (see export_vtt) and the
    timecode separator (format_timestamp_vtt's '.' instead of ',')."""
    vtt_file.write(f"{index}\n")
    vtt_file.write(
        f"{format_timestamp_vtt(entry['start'])} --> {format_timestamp_vtt(entry['end'])}\n"
    )
    vtt_file.write(f"{_entry_text_with_speaker(entry)}\n\n")
    vtt_file.flush()


def export_vtt(results, vtt_path):
    """Writes WebVTT subtitles from a complete in-memory result list -- same
    "reusable exporter, not used for the live run's first write" role as
    export_txt/export_srt above. Unlike TXT/SRT, this one IS used for the
    live run's first write too (see main()'s Step 3): VTT is generated
    unconditionally once `results` is already fully built in memory, so
    there's no long-running merge loop to interleave incremental writes
    with -- the same reasoning that already applies to the JSON write."""
    with open(vtt_path, "w", encoding="utf-8") as vtt_file:
        vtt_file.write("WEBVTT\n\n")
        for i, entry in enumerate(results, start=1):
            _write_vtt_block(vtt_file, i, entry)


def build_result_segments(whisper_segments, diarization_segments, on_entry=None, languages=None,
                          word_turns=None, split=True):
    """Merges ASR segments with speaker labels into the in-memory shape the
    rest of the pipeline is built on: a list of
    ``{start, end, speaker, text, words}`` dicts, one per Whisper segment,
    or several when the speaker changes inside it. ``split=False`` (the
    translate task, where word times are unreliable) keeps one per segment,
    with the speaker of most of its words.

    Each word gets the speaker of the turn at its midpoint, or of the
    nearest turn in a pause. ``word_turns`` is the diarization used for
    that, without overlaps where pyannote provides one; None means
    ``diarization_segments``. A segment without words gets the speaker at
    its own midpoint, so only such a segment can be "Unknown" while there
    are turns.

    This is the single source of truth that gets serialized verbatim to
    ``<name>_result.json``, and that every exporter (export_txt, export_srt,
    and any future VTT/DOCX exporter) reads from -- renaming a speaker or
    adding a new export format becomes an operation on this list / its JSON
    dump, not a re-run of Whisper+pyannote. ``words`` (word-level timestamps) is
    a list of ``{start, end, word, probability}`` dicts sourced from each
    Whisper segment's ``.words`` (populated because the caller passes
    ``word_timestamps=True``) -- ``[]`` for a segment with no recognized
    words (e.g. pure noise/silence that still got yielded as a segment),
    never an error. This is data-only for now: no exporter renders it yet
    (no karaoke-style word-by-word display), it just needs to be correct and
    present in the JSON for a future consumer.

    Emits one "[PROGRESS]merge|..." line per input segment, which the GUI
    parses while this runs, and prints one console line per entry.

    ``on_entry(index, entry)``, if given, is called immediately after each
    entry is built (before moving on to the next segment). main() uses this
    to write+flush that entry to the TXT/SRT files right away instead of
    waiting for the whole list to be built -- this is what makes
    tests/test_resilience.py::test_killed_mid_write_keeps_the_segments_already_shown
    still pass: a hard kill mid-run only ever loses the segment currently in
    flight, never everything already produced. Building the full list first
    and writing files only afterward (the initially simpler-looking design)
    was tried and reverted precisely because it reopened that exact
    already-fixed "total loss on kill" bug for any workload where
    per-segment work takes non-trivial wall-clock time.

    Speaker labels are only written when they tell the reader something.
    ``diarization_segments=None`` (diarization skipped, --speakers 1), or
    fewer than two distinct speakers across the finished pieces, gives
    every entry NO_SPEAKER_LABEL instead of "Speaker 1"/"Unknown" and cuts
    no segment: "Unknown" doesn't count as a second voice, and neither does
    a pyannote speaker left with no words after smoothing (it would never
    appear in the text). The speaker lookup runs as a first pass so the
    decision is known before the first entry is written. By then main() has
    already emptied the TXT/SRT files, and a kill during the pass leaves
    them empty, so the pass must stay fast.

    ``languages`` (second-language mode only, see transcribe_bilingual) is
    a list parallel to ``whisper_segments`` holding the language code each
    segment was decoded in; each of its entries then gets a trailing
    ``"language": "<code>"`` key. Left as None (every single-language run),
    no key is added, so those entries stay exactly
    ``{start, end, speaker, text, words}``.

    Returns (results, speaker_names) -- speaker_names is the raw-label ->
    "Speaker N" mapping, used by the caller for the count and to key the
    --speaker-embeddings sidecar; empty when no labels were written.
    """
    pieces_by_segment = []
    if diarization_segments is not None:
        find_speaker = _speaker_finder(diarization_segments if word_turns is None else word_turns)
        pieces_by_segment = [_speaker_pieces(seg, diarization_segments, find_speaker, split)
                             for seg in whisper_segments]
    found = {speaker for pieces in pieces_by_segment for speaker, _ in pieces if speaker != "Unknown"}
    label_speakers = len(found) >= 2
    if not label_speakers:
        pieces_by_segment = [[("Unknown", seg.words or [])] for seg in whisper_segments]

    speaker_names = {}
    next_speaker_num = 1

    def get_readable_name(raw_speaker):
        nonlocal next_speaker_num
        if raw_speaker not in speaker_names:
            speaker_names[raw_speaker] = f"Speaker {next_speaker_num}"
            next_speaker_num += 1
        return speaker_names[raw_speaker]

    results = []
    total_segments = len(whisper_segments) or 1
    for i, (segment, pieces) in enumerate(zip(whisper_segments, pieces_by_segment), start=1):
        for n, (raw_speaker, piece_words) in enumerate(pieces):
            if not label_speakers:
                speaker = NO_SPEAKER_LABEL
            elif raw_speaker == "Unknown":
                speaker = "Unknown"
            else:
                speaker = get_readable_name(raw_speaker)
            text = segment.text if len(pieces) == 1 else "".join(w.word for w in piece_words)
            text = text.strip()
            start = segment.start if n == 0 else piece_words[0].start
            end = segment.end if n == len(pieces) - 1 else piece_words[-1].end

            prefix = f"{speaker}: " if speaker else ""
            print(f"[{format_timestamp(start)}] {prefix}{text}")

            words = [
                {
                    "start": w.start,
                    "end": w.end,
                    "word": w.word,
                    "probability": w.probability,
                }
                for w in piece_words
            ]

            entry = {
                "start": start,
                "end": end,
                "speaker": speaker,
                "text": text,
                "words": words,
            }
            if languages is not None:
                entry["language"] = languages[i - 1]
            results.append(entry)
            if on_entry is not None:
                on_entry(len(results), entry)
        emit_progress("merge", i / total_segments * 100)

    return results, speaker_names


def extract_speaker_embeddings(diarization_result, speaker_names):
    """Maps pyannote's per-speaker embedding vectors (voice profiles --
    "free" from speaker-diarization-community-1's own clustering
    step, confirmed by a 2026-09-13 spike) to the same human-readable "Speaker N" labels
    build_result_segments() already assigned, instead of pyannote's own
    raw internal labels.

    diarization_result.speaker_embeddings is `np.ndarray | None` --- None
    on the legacy (pre-community-1) code path or when there were no
    speakers at all; both cases return {} rather than raising, since
    embeddings are a value-add layered on top of diarization, never a
    requirement for diarization itself to have succeeded.
    community-1's contract is: row i of speaker_embeddings corresponds to
    diarization_result.speaker_diarization.labels()[i] (pyannote's own
    Annotation.labels(), sorted deduplicated label list) -- if that
    attribute is missing (older pyannote without .speaker_diarization) or
    lacks .labels(), there is no reliable way to know which row belongs to
    which speaker, so this also returns {} rather than guessing an order.

    Returns {"Speaker 1": [float, ...], ...} -- plain Python floats (not
    numpy scalars), since this dict is only ever consumed by
    json.dump() (see main()'s --speaker-embeddings handling) or compared
    via gui_pyside/speaker_profiles.py's pure-stdlib cosine_similarity(),
    neither of which needs/wants a numpy dependency.
    """
    embeddings = getattr(diarization_result, "speaker_embeddings", None)
    if embeddings is None:
        return {}
    annotation = getattr(diarization_result, "speaker_diarization", None)
    if annotation is None or not hasattr(annotation, "labels"):
        return {}
    raw_labels = annotation.labels()
    result = {}
    for raw_label, vector in zip(raw_labels, embeddings):
        readable = speaker_names.get(raw_label)
        if readable is None:
            continue
        result[readable] = [float(x) for x in vector]
    return result


def export_txt(results, txt_path):
    """Writes the plain-text transcript from a complete in-memory result
    list -- no dependency on the raw whisper/diarization objects. This is
    the reusable exporter: the one to call again later, against a result
    list reloaded from ``<name>_result.json``, after e.g. a speaker rename
    or any edit that doesn't need Whisper/pyannote to
    re-run. The initial live run in main() does NOT go through this
    function -- see build_result_segments' on_entry docstring for why it
    needs to interleave writing with merging instead of writing the whole
    file in one shot."""
    with open(txt_path, "w", encoding="utf-8") as txt_file:
        for entry in results:
            _write_txt_line(txt_file, entry)


def export_srt(results, srt_path):
    """Writes SRT subtitles from a complete in-memory result list. Same
    "reusable exporter, not used for the live run's first write" role as
    export_txt above."""
    with open(srt_path, "w", encoding="utf-8") as srt_file:
        for i, entry in enumerate(results, start=1):
            _write_srt_block(srt_file, i, entry)


# Model hints for mixed Russian-English technical speech —
# help avoid "Russifying" phonetically foreign (English) terms
# (Jetpack Compose, coroutines, Spring Boot, etc.)
def emit_progress(stage, percent):
    """Machine-readable progress line — parsed by the GUI for the progress bar.
    In a plain terminal it just looks like a technical line and shouldn't be distracting."""
    percent = max(0.0, min(100.0, float(percent)))
    print(f"[PROGRESS]{stage}|{percent:.1f}", flush=True)


def emit_download(event, kind, extra=None):
    """Machine-readable first-run download line for the GUI (installer spec
    6.7): `[DOWNLOAD]<event>|<kind>[|<extra>]`. event: start / done / failed;
    kind: speech / speaker; extra: the size in MB for `start`, "network" for
    a `failed` caused by the network, None = field omitted. Printed only
    online and only for a model that is not in the local cache."""
    fields = [event, kind] if extra is None else [event, kind, str(extra)]
    print(f"[DOWNLOAD]{'|'.join(fields)}", flush=True)


def emit_output_name(name):
    """`[OUTPUT]<JSON string>`: the name this run's results are saved under,
    for the GUI. json.dumps escapes non-ASCII, so the name survives any pipe
    encoding."""
    print(f"[OUTPUT]{json.dumps(name)}", flush=True)


def emit_live_result(index, text, words):
    """[LIVE] result line for one finished live-ASR window -- parsed by
    gui_pyside/workers.py's LiveTranscribeWorker. Same "machine-readable
    line, flush=True" shape as emit_progress() above."""
    print(f"[LIVE]{json.dumps({'index': index, 'text': text, 'words': words})}", flush=True)


def emit_live_error(index, message):
    """One live-ASR window failed (e.g. a truncated/unreadable chunk WAV) --
    reported so the GUI can just skip that window's text, WITHOUT ending the
    live session over a single bad chunk."""
    print(f"[LIVE-ERROR]{json.dumps({'index': index, 'message': message})}", flush=True)


# A live window can hold only a speech edge, and Whisper turns that into a
# stock line ("Thank you for watching."); these per-segment limits drop it.
live_segment_no_speech_threshold = 0.6
live_segment_min_avg_logprob = -1.0
live_segment_max_compression_ratio = 2.4


def _live_segment_is_junk(seg):
    return (seg.no_speech_prob > live_segment_no_speech_threshold
            or seg.avg_logprob < live_segment_min_avg_logprob
            or seg.compression_ratio > live_segment_max_compression_ratio)


def run_live_session(whisper_model, language, beam_size, commands):
    """Processes a stream of window commands with the same already-loaded
    whisper_model -- the main loop of --live-session mode. `commands`: an
    iterable of already-parsed JSON dicts (usually a generator reading
    NDJSON from stdin, see _read_stdin_commands below; in tests -- a plain
    list). Returns when `commands` is exhausted (stdin closed). A window
    whose transcribe() raised is reported via [LIVE-ERROR] and does NOT
    end the session -- one bad chunk (a truncated WAV recording, a
    transient decode failure) must not kill the whole live recording.

    Each window is decoded inside _restricted_faster_whisper_av(), the same
    fail-closed demuxer/protocol allowlist + length cap the batch path's
    decode_audio_or_explain() uses (every input file is untrusted, on the
    live path too): transcribe() gets a path here, so faster-whisper decodes it
    itself. A refused or unrestrictable window becomes a [LIVE-ERROR] like
    any other bad chunk. Safe despite the wrapper not being reentrant: this
    loop runs on the --live-session process's only thread."""
    for command in commands:
        if not isinstance(command, dict) or command.get("cmd") != "window":
            continue
        index = command.get("index")
        audio_path = command.get("audio_path")
        prompt = command.get("prompt") or None
        try:
            with _restricted_faster_whisper_av():
                segments, _info = whisper_model.transcribe(
                    audio_path,
                    language=language,
                    beam_size=beam_size,
                    vad_filter=True,
                    initial_prompt=prompt,
                    task="transcribe",
                    word_timestamps=True,
                )
                # Consumed inside the `with` too: faster-whisper 1.2.1
                # decodes eagerly in transcribe(), but a lazy decode in a
                # later version must not escape the restriction.
                words = []
                text_parts = []
                for seg in segments:
                    if _live_segment_is_junk(seg):
                        continue
                    text_parts.append(seg.text)
                    for w in seg.words:
                        words.append({"start": w.start, "end": w.end, "word": w.word, "probability": w.probability})
            emit_live_result(index, " ".join(text_parts).strip(), words)
        except Exception as e:  # noqa: BLE001 -- one bad window must not kill the whole live session
            emit_live_error(index, str(e))


def _read_stdin_commands():
    """NDJSON command generator from stdin -- one JSON string per command.
    A malformed line is skipped with a stderr warning rather than failing
    the whole session (same resilience principle as run_live_session
    above)."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            yield json.loads(line)
        except ValueError:
            print(f"WARNING: ignoring malformed live-session command line: {line!r}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Second-language mode (--second-language, 2026-11-05; the thresholds below
# come from a measurement spike on a real ru/en mix).
#
# The user names the recording's main language (--language) and one more
# language spoken in it. Whisper decodes in ONE language per call: a single
# fixed-language pass turns the other language's utterances into garbage
# (spike, ru/en mix with --language ru: en WER 72-99 %), and Whisper's own
# auto/multilingual detection drifts to the wrong language on short
# utterances. So instead: cut the speech at pauses (VAD), pick one of the two
# languages per piece, then decode each language's pieces in one transcribe()
# call with that language fixed, and interleave the results by time.

@dataclasses.dataclass(frozen=True)
class BilingualRouting:
    """Every threshold the second-language mode uses, in one place. The
    values were measured on a real ru/en mix; change them only together
    with a WER re-run on bilingual audio."""

    # VAD that cuts the recording into routing units. Finer than the
    # single-language path's VAD (faster-whisper's default, 2000 ms / 400 ms)
    # so that a short answer in the other language becomes its own unit.
    vad_min_silence_ms: int = 500
    vad_speech_pad_ms: int = 200
    # Whisper's window: longer units are cut into pieces of this length,
    # since detection only ever looks at one window.
    max_unit_s: float = 30.0
    # Bias toward the main language: the second language wins a unit only
    # when its probability, renormalized over just the two languages, is at
    # least this high...
    secondary_min_probability: float = 0.8
    # ...and the unit is at least this long. Detection on shorter units was
    # unreliable and mostly flipped single main-language words.
    secondary_min_duration_s: float = 1.5
    # A clip shorter than short_clip_max_s is decoded as one mostly
    # zero-padded 30 s window. If Whisper's no_speech_prob for that window is
    # above short_clip_no_speech_threshold, the clip's text is dropped, even
    # when avg_logprob is high. faster-whisper's own rule keeps such a window
    # because of its confident avg_logprob, and on these clips large-v3
    # produced stock phrases nobody said ("Продолжение следует...").
    # 0.6 is Whisper's default no_speech_threshold. Measured 2026-11-06:
    # stock phrases 19 -> 4 / 5 -> 0 / 2 -> 0, WER equal or lower on every
    # model/data cell, no short genuine answer lost.
    short_clip_max_s: float = 1.5
    short_clip_no_speech_threshold: float = 0.6


BILINGUAL_ROUTING = BilingualRouting()

# Share of the "transcribe" progress stage given to the per-unit language
# detection pass; the rest follows the decoded duration. Measured share of
# the bilingual wall time: 17-19 % on large-v3 and medium.
_BILINGUAL_DETECT_PROGRESS_SHARE = 20.0


def split_speech_units(speech_timestamps, sample_rate, max_unit_s):
    """VAD output (``[{"start": sample, "end": sample}, ...]``) ->
    ``[(start_s, end_s), ...]``, with anything longer than ``max_unit_s``
    cut into consecutive ``max_unit_s`` pieces."""
    units = []
    for ts in speech_timestamps:
        start, end = ts["start"] / sample_rate, ts["end"] / sample_rate
        while end - start > max_unit_s:
            units.append((start, start + max_unit_s))
            start += max_unit_s
        if end > start:
            units.append((start, end))
    return units


def choose_unit_language(language_probs, duration_s, primary, secondary, routing=None):
    """``primary`` or ``secondary`` for one unit. ``language_probs`` is
    ``{code: probability}`` over every Whisper language; only the two named
    languages count (renormalized between themselves), so a third language
    can never be chosen. The second language needs both
    ``routing.secondary_min_probability`` and
    ``routing.secondary_min_duration_s``; every doubt goes to the main
    language."""
    routing = routing or BILINGUAL_ROUTING
    p_primary = float(language_probs.get(primary, 0.0))
    p_secondary = float(language_probs.get(secondary, 0.0))
    total = p_primary + p_secondary
    if (
        total > 0
        and duration_s >= routing.secondary_min_duration_s
        and p_secondary / total >= routing.secondary_min_probability
    ):
        return secondary
    return primary


def transcribe_bilingual(model, waveform, primary, secondary, *, beam_size, initial_prompt,
                         task="transcribe", on_progress=None, routing=None, sample_rate=16000):
    """Transcribes a recording that mixes two languages. UI-free: no
    printing; progress goes to ``on_progress(percent)`` (0-100, monotonic).

    1. VAD (``routing.vad_*``) cuts the speech into units, split at
       ``routing.max_unit_s``.
    2. Each unit long enough to ever be routed to ``secondary`` gets one
       language-detection pass (``WhisperModel.detect_language`` on that
       unit's audio: one encoder pass + one decoder step, the public
       faster-whisper API, nothing patched); choose_unit_language() decides.
       Shorter units go to ``primary`` without a detection pass -- they
       could never be routed elsewhere.
    3. One ``model.transcribe()`` per language, with each of that language's
       units as its own clip (``clip_timestamps``; ``vad_filter=False`` --
       the units ARE the VAD result), ``language`` fixed, the same
       ``task``/``beam_size``/``initial_prompt``/``word_timestamps=True`` as
       the single-language path, and ``condition_on_previous_text=False``:
       a language's clips are not one continuous text, and conditioning on
       the previous clip carried errors across clips in the spike. With
       ``task="translate"`` this is a per-language translate call with the
       correct source language. Units are deliberately NOT merged into
       longer clips: measured on large-v3, merging same-language neighbours
       dropped whole short utterances and raised WER by 2.6 (ru) / 5.1 (en)
       points for a ~16 % shorter decode.
    4. A segment from a clip shorter than ``routing.short_clip_max_s`` is
       dropped when its window's ``no_speech_prob`` is above
       ``routing.short_clip_no_speech_threshold`` (stock hallucinations on
       near-silent sub-second units, see BilingualRouting).
    5. Segments of both languages sorted by start.

    The waveform is the already-decoded array (decode_audio_or_explain, i.e.
    inside _restricted_faster_whisper_av); every call here gets that array,
    never a path, so no decode happens on this path at all.

    Returns ``[(segment, language_code), ...]`` sorted by segment start."""
    import bisect

    routing = routing or BILINGUAL_ROUTING
    report = on_progress or (lambda percent: None)
    share = _BILINGUAL_DETECT_PROGRESS_SHARE

    speech = get_speech_timestamps(
        waveform,
        VadOptions(
            min_silence_duration_ms=routing.vad_min_silence_ms,
            speech_pad_ms=routing.vad_speech_pad_ms,
        ),
        sampling_rate=sample_rate,
    )
    units = split_speech_units(speech, sample_rate, routing.max_unit_s)

    total_s = sum(end - start for start, end in units) or 1.0
    detected_s = 0.0
    labelled = []
    for start, end in units:
        lang = primary
        if end - start >= routing.secondary_min_duration_s:
            audio = waveform[int(start * sample_rate):int(end * sample_rate)]
            _top, _top_prob, all_probs = model.detect_language(audio=audio)
            lang = choose_unit_language(dict(all_probs), end - start, primary, secondary, routing)
        labelled.append((start, end, lang))
        detected_s += end - start
        report(share * detected_s / total_s)

    tagged = []
    done_s = 0.0
    last_percent = share
    for lang in (primary, secondary):
        clips = [(start, end) for start, end, unit_lang in labelled if unit_lang == lang]
        if not clips:
            continue
        clip_starts = [start for start, _ in clips]
        cumulative = [0.0]
        for start, end in clips:
            cumulative.append(cumulative[-1] + (end - start))
        segments, _info = model.transcribe(
            waveform,
            language=lang,
            task=task,
            beam_size=beam_size,
            initial_prompt=initial_prompt,
            vad_filter=False,
            clip_timestamps=[t for clip in clips for t in clip],
            condition_on_previous_text=False,
            word_timestamps=True,
        )
        for segment in segments:
            # Decoded duration so far: every clip that starts before this
            # segment's end, the last one only up to that end.
            k = bisect.bisect_left(clip_starts, segment.end)
            processed = cumulative[k]
            if k > 0:
                clip_start, clip_end = clips[k - 1]
                processed -= max(0.0, clip_end - max(clip_start, segment.end))
            last_percent = max(last_percent, share + (100.0 - share) * (done_s + processed) / total_s)
            report(min(100.0, last_percent))
            # The clip this segment came from: the last one starting before
            # its midpoint (the midpoint, not the start, because a window's
            # start is rounded to 10 ms frames and can sit just before it).
            own = max(0, bisect.bisect_right(clip_starts, (segment.start + segment.end) / 2) - 1)
            own_start, own_end = clips[own]
            if (
                own_end - own_start < routing.short_clip_max_s
                and segment.no_speech_prob > routing.short_clip_no_speech_threshold
            ):
                continue
            tagged.append((segment, lang))
        done_s += cumulative[-1]

    tagged.sort(key=lambda pair: (pair[0].start, pair[0].end))
    return tagged


def second_language_error(args):
    """The error message for an unusable --second-language combination, or
    None when the flag is absent or valid. Checked in main() before any
    audio is decoded or model loaded."""
    second = args.second_language
    if second is None:
        return None
    # Imported here, not at module level: a private faster-whisper name, and
    # if a future version drops it only this flag should break, not every run.
    from faster_whisper.tokenizer import _LANGUAGE_CODES

    if args.live_session:
        return (
            "ERROR: --second-language is not available in live mode (--live-session); "
            "live transcription uses one language."
        )
    if args.language == "auto":
        return (
            "ERROR: --second-language needs a fixed main language, so it cannot be "
            "combined with --language auto. Set the recording's main language with "
            "--language (e.g. --language ru --second-language en)."
        )
    if args.no_vad:
        return (
            "ERROR: --second-language cannot be combined with --no-vad: the second-language "
            "mode needs the voice-activity detection to split the recording into speech "
            "segments and pick a language for each."
        )
    if args.language not in _LANGUAGE_CODES:
        return f"ERROR: --language '{args.language}' is not a language code Whisper knows (e.g. ru, en, de)."
    if second not in _LANGUAGE_CODES:
        return f"ERROR: --second-language '{second}' is not a language code Whisper knows (e.g. ru, en, de)."
    if second == args.language:
        return f"ERROR: --second-language must differ from --language (both are '{second}')."
    return None


class DiarizationProgress:
    """Progress hook for pyannote: instead of a tqdm bar, emits percentages in
    the same format as the rest of the progress output, so the GUI can display them."""

    def __call__(self, step_name, step_artifact, file=None, total=None, completed=None):
        if total and completed is not None and total > 0:
            emit_progress(f"diarize:{step_name}", completed / total * 100)


# ---------------------------------------------------------------------------
# Input-file hardening (2026-09-20): every audio/video file is untrusted.
#
# The bundled FFmpeg inside PyAV is a "full" build: ~414 demuxers/muxers and
# hundreds of decoders. Left alone, libav *probes the file's content* and
# picks whichever demuxer scores best, regardless of the file extension -- so
# a file renamed to .mp4 can select a demuxer nobody would ever expect (an
# ffconcat script that pulls in sibling files, a VobSub index, IAMF, ADX,
# playlist/manifest formats, ...). Two cheap, structural controls close the
# unneeded part of that surface without changing how legitimate files decode:
#   1. format_whitelist -- only real audio/video container demuxers may be
#      selected. libavformat checks it right after probing and BEFORE the
#      chosen demuxer's read_header() runs (empirically: an ffconcat file
#      that decodes without it is refused with it).
#   2. protocol_whitelist=file -- the demuxer may only read local files,
#      never open a network/pipe/rtp/... URL a container might reference.
# Plus a hard cap on how many seconds of audio may be DECODED into RAM (the
# whole waveform is held in memory as float32, ~230 MB per hour of audio,
# plus a ~3.4 GB/hour peak later in faster-whisper's feature extraction --
# measured), enforced on the frames actually decoded, not on
# a header field a hostile file could lie about.
ALLOWED_INPUT_FORMATS = ",".join((
    # MP4 / MOV / M4A / M4V / 3GP -- one libav demuxer, one name string
    "mov", "mp4", "m4a", "3gp", "3g2", "mj2",
    "matroska", "webm",                      # .mkv .webm .mka
    "avi", "asf",                            # .avi, .wma/.wmv
    "wav", "w64", "aiff", "caf", "au", "voc",
    "mp3", "aac", "ac3", "eac3", "dts", "amr", "flac", "ogg", "wv", "ape", "tta",
    "mpeg", "mpegts", "flv",
))
MAX_INPUT_HOURS_ENV = "SCRIBBY_MAX_INPUT_HOURS"
DEFAULT_MAX_INPUT_HOURS = 6.0


class InputTooLongError(Exception):
    """More audio was decoded than the input-length limit allows."""

    def __init__(self, max_hours):
        super().__init__(f"more than {max_hours:g} hours of audio")
        self.max_hours = max_hours


def _max_input_hours():
    """DEFAULT_MAX_INPUT_HOURS unless SCRIBBY_MAX_INPUT_HOURS holds a
    positive number. A single comma is accepted as the decimal separator
    (`2,5` -> 2.5, natural for e.g. a Russian locale). Unset/empty/blank
    silently means "default". Anything else that is not a positive finite
    number (junk, 0, negative, nan/inf, `2.5h`) still falls back to the
    default -- a typo must never turn the limit off -- but prints a one-line
    WARNING to stderr saying the value was ignored and which limit applies."""
    raw = os.environ.get(MAX_INPUT_HOURS_ENV, "").strip()
    if not raw:
        return DEFAULT_MAX_INPUT_HOURS
    text = raw.replace(",", ".") if raw.count(",") == 1 else raw
    try:
        value = float(text)
    except ValueError:
        value = None
    if value is None or not (0 < value < 1e6):  # also rejects nan (every comparison is False)
        print(
            f"WARNING: {MAX_INPUT_HOURS_ENV}={raw!r} is not a positive number of hours "
            f"(e.g. 2.5) and was ignored; the default limit of {DEFAULT_MAX_INPUT_HOURS:g} "
            f"hours is in effect.",
            file=sys.stderr,
        )
        return DEFAULT_MAX_INPUT_HOURS
    return value


def _restricted_container_options():
    """`container_options` for av.open(): the two whitelists above."""
    return {
        "format_whitelist": ALLOWED_INPUT_FORMATS,
        "protocol_whitelist": "file",
    }


class _DurationCappedContainer:
    """Wraps a PyAV InputContainer so decode() raises InputTooLongError once
    more than `max_hours` of audio frames have come out of it. Everything
    else delegates to the real container."""

    def __init__(self, container, max_hours):
        self._container = container
        self._max_hours = max_hours

    def __enter__(self):
        self._container.__enter__()
        return self

    def __exit__(self, *exc):
        return self._container.__exit__(*exc)

    def __getattr__(self, name):
        return getattr(self._container, name)

    def decode(self, *args, **kwargs):
        max_seconds = self._max_hours * 3600.0
        seconds = 0.0
        for frame in self._container.decode(*args, **kwargs):
            rate = getattr(frame, "sample_rate", 0) or 0
            samples = getattr(frame, "samples", 0) or 0
            if rate > 0:
                seconds += samples / rate
                if seconds > max_seconds:
                    raise InputTooLongError(self._max_hours)
            yield frame


class _RestrictedAv:
    """Stand-in for the `av` module *inside faster_whisper.audio only*:
    every attribute delegates to the real module except open(), which adds
    the whitelists and the duration cap. Installed just for the duration of
    one decode_audio() call by _restricted_faster_whisper_av()."""

    def __init__(self, real_av, max_hours):
        self._av = real_av
        self._max_hours = max_hours

    def __getattr__(self, name):
        return getattr(self._av, name)

    def open(self, file, mode="r", **kwargs):
        options = dict(kwargs.pop("container_options", None) or {})
        for key, value in _restricted_container_options().items():
            options.setdefault(key, value)
        container = self._av.open(file, mode, container_options=options, **kwargs)
        return _DurationCappedContainer(container, self._max_hours)


@contextlib.contextmanager
def _restricted_faster_whisper_av(max_hours=None):
    """Inside the `with`, faster_whisper.audio.decode_audio() opens its
    input through _RestrictedAv. Fails CLOSED: if a future faster-whisper no
    longer routes through a module-level `av`, decoding stops with an
    explicit error instead of silently running without the restrictions
    (tests/test_input_hardening.py pins this against the real library).

    NOT thread-safe / reentrant: it swaps the module-global
    `faster_whisper.audio.av` for the duration of the `with`. That is fine
    because the engine runs as a separate single-threaded process per file
    (the GUI launches it as a subprocess) -- do not call this from threads."""
    import faster_whisper.audio as fw_audio

    real_av = getattr(fw_audio, "av", None)
    if real_av is None or not hasattr(real_av, "open"):
        raise RuntimeError(
            "faster_whisper.audio no longer exposes a module-level `av`; the "
            "input-file hardening in transcribe_with_speakers.py (container "
            "allowlist, local files only) must be updated before decoding."
        )
    fw_audio.av = _RestrictedAv(real_av, _max_input_hours() if max_hours is None else max_hours)
    try:
        yield
    finally:
        fw_audio.av = real_av


def _is_video_without_audio_track(audio_path):
    """True only when `audio_path` opens fine as a real video container
    (at least one video stream, zero audio streams) -- typically a screen
    recording or muted clip saved as .mp4/.mkv/.avi/... Deliberately narrow:
    a container with no streams at all, a still image (libav probes those
    as `*_pipe`/`image2` "formats" with one video stream -- e.g. the PNG-
    prefixed polyglot in test_input_validation.py), or anything that fails
    to open answers False, so it keeps taking the generic "corrupted /
    unsupported" message instead of being mislabelled as a muted video.
    This probe never raises, so it can't mask the original decode error."""
    try:
        import av  # faster-whisper's own decoder dependency, always present
        with av.open(
            str(audio_path),
            metadata_errors="ignore",
            container_options=_restricted_container_options(),
        ) as container:
            fmt = container.format.name
            if fmt == "image2" or fmt.endswith("_pipe"):
                return False
            return len(container.streams.video) > 0 and len(container.streams.audio) == 0
    except Exception:
        return False


def decode_audio_or_explain(audio_path, sampling_rate):
    """Wraps decode_audio with a clear diagnostic printed before the raw
    exception propagates. An empty file, a non-media file renamed to look
    like audio, a directory passed by mistake, or a file that vanishes
    between the initial os.path.exists() check and this call all currently
    surface as confusing low-level exceptions deep inside the decoder
    (av.error.InvalidDataError, PermissionError/IsADirectoryError, ...).
    We can't fully validate arbitrary compressed audio/video formats
    without actually decoding them, so this doesn't replace or swallow the
    error -- it explains it to the user and re-raises the original
    exception unchanged.

    Video files need no extraction step: PyAV
    demuxes the container and decode_audio decodes its audio stream
    directly. Two properties of that, both verified empirically:
    - A video with NO audio stream makes PyAV's stream selection raise a
      bare `IndexError: tuple index out of range` -- handled below with a
      dedicated message (the file is valid, there is just nothing to
      transcribe).
    - With SEVERAL audio streams (e.g. dual-language recordings),
      decode_audio always takes the FIRST one in the container's stream
      order (`container.decode(audio=0)`) -- not the loudest, not the one
      flagged default. There is intentionally no track-selection option."""
    try:
        with _restricted_faster_whisper_av():
            waveform = decode_audio(audio_path, sampling_rate=sampling_rate)
    except InputTooLongError as e:
        print(
            f"\nERROR: '{audio_path}' contains more than {e.max_hours:g} hours of audio, "
            f"which is more than this app will load into memory at once (the whole "
            f"recording is decoded in RAM, needing roughly 3.5 GB per hour). Split it "
            f"into shorter parts, or -- if this machine has the memory for it -- raise "
            f"the limit by setting the {MAX_INPUT_HOURS_ENV} environment variable "
            f"(hours) before starting Scribby."
        )
        sys.exit(1)
    except Exception as e:
        if (
            os.path.isfile(audio_path)
            and os.path.getsize(audio_path) > 0
            and _is_video_without_audio_track(audio_path)
        ):
            print(
                f"\nERROR: '{audio_path}' has no audio track, so there is nothing to "
                f"transcribe. This is a video-only file (e.g. a screen recording made "
                f"without sound, or a muted clip). Use a file that contains audio."
            )
            raise
        print(f"\nERROR: couldn't read '{audio_path}' as audio: {e}")
        if os.path.isdir(audio_path):
            print("This path is a folder, not an audio file.")
        elif not os.path.exists(audio_path):
            print("The file no longer exists (it may have been moved, deleted, or ejected).")
        elif os.path.getsize(audio_path) == 0:
            print("The file is empty (0 bytes).")
        else:
            print("The file may be corrupted, or not a supported audio/video format.")
        raise

    # Reached only on a successful decode (every except branch above exits or
    # re-raises). libav accepts some files without any error yet yields ZERO
    # samples -- e.g. a text file named .flac -- which used to run on to a
    # "successful" empty transcript. Zero samples is "nothing to transcribe",
    # not silence: merely quiet audio has non-zero samples and is NOT an error.
    if len(waveform) == 0:
        print(
            f"\nERROR: '{audio_path}' decoded to no audio data, so there is nothing to "
            f"transcribe. The file may be empty, corrupted, or not really an audio/video "
            f"file."
        )
        sys.exit(1)
    return waveform


def warn_if_wav_duration_mismatch(audio_path, actual_seconds):
    """A WAV header's declared duration doesn't have to match the number of
    sample bytes actually present in the file -- e.g. a recording cut short
    by a full disk, or a copy interrupted partway through. decode_audio
    (faster_whisper/av) silently decodes whatever bytes are actually there
    and reports success either way, so this compares the header's declared
    length (via the stdlib `wave` module, which trusts the header) against
    what was actually decoded, and warns on a large mismatch. Only handles
    the plain WAV container -- compressed formats (mp3/m4a/...) don't have
    this exact failure mode via a fixed-size header field."""
    if not str(audio_path).lower().endswith(".wav"):
        return
    try:
        with wave.open(str(audio_path), "rb") as wf:
            frame_rate = wf.getframerate()
            # `wave` trusts whatever the header says -- it never validates
            # the sample-rate field is positive, so a malformed-but-
            # structurally-parseable header declaring 0 previously crashed
            # this function with a raw ZeroDivisionError instead of the
            # graceful "can't tell, skip the check" behavior the except
            # clause below already provides for other malformed headers.
            if frame_rate <= 0:
                return
            declared_seconds = wf.getnframes() / float(frame_rate)
    except (wave.Error, EOFError, OSError):
        return
    if declared_seconds > 0 and actual_seconds < declared_seconds * 0.9:
        print(
            f"WARNING: '{audio_path}' declares ~{declared_seconds:.1f}s of audio in its "
            f"header, but only ~{actual_seconds:.1f}s could actually be read. The file may "
            f"be truncated or corrupted (e.g. disk full during recording, an interrupted "
            f"copy). Continuing with the data that is present."
        )


# Pins the diarization pipeline to a specific, previously-verified Hugging
# Face commit revision instead of implicitly resolving "main" on every run.
# Rationale (local-ai-app-security-auditor, 2026-08-27
# audit): without a pinned revision, a future compromise of the upstream
# pyannote/speaker-diarization-community-1 repo (a real supply-chain vector --
# HF model repos are writable by their maintainers and have been compromised
# elsewhere in the ecosystem before) would be pulled in silently on the next
# fresh download, with no code change and no review on this project's side.
# Revision sha verified directly against the HF API
# (https://huggingface.co/api/models/pyannote/speaker-diarization-community-1)
# on 2026-08-27; re-verify before bumping.
# Coverage: this pin covers EVERY sub-model the pipeline loads. The pinned
# snapshot's config.yaml declares `segmentation: $model/segmentation`,
# `embedding: $model/embedding`, `plda: $model/plda`, and pyannote's
# expand_subfolders() resolves those to subfolders of this same repo at this
# same revision -- pyannote/segmentation-3.0 is never fetched or loaded
# (re-verified 2026-11-05: an offline Pipeline.from_pretrained() at this
# revision opened only files under this snapshot; pinned by
# tests/test_hash_verification.py). An older note here claimed otherwise; it
# described the retired speaker-diarization-3.1 pipeline. Re-check the new
# snapshot's config.yaml before bumping this pin.
DIARIZATION_PIPELINE_REVISION = "3533c8cf8e369892e6b79ff1bf80f7b0286a54ee"

# Same pin, same reasoning, for the faster-whisper models (both the batch
# run and --live-session): WhisperModel(...) used to resolve "main" on every
# run. tiny/small/medium/large-v3 shas come from this machine's Hugging Face
# cache (2026-11-03), "base"/"large-v2" from the API (2026-12-18). On
# 2026-12-21 all six were compared with
# https://huggingface.co/api/models/Systran/faster-whisper-<size>: each is the
# repo's head commit and its model.bin sha256 matches. Re-check before bumping.
# The file list has config.json, model.bin, tokenizer.json, vocabulary.txt.
WHISPER_MODEL_REVISIONS = {
    "tiny": "d90ca5fe260221311c53c58e660288d3deb8d356",
    "base": "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
    "small": "536b0662742c02347bc0e980a01041f333bce120",
    "medium": "08e178d48790749d25932bbc082711ddcfdfbc4f",
    "large-v2": "f0fe81560cb8b68660e564f55dd99207059c092e",
    "large-v3": "edaa852ec7e145841d8ffdb056a99866b5f0a478",
    "large-v3-turbo": "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf",  # HF API, 2026-12-28
}

# Models that are not in Systran/faster-whisper-<size>. gui_pyside/params.py
# keeps a copy (tests/test_whisper_turbo.py compares them).
WHISPER_REPO_OVERRIDES = {"large-v3-turbo": "dropbox-dash/faster-whisper-large-v3-turbo"}


def whisper_repo_id(model_choice) -> str:
    return WHISPER_REPO_OVERRIDES.get(model_choice, f"Systran/faster-whisper-{model_choice}")


# The Whisper repos (whisper_repo_id) are public: never send the user's HF
# token there (2026-11-10): a token sent to a repo that doesn't need it is
# pure exposure.
# False, not None: with None huggingface_hub sends the implicit token anyway
# and may call get_token() (an OAuth refresh request). WhisperModel's
# use_auth_token reaches snapshot_download as token=False (faster-whisper
# utils.download_model, pinned by tests/test_hf_token_scope.py); the hash
# check's model_info gets the same value. Only the gated pyannote pipeline
# gets the token.
WHISPER_HF_TOKEN = False


def load_diarization_pipeline(model_name: str, hf_token: str) -> Pipeline:
    """Loads the diarization pipeline, accounting for the difference in the
    token parameter name across pyannote.audio versions:
    - before 4.0.0: use_auth_token=...
    - from 4.0.0 on: token=...
    """
    revision = (
        DIARIZATION_PIPELINE_REVISION
        if model_name == "pyannote/speaker-diarization-community-1"
        else None
    )
    try:
        return Pipeline.from_pretrained(model_name, token=hf_token, revision=revision)
    except TypeError:
        return Pipeline.from_pretrained(model_name, use_auth_token=hf_token, revision=revision)


# Approximate on-disk size of each Whisper model variant, in decimal GB --
# used only to pre-flight-check free disk space before a download starts
# (see check_disk_space_or_explain below), not for anything precision-
# sensitive. tiny/small/medium/large-v3 measured directly against this
# project's own Hugging Face cache on 2026-08-30; base/large-v2 are the
# well-known published sizes for the same Systran/faster-whisper-* repos
# (not independently measured here -- large-v2 and large-v3 share the same
# architecture/size class). A rough number is fine: this only needs to
# catch "nowhere close to enough space", not match the real download byte
# for byte.
MODEL_DOWNLOAD_SIZE_GB = {
    "tiny": 0.1,
    "base": 0.15,
    "small": 0.5,
    "medium": 1.6,
    "large-v2": 3.1,
    "large-v3": 3.1,
    "large-v3-turbo": 1.6,
}

# pyannote/speaker-diarization-community-1, including its segmentation/,
# embedding/ and plda/ subfolders -- under 50MB on this project's cache,
# tiny next to the Whisper models above, but still worth a clean failure
# instead of a mid-download crash.
DIARIZATION_DOWNLOAD_SIZE_GB = 0.1


def _is_repo_cached(repo_id):
    """Best-effort check for whether a Hugging Face repo is already fully
    present in the local cache, so check_disk_space_or_explain below never
    blocks a run that wouldn't actually trigger a download (e.g. a machine
    that downloaded large-v3 long ago and has since filled its disk with
    unrelated files -- that run needs zero additional space). On any
    failure to determine this, assumes the repo IS cached (fails open):
    the alternative -- treating "can't tell" as "not cached" -- risks
    wrongly blocking a run that was always going to work.
    """
    try:
        cache_info = huggingface_hub.scan_cache_dir()
        return any(repo.repo_id == repo_id for repo in cache_info.repos)
    except Exception:
        return True


def check_disk_space_or_explain(repo_id, required_gb, label, cached=None):
    """Fails fast, with a clear message, when there isn't enough free disk
    space to download a model -- instead of letting the download run out of
    room partway through and surface as an opaque low-level exception deep
    inside huggingface_hub/requests (a real risk for large-v3, ~3GB). Only
    actually checks anything when the repo isn't already cached locally --
    a fully-cached repo triggers no download regardless of free space.
    ``cached`` replaces that lookup when the caller already knows the answer.
    """
    if _is_repo_cached(repo_id) if cached is None else cached:
        return
    cache_dir = huggingface_hub.constants.HF_HUB_CACHE
    # The cache directory itself may not exist yet on a genuinely first-ever
    # run -- shutil.disk_usage needs a path that exists, so walk up to the
    # nearest existing ancestor (in the common case, that's the cache dir
    # itself).
    probe_dir = cache_dir
    while probe_dir and not os.path.isdir(probe_dir):
        parent = os.path.dirname(probe_dir)
        probe_dir = parent if parent != probe_dir else None
    if not probe_dir:
        return  # no existing ancestor found -- don't block on an unrelated failure
    try:
        free_gb = shutil.disk_usage(probe_dir).free / 1e9
    except OSError:
        return  # can't determine -- don't block a run over an unrelated failure
    # Small safety margin on top of the raw download size -- this project
    # doesn't rely on huggingface_hub's internal storage layout (temp files
    # during download, blobs vs. direct-write), so a little slack covers
    # that overhead without needing to track it precisely.
    needed_gb = required_gb * 1.2
    if free_gb < needed_gb:
        print(
            f"ERROR: not enough free disk space to download {label} "
            f"(~{required_gb:.1f} GB needed, only {free_gb:.1f} GB free on "
            f"the drive holding '{cache_dir}')."
        )
        print(
            "Free up space, or point downloads to a drive with more room by "
            "setting the HF_HOME environment variable, then try again."
        )
        sys.exit(1)


def preflight_check_disk_space(model_choice, diarize=True, device="cuda"):
    """Called from main() before any heavy work starts (audio decoding,
    model loading). Split out as its own function, rather than inlined in
    main(), so tests can monkeypatch it to a no-op by default -- it hits the
    real Hugging Face cache index and the real filesystem, which the rest of
    this test suite deliberately avoids (see conftest.py's patch_engine).
    ``diarize=False`` (a single-speaker run, which never loads pyannote)
    skips the diarization repo's check. Offline mode skips it entirely:
    nothing can be downloaded, so free space is irrelevant (a missing model
    is reported by offline_preflight_or_explain instead)."""
    if hub_offline_mode():
        return
    label = f"the '{model_choice}' speech-recognition model"
    spec = onnx_recognizer.ONNX_MODELS.get(model_choice)
    if spec:
        check_disk_space_or_explain(
            spec.repo_id, spec.download_gb(device), label, cached=_onnx_files_cached(spec, device))
    else:
        check_disk_space_or_explain(
            whisper_repo_id(model_choice), MODEL_DOWNLOAD_SIZE_GB.get(model_choice, 3.1), label)
    if not diarize:
        return
    check_disk_space_or_explain(
        "pyannote/speaker-diarization-community-1",
        DIARIZATION_DOWNLOAD_SIZE_GB,
        "the speaker-identification model",
    )


# --- Offline mode (HF_HUB_OFFLINE=1) ---------------------------------------
# huggingface_hub refuses every HTTP request in offline mode and serves only
# what is already in the local cache. These helpers turn "not in the cache"
# into one explicit message and exit code 1 instead of a LocalEntryNotFoundError
# traceback from deep inside snapshot_download/hf_hub_download.

DIARIZATION_REPO_ID = "pyannote/speaker-diarization-community-1"


def hub_offline_mode():
    """True when huggingface_hub runs in offline mode (HF_HUB_OFFLINE or
    TRANSFORMERS_OFFLINE truthy when it was imported). Read from
    huggingface_hub's own constant, so this agrees exactly with what its HTTP
    layer refuses (constants.is_offline_mode() returns the same value)."""
    return bool(getattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False))


def offline_missing_model_message(label, repo_id):
    return (
        f"ERROR: Offline mode is on, and {label} ({repo_id}) is not downloaded yet, "
        "so it can't be loaded.\n"
        "Turn off Offline mode (in Scribby: Settings -> General -> Offline mode; on the "
        "command line: remove the HF_HUB_OFFLINE environment variable) and run once to "
        "download it. You can turn Offline mode back on afterwards."
    )


def _is_offline_cache_miss(exc):
    """True if `exc` (or anything in its cause/context chain) is
    huggingface_hub's "not in the cache and network disabled" error."""
    seen = set()
    while exc is not None and id(exc) not in seen:
        if isinstance(exc, (huggingface_hub.errors.LocalEntryNotFoundError,
                            huggingface_hub.errors.OfflineModeIsEnabled)):
            return True
        seen.add(id(exc))
        exc = exc.__cause__ or exc.__context__
    return False


def _file_in_cache(repo_id, filename, revision):
    """Local cache lookup only. An unexpected lookup error counts as cached
    (fails open): the real load below then decides, and its own offline
    cache miss is still reported with the same message."""
    try:
        path = huggingface_hub.try_to_load_from_cache(repo_id, filename, revision=revision)
    except Exception:
        return True
    return isinstance(path, str) and os.path.isfile(path)


def _onnx_files_cached(spec, device):
    """Per file: the GPU and the CPU variant of GigaAM share one repo."""
    return all(_file_in_cache(spec.repo_id, name, spec.revision) for name in spec.files(device))


def offline_preflight_or_explain(model_choice, diarize=True, device="cuda"):
    """In offline mode, checks that the models this run needs are in the
    local cache BEFORE any audio decoding or model loading, and exits 1 with
    offline_missing_model_message() if one is not. One probe file per repo
    (the Whisper weights; the pipeline's config.yaml at the pinned commit),
    every file for GigaAM and Parakeet. A partially cached repo that passes this is still caught at load time
    (see the offline except branches in main()). No-op when online."""
    if not hub_offline_mode():
        return
    label = f"the '{model_choice}' speech-recognition model"
    spec = onnx_recognizer.ONNX_MODELS.get(model_choice)
    if spec:
        needed = [(spec.repo_id, name, spec.revision, label) for name in spec.files(device)]
    else:
        needed = [(
            whisper_repo_id(model_choice), "model.bin", WHISPER_MODEL_REVISIONS.get(model_choice), label)]
    if diarize:
        needed.append((
            DIARIZATION_REPO_ID, "config.yaml", DIARIZATION_PIPELINE_REVISION,
            "the speaker-identification model",
        ))
    for repo_id, probe, revision, label in needed:
        if not _file_in_cache(repo_id, probe, revision):
            print(offline_missing_model_message(label, repo_id))
            sys.exit(1)


def _exception_chain(exc):
    """exc and everything in its __cause__/__context__ chain, cycle-safe."""
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        yield exc
        exc = exc.__cause__ or exc.__context__


def _is_network_failure(exc):
    """True if a model download failed because the Hugging Face server could
    not be reached (online only; call it after the offline branch). Types
    measured on this stack, installer plan task 2: a pinned Whisper download
    raises a raw httpx.ConnectError/ConnectTimeout; an unpinned one and the
    pyannote config.yaml raise LocalEntryNotFoundError around it (which also
    wraps 408/429/5xx, so those count too). A 401/403/404 anywhere in the
    chain is an access/name problem, never the network. Builtin
    ConnectionError/TimeoutError and bare OSError are deliberately not
    checked: OfflineModeIsEnabled, BrokenPipeError and the cache lock's own
    timeout error are their subclasses."""
    chain = list(_exception_chain(exc))
    for link in chain:
        if isinstance(link, huggingface_hub.errors.HfHubHTTPError):
            status = getattr(getattr(link, "response", None), "status_code", None)
            if status in (401, 403, 404):
                return False
    return any(
        isinstance(link, huggingface_hub.errors.LocalEntryNotFoundError) or _is_httpx_transport_error(link)
        for link in chain
    )


def _is_httpx_transport_error(exc):
    """isinstance(exc, httpx.TransportError) without importing httpx here:
    shipped modules import no raw HTTP client (every request goes through
    huggingface_hub; pinned by tests/test_public_docs_accuracy.py). Matches
    the class by name and top-level module in exc's MRO, so ConnectError,
    ConnectTimeout, ProxyError, ReadError etc. all count."""
    return any(
        cls.__name__ == "TransportError" and cls.__module__.split(".")[0] == "httpx"
        for cls in type(exc).__mro__
    )


def network_failure_message(label):
    """Plain-English explanation for a first-run download that could not
    reach the server. Promises neither a resume nor progress."""
    return (
        f"ERROR: couldn't download {label}: the model download server could not be reached.\n"
        "Models are downloaded once, on first use. Please check the internet connection "
        "and run again."
    )


def _download_size_mb(size_gb):
    return None if size_gb is None else round(size_gb * 1024)


def load_whisper_model_or_explain(model_choice, device, compute_type, revision):
    """WhisperModel(...) for a public Whisper repo (no token, see
    WHISPER_HF_TOKEN). In offline mode a cache miss exits 1 with the
    explicit message instead of a traceback. Online, a model that is not in
    the cache is announced with [DOWNLOAD] lines (emit_download); if that
    download fails for a network reason it exits 1 with
    network_failure_message(). Every other error propagates unchanged."""
    repo_id = whisper_repo_id(model_choice)
    label = f"the '{model_choice}' speech-recognition model"
    downloading = not hub_offline_mode() and not _file_in_cache(repo_id, "model.bin", revision)
    if downloading:
        emit_download("start", "speech", _download_size_mb(MODEL_DOWNLOAD_SIZE_GB.get(model_choice)))
    try:
        model = WhisperModel(
            # faster-whisper's own "large-v3-turbo" name means another repo.
            WHISPER_REPO_OVERRIDES.get(model_choice, model_choice),
            device=device, compute_type=compute_type,
            revision=revision, use_auth_token=WHISPER_HF_TOKEN,
        )
    except Exception as e:
        if hub_offline_mode() and _is_offline_cache_miss(e):
            print(offline_missing_model_message(label, repo_id))
            sys.exit(1)
        if downloading:
            # A plain `failed` only means "the load did not finish" (it is
            # also printed for e.g. a CUDA error after a finished download);
            # only the `network` marker says it was the network.
            if _is_network_failure(e):
                emit_download("failed", "speech", "network")
                print(network_failure_message(label))
                sys.exit(1)
            emit_download("failed", "speech")
        raise
    if downloading:
        emit_download("done", "speech")
    return model


# Record of model weight files that already verified clean, so an
# already-cached model can be re-verified on EVERY run without re-hashing
# multi-GB weights every time (see verify_download_hash_or_explain). Lives in
# this app's own %APPDATA%\Scribby folder (the same expression store.py and
# summarize.py use), not inside the Hugging Face cache.
MODEL_HASH_STAMPS_PATH = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "Scribby", "verified_model_hashes.json"
)


def _load_hash_stamps():
    """{"<repo_id>@<revision>": {"<rfilename>": {"sha256", "path", "size",
    "mtime_ns"}}}. Missing/unreadable/malformed -> {} (= verify everything
    again), never an error."""
    try:
        with open(MODEL_HASH_STAMPS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_hash_stamps(stamps):
    """Best-effort. A plain write, not tempfile+rename: a torn/partial file
    only ever reads back as malformed, which _load_hash_stamps() treats as
    "nothing verified yet" -- the safe direction."""
    try:
        os.makedirs(os.path.dirname(MODEL_HASH_STAMPS_PATH), exist_ok=True)
        with open(MODEL_HASH_STAMPS_PATH, "w", encoding="utf-8") as f:
            json.dump(stamps, f, indent=2)
    except OSError:
        pass


def _cached_main_revision(repo_id):
    """The commit an unpinned repo's local cache actually holds (the HF cache
    layout's models--<org>--<name>/refs/main), or None if not cached."""
    ref_path = os.path.join(
        huggingface_hub.constants.HF_HUB_CACHE,
        "models--" + repo_id.replace("/", "--"), "refs", "main",
    )
    try:
        with open(ref_path, "r", encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def _sha256_of_file(path, chunk_size=4 * 1024 * 1024):
    """Streams the file in fixed-size chunks rather than reading it whole
    into memory -- matters here since these are multi-hundred-MB to
    multi-GB model weight files."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_download_hash_or_explain(repo_id, label, hf_token, revision=None):
    """Best-effort SHA256 verification of a model's weight files against the
    hash Hugging Face itself reports for that repo -- extra corroboration on
    top of the ETag check huggingface_hub already performs during the
    download itself.

    Called by main() after EVERY successful model load, freshly downloaded
    or already cached (2026-11-03 fix: it used to run only right after a
    fresh download, so a cached model tampered with later was never
    re-checked). To keep that cheap -- a full re-hash of multi-GB weights on
    every run costs real time on slower drives (network-mounted caches,
    HDDs; ~1.5s for a 3GB file on this machine's NVMe) -- every file that
    verifies clean is recorded in MODEL_HASH_STAMPS_PATH together with its
    expected SHA256 and its (path, size, mtime_ns). A later run whose file
    still has the same path/size/mtime is accepted without hashing and
    without any network call; any change to those (a rewritten or replaced
    file) forces a full re-hash against the recorded expected hash, which
    for a commit-pinned revision is immutable -- so that works offline too.
    The stamp is keyed by repo AND revision; `revision=None` is resolved to
    the commit the local cache actually holds (_cached_main_revision), so an
    unpinned repo is compared against the snapshot it really has, never
    against whatever "main" moved to upstream since (which would be a false
    tamper alarm). Honest limit: an attacker who can rewrite the cache AND
    restore the old mtime with the same size, or who can edit the stamp
    file, is not caught -- that is the same local user who could edit this
    script itself, outside this check's threat model (corruption and
    after-the-fact replacement of cached weights).

    Scope, confirmed empirically against these two repos via
    HfApi().model_info(repo_id, files_metadata=True): only Git-LFS-tracked
    files -- the actual model weights (model.bin, pytorch_model.bin,
    *.npz) -- expose a real SHA256, via `sibling.lfs.sha256`. Small
    non-LFS text files in the same repos (config.json, tokenizer.json,
    vocabulary.json, config.yaml, README.md) only expose a Git blob SHA1
    (`sibling.blob_id`), which is a hash of a Git object wrapper around the
    content, not a SHA256 of the raw file -- reproducing it would need
    Git's own blob-hashing scheme. Out of scope here: it's not what "SHA256
    against the HF repo" means, and small text config files downloaded
    over HTTPS are not where a multi-GB corrupted-download risk actually
    lives. Only LFS files are checked; everything else is silently skipped.

    Honest limit on what this catches: this asks Hugging Face for the
    CURRENT sha256 of each file and compares it to what just landed on
    disk. That catches transit corruption and local tampering after
    download. It does NOT catch a scenario where the upstream repo itself
    was already compromised before this call ran -- the API would report
    the compromised file's own (self-consistent) hash. That threat is what
    DIARIZATION_PIPELINE_REVISION's commit pin defends against instead; this
    check is a complementary, narrower guarantee, not a replacement for it.

    Fails open -- prints nothing and returns -- if the Hub API is
    unreachable, the repo/revision can't be resolved, or any other
    unexpected error occurs while gathering expected hashes: inability to
    check is not evidence of tampering, and this must never turn an
    otherwise-successful download into a hard failure over a network
    hiccup or an API shape this wasn't written against. The one outcome
    treated seriously is a genuine SHA256 mismatch: it means the bytes
    sitting in the local cache right now do not match what Hugging Face has
    on record for that exact filename, which on a privacy-focused local
    tool is worth stopping for rather than silently proceeding to run
    untrusted weights.
    """
    revision = revision or _cached_main_revision(repo_id)
    stamps = _load_hash_stamps()
    stamp_key = f"{repo_id}@{revision}"
    recorded = stamps.get(stamp_key) if revision else None
    if isinstance(recorded, dict):
        expected_hashes = [
            (filename, entry["sha256"])
            for filename, entry in recorded.items()
            if isinstance(entry, dict) and isinstance(entry.get("sha256"), str)
        ]
    elif hub_offline_mode():
        # Offline mode and no stamp for this repo@revision (never verified on
        # this computer, or the stamp file was deleted): there is nothing to
        # compare against without asking Hugging Face, so the run proceeds
        # unverified, with a note, instead of failing. This is the SAME
        # outcome as online when the Hub can't be reached (the except below
        # returns silently); it is deterministic and visible instead of
        # depending on a request timing out. A stamp that does exist is used
        # exactly as online (unchanged file: accepted; changed file: full
        # re-hash against the recorded hash, which needs no network), so
        # offline mode weakens nothing for a model that was verified before.
        # Nothing is stamped here, so the next online run still verifies it.
        print(
            f"NOTE: Offline mode: {label} has not been hash-checked against Hugging Face on "
            "this computer yet, so this run uses it unchecked. The check runs on the next "
            "run with Offline mode off."
        )
        return
    else:
        recorded = {}
        try:
            info = huggingface_hub.HfApi().model_info(
                repo_id, files_metadata=True, token=hf_token, revision=revision
            )
            expected_hashes = [
                (s.rfilename, s.lfs.sha256)
                for s in info.siblings
                if getattr(s, "lfs", None) is not None
            ]
        except Exception:
            return  # can't determine expected hashes -- don't block a run over this

    new_record = {}
    for filename, expected_sha256 in expected_hashes:
        entry = {"sha256": expected_sha256}
        new_record[filename] = entry
        local_path = huggingface_hub.try_to_load_from_cache(
            repo_id, filename, revision=revision
        )
        if not local_path or not isinstance(local_path, str) or not os.path.isfile(local_path):
            continue  # this particular LFS file wasn't actually downloaded -- nothing to check
        try:
            st = os.stat(local_path)
        except OSError:
            continue
        fingerprint = {"path": local_path, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
        previous = recorded.get(filename)
        if (
            isinstance(previous, dict)
            and previous.get("sha256") == expected_sha256
            and all(previous.get(k) == v for k, v in fingerprint.items())
        ):
            entry.update(fingerprint)  # verified clean before, unchanged since
            continue
        try:
            actual_sha256 = _sha256_of_file(local_path)
        except OSError:
            continue  # can't read it right now -- don't block a run over an unrelated failure
        if actual_sha256 == expected_sha256:
            entry.update(fingerprint)
        else:
            print(
                f"ERROR: the model file '{filename}' for {label} does not match "
                f"the SHA256 Hugging Face reports for it.\n"
                f"  expected: {expected_sha256}\n"
                f"  actual:   {actual_sha256}\n"
                "This can mean a corrupted download or a tampered-with cache. Delete the "
                "cached copy and try again, e.g.:\n"
                f"  huggingface-cli delete-cache"
            )
            sys.exit(1)

    if revision and new_record != recorded:
        stamps[stamp_key] = new_record
        _save_hash_stamps(stamps)


def onnx_option_error(args, spec):
    """The error message for an option GigaAM or Parakeet doesn't have, or None."""
    for used, option in (
        (args.live_session, "--live-session"),
        (args.task == "translate", "--task translate"),
        (args.prompt, "--prompt"),
        (args.second_language, "--second-language"),
        (args.no_vad, "--no-vad"),
    ):
        if used:
            return f"ERROR: {option} works only with the Whisper models, not with --model {spec.key}."
    if args.language != "auto" and args.language not in spec.languages:
        return (
            f"ERROR: --model {spec.key} doesn't support --language {args.language}. "
            f"It recognizes: {', '.join(sorted(spec.languages))}."
        )
    return None


def _download_onnx_model_or_explain(spec, device):
    """Returns the folder with the files for ``device``. The same [DOWNLOAD]
    lines and explanations as load_whisper_model_or_explain."""
    from faster_whisper.utils import disabled_tqdm

    label = f"the '{spec.key}' speech-recognition model"
    downloading = not hub_offline_mode() and not _onnx_files_cached(spec, device)
    if downloading:
        emit_download("start", "speech", _download_size_mb(spec.download_gb(device)))
    try:
        folder = huggingface_hub.snapshot_download(
            spec.repo_id, revision=spec.revision, allow_patterns=list(spec.files(device)),
            token=False, local_files_only=not downloading, tqdm_class=disabled_tqdm,
        )
    except Exception as e:
        if hub_offline_mode() and _is_offline_cache_miss(e):
            print(offline_missing_model_message(label, spec.repo_id))
            sys.exit(1)
        if downloading:
            if _is_network_failure(e):
                emit_download("failed", "speech", "network")
                print(network_failure_message(label))
                sys.exit(1)
            emit_download("failed", "speech")
        raise
    if downloading:
        emit_download("done", "speech")
    # Before the load: onnxruntime must not parse a file that was tampered with.
    verify_download_hash_or_explain(spec.repo_id, label, False, revision=spec.revision)
    return folder


def recognize_with_onnx_or_explain(spec, device, waveform):
    """Segments with words from GigaAM or Parakeet. The model lives only
    inside this call, so its GPU memory is free before pyannote loads."""
    try:
        import onnx_asr  # noqa: F401
    except ImportError:
        print(f"ERROR: --model {spec.key} needs the onnx-asr package, which is not installed. "
              "Run setup.ps1 again to install it.")
        sys.exit(1)
    folder = _download_onnx_model_or_explain(spec, device)
    try:
        model, used_device = onnx_recognizer.load_model(spec, folder, device)
        if used_device != device:
            print(f"WARNING: ONNX Runtime could not use the GPU, so {spec.label} runs on the CPU (slower). "
                  "Run setup.ps1 again to repair the installation.")
        print(f"Model: {spec.key}, device: {used_device}")
        print("Recognizing speech...")
        segments = onnx_recognizer.recognize(
            model, spec, waveform, on_progress=lambda percent: emit_progress("transcribe", percent))
    except Exception as e:
        if device == "cuda" and any(onnx_recognizer.is_out_of_memory(link) for link in _exception_chain(e)):
            print(f"ERROR: CUDA out of memory while running {spec.label}. Close other programs that "
                  "use the GPU, or run with --device cpu.")
            sys.exit(1)
        if device == "cuda" and any(onnx_recognizer.is_gpu_failure(link) for link in _exception_chain(e)):
            # "CUDA error:" is what the GUI recognizes (workers.classify_gpu_failure).
            print(f"ERROR: CUDA error: {spec.label} stopped working on the GPU ({e}). Run with "
                  "--device cpu, or update the NVIDIA driver.")
            sys.exit(1)
        raise
    emit_progress("transcribe", 100)
    if not segments:
        print("No speech found in this recording.")
    return segments


def parse_args():
    parser = argparse.ArgumentParser(
        description="Audio transcription with speaker identification (locally, on GPU)."
    )
    parser.add_argument("audio", nargs="?", default=None, help="Path to the audio file")
    parser.add_argument(
        "--version", action="version", version=version_text(),
        help="Print the Scribby version and exit"
    )
    parser.add_argument(
        "--detect-hardware", action="store_true",
        help="Print JSON with hardware info (GPU/VRAM/CPU/RAM) and exit without transcribing anything"
    )
    parser.add_argument(
        "--speakers", type=int, default=None,
        help="Exact number of speakers. If not specified, determined automatically. "
             "1 skips speaker identification entirely (no pyannote model, no "
             "HF_TOKEN needed) and writes the transcript without speaker labels"
    )
    parser.add_argument(
        "--min-speakers", type=int, default=None,
        help="Minimum number of speakers (if the exact number is unknown)"
    )
    parser.add_argument(
        "--max-speakers", type=int, default=None,
        help="Maximum number of speakers (if the exact number is unknown)"
    )
    parser.add_argument(
        "--output-dir", default=None,
        help="Folder to save the result to. Defaults to next to the audio file"
    )
    parser.add_argument(
        "--model", default="large-v3",
        choices=["tiny", "base", "small", "medium", "large-v2", "large-v3", "large-v3-turbo",
                 "gigaam-v4", "parakeet-v3"],
        help="Whisper model size. Bigger = more accurate but slower (default large-v3). "
             "large-v3-turbo is faster than large-v3, but can't translate and is weak on Hindi. "
             "gigaam-v4 (Russian, English) and parakeet-v3 (25 European languages) are not "
             "Whisper: --task translate, --prompt, --second-language and --no-vad don't work "
             "with them, --compute-type and --beam-size are ignored"
    )
    parser.add_argument(
        "--language", default="ru",
        help="Speech language code, e.g. ru, en, de. Value auto detects it automatically"
    )
    parser.add_argument(
        "--second-language", default=None, metavar="CODE",
        help="A second language spoken in the recording (e.g. en), besides --language. "
             "Each speech segment is transcribed in whichever of the two it is in; "
             "terms inside a sentence stay with that sentence's language. Needs a fixed "
             "--language (not auto) and the VAD (not --no-vad). The _result.json then "
             "tags every segment with its \"language\""
    )
    parser.add_argument(
        "--compute-type", default=None,
        choices=["int8", "int8_float16", "float16", "float32"],
        help="Computation precision. float16 is more accurate, int8_float16 is more memory-efficient. "
             "Default: int8_float16 on GPU, int8 on CPU (the float16 variants have no CPU "
             "acceleration path in ctranslate2 and fail outright there)"
    )
    parser.add_argument(
        "--beam-size", type=int, default=5,
        help="Beam width during decoding. Bigger = more accurate and slower (default 5)"
    )
    parser.add_argument(
        "--prompt", default=None,
        help="Terms to hint the model, e.g. names and jargon in the recording. "
             "Applies to the first 30 s of speech only, unless --language is zh "
             "or auto and there is no --second-language"
    )
    parser.add_argument(
        "--no-vad", action="store_true",
        help="Disable the VAD filter (silence trimming). Usually best left on"
    )
    parser.add_argument(
        "--task", default="transcribe", choices=["transcribe", "translate"],
        help="transcribe (default) keeps the spoken language. translate has "
             "faster-whisper translate the speech to English text instead "
             "(a real faster-whisper API parameter, not a separate model). "
             "Output filenames get an '_en' suffix so a translated run never "
             "overwrites a same-file transcribe run's output. "
             "Not available with --model large-v3-turbo"
    )
    parser.add_argument(
        "--device", default=None, choices=["cuda", "cpu"],
        help="Where to compute. cpu is slow, but works without a GPU. "
             "Default: cuda if a GPU is detected, otherwise cpu"
    )
    parser.add_argument(
        "--speaker-embeddings", action="store_true",
        help="Also save a <name>_speakers.json sidecar file mapping each "
             "detected speaker to their voice embedding vector. Off by "
             "default: a voice embedding is biometric data -- only pass "
             "this when the caller has the user's explicit opt-in (the GUI "
             "only adds this flag "
             "when Settings' 'Recognize speakers across recordings' "
             "toggle is on)"
    )
    parser.add_argument(
        "--live-session", action="store_true",
        help="Internal mode for the GUI's live microphone transcription. "
             "Loads the "
             "model once, then reads NDJSON window commands from stdin "
             "and prints '[LIVE]{...}'/'[LIVE-ERROR]{...}' result lines "
             "to stdout until stdin closes. Not meant to be invoked "
             "directly from the command line."
    )
    return parser.parse_args()


def single_speaker_requested(args):
    """True when the caller has said there is exactly one speaker:
    --speakers 1, or the equivalent --min-speakers 1 --max-speakers 1 (the
    same constraint pyannote would get, spelled as a range). Diarization is
    then skipped -- it could only ever answer "one speaker", so loading
    pyannote (gated download, HF_TOKEN, ~GPU memory) buys nothing, and the
    transcript is written without speaker labels. --speakers wins over
    min/max, same precedence as diarization_kwargs in main()."""
    if args.speakers is not None:
        return args.speakers == 1
    return args.min_speakers == 1 and args.max_speakers == 1


def detect_hardware():
    """Returns a dict with hardware info for GUI auto-configuration."""
    info = {
        "cuda_available": False,
        "gpu_name": None,
        "vram_gb": None,
        "cpu_count": os.cpu_count(),
        "ram_gb": None,
    }
    try:
        info["cuda_available"] = torch.cuda.is_available()
        if info["cuda_available"]:
            info["gpu_name"] = torch.cuda.get_device_name(0)
            total_bytes = torch.cuda.get_device_properties(0).total_memory
            info["vram_gb"] = round(total_bytes / (1024 ** 3), 1)
    except Exception:
        pass
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / (1024 ** 3), 1)
    except ImportError:
        pass
    return info


def main():
    args = parse_args()

    if args.detect_hardware:
        print(json.dumps(detect_hardware()))
        return

    if not args.audio and not args.live_session:
        print("No audio file path specified.")
        sys.exit(1)

    audio_path = args.audio
    if audio_path and not os.path.exists(audio_path):
        print(f"File not found: {audio_path}")
        sys.exit(1)

    if args.device is None:
        # No explicit --device: run_transcribe.ps1 and any direct CLI
        # invocation never pass one, and previously this silently defaulted
        # to "cuda" unconditionally -- on a machine with no GPU at all that
        # is an immediate, unhandled RuntimeError from deep inside
        # ctranslate2 ("CUDA failed with error no CUDA-capable device is
        # detected"), with no fallback and no hint that --device cpu exists
        # (confirmed empirically -- local-ai-app-performance-engineer,
        # 2026-08-27 CPU/weak-hardware audit). torch.cuda.is_available()
        # doesn't catch every failure mode (a GPU can be present but lack
        # compiled kernels for its architecture, e.g. a CUDA build of
        # torch that predates the GPU), but it reliably
        # covers the "no GPU at all" case this default exists to guard
        # against; anyone who wants to force one device or the other can
        # still pass --device explicitly (the GUI always does).
        args.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"--device not specified, auto-detected: {args.device}")

    onnx_spec = onnx_recognizer.ONNX_MODELS.get(args.model)
    if onnx_spec:
        onnx_error = onnx_option_error(args, onnx_spec)
        if onnx_error:
            print(onnx_error)
            sys.exit(1)
        if args.compute_type is not None or args.beam_size != 5:
            print(f"--compute-type and --beam-size apply to Whisper only; {onnx_spec.label} ignores them.")
    elif args.compute_type is None:
        # Same reasoning as --device above: the Device tooltip's
        # promise ("cpu -- works everywhere but slowly") only holds if the
        # no-flags path actually runs on a GPU-less machine. int8_float16
        # (the right choice on GPU) is a hard failure on CPU (see the
        # --compute-type/--device cross-check below) -- int8 is the fast,
        # broadly-supported CPU choice. An explicit --compute-type always
        # wins; this only fills in when the flag was omitted entirely.
        args.compute_type = "int8_float16" if args.device == "cuda" else "int8"
        print(f"--compute-type not specified, auto-detected: {args.compute_type}")

    # argparse's `choices=` already rejects bad --model/--compute-type/
    # --device values; the numeric speaker-count/beam-size flags need their
    # own sanity check since argparse's `type=int` accepts any integer.
    if args.speakers is not None and args.speakers <= 0:
        print(f"ERROR: --speakers must be a positive integer (got {args.speakers}).")
        sys.exit(1)
    # Only validated when --speakers is absent: further down, num_speakers
    # (from --speakers) takes priority over min/max in diarization_kwargs --
    # min/max are never even read once an exact count is given. Checking
    # this unconditionally used to reject a perfectly valid
    # "--speakers 3 --min-speakers 10 --max-speakers 2" call over a
    # min/max contradiction that gets silently ignored anyway (a plausible
    # shape in practice: a GUI or wrapper script that always forwards
    # min/max alongside an exact count, e.g. leftover/default values from a
    # form the user never touched).
    if (
        args.speakers is None
        and args.min_speakers is not None
        and args.max_speakers is not None
        and args.min_speakers > args.max_speakers
    ):
        print(
            f"ERROR: --min-speakers ({args.min_speakers}) cannot be greater than "
            f"--max-speakers ({args.max_speakers})."
        )
        sys.exit(1)
    if not onnx_spec and args.beam_size < 1:
        print(f"ERROR: --beam-size must be at least 1 (got {args.beam_size}).")
        sys.exit(1)
    # argparse's `choices=` validates --compute-type and --device each on
    # their own, but not the combination: ctranslate2's CPU backend has no
    # float16 acceleration path at all, so float16/int8_float16 on
    # --device cpu isn't just slow, it's a hard ValueError from deep inside
    # ctranslate2.models.Whisper.__init__ (confirmed empirically -- see
    # local-ai-app-performance-engineer's 2026-08-27 CPU audit) -- after
    # already loading torch/faster-whisper/pyannote and printing the model
    # config line, with nothing pointing the user at --compute-type as the
    # actual cause. Catching it here, before any heavy work starts, turns an
    # opaque stack trace into an actionable message.
    if not onnx_spec and args.device == "cpu" and args.compute_type in ("float16", "int8_float16"):
        print(
            f"ERROR: --compute-type {args.compute_type} is not supported on --device cpu "
            f"(ctranslate2 has no CPU float16 acceleration path -- this fails immediately, "
            f"not just slowly). Use --compute-type int8 (fast) or float32 (slow, most "
            f"accurate) instead."
        )
        sys.exit(1)
    if args.task == "translate" and args.model == "large-v3-turbo":
        # Turbo was not trained to translate: it silently returns the source language.
        print("ERROR: --model large-v3-turbo can't translate to English. Use --model large-v3 with --task translate.")
        sys.exit(1)
    second_language_message = second_language_error(args)
    if second_language_message:
        print(second_language_message)
        sys.exit(1)

    if args.live_session:
        # C6 Phase 1 -- does NOT go through hf_token/diarization/decode_audio
        # below at all: a live session only transcribes (small model),
        # diarization happens as a separate batch pass AFTER Stop (the
        # Live design's "Variant A"), through the
        # same, unmodified main() without --live-session.
        preflight_check_disk_space(args.model)
        offline_preflight_or_explain(args.model, diarize=False)
        print(_speech_model_loading_line(args.device))
        _enable_ctranslate2_dll_fix_for(args.device)
        try:
            print(f"Model: {args.model}, precision: {args.compute_type}, device: {args.device}")
            live_revision = WHISPER_MODEL_REVISIONS.get(args.model)
            # Public repo: no token at all (see WHISPER_HF_TOKEN).
            live_whisper_model = load_whisper_model_or_explain(
                args.model, args.device, args.compute_type, live_revision)
            verify_download_hash_or_explain(
                whisper_repo_id(args.model), f"the '{args.model}' speech-recognition model",
                WHISPER_HF_TOKEN, revision=live_revision,
            )
            live_language = None if args.language == "auto" else args.language
            print("Live session ready.", flush=True)
            run_live_session(live_whisper_model, live_language, args.beam_size, _read_stdin_commands())
        finally:
            _disable_ctranslate2_dll_fix()
        return

    num_speakers = args.speakers
    output_dir = args.output_dir

    initial_prompt = args.prompt or None
    language = None if args.language == "auto" else args.language

    # A single-speaker run never loads pyannote (see
    # single_speaker_requested), so the token -- only needed for that gated
    # model -- is not required for it. The public Whisper repos never get
    # it (WHISPER_HF_TOKEN). It is not even resolved unless diarization
    # runs (A3, 2026-11-10): for a token from `hf auth login`,
    # get_hf_token_for_request() goes through huggingface_hub.get_token(),
    # which may refresh an OAuth token over the network.
    diarize = not single_speaker_requested(args)
    # Offline mode: get_hf_token_for_request() skips its OAuth refresh (see
    # hf_token.py), and a missing token is NOT an error -- the token is only
    # needed to DOWNLOAD the gated pipeline; a cached pipeline at the pinned
    # commit loads from disk without one (verified 2026-11-22 on this stack:
    # HF_HUB_OFFLINE=1, no HF_TOKEN, no token file, token=False ->
    # Pipeline.from_pretrained returned the pipeline). An uncached pipeline is
    # reported by offline_preflight_or_explain below, not as a token problem.
    offline = hub_offline_mode()
    hf_token = hf_token_source.get_hf_token_for_request() if diarize else None
    if offline:
        print("Offline mode: models are loaded from the local cache only, no network requests.")
    if diarize and not hf_token and not offline:
        print("ERROR: Hugging Face token is not set.")
        print("Scribby reads the HF_TOKEN environment variable, or the token file that")
        print("`hf auth login` saves. Either works. Run `hf auth login` (the hf tool is in")
        print("venv312\\Scripts) and paste the token at its prompt, or add an HF_TOKEN user")
        print("environment variable in Windows Settings. Do not type the token into a command line.")
        print("(Not needed for a single-speaker recording: run with --speakers 1.)")
        sys.exit(1)

    # Fail fast if a model download is about to start but there isn't
    # enough free disk space to finish it -- before spending any time on
    # audio decoding or loading models that would otherwise succeed. See
    # preflight_check_disk_space's own docstring for why this is a no-op
    # whenever the relevant model is already cached locally.
    preflight_check_disk_space(args.model, diarize=diarize, device=args.device)
    offline_preflight_or_explain(args.model, diarize=diarize, device=args.device)

    whisper_revision = WHISPER_MODEL_REVISIONS.get(args.model)
    diarization_repo_id = DIARIZATION_REPO_ID

    # --- Step 0: decode the audio once, up front ---
    # Both steps below need the audio decoded to a 16kHz waveform. Step 2
    # (diarization) always did this via decode_audio_or_explain(); step 1
    # used to hand faster-whisper the raw file path instead, which meant an
    # unusual-but-real file could crash *inside* faster-whisper with a
    # completely unexplained low-level exception, before
    # decode_audio_or_explain's diagnostic ever ran (that wrapper only
    # covered step 2). Confirmed empirically: a structurally-valid WAV with
    # more channels than libav's default channel-layout mapping supports
    # (threshold found between 24 and 32 channels -- plausible from a
    # multi-mic field recorder or an audio-interface loopback capture, see
    # PHASE 2 QA audit) raises a bare av.error.ArgumentError with zero
    # explanation the moment whisper_model.transcribe() touches it, i.e.
    # before diarization is ever reached. Decoding once, up front, means
    # both steps share the exact same explained failure path, and a bad
    # file is now caught before the (potentially large, GPU-bound) Whisper
    # model is even loaded -- fail fast instead of wasting that work.
    sample_rate = 16000
    # Now, not when the results are written: the source may be changed or
    # removed while a long run is going on.
    fingerprint = output_naming.source_fingerprint(audio_path)
    waveform_np = decode_audio_or_explain(audio_path, sample_rate)
    warn_if_wav_duration_mismatch(audio_path, len(waveform_np) / sample_rate)
    waveform_tensor = torch.from_numpy(waveform_np).unsqueeze(0)  # (samples,) -> (1, samples)

    # --- Step 1: transcribe speech to text (on GPU) ---
    print(_speech_model_loading_line(args.device))
    segment_languages = None
    if onnx_spec:
        whisper_segments = recognize_with_onnx_or_explain(onnx_spec, args.device, waveform_np)
    else:
        _enable_ctranslate2_dll_fix_for(args.device)
        try:
            print(f"Model: {args.model}, precision: {args.compute_type}, device: {args.device}")
            whisper_model = load_whisper_model_or_explain(
                args.model, args.device, args.compute_type, whisper_revision)
            # Every run, cached or freshly downloaded -- cheap when nothing
            # changed, see verify_download_hash_or_explain's docstring.
            verify_download_hash_or_explain(
                whisper_repo_id(args.model), f"the '{args.model}' speech-recognition model", WHISPER_HF_TOKEN,
                revision=whisper_revision,
            )

            print("Recognizing speech...")
            if args.second_language:
                print(
                    f"Second-language mode: {language} + {args.second_language} "
                    f"(a language is chosen for each speech segment)."
                )
                routed = transcribe_bilingual(
                    whisper_model, waveform_np, language, args.second_language,
                    beam_size=args.beam_size, initial_prompt=initial_prompt, task=args.task,
                    on_progress=lambda percent: emit_progress("transcribe", percent),
                )
                whisper_segments = [segment for segment, _ in routed]
                segment_languages = [lang for _, lang in routed]
                emit_progress("transcribe", 100)
                secondary_count = segment_languages.count(args.second_language)
                print(
                    f"Segments: {len(segment_languages) - secondary_count} in '{language}', "
                    f"{secondary_count} in '{args.second_language}'."
                )
            else:
                segments, info = whisper_model.transcribe(
                    waveform_np,
                    language=language,
                    beam_size=args.beam_size,
                    vad_filter=not args.no_vad,
                    initial_prompt=initial_prompt,
                    task=args.task,
                    # False halves WER (fewer loops and dropped windows) but confines
                    # initial_prompt to the first 30 s window and strips most zh punctuation.
                    condition_on_previous_text=language in (None, "zh"),
                    # Word-level timestamps: unconditional, no
                    # CLI flag/GUI toggle. A direct A/B timing spot-check (3 runs
                    # each, tiny model/CPU, ~4.5s clip) showed no meaningfully
                    # measurable difference (~0.22s vs ~0.24s) -- not a rigorous
                    # benchmark across models/hardware, but enough to say there's no
                    # real trade-off here worth surfacing as a toggle. Populates
                    # each yielded segment's `.words` (a list of
                    # faster_whisper.transcribe.Word(start, end, word, probability)
                    # namedtuples, confirmed via inspect.signature against the
                    # installed faster-whisper 1.2.1 -- not assumed from general
                    # faster-whisper docs) instead of `None`. build_result_segments()
                    # below is what actually turns this into entry["words"].
                    word_timestamps=True,
                )
                # Whisper yields segments via a generator — iterate manually so we
                # can report progress along the way (share of the recording processed).
                total_duration = getattr(info, "duration", None) or 0
                whisper_segments = []
                for seg in segments:
                    whisper_segments.append(seg)
                    if total_duration:
                        emit_progress("transcribe", seg.end / total_duration * 100)
                emit_progress("transcribe", 100)
        finally:
            # Roll back the PATH/DLL directories BEFORE pyannote starts using
            # the GPU via torch — otherwise a cuDNN version conflict occurs.
            _disable_ctranslate2_dll_fix()

    # --- Step 2: diarization (speaker identification, on GPU) ---
    # Skipped entirely for a single-speaker run (single_speaker_requested):
    # no pyannote load, no hash check/HF request for it, no GPU memory.
    # diarization_segments=None tells build_result_segments to write the
    # transcript without speaker labels.
    diarization_result = None
    diarization_segments = None
    word_turns = None
    if not diarize:
        print("Exactly one speaker -- skipping speaker identification.")
    else:
        print("Loading speaker identification model (may take a while on first run)...")
        # Same [DOWNLOAD] protocol as load_whisper_model_or_explain; the probe
        # is the pinned commit's config.yaml (as offline_preflight_or_explain).
        speaker_downloading = not offline and not _file_in_cache(
            DIARIZATION_REPO_ID, "config.yaml", DIARIZATION_PIPELINE_REVISION)
        if speaker_downloading:
            emit_download("start", "speaker", _download_size_mb(DIARIZATION_DOWNLOAD_SIZE_GB))
        try:
            # False, not None, when offline without a token: None would make
            # huggingface_hub look up the implicit token (get_token(), which
            # may try an OAuth refresh); online a missing token exited above.
            diarization_pipeline = load_diarization_pipeline(
                DIARIZATION_REPO_ID, hf_token or False
            )
        except Exception as e:
            if offline and _is_offline_cache_miss(e):
                print(offline_missing_model_message("the speaker-identification model", diarization_repo_id))
                sys.exit(1)
            if speaker_downloading:
                if _is_network_failure(e):
                    emit_download("failed", "speaker", "network")
                    print(network_failure_message("the speaker-identification model"))
                    sys.exit(1)
                emit_download("failed", "speaker")
            print(f"\nERROR: couldn't load the speaker-identification model: {e}")
            print(
                "This usually means either no internet connection (needed once, to reach "
                "Hugging Face Hub and download/verify the gated model) or an invalid/expired "
                "HF_TOKEN without access to pyannote/speaker-diarization-community-1. This "
                "tool never sends your audio anywhere, but it does need the network the first "
                "time it fetches this model. Check your connection and "
                "https://huggingface.co/settings/tokens, then try again."
            )
            raise
        if speaker_downloading:
            emit_download("done", "speaker")
        # Covers every weight file the pipeline loads (segmentation/, embedding/,
        # plda/ of the pinned commit). pyannote/segmentation-3.0 is deliberately
        # NOT verified: the pinned pipeline never loads it (see the note above
        # DIARIZATION_PIPELINE_REVISION), so checking it only cost an HF API
        # request carrying HF_TOKEN on machines without a stamp for it.
        verify_download_hash_or_explain(
            diarization_repo_id,
            "the speaker-identification model",
            hf_token,
            revision=DIARIZATION_PIPELINE_REVISION,
        )
        diarization_pipeline.to(torch.device(args.device))
        if not use_fast_cpu_embeddings(diarization_pipeline, args.device) and args.device == "cpu":
            print("Note: fast speaker detection does not support this pyannote version; "
                  "using the slower standard path.")

        if num_speakers:
            speakers_label = f"exactly {num_speakers} people"
        elif args.min_speakers or args.max_speakers:
            speakers_label = f"from {args.min_speakers or '?'} to {args.max_speakers or '?'}"
        else:
            speakers_label = "count determined automatically"
        print(f"Identifying speakers ({speakers_label})...")
        # By default pyannote.audio reads the file via torchcodec, which on
        # Windows often fails to load due to missing FFmpeg DLLs.
        # soundfile/libsndfile isn't an option either — it can't handle compressed
        # formats like m4a. So we use the same decoder that already reads this
        # file successfully for faster-whisper (the av library, with its own
        # FFmpeg built in, no external DLLs), and hand diarization the same
        # ready tensor already decoded once in Step 0 above.
        audio_input = {"waveform": waveform_tensor, "sample_rate": sample_rate}

        diarization_kwargs = {}
        if num_speakers is not None:
            diarization_kwargs["num_speakers"] = num_speakers
        else:
            if args.min_speakers is not None:
                diarization_kwargs["min_speakers"] = args.min_speakers
            if args.max_speakers is not None:
                diarization_kwargs["max_speakers"] = args.max_speakers

        diarization_result = diarization_pipeline(
            audio_input, hook=DiarizationProgress(), **diarization_kwargs
        )
        emit_progress("diarize", 100)
        # community-1 returns the result via .speaker_diarization, older
        # versions of pyannote.audio via .itertracks(yield_label=True)
        if hasattr(diarization_result, "speaker_diarization"):
            diarization_segments = list(diarization_result.speaker_diarization)
        else:
            diarization_segments = list(diarization_result.itertracks(yield_label=True))
        # community-1 only: the same turns with one speaker at a time.
        exclusive = getattr(diarization_result, "exclusive_speaker_diarization", None)
        if exclusive is not None:
            word_turns = list(exclusive)

    # --- Step 3: merge the text with the speakers ---
    translate = args.task == "translate"
    wanted_name = output_naming.base_output_name(audio_path, translate)
    base_name = output_naming.resolve_output_name(audio_path, output_dir, translate, lambda: fingerprint)
    # The voice-embedding sidecar only exists when diarization ran (see the
    # write below), so a single-speaker run never writes it.
    write_speakers_sidecar = args.speaker_embeddings and diarize

    def outputs_for(name):
        folder = output_naming.output_folder(audio_path, output_dir, name)
        paths = [os.path.join(folder, name + suffix) for suffix in (
            "_transcript_speakers.txt", "_transcript_speakers.srt", "_transcript_speakers.vtt",
            "_result.json", "_speakers.json")]
        return folder, paths, paths if write_speakers_sidecar else paths[:-1]

    target_dir, paths, written_paths = outputs_for(base_name)
    # Before anything is truncated: a file held by another program must cost
    # neither the finished recognition nor the previous results. The voice data
    # and the summary (the GUI writes it after this process exits) count even if
    # this run makes none: the old ones must not stay beside a new transcript.
    blocked = output_naming.find_unwritable(
        [*paths, os.path.join(target_dir, base_name + ".summary.txt")])
    if blocked:
        base_name = output_naming.free_output_name(audio_path, output_dir, translate)
        target_dir, paths, written_paths = outputs_for(base_name)
    txt_path, srt_path, vtt_path, json_path, speakers_path = paths
    if output_dir:
        try:
            os.makedirs(target_dir, exist_ok=True)
        except OSError as e:
            print(f"\nERROR: couldn't create output folder '{target_dir}': {e}")
            print("Check whether a file (not a folder) already exists at that exact path.")
            raise
    emit_output_name(base_name)

    if any(os.path.exists(p) for p in written_paths):
        print(
            f"WARNING: output already exists and will be overwritten: "
            f"{', '.join(written_paths)}"
        )

    # Build the in-memory result list (the single source of truth) while
    # writing TXT/SRT incrementally, one entry at a time, via the on_entry
    # callback -- this is what preserves the original crash-safety property
    # (flush after every segment, so a hard kill only loses the segment
    # currently in flight). See build_result_segments' on_entry docstring
    # for why a simpler "build the whole list, then export from it" shape
    # was tried and rejected: it silently reopens a data-loss bug that
    # tests/test_resilience.py regression-tests for. export_txt/export_srt
    # (defined above) are NOT used for this initial write for the same
    # reason -- they exist for regenerating output later from a saved
    # <name>_result.json (e.g. after a speaker rename), where the whole
    # list is already known upfront and there is no long-running merge to
    # interleave with.
    results = []
    try:
        # Before the results: a run killed while writing them must recognise
        # its own half-written files on a retry.
        output_naming.write_source_mark(target_dir, base_name, fingerprint)
        with open(txt_path, "w", encoding="utf-8") as txt_file, \
             open(srt_path, "w", encoding="utf-8") as srt_file:

            def write_entry(index, entry):
                _write_txt_line(txt_file, entry)
                _write_srt_block(srt_file, index, entry)

            results, speaker_names = build_result_segments(
                whisper_segments, diarization_segments, on_entry=write_entry,
                languages=segment_languages, word_turns=word_turns, split=not translate,
            )

        # The JSON is the new single source of truth for this result --
        # written in one shot, after TXT/SRT are already safely on disk,
        # since a partially written JSON array isn't parseable/recoverable
        # the way a partial TXT/SRT file is; there is no equivalent "flush
        # after every segment" story available for a single top-level JSON
        # array. A crash between the TXT/SRT write above and this JSON
        # write only costs the JSON file, not the primary transcript
        # outputs.
        with open(json_path, "w", encoding="utf-8") as json_file:
            json.dump(results, json_file, ensure_ascii=False, indent=2)

        # "Speaker 1" of this result need not be the voice an earlier run
        # stored under that label. Only once the JSON is replaced: until then
        # the old sidecar still matches it.
        stale_voices_error = None
        if not write_speakers_sidecar and os.path.lexists(speakers_path):
            try:
                os.remove(speakers_path)
            except OSError:
                # Windows lets a program that holds a file open allow writing
                # to it but not deleting it.
                try:
                    with open(speakers_path, "w", encoding="utf-8") as speakers_file:
                        speakers_file.write("{}")
                except OSError as e:
                    stale_voices_error = e

        # VTT is generated unconditionally on every run, same as JSON, and
        # for the same reason written in one shot via the reusable exporter
        # rather than incrementally: `results` is already fully built in
        # memory by this point (the on_entry callback above only interleaves
        # writes for TXT/SRT, which is where crash-safety actually matters --
        # see build_result_segments' on_entry docstring), so there's no
        # long-running merge left to interleave a per-entry VTT write with.
        export_vtt(results, vtt_path)

        # Opt-in only (voice profiles) -- a *separate* sidecar file, not a field inside
        # results/json_path, so the existing _result.json list schema (and
        # every consumer of it: transcript_export.py, TranscriptWindow,
        # export_txt/srt/vtt, tests/test_export_parity.py) stays exactly
        # as it was for every run that doesn't opt in. Written only when
        # --speaker-embeddings was explicitly passed (the GUI only passes
        # it when Settings' "Recognize speakers across recordings" toggle
        # is on) -- this is biometric data (voice embeddings identify a
        # specific person across recordings) and gets the strictest
        # consent/retention handling. Written unconditionally
        # (even as `{}`) once the flag is on, same "always write once
        # flagged" contract as VTT/JSON above -- an empty dict cleanly
        # means "no speakers detected", not "feature never ran". That also
        # covers a diarized run written without labels (fewer than two
        # speakers): speaker_names is empty then, so the sidecar is `{}` --
        # no voiceprint is stored that no label could ever be matched to.
        # A single-speaker run (diarization skipped) writes no sidecar at
        # all: absent = "embeddings were not produced for this run".
        if write_speakers_sidecar:
            speaker_embeddings = extract_speaker_embeddings(diarization_result, speaker_names)
            with open(speakers_path, "w", encoding="utf-8") as speakers_file:
                json.dump(speaker_embeddings, speakers_file, ensure_ascii=False, indent=2)
    except OSError as e:
        print(
            f"\nERROR: couldn't write the transcript to '{txt_path}' / '{srt_path}' / "
            f"'{vtt_path}' / '{json_path}': {e}"
        )
        print(
            "Check that the destination disk isn't full and the output folder is "
            "writable. The speech recognition and speaker identification work already "
            "done was not saved -- fix the destination and re-run."
        )
        raise

    labelled = bool(speaker_names)
    print(f"\nDone!")
    # The notices come only now: a redirected stdout that can't encode a name
    # raises here, and the results must already be on disk.
    if stale_voices_error:
        print(
            f"WARNING: couldn't delete the voice data of an earlier run, '{speakers_path}': "
            f"{stale_voices_error.strerror}. Its voices may not match the speakers in this "
            f"transcript. Delete the file before you rename speakers."
        )
    if blocked:
        blocked_path, error = blocked
        print(
            f"Couldn't write to '{os.path.basename(blocked_path)}' ({error.strerror}): it may be open "
            f"in another program or read-only. The earlier results are unchanged, and this run is "
            f"saved as '{base_name}'."
        )
    elif base_name != wanted_name:
        print(
            f"The name '{wanted_name}' is taken by results of another recording, or by results "
            f"that don't say which recording they came from. Saved as '{base_name}' to keep them."
        )
    print(f"Transcript{' with speakers' if labelled else ''} saved: {txt_path}")
    print(f"Subtitles{' with speakers' if labelled else ''}: {srt_path}")
    print(f"WebVTT subtitles: {vtt_path}")
    print(f"Structured result (JSON) saved: {json_path}")
    if write_speakers_sidecar:
        print(f"Speaker voice embeddings (opt-in) saved: {speakers_path}")
    if labelled:
        print(f"\nSpeakers detected: {len(speaker_names)}")
    elif diarize:
        print("\nFewer than two speakers detected -- transcript written without speaker labels.")
    else:
        print("\nSingle speaker -- transcript written without speaker labels.")


if __name__ == "__main__":
    main()
