# coding: utf-8
"""
Main window content, per the UI redesign's "Главное окно" (main window)
layout: page heading (+ Live/settings buttons), dropzone,
Save-to / Speakers list-card, profile chips, hardware-warning banner,
run/stop, progress, and the Result panel (diagnostic log only -- the
speaker-labelled transcript lives in its own searchable/filterable
`TranscriptWindow`, opened via the "Open transcript" button in the panel's
header; see that class's docstring for why it's non-modal).

Reads recognition params/device/system data live from the SettingsTab
instance passed in at construction (via `.collect()`, `.system`, and its
`paramsChanged` signal) rather than duplicating that state here -- this tab
only owns what's specific to it: the picked audio file, output
directory, and speakers mode.
"""
import html
import json
import logging
import math
import os
import re
import tempfile
import time
import wave
from dataclasses import dataclass, replace

from PySide6.QtCore import QCoreApplication, QEvent, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QFontMetricsF, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextDocument,
    QTextFormat, QTextLayout, QTextOption,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import FlowLayout, IndeterminateProgressBar, ProgressBar

import glossaries
import i18n
import live_capture
import params
import pii_patterns
import pii_redaction
import speaker_profiles
import store
import summary_errors
import theme as th
import transcript_export
from consent_dialog import ConsentDialog
from hf_access_dialog import HfAccessDialog
from widgets import (
    Card, ClickableFrame, FocusRingButton, LinkButton, SegmentedControl, row_divider, set_focus_ring_tokens,
)
import dialog_dirs
from done_card import DoneCard
from workers import (
    CAPTURE_UNSUPPORTED_FORMAT,
    LIVE_MODEL,
    PYTHON_EXE,
    REDACTION_TIMEOUT_SECONDS,
    SCRIPT_PATH,
    LiveCaptureWorker,
    LiveTranscribeWorker,
    RedactionWorker,
    SummarizeWorker,
    HfAccessCheckWorker,
    TranscribeWorker,
    build_live_session_args,
    classify_gpu_failure,
    parse_download_line,
)

import hf_access  # project root, on sys.path via workers (BASE_DIR)
import hf_token  # project root, on sys.path via workers (BASE_DIR)
import output_naming  # project root, shared with the engine's output subfolder

logger = logging.getLogger(__name__)

AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".ogg", ".flac", ".aac", ".wma"}
# Video input: video files need no extraction step -- the engine's
# decoder (PyAV) demuxes these containers and reads their audio track
# directly. Only containers verified to decode end-to-end are listed
# (mp4/mov/mkv h264+aac, webm vp9+opus, avi mpeg4+mp3; .m4v is the same
# mov/mp4 demuxer under Apple's video extension). A video with no audio
# track, or with several (the first is used), is handled/documented in the
# engine's decode_audio_or_explain().
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
# What DropZone/Browse accept. "AUDIO_EXTENSIONS" alone stays audio-only so
# the file-dialog "Audio"/"Video" filter groups can be built from the parts.
MEDIA_EXTENSIONS = AUDIO_EXTENSIONS | VIDEO_EXTENSIONS
# T16 #7: after this long with no line at all from the batch engine, the
# status line says so (non-fatal: the process is never stopped for it). A
# first run on a fresh PC can sit silent for minutes in imports or a model
# download.
ENGINE_SILENCE_HINT_SECONDS = 90
# "aac, flac, ... wma · avi, m4v, ... webm": derived from the sets above so it
# can't drift from what DropZone really accepts. Deliberately NOT a tr()
# string -- file extensions are not translated -- which is also why the
# unsupported-format error needs only one short translatable sentence.
SUPPORTED_FORMATS_TEXT = " · ".join(
    ", ".join(e.lstrip(".") for e in sorted(group))
    for group in (AUDIO_EXTENSIONS, VIDEO_EXTENSIONS)
)
# C6 Phase 1 -- a draft pending legal review (not a placeholder: this is
# real, working text, but not the final legally-vetted wording --
# a user decision from 2026-09-22, and the same caveat already attached
# to speaker_id_enabled's sub-text). The wording lives in
# TaskTab._live_consent_title()/_live_consent_text() as literal self.tr()
# calls (pyside6-lupdate cannot extract a tr(variable) -- the dialog used to
# be English-only for that reason). Any English change after legal review
# means re-translating all 8 other catalogs.
#
# Version of that wording. settings.json stores the version a user
# acknowledged ("live_consent_version"); an older (or missing) one shows the
# dialog again, once. Bump it with EVERY change to the English consent
# strings -- tests/test_live_consent_version.py pins a hash of them per
# version and fails until you do. 1 = the text acknowledged as a bare
# boolean before 2026-11-07; 2 = the 2026-11-07 accuracy rewrite (D1-D7);
# 3 = the in-app security check was removed, so the network sentence no
# longer names it (2026-11-22); 4 = the network sentence also names
# update checks (api.github.com) (2026-12-13).
LIVE_CONSENT_VERSION = 4

# True until the first summary generation in THIS process has got past model
# loading (TaskTab._on_summary_progress): only then is the first-run GPU
# warm-up hint shown. Module-level on purpose -- once per process, not per
# window or per run.
_SUMMARY_FIRST_RUN_PENDING = True

LIVE_RECORDINGS_TEMP_DIR = os.path.join(tempfile.gettempdir(), "Scribby", "live_recordings")

SPEAKERS_MIN, SPEAKERS_MAX = 1, 12

STAGE_WEIGHTS = [("transcribe", 0.0, 60.0), ("diarize", 60.0, 95.0), ("merge", 95.0, 100.0)]
STAGE_TITLES = {
    "transcribe": "Speech recognition",
    "diarize": "Speaker detection",
    "merge": "Assembling result",
}
STAGE_ORDER = [name for name, _, _ in STAGE_WEIGHTS]


def _stage_weight_fraction(stage_name):
    """This stage's share of the whole job as a 0-1 fraction of
    STAGE_WEIGHTS' static split (e.g. "diarize" -> 0.35), or None if
    `stage_name` isn't one of the known stages. Used only by the ETA math
    below -- the progress *bar*'s position always uses the raw STAGE_WEIGHTS
    ranges directly (see `_update_progress`), unchanged from before, since
    that mapping is pinned by tests/test_progress_math.py."""
    for name, start, end in STAGE_WEIGHTS:
        if name == stage_name:
            return (end - start) / 100.0
    return None

# The "Unsupported format" message lives as a literal self.tr(...) in
# DropZone._apply_style() (pyside6-lupdate only extracts literals passed
# straight to tr(), and a module-level constant could never be translated).

# SRT is `index / HH:MM:SS,mmm --> HH:MM:SS,mmm / text / (blank)` -- see
# transcribe_with_speakers.py's format_timestamp() / srt_file.write() around
# line 565-606. The engine always prefixes each entry's text with
# "Speaker N: " or "Unknown: " (get_readable_name(), line ~599's
# `line = f"{speaker}: {text}"`, reused verbatim for both the .txt and .srt).
#
# parse_srt_transcript() below is now a FALLBACK, not the primary path --
# see load_transcript_rows()/transcript_rows_from_json() further down for
# why. It only recognizes the literal "Speaker N"/"Unknown" prefixes, which
# is exactly what made a renamed speaker (e.g. "Nikolai: ...") indistinguish-
# able from an unparseable line: both degrade to speaker_idx=None. Once a
# run's `_result.json` exists, load_transcript_rows() reads that directly
# instead (speaker as a real field, no regex, no rename ambiguity) and only
# falls back to this SRT parse for older output folders that predate the
# Step-0 JSON refactor.
_SRT_TIME_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->")
_SPEAKER_PREFIX_RE = re.compile(r"^(?:Speaker (\d+)|Unknown):\s*(.*)$", re.S)


def _fmt_hms(seconds):
    seconds = int(max(0, seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _probe_audio_info(path):
    """Best-effort (channels, sample_rate, duration_seconds) for the
    "48 kHz · stereo · 00:09:30" subtitle shown under the file name, or None.
    Only .wav is probed via the stdlib `wave` module -- no new dependency
    for the common case; every other format (mp3/m4a/flac/ogg/aac/wma and
    the C5 video containers) falls
    back to showing the full path, same as the previous build. A real
    cross-format probe would need mutagen/ffprobe, out of scope here.
    Kept separate from _format_audio_sub() so a language switch re-renders
    the subtitle without opening the file again."""
    if os.path.splitext(path)[1].lower() == ".wav":
        try:
            with wave.open(path, "rb") as wf:
                channels = wf.getnchannels()
                rate = wf.getframerate()
                frames = wf.getnframes()
                duration = frames / float(rate) if rate else 0
                return channels, rate, duration
        except Exception:
            pass
    return None


def _format_audio_sub(path, info):
    """The DropZone subtitle for `info` (from _probe_audio_info) in the
    current UI language; the full path when nothing could be probed."""
    if info is None:
        return path
    channels, rate, duration = info
    if channels == 1:
        #: Drop zone subtitle: a one-channel audio file.
        ch_text = QCoreApplication.translate("DropZone", "mono")
    elif channels == 2:
        #: Drop zone subtitle: a two-channel audio file.
        ch_text = QCoreApplication.translate("DropZone", "stereo")
    else:
        #: Drop zone subtitle: the channel count of an audio file with neither
        #: one nor two channels, abbreviated ("6ch"). {count} is the number.
        ch_text = QCoreApplication.translate("DropZone", "{count}ch").format(count=channels)
    khz = rate / 1000.0
    khz_text = f"{khz:.0f}" if khz == int(khz) else i18n.format_decimal(khz, 1)
    #: Drop zone subtitle under the file name, e.g. "48 kHz · stereo · 00:09:30".
    #: {khz} is the sample rate in kHz, {channels} is "mono"/"stereo"/"6ch",
    #: {duration} is the length (HH:MM:SS, Latin digits).
    return QCoreApplication.translate("DropZone", "{khz} kHz · {channels} · {duration}").format(
        khz=khz_text, channels=ch_text, duration=_fmt_hms(duration))


def parse_srt_transcript(path):
    """Returns a list of {"time": "HH:MM:SS", "speaker_idx": int|None,
    "text": str} or None if the file is missing/unreadable. speaker_idx is
    0-based (Speaker 1 -> 0 -> badge S1, Speaker 2 -> 1 -> badge S2, Speaker
    3+ -> cycled extra palette per theme.speaker_badge_colors); "Unknown" or
    an unparseable line -> None (rendered as a neutral "?" badge).

    Trojan-Source defense (QA, 2026-09-14): "text" passes through
    transcript_export.strip_bidi_controls() before being returned -- this is
    one of the two row-building functions TranscriptWindow displays through
    (see transcript_rows_from_json() below for the JSON-primary path), so
    both must sanitize independently rather than relying on one covering
    the other."""
    try:
        # errors="replace" (not the default "strict"): this file is the
        # engine's own output, but the output directory is as writable by
        # anything else on the machine as by the engine, and a run
        # interrupted mid-write can leave a truncated multi-byte UTF-8
        # sequence at EOF -- either way an invalid byte here must degrade to
        # a garbled character, not raise UnicodeDecodeError and blow up this
        # synchronous call inside the GUI's Qt slot (_on_finished).
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except OSError:
        return None

    rows = []
    any_prefix = False
    for block in re.split(r"\r?\n\r?\n+", content.strip()):
        lines = block.splitlines()
        if len(lines) < 3:
            continue
        m = _SRT_TIME_RE.search(lines[1])
        if not m:
            continue
        h, mm, s, _ms = m.groups()
        text = "\n".join(lines[2:]).strip()
        sm = _SPEAKER_PREFIX_RE.match(text)
        if sm:
            any_prefix = True
            speaker_idx = (int(sm.group(1)) - 1) if sm.group(1) else None
            body = sm.group(2)
        else:
            speaker_idx = None
            body = text
        rows.append({
            "time": f"{h}:{mm}:{s}",
            "speaker_idx": speaker_idx,
            "text": transcript_export.strip_bidi_controls(body),
        })
    # Not one "Speaker N"/"Unknown" prefix in the whole file: the engine
    # wrote it without speaker labels (single speaker), so its rows get no
    # badge at all, same as transcript_rows_from_json()'s "labelled" key.
    for row in rows:
        row["labelled"] = any_prefix
    return rows


def transcript_rows_from_json(entries):
    """Builds TranscriptWindow/SummarizeWorker's row shape ({"time",
    "speaker_idx", "text"}) directly from a `_result.json` list already
    loaded via transcript_export.load_result_json() -- the JSON-primary
    counterpart to parse_srt_transcript() above, and the actual fix for the
    "renamed speaker loses its badge" regression found after speaker
    rename shipped.

    Every entry already carries `speaker` as its own field (never embedded
    in the text the way the SRT/TXT export writes it), so there's no regex
    and no ambiguity: speaker_idx is assigned by first-appearance order of
    distinct `entry["speaker"]` STRING values, not by parsing a "Speaker N"
    numeral out of the label. That's what makes a rename safe -- "Speaker 1"
    renamed to "Nikolai" is still the first distinct speaker encountered, so
    it still gets ordinal 0 and the exact badge/filter chip it had before
    the rename, regardless of what the label actually reads.

    "Unknown" (pyannote's own label for "no diarization segment covers this
    point in time" -- transcribe_with_speakers.py's get_speaker_at_time())
    is intentionally excluded from ordinal assignment and always maps to
    speaker_idx=None, same neutral "?" badge/filter bucket
    parse_srt_transcript() gives it today. That's a real "nobody was
    identified as speaking here" case, distinct from "this codepath hasn't
    run yet" -- renaming should never turn it into a numbered speaker, and a
    numbered speaker should never collapse into it.

    Malformed individual entries (missing "speaker"/"text"/"start") degrade
    field-by-field to the same safe defaults an unparseable SRT line would
    get (speaker_idx=None, "" text, "00:00:00" time) rather than raising --
    this is the engine's own JSON, but the rename dialog is itself a
    manual-edit UI on top of that same file, and a hand-edited JSON missing
    a key shouldn't crash the transcript viewer.

    "words" is passed through verbatim (`entry["words"]`, or `[]` if
    missing/falsy -- covers both a transcript predating word-level
    timestamps, which never wrote the key, and a segment with no recognized
    words). TranscriptWindow._rebuild_rows() uses it for Phase C #1's
    low-confidence-word highlighting; parse_srt_transcript()'s rows never
    carry a "words" key at all (SRT has no per-word data), which is exactly
    what makes an old/JSON-less transcript degrade to the un-highlighted
    rendering instead of crashing.

    Trojan-Source defense (QA, 2026-09-14): "text" passes through
    transcript_export.strip_bidi_controls() before being returned (see
    parse_srt_transcript() above for the SRT-fallback twin of this fix).
    "words" is intentionally NOT sanitized here -- individual word tokens
    are sanitized separately, at the point build_confidence_highlighted_html()
    below reconstructs display text from them, since that function builds
    its own string independently of this one's "text" field rather than
    reusing it.

    "labelled" is False for an entry carrying the engine's no-label marker
    (`"speaker": ""`, transcript_export.NO_SPEAKER_LABEL -- a single-speaker
    transcript): such a row has speaker_idx=None and is rendered with no
    badge at all (TranscriptWindow) and no prefix (summarize._format_rows),
    rather than the "?" an "Unknown" row gets."""
    ordinals = {}
    for entry in entries or []:
        speaker = entry.get("speaker")
        if (speaker is not None and speaker != "Unknown" and not transcript_export.is_unlabelled(entry)
                and speaker not in ordinals):
            ordinals[speaker] = len(ordinals)
    rows = []
    for entry in entries or []:
        speaker = entry.get("speaker")
        idx = None if speaker is None or speaker == "Unknown" else ordinals.get(speaker)
        row = {
            "time": _fmt_hms(entry.get("start") or 0),
            "speaker_idx": idx,
            "text": transcript_export.strip_bidi_controls(entry.get("text") or ""),
            "words": entry.get("words") or [],
            "labelled": not transcript_export.is_unlabelled(entry),
        }
        # The label exactly as in the transcript files ("Speaker 2", or the
        # name Rename speakers gave it): summarize.py uses it for the
        # transcript it sends the model and for the Participants list, so the
        # summary names speakers the way the transcript does (2026-11-07).
        if idx is not None and isinstance(speaker, str):
            row["speaker_name"] = transcript_export.strip_bidi_controls(speaker)
        rows.append(row)
    return rows


def load_transcript_rows(json_path, srt_path):
    """Resolves the rows TranscriptWindow/SummarizeWorker/the rename-refresh
    path should use for a given run: `_result.json` if it exists and is
    readable (transcript_export.load_result_json() returns a real list,
    shaped as a list of dicts, only for that case), falling back to
    parse_srt_transcript(srt_path) otherwise -- missing JSON (output folders
    from before this session's Step-0 refactor), a deleted/corrupted JSON,
    or JSON that parses but isn't shaped like the engine's own output all
    degrade to the same fallback rather than raising or returning nothing,
    so opening an old run's transcript still works, just without
    rename-safety, exactly as it did before this fix existed."""
    entries = transcript_export.load_result_json(json_path)
    if isinstance(entries, list) and all(isinstance(e, dict) for e in entries):
        return transcript_rows_from_json(entries)
    return parse_srt_transcript(srt_path) if srt_path else None


# ------------------------------------------------------------------ Phase C #1: low-confidence word highlighting
#
# entry["words"][i]["probability"] (word-level timestamps) is real data on
# disk on every run since 2026-09-07, but nothing reads
# it. This surfaces it in TranscriptWindow only -- exporters
# (transcript_export.py) and the engine are explicitly out of scope for
# this feature.

LOW_CONFIDENCE_THRESHOLD = 0.5
# Not yet empirically tuned against real professional call recordings --
# same "documented default, needs future live tuning" status already
# accepted for the voice-profile speaker-matching threshold before its own
# live-verification pass. Reasoning behind 0.5 specifically:
#
# - This project's own live-verification run for Phase A #3 (clean
#   System.Speech.Synthesis-generated TTS speech, WhisperModel tiny/CPU)
#   measured real word probabilities in the 0.62-0.998 range. 0.5 sits
#   below that entire observed range, so on clean/synthesized audio this
#   threshold flags nothing -- it won't make an ordinary transcript look
#   error-ridden just because it exists.
# - Real call recordings (background noise, overlapping speech, accents,
#   phone-line compression) will have a materially wider and lower
#   probability spread than that clean-speech baseline. 0.5 stays clear of
#   the normal confidence dip real audio causes even on words Whisper still
#   gets right, while still catching genuinely uncertain transcriptions --
#   words the model is truly unsure about tend to sit well below that,
#   often under 0.3-0.4.
# - No large real-world call-recording dataset has been run through this
#   yet [VERIFY / future tuning]. If it proves too aggressive or too lax in
#   practice, adjust here -- this constant is the single place the
#   threshold is defined; nothing else hardcodes 0.5 independently.


def _row_has_low_confidence_words(words, threshold=LOW_CONFIDENCE_THRESHOLD):
    """True if at least one word in `words` (a row's ``entry["words"]``,
    possibly []) has a numeric probability below `threshold` -- gates
    whether TranscriptWindow._rebuild_rows() needs to switch that row's text
    label into the RichText highlighting path at all. A non-numeric/missing
    probability on an individual word degrades to "not flagged" rather than
    raising, same defensive spirit as the rest of this file's JSON handling."""
    for w in words or []:
        probability = w.get("probability")
        if isinstance(probability, (int, float)) and probability < threshold:
            return True
    return False


def build_confidence_highlighted_html(words, tok, threshold=LOW_CONFIDENCE_THRESHOLD):
    """Builds the RichText HTML for a transcript row's text label once
    _row_has_low_confidence_words() has already said at least one word
    qualifies. Reconstructs the displayed text directly from `words` (each
    ``word["word"]`` token) rather than overlaying markup onto the row's
    separate `text` field -- faster-whisper's word tokens already carry
    their own natural spacing (leading-space-prefixed BPE tokens, confirmed
    against the installed faster-whisper's own restore_speech_timestamps()
    convention), so joining them back together reproduces `text` with no
    separate alignment step and no risk of a highlighted span landing on the
    wrong substring. Only the very first/last token's surrounding
    whitespace is trimmed (mirrors transcribe_with_speakers.py's own
    ``segment.text.strip()``); internal spacing between words is left
    exactly as faster-whisper produced it.

    Every token is html.escape()'d before being placed in markup -- this is
    Whisper-transcribed speech, free text that can incidentally contain
    "<...>"-shaped substrings (see the 2026-09-05 audit fix this file's
    text_lbl/summary_label already carry, and
    test_transcript_row_label_is_forced_to_plain_text_format_for_html_like_text).
    A low-confidence word is exactly the kind of token this feature exists
    to draw the eye to, so it must still render literally, never as
    interpreted markup -- escaping every token before wrapping it in this
    function's own fixed `<span style="background-color:...">` is exactly
    as safe as the old forced-PlainText guard, it just allows one
    additional, fully-controlled kind of markup instead of none.

    Trimming targets the first/last token that actually has content, not
    positional index 0/-1 -- a malformed word entry with an empty/missing
    "word" at either end (hand-edited JSON) must not leave a stray leading
    or trailing space on the next real token instead.

    Trojan-Source defense (QA, 2026-09-14): each token passes
    through transcript_export.strip_bidi_controls() before html.escape() --
    this function reconstructs its own string from per-word tokens rather
    than reusing a row's already-sanitized "text" field (see
    transcript_rows_from_json()'s docstring), so it needs its own,
    independent sanitization pass to stay covered."""
    tokens = [(w.get("word") or "", w.get("probability")) for w in words]
    tokens = [
        (transcript_export.strip_bidi_controls(text), probability)
        for text, probability in tokens
        if text
    ]
    if not tokens:
        return ""
    first_text, first_probability = tokens[0]
    tokens[0] = (first_text.lstrip(), first_probability)
    last_text, last_probability = tokens[-1]
    tokens[-1] = (last_text.rstrip(), last_probability)

    parts = []
    for text, probability in tokens:
        if not text:
            continue
        escaped = html.escape(text)
        if isinstance(probability, (int, float)) and probability < threshold:
            parts.append(f'<span style="background-color:{tok["warnBg"]};">{escaped}</span>')
        else:
            parts.append(escaped)
    return "".join(parts)


# ------------------------------------------------------------------ helpers

class ElidingLabel(QLabel):
    """QLabel that ellipsizes its text to fit the current width (middle by
    default -- long file/output paths) and always keeps the full string in
    a tooltip.

    Sizing (UX layout audit, 2026-11-03): sizeHint() is the *full* text's
    width, so a layout gives the label all of it whenever there is room,
    while minimumSizeHint() is just an ellipsis -- the label never forces
    its window wider (MainWindow's minimum width follows the content's
    real minimum now, so a plain QLabel holding a long filename or status
    message would otherwise drag that minimum up with it). setText()/text()
    are the full text too, so a plain QLabel can be swapped for this one
    without touching its callers; QLabel.text(label) is what is painted."""

    def __init__(self, parent=None, elide_mode=Qt.TextElideMode.ElideMiddle):
        super().__init__(parent)
        self._full_text = ""
        self._elide_mode = elide_mode

    def setFullText(self, text, tooltip=None):
        self._full_text = text or ""
        self.setToolTip(tooltip if tooltip is not None else self._full_text)
        self.setAccessibleName(self._full_text)
        self._reelide()
        self.updateGeometry()

    def setText(self, text):
        self.setFullText(text)

    def text(self):
        return self._full_text

    def _chrome_width(self):
        return self.width() - self.contentsRect().width()

    def sizeHint(self):
        hint = super().sizeHint()
        # Rounded up: QFontMetrics rounds to nearest, and on a scaled display
        # a label a fraction of a pixel too narrow elides or wraps its text.
        advance = math.ceil(QFontMetricsF(self.font()).horizontalAdvance(self._full_text))
        return QSize(self._chrome_width() + advance, hint.height())

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        return QSize(self._chrome_width() + self.fontMetrics().horizontalAdvance("…"), hint.height())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._reelide()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self._reelide()

    def _reelide(self):
        if not self._full_text:
            elided = ""
        else:
            elided = self.fontMetrics().elidedText(
                self._full_text, self._elide_mode, max(self.contentsRect().width(), 10))
        if QLabel.text(self) != elided:
            super().setText(elided)


class WrappingStatusLabel(ElidingLabel):
    """The TaskTab status line (UX review L5, 2026-11-25): word-wraps onto at
    most MAX_LINES lines instead of eliding, so a long translated message
    keeps its meaning -- middle elision turned the ru «Batch paused: ...
    isn't set up» into «определение гов…настроено», dropping the negation.

    Two lines (2 x 17 px at the 12.5 px status font) fit inside the 37 px
    action row the Start button already sets, so a message that wraps does
    not move anything; the third line is only reached near the window's
    minimum width (ru/de/fr), where it costs one line of page height --
    the page scrolls -- rather than a dropped word. Width behaviour is
    ElidingLabel's (sizeHint = full single-line text, minimum = an
    ellipsis), so the status line still never raises the window minimum.
    Text that does not fit in MAX_LINES even word-wrapped (a long exported
    filename is one unbreakable word) falls back to ElidingLabel's
    single-line middle elision; the tooltip/accessible name always hold the
    full text."""

    MAX_LINES = 3

    def __init__(self, parent=None):
        super().__init__(parent, elide_mode=Qt.TextElideMode.ElideMiddle)
        # The wrap is done here with explicit newlines; rich-text detection
        # would ignore them (and a status message is never markup).
        self.setTextFormat(Qt.TextFormat.PlainText)

    def wrapped_lines(self, width):
        """The full text broken into lines at `width` px, or None when it
        needs more than MAX_LINES or a single word is wider than `width`."""
        text = self._full_text
        layout = QTextLayout(text, self.font())
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapMode.WordWrap)
        layout.setTextOption(option)
        lines = []
        layout.beginLayout()
        try:
            while True:
                line = layout.createLine()
                if not line.isValid():
                    break
                line.setLineWidth(width)
                if line.naturalTextWidth() > width or len(lines) == self.MAX_LINES:
                    return None
                lines.append(text[line.textStart():line.textStart() + line.textLength()].rstrip(" "))
        finally:
            layout.endLayout()
        return lines

    def _reelide(self):
        width = max(self.contentsRect().width(), 10)
        lines = self.wrapped_lines(width) if self._full_text else None
        if lines is None:
            super()._reelide()
            return
        shown = "\n".join(lines)
        if QLabel.text(self) != shown:
            QLabel.setText(self, shown)


class Stepper(QWidget):
    """"−"/value/"+" stepper -- the Speakers row's count control. In Auto
    mode the whole control is dimmed (opacity 0.4, design spec "степпер
    приглушён") and the buttons become no-ops without touching the
    underlying int, so switching back to Exact/Range picks up where it left
    off rather than resetting."""

    valueChanged = Signal(int)

    def __init__(self, lo, hi, tok, parent=None):
        super().__init__(parent)
        self.lo, self.hi = lo, hi
        self._value = lo
        self._enabled = True
        self._display_override = None
        # Every text value_lbl can show, sized for up front so the control's
        # width never changes with its content: the numbers by default,
        # plus whatever an owner adds via set_reserved_texts() (SpeakersControl:
        # its translated "Auto" and the "N–N+2" range labels).
        self._reserved_texts = [str(v) for v in range(lo, hi + 1)]
        self._extra_reserved_texts = []

        from PySide6.QtWidgets import QGraphicsOpacityEffect
        self._opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity)
        self._opacity.setOpacity(1.0)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)

        self.dec_btn = FocusRingButton("−")
        self.dec_btn.setFixedSize(30, 28)
        self.dec_btn.clicked.connect(self._dec)
        layout.addWidget(self.dec_btn)

        self.value_lbl = QLabel(str(self._value))
        # setMinimumWidth, not setFixedWidth -- 44px comfortably fits this
        # control's numeric content (a 1-12 count, or a "N-N+2" range up to
        # "12-14"), but Auto mode shows a *translated word* here instead
        # (set_locked's display_text, e.g. self.tr("Auto")), and at least
        # one shipped locale's translation is long enough to matter:
        # German's "Automatisch" (11 chars) hard-clipped to a nonsense
        # center-aligned fragment ("tomatis") inside a fixed 44px box with
        # no word-wrap/eliding of its own (local-ai-app-ux-designer UX
        # audit, 2026-09-16, caught via a real German-locale screenshot of
        # this row). A minimum instead of a fixed width keeps the numeric
        # states at their original compact size while letting the label
        # grow for a longer Auto label -- same "wrap/grow instead of clip"
        # fix already applied to _param_row's captions in settings_tab.py
        # this same session.
        # ...and _fit_value_width() keeps that minimum >= the current text's
        # own width: an explicit minimum overrides QLabel's minimumSizeHint,
        # so a bare 44 let the layout squeeze "Automático"/"Automatisch" back
        # to 44px whenever the window sat at its minimum width (UX layout
        # audit, 2026-11-03).
        self.value_lbl.setMinimumWidth(44)
        self.value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vf = QFont()
        vf.setWeight(QFont.Weight.DemiBold)
        self.value_lbl.setFont(vf)
        layout.addWidget(self.value_lbl)

        self.inc_btn = FocusRingButton("+")
        self.inc_btn.setFixedSize(30, 28)
        self.inc_btn.clicked.connect(self._inc)
        layout.addWidget(self.inc_btn)

        self.apply_theme(tok)
        self._refresh()

    def value(self):
        return self._value

    def set_value(self, v, emit=False):
        v = max(self.lo, min(self.hi, v))
        changed = v != self._value
        self._value = v
        self._refresh()
        if changed and emit:
            self.valueChanged.emit(self._value)

    def _dec(self):
        if self._enabled:
            self.set_value(self._value - 1, emit=True)

    def _inc(self):
        if self._enabled:
            self.set_value(self._value + 1, emit=True)

    def set_locked(self, locked, display_text=None):
        self._enabled = not locked
        self._display_override = display_text
        self._opacity.setOpacity(0.4 if locked else 1.0)
        self._refresh()

    def _refresh(self):
        self.value_lbl.setText(self._display_override if self._display_override is not None else str(self._value))
        self._fit_value_width()
        at_lo = (not self._enabled) or self._value <= self.lo
        at_hi = (not self._enabled) or self._value >= self.hi
        self.dec_btn.setEnabled(not at_lo)
        self.inc_btn.setEnabled(not at_hi)
        cursor = Qt.CursorShape.ArrowCursor if not self._enabled else Qt.CursorShape.PointingHandCursor
        self.dec_btn.setCursor(Qt.CursorShape.ArrowCursor if at_lo else cursor)
        self.inc_btn.setCursor(Qt.CursorShape.ArrowCursor if at_hi else cursor)
        self._sync_a11y()

    def _sync_a11y(self):
        """The visible "−"/"+" glyphs say little to a screen reader: name the
        buttons by what they do and let the description carry the current
        value (what the label next to them shows)."""
        #: Screen-reader name of the "−" button of a numeric stepper (e.g. the speaker count).
        self.dec_btn.setAccessibleName(self.tr("Decrease"))
        #: Screen-reader name of the "+" button of a numeric stepper (e.g. the speaker count).
        self.inc_btn.setAccessibleName(self.tr("Increase"))
        value = self.value_lbl.text()
        self.dec_btn.setAccessibleDescription(value)
        self.inc_btn.setAccessibleDescription(value)

    def apply_theme(self, tok):
        btn_qss = f"""
            QPushButton {{
                background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; font-size: 14px;
            }}
            QPushButton:hover {{ background: {tok['btnHi']}; }}
            QPushButton:disabled {{ color: {tok['dis']}; background: {tok['btn']}; }}
        """
        self.dec_btn.setStyleSheet(btn_qss)
        self.inc_btn.setStyleSheet(btn_qss)
        self.value_lbl.setStyleSheet(f"color: {tok['fg']}; font-size: 13px;")
        self._fit_value_width()

    def set_reserved_texts(self, texts):
        """Extra strings value_lbl must always have room for (on top of the
        lo..hi numbers) -- replaces the previous set; call again after a
        language switch."""
        self._extra_reserved_texts = [t for t in texts if t]
        self._fit_value_width()

    def _fit_value_width(self):
        # The widest of every text this label can show, not just the current
        # one: a width that followed the text made the whole Speakers control
        # change width on each Auto/Exact/Range switch, and since it sits
        # right-aligned in its row, the segmented control beside it jumped
        # sideways (UX follow-up 2026-11-04). Still a *minimum*, and still
        # at least the current text's own sizeHint (see the comment on
        # setMinimumWidth in __init__): an explicit minimum overrides
        # QLabel's own, so the layout must never be allowed below it.
        # Reset first: QLabel's sizeHint() is clamped to the current explicit
        # minimum, so a wide Auto label would otherwise never shrink back.
        lbl = self.value_lbl
        lbl.setMinimumWidth(0)
        lbl.ensurePolished()
        fm = lbl.fontMetrics()
        m = lbl.contentsMargins()
        chrome = m.left() + m.right() + 2 * lbl.margin()
        # The rect-taking boundingRect() overload is the one QLabel's own
        # sizeHint() uses (whole pixels, rounded up); the plain one can come
        # out a pixel narrower for some glyphs ("Automático").
        box = QRect(0, 0, 4000, 200)
        widest = max((max(fm.boundingRect(box, int(Qt.AlignmentFlag.AlignLeft), t).width(), fm.horizontalAdvance(t))
                      for t in self._reserved_texts + self._extra_reserved_texts), default=0)
        lbl.setMinimumWidth(max(44, lbl.sizeHint().width(), widest + chrome))


class SpeakersControl(QWidget):
    """Auto/Exact/Range segmented control + one stepper -- design spec: Exact is
    a single number (1-12), Range derives "N-(N+2)" from that same number
    (no separate min/max steppers in the new design)."""

    changed = Signal()

    def __init__(self, tok, parent=None):
        super().__init__(parent)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)

        self.segment = SegmentedControl(
            [("auto", self.tr("Auto")), ("exact", self.tr("Exact")), ("range", self.tr("Range"))], tok)
        self.segment.currentChanged.connect(self._on_mode_changed)
        outer.addWidget(self.segment)

        self.stepper = Stepper(SPEAKERS_MIN, SPEAKERS_MAX, tok)
        self.stepper.valueChanged.connect(self._on_value_changed)
        outer.addWidget(self.stepper)

        self._mode = "auto"
        self._reserve_stepper_texts()
        self._apply_mode_visual()

    def _reserve_stepper_texts(self):
        # Same strings _apply_mode_visual() can put in the stepper -- the
        # stepper keeps one fixed width for all of them, so this control's
        # segment doesn't shift when the mode changes.
        self.stepper.set_reserved_texts(
            [self.tr("Auto")] + [f"{v}–{v + 2}" for v in range(SPEAKERS_MIN, SPEAKERS_MAX + 1)])

    def _on_mode_changed(self, key):
        self._mode = key
        self._apply_mode_visual()
        self.changed.emit()

    def _on_value_changed(self, _v):
        if self._mode == "range":
            self._apply_mode_visual()
        self.changed.emit()

    def _apply_mode_visual(self):
        if self._mode == "auto":
            self.stepper.set_locked(True, display_text=self.tr("Auto"))
        elif self._mode == "exact":
            self.stepper.set_locked(False)
        else:
            v = self.stepper.value()
            self.stepper.set_locked(False, display_text=f"{v}–{v + 2}")

    def mode(self):
        return self._mode

    def value(self):
        return self.stepper.value()

    def single_speaker(self):
        """Exact = 1: the engine gets `--speakers 1` and skips diarization
        (no pyannote, no HF_TOKEN needed, no speaker labels in the output).
        Range never qualifies: from this control it is always N..N+2."""
        return self._mode == "exact" and self.stepper.value() == 1

    def set_state(self, mode, value):
        self._mode = mode if mode in ("auto", "exact", "range") else "auto"
        self.segment.setCurrent(self._mode)
        self.stepper.set_value(max(SPEAKERS_MIN, min(SPEAKERS_MAX, value)))
        self._apply_mode_visual()

    def apply_theme(self, tok):
        self.segment.apply_theme(tok)
        self.stepper.apply_theme(tok)

    def retranslate_ui(self):
        for key, text in (("auto", self.tr("Auto")), ("exact", self.tr("Exact")), ("range", self.tr("Range"))):
            if key in self.segment._buttons:
                self.segment._buttons[key].setText(text)
        self._reserve_stepper_texts()
        self._apply_mode_visual()
        self.stepper._sync_a11y()


class DropZone(QFrame):
    """Audio file card: click-to-browse plus real Qt drag-and-drop.

    Phase A #6 (batch queue): `filesDropped` always carries a *list* of
    valid audio paths, even for a single file, rather than the old
    single-path `fileDropped` signal that only ever looked at `urls[0]` and
    silently discarded any further files dropped at once. There was exactly
    one listener (`TaskTab._on_file_chosen`, now `_on_files_chosen`) at the
    time of this change, so the old signal was renamed/replaced outright
    rather than kept alongside a second one."""

    filesDropped = Signal(list)
    browseRequested = Signal()
    # The clear (x) button -- TaskTab._on_clear_selection decides what a
    # clear actually resets; DropZone only shows the button and asks.
    clearRequested = Signal()

    def __init__(self, tok, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover = False
        self._drag_active = False
        self._error_timer = QTimer(self)
        self._error_timer.setSingleShot(True)
        self._error_timer.timeout.connect(self._clear_error)
        self._error_active = False
        self._file_path = None
        self._file_info = None  # _probe_audio_info() of _file_path
        self._file_sub = ""
        # Whether TaskTab currently allows clearing (False while a run or
        # Live recording is in progress). The button shows only when this
        # is True AND a file is displayed.
        self._clear_allowed = True
        # The displayed file is a raw Live WAV kept for a retry: the same
        # button then discards (deletes) it -- TaskTab.set_clear_discards().
        self._clear_discards = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 17, 20, 17)
        layout.setSpacing(16)

        self.icon = QLabel("♪")
        self.icon.setFixedSize(42, 42)
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.title_lbl = ElidingLabel()
        tf = QFont()
        tf.setPointSize(11)
        tf.setWeight(QFont.Weight.DemiBold)
        self.title_lbl.setFont(tf)
        self.title_lbl.setFullText(self.tr("Drag an audio or video file here"))
        self.sub_lbl = ElidingLabel()
        self.sub_lbl.setFullText(self.tr("wav, mp3, m4a, flac, mp4, mkv — or choose manually"))
        text_col.addWidget(self.title_lbl)
        text_col.addWidget(self.sub_lbl)
        layout.addLayout(text_col, 1)

        # Clear (x) and Browse share one tight group, so the x reads as part
        # of the controls rather than floating 16 px away. Created before
        # browse_btn: creation order is the tab order (x, then Browse),
        # matching the left-to-right visual order.
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.clear_btn = FocusRingButton("✕")
        self.clear_btn.setFixedSize(28, 28)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.clear_btn.clicked.connect(self.clearRequested.emit)
        self.clear_btn.setVisible(False)
        buttons.addWidget(self.clear_btn)

        self.browse_btn = FocusRingButton(self.tr("Browse…"))
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse_btn.clicked.connect(self.browseRequested.emit)
        buttons.addWidget(self.browse_btn)
        layout.addLayout(buttons)
        self._retranslate_clear_btn()

        self.apply_theme(tok)

    def set_file(self, path):
        self._file_path = path
        self._file_info = _probe_audio_info(path)
        self._file_sub = _format_audio_sub(path, self._file_info)
        self._apply_style()
        self._sync_clear_btn()

    def clear_file(self):
        """Back to the empty "Drag an audio or video file here" state."""
        self._file_path = None
        self._file_info = None
        self._file_sub = ""
        self._apply_style()
        self._sync_clear_btn()

    def set_clear_allowed(self, allowed):
        self._clear_allowed = bool(allowed)
        self._sync_clear_btn()

    def _sync_clear_btn(self):
        visible = bool(self._file_path) and self._clear_allowed
        if not visible and self.clear_btn.hasFocus():
            # Hiding the focused button would drop keyboard focus on the
            # floor; keep it in the drop zone instead.
            self.browse_btn.setFocus(Qt.FocusReason.OtherFocusReason)
        self.clear_btn.setVisible(visible)

    def set_clear_discards(self, discards):
        discards = bool(discards)
        if discards != self._clear_discards:
            self._clear_discards = discards
            self._retranslate_clear_btn()

    def _retranslate_clear_btn(self):
        if self._clear_discards:
            text = self.tr("Discard live recording")
        else:
            text = self.tr("Clear selection")
        self.clear_btn.setToolTip(text)
        # The visible "✕" glyph means nothing to a screen reader.
        self.clear_btn.setAccessibleName(text)

    def enterEvent(self, e):
        self._hover = True
        self._apply_style()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self._apply_style()
        super().leaveEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._drag_active = True
            self._apply_style()

    def dragLeaveEvent(self, e):
        self._drag_active = False
        self._apply_style()

    def dropEvent(self, e):
        """Iterates every dropped URL (not just `urls[0]`, the pre-Phase-A#6
        behavior that silently discarded any further files) and splits them
        into valid/invalid by extension. Valid files (if any) are emitted
        together as one `filesDropped` list -- a drop of N files means one
        signal, not N -- so TaskTab can decide in one place how to fold them
        into "current file" + "queue". If one or more files were rejected,
        the existing single-invalid-file error flash still fires (same
        `_show_error()`/timer as before) without blocking the valid files
        from being added; only an all-invalid drop looks the same as
        before (error flash, no signal emitted)."""
        self._drag_active = False
        urls = e.mimeData().urls()
        if not urls:
            self._apply_style()
            return
        valid_paths = []
        any_invalid = False
        for url in urls:
            path = url.toLocalFile()
            ext = os.path.splitext(path)[1].lower()
            # isfile(): a *directory* named e.g. "x.mp4" (or a dangling path)
            # has a valid-looking extension but is not a media file -- reject
            # it here with the same invalid-drop flash instead of letting it
            # reach the engine's "This path is a folder" error.
            if path and ext in MEDIA_EXTENSIONS and os.path.isfile(path):
                valid_paths.append(path)
            else:
                any_invalid = True
        if valid_paths:
            self.filesDropped.emit(valid_paths)
        if any_invalid:
            self._show_error()
        self._apply_style()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.browseRequested.emit()
        super().mousePressEvent(e)

    def _show_error(self):
        self._error_active = True
        self._apply_style()
        self._error_timer.start(2200)

    def _clear_error(self):
        self._error_active = False
        self._apply_style()

    def retranslate_ui(self):
        self.browse_btn.setText(self.tr("Browse…"))
        self._retranslate_clear_btn()
        if self._file_path:
            # "mono"/"stereo" and the kHz decimal follow the UI language.
            self._file_sub = _format_audio_sub(self._file_path, self._file_info)
        self._apply_style()  # re-sets title + sub for the current state (idle/file/error)

    def apply_theme(self, tok):
        self._tok = tok
        grad_a, grad_b = tok["file_icon_grad"]
        self.icon.setStyleSheet(
            f"background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {grad_a}, stop:1 {grad_b}); "
            f"border-radius: 8px; color: #ffffff; font-size: 18px;"
        )
        self.browse_btn.setStyleSheet(
            f"QPushButton {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']}; "
            f"border-radius: 6px; padding: 6px 16px; font-size: 12.5px; }}"
            f"QPushButton:hover {{ background: {tok['btnHi']}; }}"
        )
        # Quiet "✕" at rest (fg2: 6.5:1 dark, 6.1:1 light on the card); on
        # hover the theme-fixed close-hover look (white on `stop`, ~5.6:1).
        # A red glyph on a faint red tint, like the queue rows' "Remove from
        # queue" button, is only ~2.5:1 on the dark card. The transparent
        # 1 px border reserves room for the focus ring: a QSS-styled
        # QPushButton loses Qt's native focus rectangle.
        self.clear_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {tok['fg2']}; border: 1px solid transparent; "
            f"border-radius: 6px; font-size: 13px; padding: 0; }}"
            f"QPushButton:hover {{ background: {tok['stop']}; color: #ffffff; }}"
            f"QPushButton:pressed {{ background: {tok['stop_active']}; color: #ffffff; }}"
            f"QPushButton:focus {{ border: 1px solid {tok['acc']}; }}"
        )
        self._apply_style()

    def _apply_style(self):
        tok = self._tok
        if self._error_active:
            # Short, translatable sentence in the (red) title line; the
            # full list of accepted extensions goes on the sub line as a
            # language-neutral string (SUPPORTED_FORMATS_TEXT, ~65 chars at
            # 12 px -- fits at the 700 px window minimum), instead of one
            # ~90-char sentence that middle-ellipsised its own format list
            # away in the single-line ElidingLabel.
            border, bg = tok["stop"], th.rgba(tok["stop"], 0.08)
            self.title_lbl.setFullText(self.tr("Unsupported format — audio or video only"))
            self.sub_lbl.setFullText(SUPPORTED_FORMATS_TEXT)
            # Pure-Latin text has LTR content direction even in the ar (RTL)
            # UI and would hug the left edge under a right-aligned title;
            # align it to the leading edge explicitly.
            self.sub_lbl.setAlignment(
                (Qt.AlignmentFlag.AlignRight if self.isRightToLeft() else Qt.AlignmentFlag.AlignLeft)
                | Qt.AlignmentFlag.AlignVCenter)
            self.title_lbl.setStyleSheet(f"color: {tok['stop']}; border: none; background: transparent;")
        else:
            border = tok["acc"] if self._drag_active else tok["line"]
            bg = tok["cardHover"] if (self._hover or self._drag_active) else tok["card"]
            # Restore BOTH lines when the error flash ends -- with a file
            # already loaded the title used to keep showing the error text
            # (only the no-file branch reset it), and the sub line now also
            # changes during the flash.
            self.sub_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            if self._file_path:
                self.title_lbl.setFullText(os.path.basename(self._file_path), tooltip=self._file_path)
                self.sub_lbl.setFullText(self._file_sub)
            else:
                self.title_lbl.setFullText(self.tr("Drag an audio or video file here"))
                self.sub_lbl.setFullText(self.tr("wav, mp3, m4a, flac, mp4, mkv — or choose manually"))
            self.title_lbl.setStyleSheet(f"color: {tok['fg']}; border: none; background: transparent;")
        self.sub_lbl.setStyleSheet(f"color: {tok['fg2']}; font-size: 12px; border: none; background: transparent;")
        width = "2px" if self._drag_active else "1px"
        self.setStyleSheet(
            f"DropZone {{ border: {width} solid {border}; border-radius: 8px; background-color: {bg}; }}"
        )


def _summary_html(markdown, metrics):
    """HTML of a summary's Markdown for a rich-text QLabel, safe for untrusted
    model output: raw HTML stays literal text, links and images become
    "text (address)", so nothing is loaded or clickable. QLabel's own
    MarkdownText format can't be used: it renders inline HTML and opens image
    paths, including UNC ones."""
    source = re.sub(r"(?<=\S)[ \t]+\n", "\n", re.sub(r"\r\n?", "\n", markdown))
    source = _guard_literals(source)
    # "[Name]: word" is a link definition, which Qt hides, and a backslash at a
    # line end is a hard break: a guard character, removed at the end, breaks up both.
    source = source.replace("]:", f"]{_MD_GUARD}:").replace("\\\n", f"\\{_MD_GUARD}\n")
    # The leading newline stops Qt from dropping a "---" block at the start as
    # YAML front matter.
    source = "\n" + source
    features = (QTextDocument.MarkdownFeature.MarkdownDialectGitHub
                | QTextDocument.MarkdownFeature.MarkdownNoHTML)
    doc = QTextDocument()
    doc.setMarkdown(source, features)
    _restore_line_breaks(doc, source, features)

    active, items = [], []
    block = doc.begin()
    while block.isValid():
        text_list = block.textList()
        if text_list is not None:
            marker = _TASK_MARKERS.get(block.blockFormat().marker()) or text_list.itemText(block)
            # itemText() gives "." for every bullet style.
            items.append((block, text_list, "•" if marker == "." else marker, text_list.format().indent()))
        it = block.begin()
        while not it.atEnd():
            fragment = it.fragment()
            fmt = fragment.charFormat()
            if fmt.isAnchor() or fmt.isImageFormat():
                active.append((fragment.position(), fragment.length(), fragment.text(), fmt))
            it += 1
        block = block.next()

    # List markers become text: Qt leaves them out of copied text otherwise.
    for block, text_list, marker, level in items:
        text_list.remove(block)
        cursor = QTextCursor(block)
        block_format = cursor.blockFormat()
        block_format.clearProperty(QTextFormat.Property.BlockMarker)
        block_format.setIndent(level)
        block_format.setTextIndent(-metrics.horizontalAdvance(marker + " "))
        cursor.setBlockFormat(block_format)
    edits = [(position, length, _inert_text(text, fmt)) for position, length, text, fmt in active]
    edits += [(block.position(), 0, marker + " ") for block, _list, marker, _level in items]
    # Back to front, so earlier positions stay valid; at one position the
    # marker (length 0) goes in last and ends up first.
    for position, length, text in sorted(edits, reverse=True):
        cursor = QTextCursor(doc)
        cursor.setPosition(position)
        cursor.setPosition(position + length, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertText(text, QTextCharFormat())

    # Images are text by now. toHtml() takes any U+FFFC left for an object and
    # drops the text around it.
    cursor = doc.find("\ufffc")
    while not cursor.isNull():
        cursor.removeSelectedText()
        cursor = doc.find("\ufffc", cursor)

    # The body style carries this document's font, which would override the
    # label's. Bidi controls are stripped last: "&#x202E;" decodes to one.
    result = re.sub(r"<body[^>]*>", "<body>", doc.toHtml(), count=1)
    result = result.replace(_MD_GUARD, "").replace(_MD_STAR, "*").replace(_MD_BACKSLASH, "\\")
    return transcript_export.strip_bidi_controls(result)


# Not U+FDD0/U+FDD1: QTextDocument uses those as frame boundaries.
_MD_GUARD = "\ufdef"
# Stand-ins for a literal * and \ that Markdown would take for markup.
_MD_STAR = "\ufdee"
_MD_BACKSLASH = "\ufded"
_MD_LITERAL_STARS_RE = re.compile(
    r"(?<=[{0}])\*+(?=[{0}])|(?<=[)\]])\*(?=[{0}])".format(
        transcript_export.MD_WORD_CHARS + _MD_GUARD + _MD_BACKSLASH))
_WINDOWS_PATH_RE = re.compile(transcript_export.WINDOWS_PATH_PATTERN)


def _guard_literals(source):
    """Keeps Markdown from eating the * in 2*3*4 and the \\ in C:\\_build.
    Code spans need no exception: the stand-ins are turned back everywhere."""
    def guard_path(m):
        path = m[0]
        if re.match(r"\\\\[^\\]", path):
            path = _MD_BACKSLASH * 2 + path[2:]
        # "\\" is an escaped backslash; the guard keeps a _ after it literal.
        return re.sub(r"(\\\\)|\\", lambda b: b[1] + _MD_GUARD if b[1] else _MD_BACKSLASH, path)

    # Stand-ins already in the model's text would turn into * and \.
    source = source.replace(_MD_STAR, "").replace(_MD_BACKSLASH, "")
    source = _WINDOWS_PATH_RE.sub(guard_path, source)
    return _MD_LITERAL_STARS_RE.sub(lambda m: _MD_STAR * len(m[0]), source)


# md4c's MD_FLAG_HARD_SOFT_BREAKS; Qt passes it through but has no name for it.
_MD_HARD_BREAKS = QTextDocument.MarkdownFeature(0x8000)


def _restore_line_breaks(doc, source, features):
    """Turns the spaces Qt put in place of the source's line breaks into
    U+2028. Hard breaks in `doc` itself would split a list item into several.
    Both parses give the same positions: a break is one character in either."""
    broken = QTextDocument()
    broken.setMarkdown(source, features | _MD_HARD_BREAKS)
    block = broken.begin().next()
    while block.isValid():
        position = block.position() - 1
        if doc.characterAt(position) == " ":
            cursor = QTextCursor(doc)
            cursor.setPosition(position)
            cursor.setPosition(position + 1, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertText("\u2028", cursor.charFormat())
        block = block.next()


_TASK_MARKERS = {
    QTextBlockFormat.MarkerType.Unchecked: "☐",
    QTextBlockFormat.MarkerType.Checked: "☑",
}


def _inert_text(text, fmt):
    """Plain-text stand-in for a link or image fragment that keeps its address visible."""
    if fmt.isImageFormat():
        address = fmt.toImageFormat().name()
        text = fmt.property(QTextFormat.Property.ImageAltText) or ""
    else:
        address = fmt.anchorHref()
    if not text:
        return address
    # Bare addresses are autolinked with a scheme Qt adds itself.
    return text if address in (text, "http://" + text, "mailto:" + text) else f"{text} ({address})"


def _show_summary_markdown(label, markdown):
    label.ensurePolished()
    # setTextFormat() re-renders the current text in the new format: clear it
    # first, or an error text quoting a file name would be parsed as HTML.
    label.clear()
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setText(_summary_html(markdown, label.fontMetrics()))


def _show_summary_notice(label, text):
    label.clear()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(text)


class TranscriptWindow(QWidget):
    """Non-modal window showing the full speaker-labelled transcript with
    free-text search and a speaker filter -- opened via the Result card's
    "Open transcript" button (replacing the old Transcript/Log toggle,
    task_tab.py's TaskTab._build_ui) once a job finishes.

    Non-modal (`.show()`, not `.exec()` via `_ScrollableModalDialog`,
    main.py): unlike Settings, a user plausibly wants to keep
    this window open -- scrolling and searching a long transcript -- while
    still watching the main tab (progress of a later run, Open folder,
    etc.); a modal `exec()` would block exactly that.

    One persistent instance per TaskTab (`TaskTab._transcript_window`),
    reused across opens via `load_rows()` rather than rebuilt from scratch
    each time -- closing the window (native X) just hides it (QWidget's
    default closeEvent, no WA_DeleteOnClose), so reopening is instant and
    doesn't re-run `load_transcript_rows()`.

    Row look (time + speaker badge + text) is copied verbatim from the old
    TaskTab._render_transcript() rather than inventing a new one, so a row
    here reads identically to how it used to read inline in the Result
    panel. Filtering (search text / speaker chip) only toggles
    `setVisible()` on already-built row widgets -- no rebuild-on-keystroke
    -- so typing in the search box stays cheap even for a long transcript.
    Row widgets themselves are only rebuilt on new data (`load_rows`) or a
    theme change (`apply_theme`), the same infrequent-rebuild contract
    `_update_chips`/the old `_render_transcript` already followed (see
    tests/test_theme_toggle_spam.py's regression guard for why that
    distinction matters -- a rebuild-per-keystroke pattern here would be
    the same class of bug that test exists to catch)."""

    def __init__(self, mono_font, dark, parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.resize(560, 640)
        self._mono_font = mono_font
        self.dark = dark
        # Output file name shown in the title (load_rows()); kept so
        # retranslate_ui() can rebuild the title in the new language.
        self._title_hint = None
        self._rows = []
        self._row_entries = []  # (row_widget, speaker_key, text_lower)
        self._speaker_key = "all"
        self._speaker_buttons = {}  # key -> QPushButton

        # Summary state -- set by TaskTab via set_summary() whenever the
        # summarization stage (see summarize.py/workers.SummarizeWorker)
        # changes state, not owned/computed by this window itself. "enabled"
        # is whether this *run* had "Generate summary" on at all (gates
        # whether the Summary segment button is clickable); "state" covers
        # every other case a click while enabled can land on -- each maps to
        # its own placeholder text in _render_summary() rather than ever
        # showing a blank pane.
        self._summary_enabled = False
        self._summary_state = "idle"  # "idle" | "running" | "ready" | "error" | "cancelled"
        self._summary_text = ""
        self._summary_error = ""
        self._summary_percent = 0.0

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(10)

        # Labels (like every other static text here) are set in
        # _apply_static_texts(), the single place retranslate_ui() re-runs.
        self.view_seg = SegmentedControl(
            [("transcript", ""), ("summary", "")], th.tokens(dark),
        )
        self.view_seg.currentChanged.connect(self._on_view_changed)
        self.view_seg.setKeyEnabled("summary", False)
        outer.addWidget(self.view_seg)

        self.view_stack = QStackedWidget()
        outer.addWidget(self.view_stack, 1)

        # ---- Transcript page (search + speaker filter + row list) --------
        self.transcript_page = QWidget()
        tp_lay = QVBoxLayout(self.transcript_page)
        tp_lay.setContentsMargins(0, 0, 0, 0)
        tp_lay.setSpacing(10)

        self.search_edit = QLineEdit()
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._apply_filter)
        tp_lay.addWidget(self.search_edit)

        self.speaker_wrap = QWidget()
        self.speaker_flow = FlowLayout(self.speaker_wrap, needAni=False)
        self.speaker_flow.setContentsMargins(0, 0, 0, 0)
        self.speaker_flow.setHorizontalSpacing(6)
        self.speaker_flow.setVerticalSpacing(6)
        tp_lay.addWidget(self.speaker_wrap)

        self.count_label = QLabel("")
        tp_lay.addWidget(self.count_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.body = QWidget()
        self.body_lay = QVBoxLayout(self.body)
        self.body_lay.setContentsMargins(0, 0, 6, 0)
        self.body_lay.setSpacing(9)
        self.body_lay.addStretch(1)
        self.scroll.setWidget(self.body)
        tp_lay.addWidget(self.scroll, 1)

        self.empty_msg = QLabel("")
        self.empty_msg.setWordWrap(True)
        self.empty_msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tp_lay.addWidget(self.empty_msg)

        self.no_match_msg = QLabel("")
        self.no_match_msg.setWordWrap(True)
        self.no_match_msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tp_lay.addWidget(self.no_match_msg)

        self.view_stack.addWidget(self.transcript_page)

        # ---- Summary page --------------------------------------------------
        # Kept deliberately simple (one scrollable, selectable label) rather
        # than a QTextEdit + toolbar: summary text is short (a few paragraphs
        # at most, see SummaryModelSpec.max_tokens_final) compared to a full
        # transcript, and QLabel's TextSelectableByMouse already covers
        # "copy the summary out" without extra chrome.
        self.summary_page = QWidget()
        sp_lay = QVBoxLayout(self.summary_page)
        sp_lay.setContentsMargins(0, 0, 0, 0)
        self.summary_scroll = QScrollArea()
        self.summary_scroll.setWidgetResizable(True)
        self.summary_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.summary_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        # Model output over an untrusted recording: never AutoText, which
        # would render any HTML in it. _show_summary_markdown() is the only
        # place that switches this label to rich text.
        self.summary_label.setTextFormat(Qt.TextFormat.PlainText)
        summary_body = QWidget()
        summary_body_lay = QVBoxLayout(summary_body)
        summary_body_lay.setContentsMargins(2, 2, 8, 2)
        summary_body_lay.addWidget(self.summary_label)
        summary_body_lay.addStretch(1)
        self.summary_scroll.setWidget(summary_body)
        sp_lay.addWidget(self.summary_scroll)
        self.view_stack.addWidget(self.summary_page)

        self.view_stack.setCurrentWidget(self.transcript_page)

        self._apply_static_texts()
        self.apply_theme(dark)
        self._sync_accessibility()

    # -------------------------------------------------------------- i18n

    def _apply_static_texts(self):
        """Every fixed (state-independent) text of this window, from
        self.tr(); shared by __init__ and retranslate_ui() so each literal
        lives in one place."""
        self._apply_window_title()
        # SegmentedControl has no relabel API; writing the button text
        # directly is the same approach SpeakersControl/LiveTranscriptionWindow
        # .retranslate_ui() already use.
        for key, text in (("transcript", self.tr("Transcript")), ("summary", self.tr("Summary"))):
            self.view_seg._buttons[key].setText(text)
        self.search_edit.setPlaceholderText(self.tr("Search transcript…"))
        #: Shown instead of the transcript when it could not be loaded.
        #: "_result.json" and ".srt" are file names/extensions, keep them as is.
        self.empty_msg.setText(self.tr(
            "Transcript not available — couldn't find or read the transcript "
            "output files (_result.json or .srt). Check the Log panel for details."))
        self.no_match_msg.setText(self.tr("No lines match your search."))
        all_btn = self._speaker_buttons.get("all")
        if all_btn is not None:
            all_btn.setText(self._all_chip_label())

    def _apply_window_title(self):
        if self._title_hint:
            #: Window title. {title_hint} is the transcript's output file name
            #: (e.g. "meeting_transcript_speakers.txt"); keep it verbatim.
            title = self.tr("Scribby — Transcript — {title_hint}").format(title_hint=self._title_hint)
        else:
            title = self.tr("Scribby — Transcript")
        self.setWindowTitle(title)

    def _all_chip_label(self):
        #: Speaker filter chip that shows the lines of every speaker (the other
        #: chips are the speaker codes S1, S2, ...).
        return self.tr("All")

    def retranslate_ui(self):
        """Same role as LiveTranscriptionWindow.retranslate_ui(): this window
        is built once and reused (TaskTab._transcript_window), so a language
        switch must re-run its tr() calls. State-dependent texts (line
        counter, summary pane) are re-rendered for the state the window is in
        right now; nothing is reset or rebuilt -- the rows, search text,
        speaker filter and visible page stay as they are (row widgets carry
        no translatable text: time codes, S1/? badges, transcript content)."""
        self._apply_static_texts()
        self._apply_filter()
        self._render_summary()
        self._sync_accessibility()

    def _sync_accessibility(self):
        """Names for the stock widgets that have no text of their own, from
        the segmented control's labels / the search placeholder -- re-run by
        retranslate_ui() after those texts change."""
        self.search_edit.setAccessibleName(self.search_edit.placeholderText())
        self.scroll.setAccessibleName(self.view_seg._buttons["transcript"].text())
        self.summary_scroll.setAccessibleName(self.view_seg._buttons["summary"].text())

    # -------------------------------------------------------------- data

    def load_rows(self, rows, title_hint=None):
        self._title_hint = title_hint
        self._apply_window_title()
        self._rows = rows or []
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self._speaker_key = "all"
        self._rebuild_speaker_chips()
        self._rebuild_rows()
        # New data means a new run -- always land back on the Transcript
        # view rather than possibly reopening on a stale Summary view left
        # over from a previous run.
        self.view_seg.setCurrent("transcript")
        self.view_stack.setCurrentWidget(self.transcript_page)

    # -------------------------------------------------------------- summary

    def set_summary(self, enabled, state, text="", error=""):
        """Called by TaskTab whenever the summarization stage's state
        changes (run started with/without it enabled, progress, done,
        failed, cancelled) -- this window never computes or fetches summary
        state itself. `enabled=False` means this run never had "Generate
        summary" on at all; the Summary segment button is disabled in that
        case (nothing will ever appear there for this run). Any other state
        keeps the button clickable and shows an explanatory placeholder
        instead of a blank pane -- see _render_summary()."""
        self._summary_enabled = enabled
        self._summary_state = state
        self._summary_text = text or ""
        self._summary_error = error or ""
        self.view_seg.setKeyEnabled("summary", enabled)
        if not enabled and self.view_seg.currentKey() == "summary":
            self.view_seg.setCurrent("transcript")
            self.view_stack.setCurrentWidget(self.transcript_page)
        self._render_summary()

    def set_summary_progress(self, percent):
        self._summary_percent = percent
        if self._summary_state == "running":
            self._render_summary()

    def _on_view_changed(self, key):
        page = {"transcript": self.transcript_page, "summary": self.summary_page}[key]
        self.view_stack.setCurrentWidget(page)

    def _render_summary(self):
        if not self._summary_enabled:
            # The switch's name is looked up in SettingsTab's own context, so
            # the quoted name is always exactly the label the user sees in
            # Settings (a separate TranscriptWindow copy of it could drift).
            setting = QCoreApplication.translate("SettingsTab", "Generate summary")
            #: {setting} is the name of the "Generate summary" switch in
            #: Settings, inserted already translated; keep the quotes around
            #: it (use your language's quotation marks).
            text = self.tr(
                "Summary wasn't enabled for this run. Turn on \"{setting}\" "
                "in Settings, then run the transcription again.").format(setting=setting)
        elif self._summary_state == "running":
            #: {percent} is a whole number 0-100 (Latin digits). The "%" sign is
            #: part of this text: place and space it as your language writes
            #: percentages.
            text = self.tr(
                "Generating summary… {percent}%\n\nThis can take a while the first "
                "time (downloading and loading the model)."
            ).format(percent=i18n.format_decimal(int(round(self._summary_percent))))
        elif self._summary_state == "ready" and self._summary_text:
            _show_summary_markdown(self.summary_label, self._summary_text)
            return
        elif self._summary_state == "ready":
            text = self.tr("(empty summary)")
        elif self._summary_state == "error":
            #: {error} is the reason, already translated (an error text from
            #: the system or a library inside it stays English); keep it as is.
            text = self.tr("Summary failed: {error}").format(
                error=summary_errors.summary_error_text(self._summary_error))
        elif self._summary_state == "cancelled":
            text = self.tr("Summary generation was cancelled.")
        else:  # "idle" -- enabled for this run but not started yet
            text = self.tr("The summary will be generated after transcription finishes.")
        _show_summary_notice(self.summary_label, text)

    def _distinct_speaker_keys(self):
        seen = []
        has_none = False
        for row in self._rows:
            if row.get("labelled", True) is False:
                continue  # no badge, so no filter chip either
            idx = row.get("speaker_idx")
            if idx is None:
                has_none = True
            elif idx not in seen:
                seen.append(idx)
        seen.sort()
        keys = [("all", self._all_chip_label())]
        keys += [(str(idx), f"S{idx + 1}") for idx in seen]
        if has_none:
            keys.append(("none", "?"))
        return keys

    def _rebuild_speaker_chips(self):
        while self.speaker_flow.count():
            w = self.speaker_flow.takeAt(0)
            if w:
                w.deleteLater()
        self._speaker_buttons = {}
        for key, label in self._distinct_speaker_keys():
            btn = FocusRingButton(label)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setCheckable(True)
            btn.clicked.connect(lambda _checked=False, k=key: self._on_speaker_clicked(k))
            self.speaker_flow.addWidget(btn)
            self._speaker_buttons[key] = btn
        # Single-speaker (or no-speaker) transcripts don't need a filter row
        # at all -- "All" plus exactly one real choice can't narrow anything.
        self.speaker_wrap.setVisible(len(self._speaker_buttons) > 2)
        self._style_speaker_chips()

    def _on_speaker_clicked(self, key):
        self._speaker_key = key
        self._style_speaker_chips()
        self._apply_filter()

    def _rebuild_rows(self):
        while self.body_lay.count() > 1:  # keep the trailing stretch
            item = self.body_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._row_entries = []
        tok = th.tokens(self.dark)
        for row in self._rows:
            r = QWidget()
            rl = QHBoxLayout(r)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(11)

            t_lbl = QLabel(row["time"])
            t_lbl.setFont(self._mono_font)
            t_lbl.setStyleSheet(f"color: {tok['fg2']}; font-size: 10.5px;")
            t_lbl.setFixedWidth(56)
            rl.addWidget(t_lbl, 0, Qt.AlignmentFlag.AlignTop)

            idx = row.get("speaker_idx")
            # A single-speaker transcript (row "labelled" False, see
            # transcript_rows_from_json) gets no badge at all -- not the
            # "?" an unattributed row in a multi-speaker transcript gets.
            if row.get("labelled", True) is not False:
                if idx is None:
                    badge_fg, badge_bg, badge_text = tok["fg4"], tok["seg"], "?"
                else:
                    badge_fg, badge_bg = th.speaker_badge_colors(idx, self.dark)
                    badge_text = f"S{idx + 1}"
                badge = QLabel(badge_text)
                badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                badge.setStyleSheet(
                    f"color: {badge_fg}; background: {badge_bg}; border-radius: 4px; "
                    f"padding: 1px 7px; font-size: 11px; font-weight: 600;"
                )
                rl.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

            text_lbl = QLabel()
            words = row.get("words") or []
            if _row_has_low_confidence_words(words):
                # Phase C #1: at least one word is below
                # LOW_CONFIDENCE_THRESHOLD -- switch this row (only this
                # row, not every row) into RichText mode with fully escaped,
                # self-built markup (see build_confidence_highlighted_html's
                # docstring for why this is not a reopening of the
                # 2026-09-05 auto-text-interpretation hole below).
                text_lbl.setTextFormat(Qt.TextFormat.RichText)
                text_lbl.setText(build_confidence_highlighted_html(words, tok))
            else:
                # Same fix as summary_label above (2026-09-05 audit, found as
                # a drive-by while auditing the new summarization feature's
                # output rendering): this is Whisper-transcribed speech, also
                # free text that can incidentally contain "<...>"-shaped
                # substrings (code generics, HTML/XML discussed verbally) --
                # force PlainText so QLabel's default Qt.AutoText
                # auto-detection never reinterprets it as markup. Also the
                # path every row with no word-level data (older transcripts,
                # SRT fallback) takes -- renders exactly as it did before
                # Phase C #1 existed.
                text_lbl.setTextFormat(Qt.TextFormat.PlainText)
                text_lbl.setText(row["text"])
            text_lbl.setWordWrap(True)
            text_lbl.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px;")
            rl.addWidget(text_lbl, 1)

            self.body_lay.insertWidget(self.body_lay.count() - 1, r)
            speaker_key = "none" if idx is None else str(idx)
            self._row_entries.append((r, speaker_key, row["text"].lower()))
        self._apply_filter()

    def _apply_filter(self):
        query = self.search_edit.text().strip().lower()
        visible_count = 0
        for widget, speaker_key, text_lower in self._row_entries:
            match_speaker = self._speaker_key == "all" or speaker_key == self._speaker_key
            match_text = (not query) or (query in text_lower)
            visible = match_speaker and match_text
            widget.setVisible(visible)
            if visible:
                visible_count += 1
        total = len(self._row_entries)
        has_rows = total > 0
        self.scroll.setVisible(has_rows and visible_count > 0)
        self.empty_msg.setVisible(not has_rows)
        self.no_match_msg.setVisible(has_rows and visible_count == 0)
        self.count_label.setVisible(has_rows)
        if has_rows:
            #: Line counter above the transcript. %n is the TOTAL number of
            #: lines and picks the plural form (e.g. ru "из %n строки/строк");
            #: {shown} is how many of them match the current search/speaker
            #: filter (0 to %n).
            self.count_label.setText(
                self.tr("Showing {shown} of %n line(s)", "", total).format(shown=visible_count))

    # -------------------------------------------------------------- theme

    def _style_speaker_chips(self):
        tok = th.tokens(self.dark)
        for key, btn in self._speaker_buttons.items():
            on = key == self._speaker_key
            btn.setChecked(on)
            bg = th.ACC_SOLID if on else tok["seg"]
            fg = "#ffffff" if on else tok["fg3"]
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: none; border-radius: 999px; padding: 4px 12px;
                    font-size: 11.5px; font-weight: 600; background: {bg}; color: {fg};
                }}
            """)

    def apply_theme(self, dark):
        self.dark = dark
        tok = th.tokens(dark)
        # Same WA_StyledBackground fix as TaskTab.apply_theme -- this is
        # also a plain QWidget acting as a real top-level window, so it
        # needs the attribute explicitly too, for the same reason (see that
        # method's comment for the full explanation).
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"background-color: {tok['bg']}; color: {tok['fg']};")
        self.search_edit.setStyleSheet(f"""
            QLineEdit {{
                background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; padding: 7px 10px; font-size: 12.5px;
            }}
            QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}
        """)
        self.count_label.setStyleSheet(f"color: {tok['fg2']}; font-size: 11px; border: none; background: transparent;")
        self.scroll.setStyleSheet("background: transparent; border: none;")
        self.body.setStyleSheet("background: transparent;")
        for msg in (self.empty_msg, self.no_match_msg):
            msg.setStyleSheet(f"color: {tok['fg2']}; font-size: 11.5px; border: none; background: transparent;")
        self._style_speaker_chips()
        self._rebuild_rows()

        self.view_seg.apply_theme(tok)
        self.summary_scroll.setStyleSheet("background: transparent; border: none;")
        self.summary_label.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")


class LiveTranscriptionWindow(QWidget):
    """Non-modal window for C6 Phase 1's live microphone transcription --
    product feedback (2026-09-23) moved this out of an inline File/Live mode
    switch in the main tab into its own window, opened via the header's
    Live button (TaskTab._on_open_live_window). Owns the LivePanel widget
    (Start/Stop + the growing live QTextEdit) that used to be constructed
    directly under TaskTab, plus free-text highlight search over it and an
    on-demand "Generate summary" of everything transcribed so far.

    Non-modal (`.show()`, not `.exec()` via `_ScrollableModalDialog`), same
    reasoning as TranscriptWindow's own docstring: a user plausibly wants to
    keep watching the transcript grow -- and use Settings/the main tab --
    while this window stays open; a modal `exec()` would block exactly that.

    One persistent instance per TaskTab (`TaskTab._live_window`), built
    lazily on first open and reused via show()/raise_()/activateWindow()
    rather than rebuilt from scratch each time -- same contract as
    `TaskTab._transcript_window`/`_open_transcript_window`.

    This window never owns a SummarizeWorker itself -- same split as
    TranscriptWindow, which never owns TaskTab._summarize_worker either. It
    only emits `summaryRequested` on the button click and renders whatever
    state TaskTab drives back in via `set_summary()`
    (TaskTab._on_live_summary_requested owns the actual worker)."""

    startRequested = Signal()
    stopRequested = Signal()
    summaryRequested = Signal()

    def __init__(self, tok, dark, parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        # Set by TaskTab (_confirm_close_live_window): called on a close
        # request, returns False to keep the window open. This window owns
        # no recording state itself -- TaskTab decides whether closing it
        # would leave a recording running unseen (a recording must never
        # continue without a visible window).
        self.close_guard = None
        self.setWindowTitle(self.tr("Scribby — Live transcription"))
        self.resize(560, 640)
        self.dark = dark

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(10)

        self.view_seg = SegmentedControl(
            [("live", self.tr("Live")), ("summary", self.tr("Summary"))], tok,
        )
        self.view_seg.currentChanged.connect(self._on_view_changed)
        self.view_seg.setKeyEnabled("summary", False)
        outer.addWidget(self.view_seg)

        self.view_stack = QStackedWidget()
        outer.addWidget(self.view_stack, 1)

        # ---- Live page (search + live panel + summary button) -----------
        self.live_page = QWidget()
        lp_lay = QVBoxLayout(self.live_page)
        lp_lay.setContentsMargins(0, 0, 0, 0)
        lp_lay.setSpacing(10)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(self.tr("Search live transcript…"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._apply_search)
        search_row.addWidget(self.search_edit, 1)
        self.match_count_label = QLabel("")
        search_row.addWidget(self.match_count_label)
        lp_lay.addLayout(search_row)

        # First-run model download (installer spec 6.7): a busy bar and one
        # wrapped line (the 560 px window fits it in ~2 lines), hidden
        # otherwise. Driven by TaskTab via set_model_download(); the texts
        # come from TaskTab (download_texts), shared with the Task window.
        self.download_texts = None
        self._download_state = (None, None, None)  # (kind, size_mb, failure)
        self.download_bar = IndeterminateProgressBar(start=False)
        self.download_bar.setFixedHeight(4)
        self.download_bar.setVisible(False)
        lp_lay.addWidget(self.download_bar)
        self.download_label = QLabel("")
        self.download_label.setWordWrap(True)
        self.download_label.setTextFormat(Qt.TextFormat.PlainText)
        self.download_label.setVisible(False)
        lp_lay.addWidget(self.download_label)

        self.live_panel = LivePanel(tok)
        self.live_panel.startRequested.connect(self.startRequested)
        self.live_panel.stopRequested.connect(self.stopRequested)
        lp_lay.addWidget(self.live_panel, 1)

        self.summary_btn = FocusRingButton(self.tr("Generate summary"))
        self.summary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.summary_btn.setEnabled(False)
        self.summary_btn.clicked.connect(self.summaryRequested)
        lp_lay.addWidget(self.summary_btn)

        self.view_stack.addWidget(self.live_page)

        # ---- Summary page ------------------------------------------------
        # Same simple, single scrollable/selectable QLabel shape as
        # TranscriptWindow.summary_page -- a live summary is short text too,
        # no percent/stage chrome needed beyond what set_summary() drives.
        self.summary_page = QWidget()
        sp_lay = QVBoxLayout(self.summary_page)
        sp_lay.setContentsMargins(0, 0, 0, 0)
        self.summary_scroll = QScrollArea()
        self.summary_scroll.setWidgetResizable(True)
        self.summary_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.summary_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        # Plain by default for the same reason as TranscriptWindow.summary_label.
        self.summary_label.setTextFormat(Qt.TextFormat.PlainText)
        summary_body = QWidget()
        summary_body_lay = QVBoxLayout(summary_body)
        summary_body_lay.setContentsMargins(2, 2, 8, 2)
        summary_body_lay.addWidget(self.summary_label)
        summary_body_lay.addStretch(1)
        self.summary_scroll.setWidget(summary_body)
        sp_lay.addWidget(self.summary_scroll)
        self.view_stack.addWidget(self.summary_page)

        self.view_stack.setCurrentWidget(self.live_page)
        self._sync_accessibility()

        self._summary_state = "idle"
        self._summary_text = ""
        self._summary_error = ""
        self.apply_theme(dark)

    def closeEvent(self, event):
        """Closing this window used to just hide it while the microphone kept
        recording, with nothing on screen saying so. Now close_guard decides
        (TaskTab asks "Stop recording?"; Yes stops and closes, No keeps the
        window open and recording)."""
        if self.close_guard is not None and not self.close_guard():
            event.ignore()
            return
        super().closeEvent(event)

    def retranslate_ui(self):
        """Same role as TaskTab.retranslate_ui(): this window is built once
        and reused, so its setText(self.tr(...)) calls must be re-run after
        a language switch. State-dependent texts (summary state, match
        counter, the live panel's Start/Stop label) are re-rendered for
        whatever state the window is in right now -- nothing is reset, the
        visible page and the search query stay as they are."""
        self.setWindowTitle(self.tr("Scribby — Live transcription"))
        for key, text in (("live", self.tr("Live")), ("summary", self.tr("Summary"))):
            if key in self.view_seg._buttons:
                self.view_seg._buttons[key].setText(text)
        self.search_edit.setPlaceholderText(self.tr("Search live transcript…"))
        self.summary_btn.setText(self.tr("Generate summary"))
        self.live_panel.retranslate_ui()
        self._render_summary_label()
        self._render_download()
        self._apply_search()
        self._sync_accessibility()

    def _sync_accessibility(self):
        """Screen-reader names for the search box, the live text and the
        summary scroll area, from the already-translated texts next to them."""
        self.search_edit.setAccessibleName(self.search_edit.placeholderText())
        self.live_panel.live_text.setAccessibleName(self.view_seg._buttons["live"].text())
        self.summary_scroll.setAccessibleName(self.view_seg._buttons["summary"].text())

    # -------------------------------------------------------------- TaskTab-driven API

    def set_live_text(self, text):
        self.live_panel.set_live_text(text)
        self._update_summary_btn()
        self._apply_search()

    def _update_summary_btn(self):
        # Disabled while a summary is generating -- a second click would
        # otherwise start a second LLM next to the first (TaskTab's
        # _on_live_summary_requested also ignores re-entry on its own).
        self.summary_btn.setEnabled(
            bool(self.live_panel.live_text.toPlainText().strip()) and self._summary_state != "running")

    def set_model_download(self, kind, size_mb, failure=None):
        """kind "speech"/"speaker" = a model is downloading (bar running,
        status line); None = not any more (bar stopped and hidden). failure
        "failed"/"failed_network" (with kind None) keeps the line showing why
        the download failed; it is cleared by the next call or clear()."""
        self._download_state = (kind, size_mb, failure if kind is None else None)
        self._render_download()

    def _render_download(self):
        kind, size_mb, failure = self._download_state
        downloading = kind is not None
        text, bar_name = ("", "")
        if self.download_texts is not None:
            # Idle: ("", name) -- the hidden bar keeps a name too.
            text, bar_name = self.download_texts(kind, size_mb, failure)
        self.download_bar.setAccessibleName(bar_name)
        self.download_bar.setVisible(downloading)
        if downloading and not self.download_bar.isStarted():
            self.download_bar.start()
        elif not downloading and self.download_bar.isStarted():
            self.download_bar.stop()
        self.download_label.setText(text)
        self.download_label.setVisible(bool(text))

    def set_recording(self, recording):
        self.live_panel.set_recording(recording)

    def set_stopping(self, stopping):
        self.live_panel.set_stopping(stopping)

    def clear(self):
        self.live_panel.clear()
        self.set_model_download(None, None)
        self.search_edit.clear()
        self.summary_btn.setEnabled(False)
        self.set_summary("idle")
        self.view_seg.setCurrent("live")
        self.view_stack.setCurrentWidget(self.live_page)

    def set_summary(self, state, text="", error=""):
        """state: "idle" | "running" | "ready" | "error" -- called by
        TaskTab._on_live_summary_requested's worker-signal handlers, this
        window never computes or fetches summary state itself (same split
        as TranscriptWindow.set_summary())."""
        self._summary_state = state
        self._summary_text = text
        self._summary_error = error
        self._update_summary_btn()
        self.view_seg.setKeyEnabled("summary", state != "idle")
        self._render_summary_label()
        if state == "ready":
            self.view_seg.setCurrent("summary")
            self.view_stack.setCurrentWidget(self.summary_page)

    def _render_summary_label(self):
        """summary_label's text for the current summary state -- shared by
        set_summary() and retranslate_ui()."""
        state = self._summary_state
        if state == "ready" and self._summary_text:
            _show_summary_markdown(self.summary_label, self._summary_text)
            return
        if state == "running":
            text = self.tr("Generating summary…")
        elif state == "ready":
            text = self.tr("(empty summary)")
        elif state == "error":
            text = self.tr("Summary failed: {error}").format(
                error=summary_errors.summary_error_text(self._summary_error))
        else:  # "idle"
            text = ""
        _show_summary_notice(self.summary_label, text)

    def _on_view_changed(self, key):
        page = {"live": self.live_page, "summary": self.summary_page}[key]
        self.view_stack.setCurrentWidget(page)

    # -------------------------------------------------------------- search

    def _apply_search(self):
        """Live text is one continuous streaming blob, not discrete rows
        like TranscriptWindow -- so "search" here means highlighting every
        case-insensitive occurrence in place via QTextEdit.ExtraSelection,
        not filtering/hiding anything (there is nothing to hide)."""
        query = self.search_edit.text().strip()
        doc = self.live_panel.live_text.document()
        selections = []
        if query:
            fmt = QTextCharFormat()
            fmt.setBackground(QColor("#ffd54f"))
            cursor = QTextCursor(doc)
            while True:
                cursor = doc.find(query, cursor, QTextDocument.FindFlags())
                if cursor.isNull():
                    break
                sel = QTextEdit.ExtraSelection()
                sel.cursor = cursor
                sel.format = fmt
                selections.append(sel)
        self.live_panel.live_text.setExtraSelections(selections)
        # %n-based plural, same convention as TaskTab's "%n more file(s)
        # queued" (see i18n.py for why a "{n} matches" format can't be
        # pluralized correctly once Russian is a target).
        self.match_count_label.setText(
            self.tr("%n match(es)", "", len(selections)) if query else "")

    # -------------------------------------------------------------- theme

    def apply_theme(self, dark):
        self.dark = dark
        tok = th.tokens(dark)
        # Same WA_StyledBackground fix as TaskTab.apply_theme/
        # TranscriptWindow.apply_theme -- a plain QWidget acting as a real
        # top-level window needs the attribute explicitly too.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"background-color: {tok['bg']}; color: {tok['fg']};")
        self.search_edit.setStyleSheet(f"""
            QLineEdit {{
                background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; padding: 7px 10px; font-size: 12.5px;
            }}
            QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}
        """)
        self.match_count_label.setStyleSheet(
            f"color: {tok['fg2']}; font-size: 11px; border: none; background: transparent;")
        self.summary_btn.setStyleSheet(f"""
            QPushButton {{
                background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; padding: 9px 14px; font-size: 12.5px;
            }}
            QPushButton:hover {{ background: {tok['btnHi']}; }}
            QPushButton:disabled {{ color: {tok['dis']}; }}
        """)
        self.view_seg.apply_theme(tok)
        self.live_panel.apply_theme(tok)
        self.summary_scroll.setStyleSheet("background: transparent; border: none;")
        self.summary_label.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")
        self.download_bar.setCustomBarColor(tok["acc"], tok["acc"])
        self.download_label.setStyleSheet(
            f"color: {tok['fg']}; font-size: 12px; border: none; background: transparent;")
        self._apply_search()


class RenameSpeakersDialog(QDialog):
    """Modal dialog for renaming speakers: one text field per
    distinct `speaker` label found in a completed run's `<name>_result.json`
    (pre-filled with the current label, e.g. "Speaker 1"), a Save action
    that rewrites the JSON with the new names and regenerates
    TXT/SRT/VTT from it, and a Cancel action that discards the edit.

    Modal (`.exec()`, unlike TranscriptWindow's non-modal `.show()`):
    renaming is a short, one-shot edit against a specific run's files, not
    something a user needs open alongside the rest of the UI the way a
    long transcript worth scrolling/searching is -- see TranscriptWindow's
    own docstring for that contrast. Opened from a "Rename speakers…"
    button next to "Open transcript" in the result card
    (TaskTab._build_ui), gated the same way that button is: disabled until
    a run has actually produced a `_result.json` (TaskTab._on_finished).

    All the actual file I/O (loading/parsing the JSON, applying the rename
    mapping, writing the JSON back, regenerating exports) lives in
    transcript_export.py, not here -- this class is only the form and the
    empty-state handling for "no JSON yet" / "JSON missing or unreadable"
    (opening this dialog before ever running a transcription, or the file
    having been moved/deleted since).

    Voice profiles (persistent speaker identification) extend
    this same form, rather than adding a new dialog: when
    `speaker_id_enabled` is true AND a `<name>_speakers.json` sidecar
    exists for this run (only written when the engine was passed
    --speaker-embeddings, see TaskTab._build_args()), each row whose
    speaker has a voice embedding in that sidecar additionally gets (a) a
    pre-filled suggested name + confidence hint if
    speaker_profiles.suggest_matches() found one above the threshold, and
    (b) a "Save this voice as a profile" checkbox, unchecked by default --
    saving to the local profile database is always a separate, explicit
    confirmation, never a side effect of accepting a naming suggestion
    (biometric data is only stored from a manually confirmed profile). A row
    without a matching embedding (e.g. this dialog
    reopened after an earlier rename already changed the JSON's speaker
    labels away from the sidecar's original "Speaker N" keys) silently
    gets neither -- graceful degradation, not an error."""

    def __init__(
        self, json_path, txt_path, srt_path, vtt_path, dark, parent=None,
        speakers_json_path=None, speaker_id_enabled=False,
    ):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Rename speakers"))
        self.setModal(True)
        self.setMinimumWidth(380)
        self._json_path = json_path
        self._txt_path = txt_path
        self._srt_path = srt_path
        self._vtt_path = vtt_path
        self._speakers_json_path = speakers_json_path
        self._speaker_id_enabled = speaker_id_enabled
        self._results = None
        self._fields = {}  # original speaker label -> QLineEdit
        self._save_profile_checks = {}  # original speaker label -> QCheckBox
        self._embeddings = {}  # original speaker label -> embedding vector
        self._hint_labels = []  # theming needs a flat list, unlike the per-speaker dicts above
        self.saved = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 16)
        outer.setSpacing(12)

        self.empty_msg = QLabel(self.tr(
            "No transcript result available to rename speakers in — run a "
            "transcription first (or check that its _result.json file "
            "still exists)."
        ))
        self.empty_msg.setWordWrap(True)
        outer.addWidget(self.empty_msg)

        self.form_widget = QWidget()
        self.form_lay = QVBoxLayout(self.form_widget)
        self.form_lay.setContentsMargins(0, 0, 0, 0)
        self.form_lay.setSpacing(8)
        outer.addWidget(self.form_widget)

        outer.addStretch(1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)
        self.cancel_btn = FocusRingButton(self.tr("Cancel"))
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)
        self.save_btn = FocusRingButton(self.tr("Save"))
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self.save_btn)
        outer.addLayout(btn_row)

        self._load()
        self.apply_theme(dark)

    def _load(self):
        """(Re)loads `_result.json` and rebuilds one row per distinct
        speaker. Safe to call again on an already-open dialog (not
        currently done, but keeps re-opening cheap/correct if that ever
        changes)."""
        self._results = transcript_export.load_result_json(self._json_path)
        speakers = transcript_export.distinct_speakers(self._results) if self._results else []
        has_data = bool(speakers)

        self.empty_msg.setVisible(not has_data)
        self.form_widget.setVisible(has_data)
        self.save_btn.setEnabled(has_data)

        # Voice profiles -- loaded fresh on every _load() call, same
        # as self._results above, rather than once in __init__: a stale
        # snapshot from before the toggle/sidecar existed would otherwise
        # persist across a re-open. Both tolerate absence cleanly (empty
        # dicts, see speaker_profiles.load_embeddings/suggest_matches
        # docstrings) so this is safe even when the feature is off.
        self._embeddings = (
            speaker_profiles.load_embeddings(self._speakers_json_path)
            if self._speaker_id_enabled else {}
        )
        suggestions = speaker_profiles.suggest_matches(self._embeddings) if self._embeddings else {}

        while self.form_lay.count():
            item = self.form_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._fields = {}
        self._save_profile_checks = {}
        self._hint_labels = []
        for speaker in speakers:
            row_widget = QWidget()
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(10)
            label = QLabel(self.tr("{speaker} →").format(speaker=speaker))
            label.setMinimumWidth(100)
            row.addWidget(label)
            suggestion = suggestions.get(speaker)
            field = QLineEdit(suggestion.name if suggestion else speaker)
            row.addWidget(field, 1)
            self._fields[speaker] = field
            field.setAccessibleName(speaker)  # the visible label is "<speaker> →"; the arrow is noise for a screen reader

            entry_widget = QWidget()
            entry_lay = QVBoxLayout(entry_widget)
            entry_lay.setContentsMargins(0, 0, 0, 0)
            entry_lay.setSpacing(3)
            entry_lay.addWidget(row_widget)

            if suggestion is not None:
                hint = QLabel(self.tr("Suggested match: was \"{speaker}\" — {confidence:.0f}% confidence").format(
                    speaker=speaker, confidence=suggestion.score * 100))
                hint.setWordWrap(True)
                entry_lay.addWidget(hint)
                self._hint_labels.append(hint)

            # Only offered for a speaker this run actually has a voice
            # embedding for (self._embeddings) -- without one there is
            # nothing to save, suggestion or not.
            if speaker in self._embeddings:
                check = QCheckBox(self.tr("Save this voice as a profile"))
                check.setChecked(False)  # always opt-in per row, even when a suggestion was accepted as-is
                entry_lay.addWidget(check)
                self._save_profile_checks[speaker] = check

            self.form_lay.addWidget(entry_widget)

    def _confirm_replace_profile(self, name, speaker):
        strip = transcript_export.strip_bidi_controls
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(self.tr("Replace voice profile?"))
        # Names come from the user or the result file and must not render as HTML.
        box.setTextFormat(Qt.TextFormat.PlainText)
        #: Asked when a profile with this name exists, or when two speakers in
        #: the dialog are being saved under one name.
        box.setText(self.tr(
            'The voice profile "{name}" holds only one voiceprint. '
            "Replace it with the voice of {speaker}?").format(name=strip(name), speaker=strip(speaker)))
        replace_btn = box.addButton(self.tr("Replace"), QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = box.addButton(self.tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel_btn)
        box.setEscapeButton(cancel_btn)
        box.exec()
        return box.clickedButton() == replace_btn

    def _on_save(self):
        """Builds the old-name -> new-name mapping from whichever fields
        were actually changed to a non-empty value (an untouched or
        blanked-out field keeps its original label rather than silently
        renaming to an empty string), applies it, writes the JSON back, and
        regenerates TXT/SRT/VTT -- all before closing the dialog, so a
        write failure (e.g. destination no longer writable) surfaces to the
        user immediately rather than after the dialog is already gone."""
        profile_names = {
            old_name: self._fields[old_name].text().strip() or old_name
            for old_name, check in self._save_profile_checks.items() if check.isChecked()}
        # Asked before anything is written, so Cancel leaves every file as it was.
        confirmed = set()
        seen = set()
        for old_name, name in profile_names.items():
            try:
                taken = name.lower() in seen or speaker_profiles.find_profile(name) is not None
            except OSError as e:
                QMessageBox.warning(self, self.tr("Couldn't save voice profile"), str(e))
                return
            if taken:
                if not self._confirm_replace_profile(name, old_name):
                    return
                confirmed.add(old_name)
            seen.add(name.lower())

        renames = {}
        for old_name, field in self._fields.items():
            new_name = field.text().strip()
            if new_name and new_name != old_name:
                renames[old_name] = new_name
        if renames:
            try:
                self._results = transcript_export.apply_speaker_renames(self._results, renames)
                transcript_export.save_result_json(self._results, self._json_path)
                transcript_export.regenerate_exports(
                    self._results, self._txt_path, self._srt_path, self._vtt_path
                )
            except OSError as e:
                QMessageBox.warning(
                    self, self.tr("Couldn't save renamed speakers"),
                    self.tr(
                        "Renaming failed while writing to disk: {error}\n\n"
                        "Check that the output files aren't open in another "
                        "program and the destination is writable, then try again.").format(error=e),
                )
                return

        # Voice profiles -- independent of the rename mapping above:
        # a checked "Save this voice as a profile" box saves that speaker's
        # embedding under its final (possibly unchanged) name, whether or
        # not the name field was actually edited. Only reachable for rows
        # that had a checkbox at all (self._embeddings had that speaker --
        # see _load()), so self._embeddings[old_name] below is always safe.
        pending = list(profile_names.items())
        while pending:
            old_name, final_name = pending.pop(0)
            # Later rows were confirmed as replacing this row's voice; that lapses if it is not saved.
            same_name_later = {n for n, name in pending if name.lower() == final_name.lower()}
            try:
                # Source sidecar + key recorded so deleting the profile can
                # also strip this voiceprint from that sidecar (2026-11-05).
                speaker_profiles.create_or_update_profile(
                    final_name, self._embeddings[old_name],
                    source_path=self._speakers_json_path, source_speaker=old_name,
                    overwrite=old_name in confirmed)
            except speaker_profiles.ProfileExistsError:
                # Another Scribby window created this profile after the check above.
                if self._confirm_replace_profile(final_name, old_name):
                    confirmed.add(old_name)
                    pending.insert(0, (old_name, final_name))
                else:
                    confirmed -= same_name_later
            except speaker_profiles.SpeakerProfileError as e:
                confirmed -= same_name_later
                QMessageBox.warning(self, self.tr("Couldn't save voice profile"), str(e))
            except OSError as e:
                # QA finding (2026-09-14):
                # two "Save this voice as a profile" actions racing on the
                # same profile file (e.g. two Scribby instances, or two
                # dialogs saving the same speaker name close together) can
                # make speaker_profiles._write()'s os.replace() raise a raw
                # PermissionError on Windows -- previously unhandled here,
                # crashing out of the whole Save action instead of the
                # existing "surface a clear warning" contract every other
                # write failure in this dialog/tab already gets.
                confirmed -= same_name_later
                QMessageBox.warning(
                    self, self.tr("Couldn't save voice profile"),
                    self.tr(
                        "Saving this voice profile failed while writing to "
                        "disk: {error}\n\nThis can happen if another Scribby "
                        "window saved a profile with the same name at the "
                        "same moment. Try again.").format(error=e),
                )

        self.saved = bool(renames)
        self.accept()

    def apply_theme(self, dark):
        tok = th.tokens(dark)
        self.setStyleSheet(f"QDialog {{ background-color: {tok['bg']}; color: {tok['fg']}; }}")
        self.empty_msg.setStyleSheet(f"color: {tok['fg2']}; font-size: 12.5px;")
        for field in self._fields.values():
            field.setStyleSheet(f"""
                QLineEdit {{
                    background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                    border-radius: 6px; padding: 6px 9px; font-size: 12.5px;
                }}
                QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}
            """)
        for hint in self._hint_labels:
            hint.setStyleSheet(f"color: {tok['fg2']}; font-size: 11px;")
        for check in self._save_profile_checks.values():
            check.setStyleSheet(f"color: {tok['fg']}; font-size: 11.5px;")
        self.cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; padding: 8px 20px; font-size: 13px;
            }}
            QPushButton:hover {{ background: {tok['btnHi']}; }}
        """)
        self.save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {tok['acc_solid']}; color: #ffffff; border: none;
                border-radius: 6px; padding: 8px 22px; font-size: 13px; font-weight: 600;
            }}
            QPushButton:hover {{ background-color: {tok['acc_solid_hover']}; }}
            QPushButton:pressed {{ background-color: {tok['acc_solid_active']}; }}
            QPushButton:disabled {{ background-color: {tok['seg']}; color: {tok['dis']}; }}
        """)


# ------------------------------------------------------------------ TaskTab

@dataclass(frozen=True)
class QueuedFile:
    """One not-yet-started file sitting in TaskTab._batch_queue, together
    with the Settings snapshot captured at the moment it was queued
    (QA, 2026-09-14: a Settings change made mid-batch must not leak into
    files that were already queued). `settings` is
    whatever self.settings_tab.collect() returned at that instant -- a
    fresh dict of plain str/bool/int values every call (see
    SettingsTab.collect()), so no deep copy is needed for it to be a safe,
    independent record. Frozen so callers can't accidentally rebind
    .path/.settings on a queued entry and have it silently diverge from
    what's shown in the queue UI."""
    path: str
    settings: dict


@dataclass(frozen=True)
class RunSnapshot:
    """The inputs a batch run's output paths depend on, captured when the
    run starts (TaskTab._start_transcription_worker). Result paths after a
    run -- Open folder, transcript, Rename speakers, exports, summary -- are
    derived from this, so editing the output-dir field or flipping
    "Translate to English" during/after a run can't point the UI at another
    run's files."""
    audio_path: str
    output_dir: str
    translate: bool
    model: str = ""  # the --model value, for the out-of-memory advice
    # From the engine's [OUTPUT] line; differs from the default name when
    # another recording already took that one. None until it arrives.
    output_name: str | None = None


# Speaker labels the engine itself writes (build_result_segments in
# transcribe_with_speakers.py) -- any other label in a _result.json is a
# rename the user made in RenameSpeakersDialog.
_ENGINE_SPEAKER_LABEL_RE = re.compile(r"Speaker \d+|Unknown")


class LivePanel(QFrame):
    """Live mode -- Start/Stop recording, a growing live transcript.
    Constructed inside LiveTranscriptionWindow (its own top-level window,
    product feedback 2026-09-23) rather than directly under TaskTab's main
    tab -- there is no drag-and-drop here, the source is the microphone,
    not a file."""

    startRequested = Signal()
    stopRequested = Signal()

    def __init__(self, tok, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 17, 20, 17)
        layout.setSpacing(10)

        self.start_stop_btn = FocusRingButton(self.tr("● Start recording"))
        self.start_stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_stop_btn.clicked.connect(self._on_clicked)
        layout.addWidget(self.start_stop_btn)

        self.live_text = QTextEdit()
        self.live_text.setReadOnly(True)
        self.live_text.setFrameShape(QFrame.Shape.NoFrame)
        self.live_text.setPlaceholderText(self.tr("Live transcript will appear here once recording starts…"))
        self.live_text.setMinimumHeight(120)
        layout.addWidget(self.live_text)

        self._recording = False
        self.apply_theme(tok)

    def _on_clicked(self):
        if self._recording:
            self.stopRequested.emit()
        else:
            self.startRequested.emit()

    def set_recording(self, recording):
        self._recording = recording
        self._render_start_stop_text()
        self._style_start_stop_btn()

    def _render_start_stop_text(self):
        self.start_stop_btn.setText(self.tr("■ Stop recording") if self._recording else self.tr("● Start recording"))

    def retranslate_ui(self):
        """Called from LiveTranscriptionWindow.retranslate_ui(). Re-renders
        the Start/Stop label for the current recording state; the
        Stopping state is the button's enabled flag (set_stopping), which a
        retranslate leaves alone."""
        self._render_start_stop_text()
        self.live_text.setPlaceholderText(self.tr("Live transcript will appear here once recording starts…"))

    def set_stopping(self, stopping):
        """Disabled between Stop and both live threads having actually
        exited -- a second click in that window used to read as "Start"
        (set_recording(False) already flipped the label) and launched a new
        capture nobody could stop."""
        self.start_stop_btn.setEnabled(not stopping)

    def set_live_text(self, text):
        self.live_text.setPlainText(text)
        scrollbar = self.live_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def clear(self):
        self.live_text.clear()

    def apply_theme(self, tok):
        self._tok = tok
        # Same pattern as Card (widgets.py) -- real theme-token keys already
        # used elsewhere in the project (card/line), not invented ones.
        self.setStyleSheet(f"LivePanel {{ background: {tok['card']}; border: 1px solid {tok['line']}; border-radius: 8px; }}")
        # Visual-verification fix (2026-09-23, real-display screenshot pass,
        # same convention as the 2026-09-01 WA_StyledBackground finding):
        # this QTextEdit had no stylesheet of its own, so it fell through to
        # qfluentwidgets' native input-control chrome -- a sharp accent-
        # colored underline along its bottom edge only, the rest of the
        # border barely visible, and a background that happened to track
        # the app's light/dark palette by coincidence rather than by using
        # this app's own tokens. It sits directly inside LivePanel's own
        # bordered/rounded card, so -- same convention as TaskTab.log_text,
        # the other read-only QTextEdit in this codebase that also lives
        # inside its own Card -- it should read as bare content, not a
        # second nested input box.
        self.live_text.setStyleSheet(
            f"QTextEdit {{ background: transparent; color: {tok['fg']}; border: none; padding: 0px; }}"
        )
        self._style_start_stop_btn()

    def _style_start_stop_btn(self):
        """Same accent/stop color pair as TaskTab._style_run_button() for
        its Start/Stop button -- this is the same semantic action (start/
        stop a recording), so it should read as this app's primary action,
        not fall back to native QPushButton chrome the way it did before
        this fix (found in the same real-display screenshot pass as the
        live_text fix above)."""
        tok = self._tok
        base, hover, active_c = (tok["stop"], tok["stop_hover"], tok["stop_active"]) if self._recording \
            else (tok["acc_solid"], tok["acc_solid_hover"], tok["acc_solid_active"])
        self.start_stop_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {base}; color: #ffffff;
                border: none; border-radius: 6px; padding: 9px 22px; font-weight: 600; font-size: 13.5px;
            }}
            QPushButton:hover {{ background-color: {hover}; }}
            QPushButton:pressed {{ background-color: {active_c}; }}
            QPushButton:disabled {{ background-color: {tok['seg']}; color: {tok['dis']}; }}
        """)


class TaskTab(QWidget):
    outputDirChanged = Signal(str)

    # MainWindow's smallest width (TaskTab is its whole content). A floor,
    # not a pin: see minimumSizeHint().
    MIN_WIDTH = 700

    def minimumSizeHint(self):
        """The layout's real minimum, but never below MIN_WIDTH. MainWindow
        sets only a minimum *height*, so Qt derives the window's minimum
        width from this and re-derives it on every layout change (language
        switch, a button shown/hidden) -- an explicit 700 px window minimum
        used to override it, and the six locales whose labels need more
        than that got their buttons clipped mid-glyph (UX layout audit,
        2026-11-03)."""
        hint = super().minimumSizeHint()
        return QSize(max(hint.width(), self.MIN_WIDTH), hint.height())

    def __init__(self, settings_tab, on_open_settings, dark=True, parent=None):
        super().__init__(parent)
        self.settings_tab = settings_tab
        self._on_open_settings = on_open_settings
        self.dark = dark

        self.audio_path = None
        self._hw_warnings = []
        self._log_lines = []
        self._log_success = []              # per line of _log_lines: paint in the success colour
        self._log_done = False
        self._card_shown = False            # stays True until the next run, see _refresh_result_panel
        self._show_progress = False
        self._run_elapsed = 0               # seconds the last successful run took, for the card
        self._worker = None
        self._start_time = None
        self._current_stage = None          # base stage name currently in progress, e.g. "diarize"
        self._current_stage_percent = 0.0   # last percent-within-stage reported for it
        self._stage_start_wall = {}         # base_stage -> time.time() when its first line arrived
        self._stage_completed_seconds = {}  # base_stage -> measured wall-clock seconds, once superseded by the next stage
        self._transcript_rows = []
        self._transcript_window = None

        # Batch queue. `self.audio_path`
        # above stays the single "current file" slot the rest of this class
        # already assumed everywhere (Rename speakers/Export DOCX/Open
        # transcript keep acting on whichever run is "current" -- see
        # _maybe_advance_queue()'s docstring for why this pass deliberately
        # does NOT build a per-file history view). `_batch_queue` only ever
        # holds files that haven't started processing yet; `_batch_active`
        # tracks whether the *current* run is part of a >1-file batch, purely
        # so the log can say which file is running (see _on_run_clicked) --
        # it isn't queue state itself.
        self._batch_queue = []
        self._batch_active = False
        # Per-file Settings snapshot (QA, 2026-09-14) -- the Settings
        # snapshot _maybe_advance_queue() staged for the queued file it's
        # about to start (see QueuedFile above); consumed and cleared by
        # the very next _build_args() call. Stays None for a manual Run
        # click, which keeps reading self.settings_tab.collect() live, same
        # as before this fix -- only auto-advanced queue entries get a
        # frozen record.
        self._active_run_settings = None
        # What the most recently started batch run actually used (see
        # RunSnapshot) -- every result path after that run is derived from
        # this, never from the live output-dir field/Settings.
        self._run_snapshot = None
        # Set by a Stop that kept a queued Live recording (_clear_batch_queue):
        # the next queue-advance makes it the current file instead of
        # starting it.
        self._hold_queue_after_stop = False
        # Starts held back while "Rename speakers" is open, in arrival order;
        # None while it is closed (_defer_while_renaming).
        self._deferred_starts = None
        # Periodic enforcement of the Live WAV retention limit while the app
        # runs (start_live_retention_checks). Only main() starts it, so a
        # TaskTab built in a test never scans a temp directory on its own.
        self._live_retention_timer = None
        # The "Save to" value _on_file_chosen auto-filled from the picked
        # file's folder (None if it filled nothing). Clearing the selection
        # empties the field again only while it still holds exactly this
        # value, i.e. the user never chose a folder themselves.
        self._autofilled_output_dir = None

        # Summarization stage (summarize.py via workers.SummarizeWorker),
        # sequenced strictly after the transcription subprocess exits (see
        # _on_finished/_start_summarization) so the two stages' GPU/VRAM use
        # never overlaps -- see summarize.py's module docstring.
        self._summarize_worker = None
        # A user-supplied PII regex can backtrack catastrophically, so "Export
        # redacted" now runs off the GUI thread (see RedactionWorker), so it
        # needs the same "one at a time, tracked so closeEvent() can reach
        # it" slot the other background workers already have.
        self._redaction_worker = None
        # Batch-flow QThreads (_worker/_summarize_worker/_redaction_worker)
        # whose result signal has already been handled -- so they no longer
        # count as busy and their slot is None again -- but whose run() may
        # still be returning. Each stays referenced here until its own
        # QThread.finished (_reap_finished_threads), the same ownership rule
        # as the live workers (see _start_live_recording): dropping the last
        # reference from the result handler destroyed the QThread under the
        # still-running thread. A list, not a slot: the next queued file's
        # worker can start before the previous thread has exited.
        self._finishing_threads = []
        # T16 #7: Elapsed used to move only on a [PROGRESS] line, so a silent
        # engine (imports, a download) looked like a frozen app. Ticks once a
        # second while a batch run is in flight (_on_elapsed_tick).
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.setInterval(1000)
        self._elapsed_timer.timeout.connect(self._on_elapsed_tick)
        self._last_engine_output = None     # time.time() of the engine's last line
        self._last_overall = 0.0            # last overall % (for the ticking estimate)
        self._silence_hint_text = None      # the hint currently on the status line
        self._status_before_silence = None  # what it replaced
        # C6 Phase 1 -- Live mode. self._live_capture_worker/
        # self._live_transcribe_worker: None when no recording is in
        # progress (the same "None means not running" contract that
        # self._worker/self._summarize_worker already use) -- cleared only
        # once each QThread has actually exited, see _start_live_recording.
        self._live_capture_worker = None
        self._live_transcribe_worker = None
        # True from a Stop click until both live threads have actually
        # exited (_maybe_finish_live_stop) -- makes Stop idempotent.
        self._live_stopping = False
        self._live_session_wav_path = None
        self._live_capture_error_reported = False
        # Set by MainWindow.closeEvent() once the close is decided (after its
        # "stop it and close?" prompts), never reset: the app is going away.
        # Handlers that would start new work check it -- a queued
        # session_finished can still arrive after the close (see
        # _on_live_session_finished).
        self.app_closing = False
        # Own window (product feedback 2026-09-23) -- same "None means not
        # yet opened, built lazily on first open" contract as
        # self._transcript_window/_open_transcript_window.
        self._live_window = None
        # Kept distinct from self._summarize_worker (the batch-flow one
        # sequenced after TranscribeWorker) so the two can never clash, even
        # though they won't realistically run concurrently -- see
        # _on_live_summary_requested.
        self._live_summarize_worker = None
        # First-run / missing-token flow (release step 7, user decisions
        # D1-D3 of 2026-11-24). _access_check_worker: the one
        # HfAccessCheckWorker in flight (Start-time check or the dialog's),
        # same ownership rule as the batch workers. _hf_verified_fp: SHA-256
        # of the local token Hugging Face last accepted with access to the
        # speaker model, IN MEMORY ONLY (never persisted or logged); cleared
        # when a diarizing run fails. _token_state: the LOCAL
        # hf_access.AccessResult behind the banner's token line.
        # _single_speaker_once: D3, «Transcribe without speaker labels» --
        # set only around one _start_transcription_worker() call.
        self._access_check_worker = None
        # The status-line text set by _on_token_save_rollback_failed, until
        # the next Start clears it (None: no such notice on screen).
        self._token_rollback_notice = None
        self._hf_verified_fp = None
        self._token_state = None
        self._token_warning = None
        # _hf_gate_failure: the AccessState of the last Start gate that
        # failed (no/invalid token, terms not accepted, unreachable) while
        # it still applies -- keeps the banner's «Set up speaker
        # identification…» action reachable after «Fix it, then press
        # Start» (UX review L7). None once the gate passes or speakers no
        # longer need a token. _start_check_busy: the page's busy bar is up
        # for the Start-time check (L6).
        self._hf_gate_failure = None
        self._start_check_busy = False
        # First-run model download (installer spec 6.7): the kind being
        # downloaded ("speech" / "speaker" from the engine's [DOWNLOAD]
        # lines, "summary" for the summary model) shares check_busy_bar with
        # the Start-time check; _download_failure ("failed" /
        # "failed_network") keeps the failure message through _on_finished.
        self._download_kind = None
        self._download_size_mb = None
        self._download_failure = None
        self._live_download_failure = None  # same, for the live engine
        # workers.classify_gpu_failure() of this run's engine output, for
        # _on_finished's status line; "oom" wins over "unusable".
        self._gpu_failure = None
        self._status_before_download = None  # see _restore_status_after_download
        self._single_speaker_once = False
        self._run_diarized = False
        self._summary_enabled_this_run = False
        self._summary_state = "idle"    # "idle" | "running" | "ready" | "error" | "cancelled"
        self._summary_text = ""
        self._summary_error = ""
        self._summary_percent = 0.0
        self._summary_stage = None      # "download" | "load" | "summarize", whose percent that is

        self._build_ui()
        self._load_from_settings()

        self.settings_tab.paramsChanged.connect(self._on_settings_changed)

        self._update_chips()
        self._revalidate()
        self._refresh_result_panel()

    # -------------------------------------------------------------- build

    def _build_ui(self):
        tok = th.tokens(self.dark)
        mono = QFont("Cascadia Mono" if "Cascadia Mono" in QFontDatabase.families() else "Consolas")
        self._mono_font = mono

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 2, 26, 26)
        outer.setSpacing(18)

        # ---- page heading + warnings/settings buttons -------------------
        head = QHBoxLayout()
        head.setSpacing(12)
        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        self.page_title = QLabel(self.tr("Transcription"))
        ptf = QFont()
        ptf.setPointSize(15)
        ptf.setWeight(QFont.Weight.DemiBold)
        self.page_title.setFont(ptf)
        # Eliding (end of the sentence) rather than a plain QLabel: the
        # subtitle is the header's longest text in several locales and must
        # never be what pins the window's minimum width (see ElidingLabel).
        self.page_subtitle = ElidingLabel(elide_mode=Qt.TextElideMode.ElideRight)
        self.page_subtitle.setText(self.tr("Local transcription with speaker labels"))
        title_col.addWidget(self.page_title)
        title_col.addWidget(self.page_subtitle)
        head.addLayout(title_col, 1)

        # Live mode's own entry point (product feedback 2026-09-23: live
        # recording used to be an inline File/Live mode switch -- see
        # LiveTranscriptionWindow's docstring for why it is now a separate
        # window instead).
        self.live_btn = ClickableFrame()
        liveb_lay = QHBoxLayout(self.live_btn)
        liveb_lay.setContentsMargins(13, 6, 13, 6)
        liveb_lay.setSpacing(7)
        self.live_glyph = QLabel("🎙")  # microphone glyph
        self.live_btn_label = QLabel(self.tr("Live"))
        liveb_lay.addWidget(self.live_glyph)
        liveb_lay.addWidget(self.live_btn_label)
        self.live_btn.clicked.connect(self._on_open_live_window)
        head.addWidget(self.live_btn)

        self.settings_btn = ClickableFrame()
        sb_lay = QHBoxLayout(self.settings_btn)
        sb_lay.setContentsMargins(13, 6, 13, 6)
        sb_lay.setSpacing(7)
        self.settings_gear = QLabel("⚙")  # gear glyph fallback for Segoe Fluent Icons' settings icon
        self.settings_text = QLabel(self.tr("Settings"))
        sb_lay.addWidget(self.settings_gear)
        sb_lay.addWidget(self.settings_text)
        self.settings_btn.clicked.connect(lambda: self._on_open_settings())
        head.addWidget(self.settings_btn)

        outer.addLayout(head)

        # ---- dropzone ------------------------------------------------------
        # Product feedback (2026-09-23): File is the only capture mode shown
        # inline now -- the File/Live mode switch and its capture_stack are
        # gone; Live mode lives entirely in its own LiveTranscriptionWindow
        # (opened via self.live_btn above), which owns its own LivePanel
        # instance instead of one constructed here.
        self.dropzone = DropZone(tok)
        self.dropzone.filesDropped.connect(self._on_files_chosen)
        self.dropzone.browseRequested.connect(self._browse_audio)
        self.dropzone.clearRequested.connect(self._on_clear_selection)
        outer.addWidget(self.dropzone)

        # ---- batch queue card (Phase A #6) ------------------------------
        # Hidden whenever there are 0 or 1 files total (the common case),
        # so the rest of the single-file UI stays pixel-identical to before
        # this feature -- same "only show UI that can actually do something"
        # convention as TranscriptWindow._rebuild_speaker_chips()'s
        # single-speaker filter-row hiding. Rebuilt (not just re-labelled)
        # on every change via _update_queue_ui() -- the list is short-lived
        # and small enough that a full rebuild per change is simpler than
        # incremental add/remove bookkeeping, same tradeoff _clear_chips()/
        # _update_chips() already make for the profile chips row.
        self.queue_card = Card(tok)
        queue_lay = QVBoxLayout(self.queue_card)
        queue_lay.setContentsMargins(14, 10, 14, 10)
        queue_lay.setSpacing(6)
        self.queue_label = QLabel("")
        queue_lay.addWidget(self.queue_label)
        self.queue_list_widget = QWidget()
        self.queue_list_lay = QVBoxLayout(self.queue_list_widget)
        self.queue_list_lay.setContentsMargins(0, 0, 0, 0)
        self.queue_list_lay.setSpacing(4)
        queue_lay.addWidget(self.queue_list_widget)
        self.queue_card.setVisible(False)
        outer.addWidget(self.queue_card)

        # ---- list-card: Save to / Speakers ------------------------------
        self.list_card = Card(tok)
        list_lay = QVBoxLayout(self.list_card)
        list_lay.setContentsMargins(0, 0, 0, 0)
        list_lay.setSpacing(0)

        save_row = QWidget()
        sr = QHBoxLayout(save_row)
        sr.setContentsMargins(20, 11, 20, 11)
        sr.setSpacing(14)
        save_col = QVBoxLayout()
        save_col.setSpacing(1)
        self.save_label = QLabel(self.tr("Save to"))
        self.save_sub = QLabel(self.tr("Next to the source file by default"))
        save_col.addWidget(self.save_label)
        save_col.addWidget(self.save_sub)
        sr.addLayout(save_col)
        sr.addStretch(1)
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText(self.tr("Not selected"))
        self.output_dir_edit.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.output_dir_edit.setFixedWidth(220)
        self.output_dir_edit.textChanged.connect(self._on_output_dir_text_changed)
        sr.addWidget(self.output_dir_edit)
        self.output_browse_btn = FocusRingButton(self.tr("Browse…"))
        self.output_browse_btn.clicked.connect(self._browse_output_dir)
        sr.addWidget(self.output_browse_btn)
        list_lay.addWidget(save_row)
        list_lay.addWidget(row_divider(tok))

        speak_row = QWidget()
        kr = QHBoxLayout(speak_row)
        kr.setContentsMargins(20, 11, 20, 11)
        kr.setSpacing(14)
        speak_col = QVBoxLayout()
        speak_col.setSpacing(1)
        self.speakers_label = QLabel(self.tr("Speakers"))
        # Word-wrapped, not elided: the hint ends with the Exact = 1 rule
        # (no diarization, no speaker labels), the part a right elision cut
        # first. At the 700-768 px window minimums it gets ~190-290 px but
        # needs ~310-435 px on one line, so it wraps to 2-3 lines there and
        # stays one line at the default width. A word-wrapped QLabel's
        # minimum width is its widest word, so it never pins the window's
        # minimum width, and its height-for-width grows the row (the page
        # scrolls, main._PageScrollArea, rather than squeezing it).
        self.speakers_sub = QLabel(self.tr("Detect automatically or set the count; 1 = no speaker labels"))
        self.speakers_sub.setWordWrap(True)
        speak_col.addWidget(self.speakers_label)
        speak_col.addWidget(self.speakers_sub)
        # The text column takes the stretch (not a spacer): a word-wrapped
        # QLabel's sizeHint is a narrow ~80-char guess, so behind a spacer
        # it would wrap even when the row has room for one line. The
        # control stays pinned to the trailing edge either way.
        kr.addLayout(speak_col, 1)
        self.speakers_control = SpeakersControl(tok)
        self.speakers_control.changed.connect(self._on_speakers_changed)
        kr.addWidget(self.speakers_control)
        list_lay.addWidget(speak_row)

        outer.addWidget(self.list_card)

        # ---- profile chips row ------------------------------------------
        chips_row = QHBoxLayout()
        chips_row.setSpacing(8)
        self.profile_label = QLabel(self.tr("Profile"))
        chips_row.addWidget(self.profile_label)
        self.chips_wrap = QWidget()
        self.chips_flow = FlowLayout(self.chips_wrap, needAni=False)
        self.chips_flow.setContentsMargins(0, 0, 0, 0)
        self.chips_flow.setHorizontalSpacing(6)
        self.chips_flow.setVerticalSpacing(6)
        chips_row.addWidget(self.chips_wrap, 1)
        self.change_settings_link = LinkButton(self.tr("Change…"))
        self.change_settings_link.clicked.connect(lambda: self._on_open_settings())
        chips_row.addWidget(self.change_settings_link)
        outer.addLayout(chips_row)

        # ---- hardware warning banner --------------------------------------
        self.warning_frame = QFrame()
        wl = QVBoxLayout(self.warning_frame)
        wl.setContentsMargins(14, 12, 14, 12)
        self.warning_label = QLabel()
        self.warning_label.setWordWrap(True)
        wl.addWidget(self.warning_label)
        # Shown only while no Hugging Face token is found (the banner's
        # unchanged token line); opens the setup dialog. Local only: the
        # banner never reaches the network.
        self.hf_setup_link = LinkButton(self.tr("Set up speaker identification…"))
        self.hf_setup_link.setAccessibleName(self.hf_setup_link.text())
        self.hf_setup_link.clicked.connect(lambda: self._open_hf_access_dialog())
        self.hf_setup_link.setVisible(False)
        wl.addWidget(self.hf_setup_link, 0, Qt.AlignmentFlag.AlignLeading)
        self.warning_frame.setVisible(False)
        outer.addWidget(self.warning_frame)

        # ---- result card ---------------------------------------------------
        self.done_card = DoneCard(tok, ElidingLabel())
        self.done_card.detailsToggled.connect(lambda _shown: self._refresh_result_panel())
        self.done_card.setVisible(False)
        outer.addWidget(self.done_card)

        # ---- action row ---------------------------------------------------
        # A widget, not a bare layout: _place_action_bar() moves it below the
        # result card.
        self.action_bar = QWidget()
        action_row = QHBoxLayout(self.action_bar)
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(12)
        self.run_btn = FocusRingButton(self.tr("▶  Start"))
        self.run_btn.clicked.connect(self._on_run_clicked)
        action_row.addWidget(self.run_btn)

        action_row.addStretch(1)
        # Eliding: status text is content-driven ("Exported <filename>",
        # error codes, long translated stage names) -- as a plain QLabel a
        # long message would raise the window's minimum width mid-run and
        # Qt would grow the window under the user. It word-wraps (up to 3
        # lines, see WrappingStatusLabel) so a long translated message is
        # never cut mid-sentence; only an unbreakable one (a long filename)
        # still elides in the middle, keeping its trailing extension.
        self.status_label = WrappingStatusLabel()
        action_row.addWidget(self.status_label)
        outer.addWidget(self.action_bar)

        # ---- progress bar + overall % + timing ---------------------------
        # percent_label used to sit directly next to status_label in the
        # action row above -- two bare numbers side by side with nothing
        # distinguishing them (e.g. "Speech recognition: 16%   10%"), which
        # read like a typo/duplicate rather than two different things (a
        # stage-relative % vs. the whole job's %). Moved below the bar, on
        # its own row, paired with an explicit "Overall progress" caption --
        # status_label (stage-specific) stays in the action row above the
        # bar, spatially and textually separated from the overall %. Text
        # format of percent_label itself ("NN%", no prefix) is unchanged --
        # tests/test_progress_math.py asserts exact equality against it.
        self.progress_bar = ProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        outer.addWidget(self.progress_bar)
        # Busy signal for the Start-time access check (UX review L6): the
        # same IndeterminateProgressBar the setup dialog shows while it
        # checks, swapped in for the (idle) determinate bar at the same
        # height so nothing moves. Shown only by _set_start_check_busy().
        self.check_busy_bar = IndeterminateProgressBar(start=False)
        self.check_busy_bar.setFixedHeight(4)
        self.check_busy_bar.setAccessibleName(self.tr("Checking access to the speaker model…"))
        self.check_busy_bar.setVisible(False)
        outer.addWidget(self.check_busy_bar)

        overall_row = QHBoxLayout()
        overall_row.setSpacing(6)
        self.overall_caption = QLabel(self.tr("Overall progress"))
        overall_row.addWidget(self.overall_caption)
        self.percent_label = QLabel("0%")
        overall_row.addWidget(self.percent_label)
        overall_row.addStretch(1)
        outer.addLayout(overall_row)

        self.timing_label = QLabel("")
        outer.addWidget(self.timing_label)

        # ---- result actions (in the card) and the log --------------------
        self.open_transcript_btn = FocusRingButton(self.tr("Open transcript"))
        self.open_transcript_btn.clicked.connect(self._open_transcript_window)
        self.rename_speakers_btn = FocusRingButton(self.tr("Rename speakers…"))
        self.rename_speakers_btn.clicked.connect(self._open_rename_dialog)
        self.export_docx_btn = FocusRingButton(self.tr("Export as DOCX"))
        self.export_docx_btn.clicked.connect(self._export_docx)
        self.export_pdf_btn = FocusRingButton(self.tr("Export as PDF"))
        self.export_pdf_btn.clicked.connect(self._export_pdf)
        # PII masking: hidden entirely (not just disabled) unless
        # Settings -> "PII masking" is on -- see _update_export_redacted_visibility().
        self.export_redacted_btn = FocusRingButton(self.tr("Export redacted"))
        self.export_redacted_btn.clicked.connect(self._export_redacted)
        self.open_result_btn = FocusRingButton(self.tr("Open folder"))
        self.open_result_btn.clicked.connect(self._open_output_folder)
        self.done_card.adopt_actions(self.open_transcript_btn, [
            self.rename_speakers_btn, self.export_docx_btn, self.export_pdf_btn,
            self.export_redacted_btn, self.open_result_btn])

        self.result_card = Card(tok)
        result_lay = QVBoxLayout(self.result_card)
        result_lay.setContentsMargins(0, 0, 0, 0)
        result_lay.setSpacing(0)

        result_head = QWidget()
        rh = QHBoxLayout(result_head)
        rh.setContentsMargins(16, 9, 16, 9)
        self.result_title = QLabel(self.tr("Log"))
        rh.addWidget(self.result_title)
        rh.addStretch(1)
        result_lay.addWidget(result_head)
        self._result_head_sep = row_divider(tok)
        result_lay.addWidget(self._result_head_sep)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFrameShape(QFrame.Shape.NoFrame)
        self.log_text.setFont(mono)
        self.log_text.setFixedHeight(168)
        result_lay.addWidget(self.log_text)
        outer.addWidget(self.result_card)

        outer.addStretch(1)

        tab_order = [self.hf_setup_link, self.run_btn, self.open_transcript_btn, self.rename_speakers_btn,
                     self.export_docx_btn, self.export_pdf_btn, self.export_redacted_btn, self.open_result_btn,
                     self.done_card.details_btn, self.log_text]
        for before, after in zip(tab_order, tab_order[1:]):
            QWidget.setTabOrder(before, after)

        # Plain container widgets laid edge-to-edge inside the cards. This
        # tab's selector-less stylesheet (apply_theme) hands the page
        # background to every descendant, and a plain QWidget
        # paints it: as opaque rectangles over the card, hiding the card's
        # own colour and cutting its rounded corners square. apply_theme()
        # makes these transparent instead (the setting cascades to their
        # children, e.g. the Speakers stepper's value label).
        self._card_fill_widgets = (save_row, speak_row, self.queue_list_widget, result_head)

        self._update_run_button_state()
        self._set_open_result_enabled(False)
        self._set_transcript_button_enabled(False)
        self._set_rename_button_enabled(False)
        self._set_export_docx_button_enabled(False)
        self._set_export_pdf_button_enabled(False)
        self._set_export_redacted_button_enabled(False)
        self._update_export_redacted_visibility()
        self._update_queue_ui()
        self.apply_theme(self.dark)
        self._sync_accessibility()

    def _sync_accessibility(self):
        """Screen-reader names for the header buttons (a ClickableFrame has no
        text of its own) and the Speakers segmented control, taken from the
        visible, already-translated label texts; re-run by retranslate_ui()."""
        self.live_btn.setAccessibleName(self.live_btn_label.text())
        self.settings_btn.setAccessibleName(self.settings_text.text())
        self.speakers_control.segment.setAccessibleName(self.speakers_label.text())
        self.output_dir_edit.setAccessibleName(self.save_label.text())
        self.log_text.setAccessibleName(self.result_title.text())

    # -------------------------------------------------------------- settings I/O

    def _load_from_settings(self):
        s = store.load_settings()
        self.output_dir_edit.setText(s.get("output_dir", ""))

        mode = s.get("speaker_mode")
        if mode not in ("auto", "exact", "range"):
            # Migrate an older settings.json (pre-redesign schema had no
            # speaker_mode key; exact/range mode was implied by which of
            # speakers/min_speakers/max_speakers were non-empty).
            if s.get("min_speakers") or s.get("max_speakers"):
                mode = "range"
            elif s.get("speakers"):
                mode = "exact"
            else:
                mode = "auto"
        try:
            speakers_val = s.get("speakers")
            speakers_int = int(speakers_val) if speakers_val not in (None, "") else int(s.get("min_speakers") or 2)
        except (TypeError, ValueError):
            speakers_int = 2
        self.speakers_control.set_state(mode, speakers_int)

    def _collect_own(self):
        return {
            "output_dir": self.output_dir_edit.text().strip(),
            "speaker_mode": self.speakers_control.mode(),
            "speakers": str(self.speakers_control.value()),
        }

    def _persist(self):
        # Read-modify-write against the file rather than a long-lived
        # in-memory copy: TaskTab and SettingsTab are independent components
        # each free to save at any time, and each only ever *sets* the keys
        # it owns here, so a stale cached copy of the *other* component's
        # keys would otherwise get written back and clobber whatever it
        # saved last.
        s = store.load_settings()
        s.update(self._collect_own())
        store.save_settings(s)

    def _on_output_dir_text_changed(self, text):
        self.outputDirChanged.emit(text.strip())
        self._persist()

    def _on_speakers_changed(self):
        self._persist()
        # Exact = 1 needs no HF_TOKEN (diarization is skipped), so the
        # warning banner depends on this control too -- see _revalidate().
        self._revalidate()

    # -------------------------------------------------------------- file selection

    def _browse_audio(self):
        def _glob(extensions):
            return " ".join(f"*{e}" for e in sorted(extensions))

        # Combined filter first (the default the dialog opens with), then
        # one group per kind. Literal tr() calls per filter -- see
        # _stage_title() for why dict-indexed tr() doesn't get extracted.
        filters = ";;".join([
            self.tr("Audio and video files ({exts})").format(exts=_glob(MEDIA_EXTENSIONS)),
            self.tr("Audio files ({exts})").format(exts=_glob(AUDIO_EXTENSIONS)),
            self.tr("Video files ({exts})").format(exts=_glob(VIDEO_EXTENSIONS)),
            self.tr("All files (*.*)"),
        ])
        paths, _ = QFileDialog.getOpenFileNames(
            self, self.tr("Choose audio or video files"), dialog_dirs.start_dir(), filters)
        if paths:
            dialog_dirs.remember(paths[0])
            self._on_files_chosen(paths)

    def _on_file_chosen(self, path):
        """Makes `path` the single "current file" -- the exact same
        single-slot state (`self.audio_path`, dropzone display, output dir
        default) TaskTab had before the Phase A #6 batch queue existed.
        Batch-queue scope decision ("no historical per-file result
        browsing"): whichever call last reassigns
        `self.audio_path` here becomes the only file "Rename speakers…",
        "Export as DOCX" and "Open transcript" can act on -- there is no
        queue history view to click back into an earlier finished file's
        results afterwards. Its TXT/SRT/JSON/VTT are still fully and
        correctly written to disk either way; a user wanting an older
        batch member's output after the GUI has moved on re-opens it from
        Explorer, same as opening any past run's output today."""
        self.audio_path = path
        self.dropzone.set_file(path)
        if not self.output_dir_edit.text().strip():
            self._autofilled_output_dir = os.path.dirname(path)
            self.output_dir_edit.setText(self._autofilled_output_dir)
        self._persist()
        self._update_run_button_state()
        self._refresh_status_idle()
        self._revalidate()

    def _is_live_active(self):
        """A Live recording is running or its threads are still settling."""
        return self._live_capture_worker is not None or self._live_transcribe_worker is not None

    def _can_clear_selection(self):
        """Clearing never touches a running pipeline: while a batch run or
        its summary is busy the current file IS the running one, and while
        Live records, its session may still become the current file."""
        return not self._is_busy() and not self._is_live_active()

    def _update_clear_selection_button(self):
        self.dropzone.set_clear_allowed(self._can_clear_selection())
        self.dropzone.set_clear_discards(self._is_kept_live_recording(self.audio_path))

    def _is_kept_live_recording(self, path):
        """`path` is a raw Live WAV this app recorded that still exists --
        i.e. not yet transcribed successfully (that deletes it)."""
        return self._is_live_recording_path(path) and os.path.isfile(path)

    def _unsaved_live_recordings(self):
        """Raw Live WAVs among the selection (current or queued) that still
        exist: each lives only in %TEMP% and nothing else points at it."""
        paths = [self.audio_path] + [item.path for item in self._batch_queue]
        return [p for p in paths if self._is_kept_live_recording(p)]

    def _has_unsaved_live_recording(self):
        return bool(self._unsaved_live_recordings())

    def _confirm_discard_live_recording(self, count=1):
        """`count`: how many kept raw Live WAVs this Discard deletes -- the
        drop zone's clear button discards the current one AND every queued
        one at once, so the question must say how many."""
        #: %n is the number of kept live recordings that will be deleted.
        title = self.tr("Discard %n live recording(s)?", "", count)
        #: %n is the number of kept live recordings that will be deleted.
        text = self.tr(
            "%n live recording(s) haven't been transcribed yet and aren't saved anywhere else. "
            "Discarding deletes them permanently.\n\nDiscard?", "", count)
        reply = QMessageBox.question(
            self, title, text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        return reply == QMessageBox.StandardButton.Yes

    def _delete_live_recordings(self, paths):
        """Deletes raw Live WAVs the user chose to discard. Returns the paths
        that could NOT be deleted (empty = all gone); on a failure (file
        locked) says so in the status line -- the retention limit still
        removes the file later. The caller drops the deleted ones from the
        selection either way (_drop_from_selection)."""
        failed = [p for p in paths if not live_capture.remove_live_recording(p)]
        if failed:
            self.status_label.setText(self.tr(
                "Couldn't delete the live recording (it may be in use). "
                "Scribby deletes it automatically later."))
        return failed

    def _drop_from_selection(self, gone_paths):
        """Removes files that no longer exist (expired or discarded) from the
        current file and the queue. If the current file is among them and
        nothing is running, the first remaining queued file becomes current
        (not started -- same as a pick); with nothing queued the selection is
        reset. True if anything changed. Never touches the file of a running
        batch run."""
        gone = {os.path.normcase(os.path.abspath(p)) for p in gone_paths if p}

        def is_gone(p):
            return bool(p) and os.path.normcase(os.path.abspath(p)) in gone

        touched = False
        queue = [item for item in self._batch_queue if not is_gone(item.path)]
        if len(queue) != len(self._batch_queue):
            self._batch_queue = queue
            self._update_queue_ui()
            touched = True
        if is_gone(self.audio_path) and not self._is_busy():
            touched = True
            if self._batch_queue:
                nxt = self._batch_queue.pop(0)
                self._update_queue_ui()
                self._batch_active = bool(self._batch_queue)
                self.audio_path = None
                self._on_file_chosen(nxt.path)
            else:
                self._reset_file_selection()
        return touched

    def _selection_is_finished_run(self):
        """The current file is the one the last run (success, error or Stop)
        already processed, nothing is queued behind it and nothing is
        running. A new pick then replaces it instead of queueing behind it:
        queueing would make Start re-run the finished file first. A raw
        Live WAV kept after a failed/cancelled run is excluded -- it exists
        only in %TEMP%, so it is never silently replaced (the clear button
        then reads "Discard live recording" and asks first)."""
        if self._is_busy() or self._is_live_active() or self._batch_queue:
            return False
        if not self.audio_path or self._run_snapshot is None or not self._run_snapshot.audio_path:
            return False
        if not self._last_run_was(self.audio_path):
            return False
        return not (self._is_live_recording_path(self.audio_path) and os.path.isfile(self.audio_path))

    def _last_run_was(self, path):
        last = self._run_snapshot.audio_path if self._run_snapshot else None
        return bool(path and last) and (
            os.path.normcase(os.path.abspath(last)) == os.path.normcase(os.path.abspath(path)))

    def _reset_file_selection(self):
        """Back to "no file picked": current file, not-yet-started queue and
        an untouched auto-filled "Save to" folder. Deliberately keeps the
        last run's log, progress and result buttons (Open folder, Open
        transcript, Rename/Export): those act on `self._run_snapshot`, not
        on the selection, and the next Start resets them anyway."""
        self.audio_path = None
        self.dropzone.clear_file()
        if self._batch_queue:
            self._batch_queue = []
            self._update_queue_ui()
        self._batch_active = False
        self._hold_queue_after_stop = False
        self._active_run_settings = None
        if (self._autofilled_output_dir is not None
                and self.output_dir_edit.text().strip() == self._autofilled_output_dir):
            self.output_dir_edit.setText("")
        self._autofilled_output_dir = None
        self._persist()
        self._update_run_button_state()
        self._refresh_status_idle()

    def _on_clear_selection(self):
        """The drop zone's clear (x) button. A no-op while busy or Live is
        recording (the button is hidden then; this guards a click that
        races the state change)."""
        if not self._can_clear_selection():
            return
        live = self._unsaved_live_recordings()
        if live:
            # User decision 2026-11-07 (option C): a kept Live WAV stays
            # until a successful retry, this explicit Discard, or the
            # retention limit. Clearing it from the selection is the
            # Discard -- keeping an unreachable copy in %TEMP% would only
            # be a privacy liability.
            if not self._confirm_discard_live_recording(len(live)):
                return
            failed = self._delete_live_recordings(live)
            if failed:
                # Some were deleted, some are locked: drop the deleted ones
                # (the selection must never point at a file that is gone),
                # keep the locked ones selectable so Discard can be retried.
                # The status line already says what happened.
                status = self.status_label.text()
                self._drop_from_selection([p for p in live if p not in failed])
                self.status_label.setText(status)
                self._update_clear_selection_button()
                return
            self._reset_file_selection()
            self.status_label.setText(self.tr("Live recording discarded"))
            return
        self._reset_file_selection()

    def _on_files_chosen(self, paths):
        """Handles one or more newly-arrived audio files -- both drag-drop
        (DropZone.filesDropped) and Browse (getOpenFileNames) funnel through
        here now, always with a list, even for a single file.

        Nothing staged yet (no current file AND nothing already queued):
        the first arrival becomes the current file via _on_file_chosen(),
        exactly like a single-file drop always has; any further arrivals in
        the same batch join the queue. Otherwise -- a file is already
        staged, running, or already queued -- every arrival is simply
        appended to the queue instead ("add more files to the batch")
        without touching whatever is already current/running; this applies
        equally whether idle-with-a-file-picked or actively processing, so
        dropping more files onto an in-progress run doesn't get treated as
        replacing the run.

        Per-file Settings snapshot (QA, 2026-09-14): every path that
        actually joins `self._batch_queue` here gets its own Settings
        snapshot (`self.settings_tab.collect()`) taken at THIS moment, not
        re-read later when the file auto-starts (see QueuedFile,
        _build_args()). The first arrival, if it becomes the current file
        instead of joining the queue, does NOT get a snapshot -- it isn't
        queued, so it keeps behaving exactly as a manually-picked file
        always has: whatever's in Settings when the user actually clicks
        Run is what applies.

        Exception (2026-11-05): a current file the last run already
        finished is not "staged" -- see _selection_is_finished_run(). It is
        replaced as if the user had cleared it first."""
        if not paths:
            return
        if self._selection_is_finished_run():
            self._reset_file_selection()
        if self.audio_path is None and not self._batch_queue:
            first, rest = paths[0], list(paths[1:])
            self._on_file_chosen(first)
            paths = rest
        if paths:
            sc = self.settings_tab.collect()
            self._batch_queue.extend(QueuedFile(p, dict(sc)) for p in paths)
            self._batch_active = True
        self._update_queue_ui()

    # ------------------------------------------------------------- live mode

    def _on_open_live_window(self):
        """Mirrors _open_transcript_window exactly in shape -- lazy
        construction, reused on every later open. No consent check here:
        opening the window is harmless chrome, consent stays gated on the
        actual Start click inside it (_on_start_live_clicked)."""
        if self._live_window is None:
            self._live_window = LiveTranscriptionWindow(th.tokens(self.dark), self.dark, parent=self)
            self._live_window.startRequested.connect(self._on_start_live_clicked)
            self._live_window.stopRequested.connect(self._on_stop_live_clicked)
            self._live_window.summaryRequested.connect(self._on_live_summary_requested)
            self._live_window.close_guard = self._confirm_close_live_window
            self._live_window.download_texts = self._download_texts
            self._live_window.set_model_download(None, None)
        self._live_window.show()
        self._live_window.raise_()
        self._live_window.activateWindow()

    def _confirm_close_live_window(self):
        """LiveTranscriptionWindow.close_guard. While the microphone is being
        recorded, closing the Live window asks first (default No, so an
        accidental close changes nothing). Yes = exactly the Stop button: the
        session is then transcribed as usual. Not recording, already
        stopping, or the app closing (MainWindow.closeEvent owns that case):
        just close."""
        if self.app_closing or self._live_stopping or self._live_capture_worker is None:
            return True
        reply = QMessageBox.question(
            self._live_window or self, self.tr("Stop recording?"),
            self.tr(
                "Scribby is still recording from your microphone. Closing this window "
                "stops the recording; what was recorded so far is then transcribed as usual.\n\n"
                "Stop recording and close this window?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return False
        self._on_stop_live_clicked()
        return True

    @staticmethod
    def _is_live_recording_path(path):
        """A raw session WAV this app recorded itself (right directory AND
        right name) -- never a file the user picked, even a same-named one
        elsewhere."""
        if not path:
            return False
        folder = os.path.normcase(os.path.abspath(os.path.dirname(path)))
        return (folder == os.path.normcase(os.path.abspath(LIVE_RECORDINGS_TEMP_DIR))
                and live_capture.is_live_recording_name(os.path.basename(path)))

    # How often the running app re-checks the Live WAV retention limit. The
    # limit can therefore be overrun by at most this much while the app is
    # open (a few minutes on 24 h).
    LIVE_RETENTION_CHECK_INTERVAL_MS = 10 * 60 * 1000

    def start_live_retention_checks(self):
        """Enforces live_capture.LIVE_FAILED_RETENTION_HOURS while the app
        stays open (the startup sweep in main() only covers app starts).
        Called by main() only -- never from __init__, so constructing a
        TaskTab in a test never scans a temp directory."""
        if self._live_retention_timer is None:
            self._live_retention_timer = QTimer(self)
            self._live_retention_timer.setInterval(self.LIVE_RETENTION_CHECK_INTERVAL_MS)
            self._live_retention_timer.timeout.connect(self._expire_retained_live_recordings)
        self._live_retention_timer.start()

    def _expire_retained_live_recordings(self):
        """Deletes raw Live WAVs in LIVE_RECORDINGS_TEMP_DIR older than the
        retention limit -- the same exact-name sweep as at startup, without
        touching chunk dirs (chunks_root=None). Never the file a batch run
        is using right now or the Live session being recorded. A deleted
        file that was current or queued is dropped from the selection, and
        the status line says why."""
        in_use = []
        if self._is_busy() and self._run_snapshot is not None:
            in_use.append(self._run_snapshot.audio_path)
        if self._is_live_active():
            in_use.append(self._live_session_wav_path)
        removed = live_capture.sweep_stale_live_leftovers(LIVE_RECORDINGS_TEMP_DIR, None, exclude=in_use)
        if not removed:
            return
        # Something queued behind an expired current recording becomes the
        # current file (not started -- same as a pick).
        if self._drop_from_selection(removed):
            self.status_label.setText(self.tr(
                "Your live recording was deleted: it was kept for %n hour(s) without being transcribed.",
                "", live_capture.LIVE_FAILED_RETENTION_HOURS))
        self._update_clear_selection_button()

    def _live_consent_already_acknowledged(self):
        """The CURRENT wording was acknowledged: the flag alone is not enough
        once the text changed (an older acknowledgement has a lower or no
        live_consent_version -- the dialog is shown again, once)."""
        s = self.settings_tab.settings
        version = s.get("live_consent_version")
        if not isinstance(version, int) or isinstance(version, bool):
            version = 0
        return bool(s.get("live_consent_acknowledged")) and version >= LIVE_CONSENT_VERSION

    def _live_consent_title(self):
        # Shown BEFORE recording starts (it only starts after OK).
        return self.tr("Before you record")

    def _live_consent_text(self):
        """The consent dialog body: a draft pending legal review (see the
        comment above LIVE_RECORDINGS_TEMP_DIR). Three paragraphs = three
        catalog messages: the recording-consent warning, what is stored
        where ({folder}), and the raw recording's retention (%n hours) plus
        network use. Changing ANY of these English strings (or the title)
        means bumping LIVE_CONSENT_VERSION -- test_live_consent_version.py
        fails until you do."""
        #: DRAFT LEGAL WORDING awaiting legal review (recording-consent
        #: warning). Translate faithfully and conservatively: do not soften
        #: or strengthen any obligation, keep the "may be restricted or
        #: illegal" hedge. Any English change after legal review requires
        #: re-translating this message in every locale.
        warning = self.tr(
            "Live mode records new audio from your microphone, including the "
            "voices of anyone else on the call or in the room -- not just your "
            "own. They may not know this is happening, and recording other "
            "people without their knowledge or consent may be restricted or "
            "illegal where you are (recording-consent laws vary by country and "
            "state, and by context -- a casual conversation is often treated "
            "differently than a work call). Getting the appropriate consent from "
            "everyone being recorded is your responsibility, not something this "
            "app verifies for you.")
        #: DRAFT LEGAL WORDING awaiting legal review (what is stored where,
        #: must match what the app really does). {folder} is the Live
        #: recordings temp folder path (keep it). The quoted “Save to” and
        #: “Recognize speakers across recordings” are UI labels: use this
        #: locale's translation of those labels. Any English change after
        #: legal review requires re-translating this message in every locale.
        storage = self.tr(
            "Preview clips in the temp folder are deleted when you stop. The "
            "recording is saved in {folder}, with its transcript and summaries "
            "unless you set a “Save to” folder (Live-window summaries always stay "
            "there). Scribby never deletes transcripts or summaries "
            "automatically. With “Recognize speakers across recordings” on (off "
            "by default), everyone's voice data is saved too.").format(
                folder=LIVE_RECORDINGS_TEMP_DIR)
        #: DRAFT LEGAL WORDING awaiting legal review (retention and network
        #: promise, must match what the app really does). %n is
        #: live_capture.LIVE_FAILED_RETENTION_HOURS, {minutes} is how often
        #: the running app re-checks it (keep both). Any English change after
        #: legal review requires re-translating this message in every locale.
        retention = self.tr(
            "The raw recording is deleted once it is transcribed; "
            "otherwise it is kept for a retry until you discard it or %n hour(s) "
            "after recording ended (checked only while Scribby is open, at start "
            "and every {minutes} minutes, so it can stay longer). "
            "Audio and transcripts never leave this device; Scribby goes online "
            "only for model downloads and their integrity checks (huggingface.co) "
            "and for update checks (api.github.com). "
            "Shown once (again if it changes).",
            "", live_capture.LIVE_FAILED_RETENTION_HOURS).format(
                minutes=self.LIVE_RETENTION_CHECK_INTERVAL_MS // 60000)
        return "\n\n".join((warning, storage, retention))

    def _show_live_consent_dialog(self):
        """Returns True if the user acknowledged (and then persists
        live_consent_acknowledged=True with live_consent_version =
        LIVE_CONSENT_VERSION), False on cancel. Wording --
        _live_consent_title()/_live_consent_text(), a draft, see the comment
        above LIVE_RECORDINGS_TEMP_DIR."""
        # ConsentDialog (consent_dialog.py), not a QMessageBox: it caps its
        # height at the screen and scrolls the text, so OK/Cancel always stay
        # reachable (the Hindi wording is taller than a 1366x768 laptop at
        # 125 %). Cancel is its default button; Esc/close reject. Tests patch
        # ConsentDialog.exec -- never call a real modal exec() in a test.
        dialog = ConsentDialog(
            self._live_consent_title(), self._live_consent_text(), self.dark, self)
        try:
            accepted = dialog.exec() == QDialog.DialogCode.Accepted
        finally:
            dialog.deleteLater()
        if not accepted:
            return False
        acknowledged = {"live_consent_acknowledged": True, "live_consent_version": LIVE_CONSENT_VERSION}
        self.settings_tab.settings.update(acknowledged)
        # Read-modify-write of just these keys, same as every _persist()
        # here -- writing settings_tab.settings back wholesale (a copy
        # cached at construction) clobbered keys other components saved
        # since, e.g. TaskTab's own output folder.
        s = store.load_settings()
        s.update(acknowledged)
        store.save_settings(s)
        return True

    def _on_start_live_clicked(self):
        if self._live_transcribe_worker is not None or self._live_capture_worker is not None:
            # A previous session's threads haven't exited yet (Stop is
            # still settling) -- starting now would orphan them.
            return
        if not self._live_model_available_or_explain():
            return
        if not self._live_consent_already_acknowledged():
            if not self._show_live_consent_dialog():
                return
        self._start_live_recording()

    def _live_model_available_or_explain(self):
        """False (after a message) when Offline mode is on and the live model
        isn't in the local cache: the engine would only exit 1 right away, so
        the microphone is never opened. Checked before the consent dialog --
        no point agreeing to a recording that can't start. Same cache check
        as the Task tab's "isn't downloaded yet" warning (params.model_cached)."""
        if not self.settings_tab.offline_mode() or params.model_cached(LIVE_MODEL):
            return True
        mb = params.MODEL_DOWNLOAD_MB.get(LIVE_MODEL, 0)
        #: Title of the message shown when Live can't start (see the next message).
        title = self.tr("Can't start live transcription")
        #: {model} is the live speech-recognition model's name ("small"), {mb}
        #: its download size in megabytes. "Offline mode" and "Settings →
        #: General" are UI labels: use the same translation as everywhere else.
        text = self.tr(
            "The live transcription model ({model}) isn't downloaded yet, and Offline mode is on. "
            "Turn off Offline mode in Settings → General to download it (~{mb} MB)."
        ).format(model=LIVE_MODEL, mb=mb)
        QMessageBox.warning(self._live_window or self, title, text)
        return False

    def _start_live_recording(self):
        os.makedirs(LIVE_RECORDINGS_TEMP_DIR, exist_ok=True)
        timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        self._live_session_wav_path = os.path.join(
            LIVE_RECORDINGS_TEMP_DIR, f"{live_capture.LIVE_RECORDING_PREFIX}{timestamp}.wav")

        self._live_window.clear()
        self._live_window.set_recording(True)

        sc = self.settings_tab.collect()
        live_args = build_live_session_args(
            (sc["language"] or "en").strip() or "en", sc["device"], sc["compute_type"])
        # Ownership rule for every live QThread below (and
        # _live_summarize_worker): the reference is released ONLY from its
        # own QThread.finished (_on_live_*_thread_finished), never right
        # after .stop() -- dropping the last Python reference to a QThread
        # that is still running destroys it under the running thread
        # ("QThread: Destroyed while thread is still running", the whole
        # process aborts). stop() only *asks* the thread to wind down.
        self._live_stopping = False
        self._live_capture_error_reported = False
        self._live_download_failure = None
        self._live_transcribe_worker = LiveTranscribeWorker(live_args, offline=self.settings_tab.offline_mode())
        self._live_transcribe_worker.partial_result.connect(self._live_window.set_live_text)
        self._live_transcribe_worker.download_event.connect(self._on_live_download_event)
        # Delivered before the thread's own finished (both queued from run(),
        # in that order), so the worker is still referenced in the handler.
        self._live_transcribe_worker.finished_with_code.connect(self._on_live_engine_finished)
        self._live_transcribe_worker.finished.connect(self._on_live_transcribe_thread_finished)
        self._live_transcribe_worker.start()

        self._live_capture_worker = LiveCaptureWorker(self._live_session_wav_path)
        # window_ready -> _on_live_window_ready (a signal/slot between two
        # threads, delivered through the GUI thread's event loop -- see the
        # rationale in Task 5 of the implementation plan for why this is NOT
        # connected directly to submit_window on the other QThread, which
        # has no event loop of its own).
        self._live_capture_worker.window_ready.connect(self._on_live_window_ready)
        self._live_capture_worker.capture_error.connect(self._on_live_capture_error)
        # Connected up front, not on Stop: a microphone failure mid-recording
        # also ends in session_finished (with what was captured so far).
        self._live_capture_worker.session_finished.connect(self._on_live_session_finished)
        self._live_capture_worker.finished.connect(self._on_live_capture_thread_finished)
        self._live_capture_worker.start()
        self._update_clear_selection_button()

    def _on_live_window_ready(self, index, wav_path):
        if self._live_transcribe_worker is not None and not self._live_stopping:
            self._live_transcribe_worker.submit_window(index, wav_path)

    def _capture_error_message(self, reason, message):
        """(text for {message}, show the try-another-microphone hint?) for a
        LiveCaptureWorker.capture_error (T16 #17): the soundcard mix-format
        case has its own text; an exception with no text (a bare
        AssertionError) no longer leaves {message} empty."""
        if reason == CAPTURE_UNSUPPORTED_FORMAT:
            #: Microphone error, fills {message} in "Microphone error: {message}" and
            #: "Recording from the microphone failed: {message}". The audio driver
            #: reports a sample format Scribby's recording library can't use.
            return self.tr("Scribby can't read audio in this microphone's format."), True
        if message:
            return message, False
        #: Microphone error, fills {message} in "Microphone error: {message}" and
        #: "Recording from the microphone failed: {message}" when Windows reported
        #: the failure without any explanation.
        return self.tr("Windows didn't give a reason"), True

    def _on_live_capture_error(self, reason, message="", error_type=""):
        # Read before stopping: frames_captured is final by the time this
        # signal is emitted (LiveCaptureWorker.run() sets it first).
        worker = self._live_capture_worker
        captured = bool(worker is not None and worker.frames_captured)
        self._live_capture_error_reported = True
        logger.warning("Microphone capture failed: reason=%s, exception=%s", reason, error_type or "?")
        message, show_hint = self._capture_error_message(reason, message)
        self.status_label.setText(self.tr("Microphone error: {message}").format(message=message))
        self._on_stop_live_clicked()
        if captured:
            text = self.tr(
                "Recording from the microphone failed: {message}\n\n"
                "Recording has stopped. The audio recorded before the error will be transcribed."
            ).format(message=message)
        else:
            text = self.tr(
                "Recording from the microphone failed: {message}\n\n"
                "Recording has stopped. No audio was recorded, so there is nothing to transcribe."
            ).format(message=message)
        if show_hint:
            #: Advice under a microphone error. The arrows are the path in Windows
            #: Settings; "Browse…" is the Task tab's button for choosing a file.
            text += "\n\n" + self.tr(
                "Try another microphone (Windows Settings → System → Sound → Input), or record "
                "with another app and open the file with Browse…."
            )
        QMessageBox.warning(self._live_window or self, self.tr("Microphone error"), text)

    def _on_live_engine_finished(self, code):
        """LiveTranscribeWorker.finished_with_code. A non-zero exit while
        recording and with no Stop (a crash, OOM, a missing model offline,
        a failed download, or no engine process at all) used to leave the
        microphone recording with nothing on screen. It now ends the session
        through the Stop path (the WAV goes to the usual batch pass under
        the usual retention rules, chunk dir removed, microphone released,
        buttons back to idle) and says why. Exit 0, or any code after a Stop,
        a microphone error or the app closing (they all stop the worker
        first), changes nothing -- except that a model-download bar left
        running always stops (spec 6.7; a download-failure line stays)."""
        worker = self._live_transcribe_worker
        download_failure, self._live_download_failure = self._live_download_failure, None
        if self._live_window is not None:
            self._live_window.set_model_download(None, None, failure=self._live_line_failure(download_failure))
        if (code == 0 or worker is None or self.app_closing or self._live_stopping
                or self._live_capture_worker is None or worker.stop_requested()):
            return
        detail = worker.last_engine_message()
        failed_to_start = worker.failed_to_start
        logger.warning("Live engine ended with exit code %s while recording; stopping the recording.", code)
        self._on_stop_live_clicked()
        #: Title of the warning shown when the live engine ends on its own
        #: during a recording (the recording is then stopped too).
        title = self.tr("Live transcription stopped")
        if failed_to_start:
            text = self.tr("The live transcription engine could not be started, so recording was stopped.")
        else:
            text = self.tr("The live transcription engine stopped unexpectedly, so recording was stopped.")
            if download_failure is not None:
                # Why: the model download failed (string shared with the
                # Task window); the engine's last line still follows.
                text = f"{text}\n\n{self._download_failure_text(download_failure)}"
        if detail:
            # The engine's own (English, untranslated) last line.
            text = f"{text}\n\n{detail}"
        self.status_label.setText(title)
        QMessageBox.warning(self._live_window or self, title, text)

    def _on_live_download_event(self, event, kind, size_mb):
        """LiveTranscribeWorker.download_event (size_mb -1 = unknown): the
        Live window's own busy bar and line, same texts as the Task window."""
        if self._live_window is None:
            return
        size = None if size_mb is None or size_mb < 0 else size_mb
        if event == "start":
            self._live_download_failure = None
            self._live_window.set_model_download(kind, size)
        elif event == "done":
            self._live_window.set_model_download(None, None)
        elif event in ("failed", "failed_network"):
            # Kept for the «Live transcription stopped» dialog: the engine
            # exits 1 right after this.
            self._live_download_failure = event
            self._live_window.set_model_download(None, None, failure=self._live_line_failure(event))

    @staticmethod
    def _live_line_failure(failure):
        """Which failure the Live window's own line keeps: only the network
        one. The neutral text says "See the details below", and nothing is
        below it in that window -- the «Live transcription stopped» dialog
        carries it, above the engine's last line."""
        return failure if failure == "failed_network" else None

    def _on_stop_live_clicked(self):
        if self._live_stopping:
            return  # second Stop click while the first is still settling
        self._live_window.set_recording(False)
        if self._live_transcribe_worker is None and self._live_capture_worker is None:
            return
        self._live_stopping = True
        self._live_window.set_stopping(True)
        if self._live_transcribe_worker is not None:
            self._live_transcribe_worker.stop()
        if self._live_capture_worker is not None:
            # run() still has to close session.wav (SessionRecorder.close())
            # and emit session_finished -> _on_live_session_finished.
            self._live_capture_worker.stop()

    def _on_live_transcribe_thread_finished(self):
        self._live_transcribe_worker = self._release_finished_thread(self._live_transcribe_worker)
        self._maybe_finish_live_stop()

    def _on_live_capture_thread_finished(self):
        worker = self._live_capture_worker
        nothing_captured = worker is not None and not worker.frames_captured
        self._live_capture_worker = self._release_finished_thread(worker)
        if nothing_captured and not self._live_capture_error_reported and not self._is_busy():
            # Stop right after Start: LiveCaptureWorker already removed the
            # empty WAV and emitted no session_finished, so no batch run
            # starts -- just say why nothing happens (a capture error has
            # its own message box instead).
            self.status_label.setText(self.tr("Nothing was recorded, so there is nothing to transcribe."))
        self._maybe_finish_live_stop()

    @staticmethod
    def _release_finished_thread(worker):
        """Called from a worker's own QThread.finished: run() has returned,
        wait() just lets the thread's last bookkeeping complete (returns
        immediately) so dropping the reference afterwards can't race it."""
        if worker is not None:
            worker.wait()
        return None

    def _retire_thread(self, worker):
        """Called from a batch worker's result handler (finished_with_code/
        finished_ok/...): the run is over as far as the UI is concerned, so
        the caller clears its slot with the returned None -- but run() is
        still on the worker thread's stack, so the reference moves to
        self._finishing_threads until _reap_finished_threads() sees the
        thread's own QThread.finished."""
        if worker is not None:
            self._finishing_threads.append(worker)
        return None

    def _reap_finished_threads(self):
        """Connected to every batch worker's QThread.finished when it is
        started. Releases (via _release_finished_thread) whichever retired
        threads have finished -- the result signal is always handled first,
        both being queued from the same worker thread in that order."""
        still_running = []
        for worker in self._finishing_threads:
            if worker.isFinished():
                self._release_finished_thread(worker)
            else:
                still_running.append(worker)
        self._finishing_threads = still_running

    def _maybe_finish_live_stop(self):
        """Back to idle once BOTH live threads are gone -- whichever exits
        last re-enables Start (it also covers a thread exiting on its own,
        e.g. the live engine crashing, with no Stop click at all)."""
        if self._live_transcribe_worker is not None or self._live_capture_worker is not None:
            return
        self._live_stopping = False
        if self._live_window is not None:
            # Nothing is recording any more, Stop or not -- don't keep
            # showing "Stop" after both threads ended on their own.
            self._live_window.set_recording(False)
            self._live_window.set_stopping(False)
        self._update_clear_selection_button()

    def _on_live_session_finished(self, session_wav_path):
        # Finalization -- Option A of the Live design: a full batch pass
        # through the existing, unmodified
        # TranscribeWorker on the saved recording, as if the user had picked
        # this WAV file manually via DropZone. (No mode switch to reset
        # here anymore -- _on_stop_live_clicked already set recording=False
        # on self._live_window before this handler ever fires, since that
        # call happens synchronously before .stop() is invoked below it.)
        if self.app_closing:
            # The window was closed: no batch run (and no queue entry) for a
            # closing app. MainWindow.closeEvent() disconnects this handler
            # before stopping capture, but a session_finished posted just
            # before the close (Stop or a microphone error a moment earlier)
            # is still delivered after disconnect(). The WAV stays on disk,
            # like after a cancelled run; a later startup sweep removes it
            # once it is older than LIVE_FAILED_RETENTION_HOURS.
            return
        if self._is_busy():
            # A batch run (or its summary) is already using the GPU --
            # queue the recording exactly like a file dropped onto a running
            # job (_on_files_chosen): _maybe_advance_queue() starts it once
            # the current pipeline is done. Starting a second
            # TranscribeWorker here would orphan the running one.
            self._batch_queue.append(QueuedFile(session_wav_path, dict(self.settings_tab.collect())))
            self._batch_active = True
            self._update_queue_ui()
            self.status_label.setText(self.tr(
                "Live recording queued — it will be transcribed after the current run finishes."))
            return
        if self._defer_while_renaming(lambda: self._on_live_session_finished(session_wav_path)):
            return
        if self._is_kept_live_recording(self.audio_path) and not self._same_path(self.audio_path, session_wav_path):
            # A raw WAV kept from an earlier failed/cancelled run is the
            # current file: replacing it would orphan it (no longer
            # retryable or discardable from the UI, yet still in %TEMP%).
            # The new session is transcribed now as always; the kept one
            # goes to the FRONT of the queue (its own ✕ = Discard), so it
            # runs right after -- the same batch semantics a kept WAV has
            # when other files are dropped behind it.
            self._batch_queue.insert(0, QueuedFile(self.audio_path, dict(self.settings_tab.collect())))
            self._batch_active = True
            self._update_queue_ui()
        self.audio_path = session_wav_path
        self.dropzone.set_file(session_wav_path)
        # Tier 1 local check only (no network here): with no token nothing
        # starts and the recording is kept (retention rules unchanged).
        local = hf_access.local_state(self.settings_tab.offline_mode(), self.speakers_control.single_speaker())
        if local.state is hf_access.AccessState.NO_TOKEN:
            self._update_run_button_state()
            code = self._exec_hf_access_dialog(gate=True, initial=local, live=True)
            if code == HfAccessDialog.RESULT_NO_SPEAKERS:
                self._single_speaker_once = True
                try:
                    self._start_transcription_worker()
                finally:
                    self._single_speaker_once = False
            elif code in (int(QDialog.DialogCode.Accepted), HfAccessDialog.RESULT_TRY_ANYWAY):
                # Verified in the dialog, or «Try anyway» (a token was found
                # after the recording stopped and the model is cached, but
                # Hugging Face couldn't be reached).
                self._start_transcription_worker()
            else:
                self.status_label.setText(self.tr(
                    "Stopped. Your live recording is kept in {folder} (deleted automatically after "
                    "%n hour(s)) — press Start to transcribe it, or ✕ to discard it.",
                    "", live_capture.LIVE_FAILED_RETENTION_HOURS).format(
                        folder=os.path.dirname(session_wav_path)))
            return
        self._start_transcription_worker()

    @staticmethod
    def _same_path(a, b):
        return bool(a) and bool(b) and os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))

    # -------------------------------------------------------------- live summary

    def _on_live_summary_requested(self):
        """Generates a one-off summary of everything transcribed so far in
        the live window, via a SEPARATE SummarizeWorker instance from the
        batch flow's self._summarize_worker (see _start_summarization) --
        kept distinct so the two can never clash, even though they won't
        realistically run concurrently."""
        if self._live_summarize_worker is not None:
            return  # one already running (summary_btn is disabled meanwhile too)
        current_text = self._live_window.live_panel.live_text.toPlainText()
        if not current_text.strip():
            return  # summary_btn should already be disabled for blank text

        rows = [{"time": "", "speaker_idx": None, "text": current_text}]
        sc = self.settings_tab.collect()
        model_key = sc.get("summary_model")
        template_key = sc.get("summary_template")
        glossary_text = glossaries.get_glossary_text(sc.get("prompt_preset"))

        if self._live_session_wav_path:
            output_path = os.path.splitext(self._live_session_wav_path)[0] + "_summary.txt"
        else:
            os.makedirs(LIVE_RECORDINGS_TEMP_DIR, exist_ok=True)
            timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
            output_path = os.path.join(LIVE_RECORDINGS_TEMP_DIR, f"live_summary_{timestamp}.txt")

        self._live_window.set_summary("running")
        self._live_summarize_worker = SummarizeWorker(
            rows, model_key, output_path, self.settings_tab.system,
            template_key=template_key, glossary_text=glossary_text,
            offline=self.settings_tab.offline_mode(),
        )
        self._live_summarize_worker.progress.connect(self._on_live_summary_progress)
        self._live_summarize_worker.finished_ok.connect(self._on_live_summary_finished_ok)
        self._live_summarize_worker.finished_error.connect(self._on_live_summary_finished_error)
        self._live_summarize_worker.cancelled.connect(self._on_live_summary_cancelled)
        # Same ownership rule as the live capture/transcribe threads (see
        # _start_live_recording): released on QThread.finished only.
        self._live_summarize_worker.finished.connect(self._on_live_summary_thread_finished)
        self._live_summarize_worker.start()

    def _on_live_summary_progress(self, stage, percent):
        # LiveTranscriptionWindow.set_summary() only distinguishes
        # running/ready/error (a live summary is short, single-shot text,
        # unlike the batch flow's TranscriptWindow.set_summary_progress()
        # percent display). The only thing kept: a live summary warms the
        # GPU for this process too, so the batch status line's first-run
        # hint (see _on_summary_progress) must not show afterwards.
        global _SUMMARY_FIRST_RUN_PENDING
        if stage == "summarize":
            _SUMMARY_FIRST_RUN_PENDING = False

    def _on_live_summary_finished_ok(self, text):
        self._live_window.set_summary("ready", text=text)

    def _on_live_summary_finished_error(self, message):
        self._live_window.set_summary("error", error=message)

    def _on_live_summary_cancelled(self):
        self._live_window.set_summary("idle")

    def _on_live_summary_thread_finished(self):
        self._live_summarize_worker = self._release_finished_thread(self._live_summarize_worker)

    # -------------------------------------------------------------- batch queue

    def _update_queue_ui(self):
        """Rebuilds the small queue card: a one-line count label plus one
        row per not-yet-started queued file with a "remove from queue"
        affordance. Hidden entirely once the queue is empty (0 or 1 file
        total, the common case) -- see the card's construction comment in
        _build_ui for the convention this follows."""
        while self.queue_list_lay.count():
            item = self.queue_list_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        n = len(self._batch_queue)
        self.queue_card.setVisible(n > 0)
        self._refresh_result_panel()
        if n == 0:
            return

        tok = th.tokens(self.dark)
        # %n-based plural, not the previous count!=1 ternary -- see
        # i18n.py for why a naive
        # singular/plural ternary is wrong once Russian (one/few/many) is a
        # real target locale, not just English's one/other.
        self.queue_label.setText(self.tr("%n more file(s) queued", "", n))
        self.queue_label.setStyleSheet(
            f"color: {tok['fg2']}; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        for item in list(self._batch_queue):
            path = item.path
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(8)
            name_lbl = ElidingLabel()
            name_lbl.setFullText(os.path.basename(path), tooltip=path)
            name_lbl.setStyleSheet(f"color: {tok['fg3']}; font-size: 12px; border: none; background: transparent;")
            rl.addWidget(name_lbl, 1)
            remove_btn = FocusRingButton("✕")
            remove_btn.setFixedSize(20, 20)
            remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            # A queued raw Live WAV exists only in %TEMP%: its ✕ discards
            # (deletes) it after a confirmation -- see _remove_from_queue.
            if self._is_kept_live_recording(path):
                remove_text = self.tr("Discard live recording")
            else:
                remove_text = self.tr("Remove from queue")
            remove_btn.setToolTip(remove_text)
            # The "✕" glyph means nothing to a screen reader.
            remove_btn.setAccessibleName(remove_text)
            remove_btn.clicked.connect(lambda _checked=False, p=path: self._remove_from_queue(p))
            remove_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {tok['fg4']}; border: none;
                    border-radius: 4px; font-size: 11px;
                }}
                QPushButton:hover {{ background: {tok['btn']}; color: {tok['stop']}; }}
            """)
            rl.addWidget(remove_btn)
            self.queue_list_lay.addWidget(row)

    def _remove_from_queue(self, path):
        """"✕" affordance on a queued row -- removes one not-yet-started
        file from the queue. Never touches `self.audio_path` or an
        in-flight run; only queued (not current) files can be removed this
        way. Removes only the first matching occurrence in case the same
        path was queued twice (each occurrence is its own QueuedFile with
        its own Settings snapshot -- matching by .path only, same as
        before this dict-of-tuples became a list of records).

        A queued raw Live WAV is discarded instead (confirmation, then the
        file is deleted): dropped from the queue it would be unreachable
        in the UI yet still sit in %TEMP% until the retention limit."""
        if self._is_kept_live_recording(path):
            if not self._confirm_discard_live_recording(1):
                return
            if self._delete_live_recordings([path]):
                return
            self.status_label.setText(self.tr("Live recording discarded"))
        for i, item in enumerate(self._batch_queue):
            if item.path == path:
                del self._batch_queue[i]
                break
        self._update_queue_ui()

    def _clear_batch_queue(self):
        """Stop cancels the whole batch, not just the in-flight file
        (batch-queue scope decision): drops every
        not-yet-started queued file. Called from both Stop branches in
        _on_run_clicked (stopping transcription or stopping summarization),
        since either one ends the current run early.

        Exception: a Live recording queued by _on_live_session_finished
        (the batch was busy when it was finalized) is kept -- unlike a
        user-picked file it exists nowhere else, and the next startup sweep
        would delete it. It is not auto-started either (Stop means stop):
        _maybe_advance_queue makes it the current file once the stopped run
        has ended, so a Start click transcribes it."""
        kept = [item for item in self._batch_queue if self._is_live_recording_path(item.path)]
        if len(kept) != len(self._batch_queue):
            self._batch_queue = kept
            self._update_queue_ui()
        self._hold_queue_after_stop = bool(kept)
        self._batch_active = False

    def _maybe_advance_queue(self):
        """Auto-advance gate: only pops and starts the next queued file once
        the CURRENT file's entire pipeline -- transcription AND
        summarization, if it was enabled for this run -- has reached a
        terminal state. Concretely that means both `self._worker` and
        `self._summarize_worker` are None, which is true at exactly these
        moments: the end of `_on_finished` when summarization was never
        started (disabled, or code != 0, or no rows to summarize), and the
        end of each of `_on_summary_finished_ok`/`_on_summary_finished_error`/
        `_on_summary_cancelled` (the three terminal outcomes once
        summarization *did* start). Calling this from every one of those
        sites -- rather than only from `_on_finished` -- is what prevents the
        next file's transcription from starting while the previous file's
        summarization is still on the GPU, which would defeat the whole
        "GPU doesn't parallelize, so a queue is natural" premise.

        A Stop click already empties `self._batch_queue` itself (see
        `_clear_batch_queue`) before either worker reports its terminal
        state, so this naturally advances to nothing after a Stop even
        though it's still invoked from the same handlers a Stop's
        non-zero exit code / cancellation routes through -- no separate
        "was this a Stop" check needed here.

        Deliberately does NOT condition advancement on the current file's
        own success/failure: a single file's transcription failing (a
        genuinely bad audio file, a transient engine error) advances to the
        next queued file the same as a clean success would, since these are
        independent per-file runs -- only an explicit Stop should end the
        whole batch early.

        Per-file Settings snapshot (QA, 2026-09-14): the popped
        QueuedFile carries the Settings snapshot taken back when this file
        joined the queue (see _on_files_chosen). Staging it on
        self._active_run_settings right before _on_run_clicked() -- rather
        than letting _build_args() re-read self.settings_tab.collect() live
        at start time -- is what stops a toggle flipped between this file
        being queued and it actually starting from silently changing its
        engine args."""
        if self._worker is not None or self._summarize_worker is not None:
            return
        if self._defer_while_renaming(self._maybe_advance_queue):
            return
        if self._hold_queue_after_stop:
            # After a Stop that kept a queued Live recording (see
            # _clear_batch_queue): make it current, don't start it.
            self._hold_queue_after_stop = False
            if self._batch_queue:
                kept = self._batch_queue.pop(0)
                self._update_queue_ui()
                self._on_file_chosen(kept.path)
                # "deleted automatically after", not "kept for up to": the
                # retention check only runs while Scribby is open, so it is
                # a lower bound, not a hard upper one (consent text, D3).
                self.status_label.setText(self.tr(
                    "Stopped. Your live recording is kept in {folder} (deleted automatically after "
                    "%n hour(s)) — press Start to transcribe it, or ✕ to discard it.",
                    "", live_capture.LIVE_FAILED_RETENTION_HOURS).format(
                        folder=os.path.dirname(kept.path)))
            self._show_last_result()
            return
        if not self._batch_queue:
            self._batch_active = False
            self._refresh_result_panel()
            return
        next_item = self._batch_queue.pop(0)
        self._active_run_settings = next_item.settings
        self._update_queue_ui()
        self._on_file_chosen(next_item.path)
        self._on_run_clicked()

    def _browse_output_dir(self):
        path = QFileDialog.getExistingDirectory(
            self, self.tr("Choose a folder to save the result in"), dialog_dirs.start_dir())
        if path:
            dialog_dirs.remember(path)
            self.output_dir_edit.setText(path)
            self._persist()

    def _current_inputs_snapshot(self):
        """What a run started right now would use -- the queued snapshot
        _maybe_advance_queue staged, else live Settings (the same choice
        _build_args() makes)."""
        sc = self._active_run_settings if self._active_run_settings is not None else self.settings_tab.collect()
        return RunSnapshot(
            audio_path=self.audio_path,
            output_dir=self.output_dir_edit.text().strip(),
            translate=bool(sc.get("translate")),
            model=params.effective_model(sc),
        )

    def _expected_output_paths(self, snapshot=None):
        """(folder, txt_path, srt_path) for the name the engine reported for
        that run, or for the default name while none is known (a new run
        may get another one, see output_naming.resolve_output_name).

        Inputs: `snapshot` if given, else the last started run's
        RunSnapshot, else (no run yet) the current field/Settings values."""
        snap = snapshot or self._run_snapshot or self._current_inputs_snapshot()
        if not snap.audio_path:
            return None, None, None
        base = snap.output_name or output_naming.base_output_name(snap.audio_path, snap.translate)
        folder = output_naming.output_folder(snap.audio_path, snap.output_dir, base)
        txt_path = os.path.join(folder, base + "_transcript_speakers.txt")
        srt_path = os.path.join(folder, base + "_transcript_speakers.srt")
        return folder, txt_path, srt_path

    def _expected_summary_path(self):
        """Kept as its own small method rather than a 4th element of
        _expected_output_paths() above -- that function's 3-tuple shape is
        asserted directly by several existing tests
        (tests/test_engine_args.py), and this path is only ever needed by
        the summarization code path below, not by every existing caller of
        _expected_output_paths()."""
        folder, txt_path, _ = self._expected_output_paths()
        if not txt_path:
            return None
        base = os.path.splitext(os.path.basename(txt_path))[0]
        # base already ends in "_transcript_speakers" -- strip that suffix so
        # the summary file reads "<name>.summary.txt", not
        # "<name>_transcript_speakers.summary.txt".
        base = base[: -len("_transcript_speakers")] if base.endswith("_transcript_speakers") else base
        return os.path.join(folder, base + ".summary.txt")

    def _expected_json_path(self, snapshot=None):
        """`<name>_result.json`'s path, matching
        transcribe_with_speakers.py's own naming exactly (see its main(),
        json_path). Kept as its own method rather than a 4th element of
        _expected_output_paths(), same reasoning as _expected_summary_path
        above (that function's 3-tuple shape is asserted by existing
        tests) -- used by the "Rename speakers…" button (Phase A #4) to
        find the JSON to load/rewrite."""
        folder, txt_path, _ = self._expected_output_paths(snapshot)
        if not txt_path:
            return None
        base = os.path.splitext(os.path.basename(txt_path))[0]
        base = base[: -len("_transcript_speakers")] if base.endswith("_transcript_speakers") else base
        return os.path.join(folder, base + "_result.json")

    def _expected_speakers_json_path(self):
        """`<name>_speakers.json`'s path (voice profiles) -- same
        base-name derivation as _expected_json_path() above, only the
        suffix differs. Only ever populated by the engine when
        --speaker-embeddings was passed (see _build_args()); callers must
        tolerate this path simply not existing on disk (opt-in feature
        off, or a run from before this feature existed)."""
        folder, txt_path, _ = self._expected_output_paths()
        if not txt_path:
            return None
        base = os.path.splitext(os.path.basename(txt_path))[0]
        base = base[: -len("_transcript_speakers")] if base.endswith("_transcript_speakers") else base
        return os.path.join(folder, base + "_speakers.json")

    def _expected_vtt_path(self):
        """`<name>_transcript_speakers.vtt`'s path -- same base name as
        the .srt from _expected_output_paths(), only the extension
        differs (see transcribe_with_speakers.py's main(), vtt_path).
        Used by the rename feature to regenerate VTT alongside TXT/SRT."""
        _, _, srt_path = self._expected_output_paths()
        if not srt_path:
            return None
        return os.path.splitext(srt_path)[0] + ".vtt"

    def _expected_docx_path(self):
        """`<name>_transcript_speakers.docx`'s path -- same base name/suffix
        handling (including the "_en" translate suffix, via
        _expected_output_paths()) as _expected_vtt_path() above, only the
        extension differs. Used by the "Export as DOCX…" button
        (DOCX export) to decide where to write
        the export; unlike VTT, DOCX is never generated by the engine, so
        this path only ever gets used on-demand from this GUI, never
        checked against an engine-written file."""
        _, _, srt_path = self._expected_output_paths()
        if not srt_path:
            return None
        return os.path.splitext(srt_path)[0] + ".docx"

    def _expected_pdf_path(self):
        """`<name>_transcript_speakers.pdf`'s path -- same base name/suffix
        handling as _expected_docx_path() above, only the extension differs.
        Used by the "Export as PDF" button; like DOCX, never generated by the
        engine, so this path is
        only ever used on-demand from this GUI."""
        _, _, srt_path = self._expected_output_paths()
        if not srt_path:
            return None
        return os.path.splitext(srt_path)[0] + ".pdf"

    def _expected_redacted_path(self):
        """`<name>_transcript_speakers.redacted.txt`'s path -- same base
        name/suffix handling as _expected_docx_path()/_expected_pdf_path()
        above, only the extension differs. Used by the "Export redacted"
        button (PII masking); like DOCX/PDF, never generated by
        the engine, only on-demand from this GUI, and deliberately a
        SEPARATE file from `<name>_transcript_speakers.txt` -- the plain
        TXT export from _expected_output_paths() is never touched or
        replaced by this feature."""
        _, _, srt_path = self._expected_output_paths()
        if not srt_path:
            return None
        return os.path.splitext(srt_path)[0] + ".redacted.txt"

    def _open_output_folder(self):
        folder, _, _ = self._expected_output_paths()
        if folder and os.path.isdir(folder):
            os.startfile(folder)

    # -------------------------------------------------------------- profile chips

    def _on_settings_changed(self):
        self._update_chips()
        self._revalidate()
        self._update_export_redacted_visibility()

    def _clear_chips(self):
        while self.chips_flow.count():
            w = self.chips_flow.takeAt(0)
            if w:
                # hide() first: deleteLater() only runs once control is back
                # in the event loop, and until then a taken-out chip still
                # paints -- never laid out again, so at QWidget's default
                # 640x480 -- as a wide strip behind the new chips (UX
                # follow-up 2026-11-04; construction rebuilds them twice
                # before the loop even starts).
                w.hide()
                w.deleteLater()

    def _update_chips(self):
        tok = th.tokens(self.dark)
        self._clear_chips()
        sc = self.settings_tab.collect()
        # "GPU (cuda)", "CPU", "VAD", the model/precision names and the
        # language codes stay verbatim in every locale (I18N-GLOSSARY.md,
        # "Kept verbatim").
        device_text = "GPU (cuda)" if sc["device"] == "cuda" else "CPU"
        #: Task tab chip: Settings -> VAD filter is off. Keep "VAD" as is and
        #: keep it short.
        vad_text = "VAD" if sc["vad"] else self.tr("no VAD")
        lang_text = sc["language"]
        if sc.get("second_language") and sc["language"] != "auto":
            lang_text = f"{sc['language']} + {sc['second_language']}"
        #: Task tab chip: the beam size setting, e.g. "beam 5". {size} is the
        #: number. Keep it short.
        beam_text = self.tr("beam {size}").format(size=sc['beam_size'])
        model = params.effective_model(sc)
        if model in params.ONNX_MODELS:
            values = [params.ENGINE_NAMES[model], device_text, vad_text]
        else:
            values = [model, sc["compute_type"], beam_text, lang_text, device_text, vad_text]
        if sc.get("translate"):
            #: Task tab chip: Settings -> "Translate to English" is on. "EN" is
            #: the target language code; keep the chip short.
            values.append(self.tr("Translate → EN"))
        if self.settings_tab.offline_mode():
            #: Task tab chip shown while Settings -> General -> Offline mode
            #: is on (no downloads, no network). Keep it one short word.
            values.append(self.tr("Offline"))
        chip_qss = (f"color: {tok['fg3']}; background: {tok['card2']}; border: 1px solid {tok['line2']}; "
                    f"padding: 3px 10px; font-size: 11.5px;")
        for v in values:
            chip = QLabel(v)
            # The design spec's pill (radius 999) as half the chip's real height: Qt's
            # stylesheet engine doesn't clamp an oversized border-radius the
            # way CSS does -- it drops the rounding and draws square corners.
            chip.setStyleSheet(chip_qss)
            chip.ensurePolished()
            chip.setStyleSheet(chip_qss + f" border-radius: {chip.sizeHint().height() // 2}px;")
            self.chips_flow.addWidget(chip)

    # -------------------------------------------------------------- hardware warnings

    def _revalidate(self):
        warnings = []
        fallback = self.settings_tab.whisper_fallback_note()
        if fallback:
            warnings.append("ℹ " + fallback)
        system = self.settings_tab.system or {}
        sc = self.settings_tab.collect()
        model, compute, beam, device = params.effective_model(sc), sc["compute_type"], sc["beam_size"], sc["device"]
        whisper = model not in params.ONNX_MODELS
        detect = not self.speakers_control.single_speaker()
        needed = params.estimate_memory_gb(model, compute, device, detect)

        if device == "cuda":
            if not system.get("cuda_available"):
                warnings.append(self.tr(
                    "⛔ GPU is selected, but no working CUDA was detected — the run will "
                    "almost certainly fail. Switch Device to CPU in Settings → Recognition."
                ))
            else:
                vram = system.get("vram_gb") or 0
                too_small_for_any = whisper and params.estimate_memory_gb("tiny", "int8", device, detect) > vram
                if needed > vram and (not whisper or too_small_for_any):
                    #: {engine} is GigaAM or Parakeet, which have no smaller
                    #: model to pick, or Whisper when even its smallest does not fit.
                    warnings.append(self.tr(
                        "⛔ {engine} needs ~{needed} GB of video memory, and this graphics card has "
                        "{vram} GB. Switch Device to CPU in Settings → Recognition."
                    ).format(engine=params.ENGINE_NAMES.get(model, "Whisper"), needed=i18n.format_decimal(needed),
                             vram=i18n.format_decimal(vram)))
                elif needed > vram:
                    warnings.append(self.tr(
                        "⛔ Expected load ~{needed} GB exceeds available VRAM "
                        "({vram} GB). Pick a lighter model or a cheaper precision."
                    ).format(needed=i18n.format_decimal(needed), vram=i18n.format_decimal(vram)))
                alone = params.estimate_memory_gb(model, compute, device, False)
                if needed > vram >= alone:
                    #: Added after a "not enough video memory" warning. "Speakers"
                    #: and "Exact" are the control's label and option on the Task tab.
                    warnings[-1] += " " + self.tr(
                        "If the recording has one speaker, set Speakers to “Exact” and 1: "
                        "without speaker detection it needs ~{needed} GB."
                    ).format(needed=i18n.format_decimal(alone))
                elif vram * 0.85 < needed <= vram:
                    warnings.append(self.tr(
                        "⚠ Expected load ~{needed} GB is close to the VRAM limit "
                        "({vram} GB). Keep other heavy apps closed."
                    ).format(needed=i18n.format_decimal(needed), vram=i18n.format_decimal(vram)))
        else:
            if whisper and compute in ("float16", "int8_float16"):
                warnings.append(self.tr(
                    "⛔ float16 isn't supported on CPU — pick int8 (fast) "
                    "or float32 (slow and very heavy)."
                ))
            if model in ("medium", params.TURBO_MODEL, "large-v2", "large-v3"):
                warnings.append(self.tr(
                    "⚠ Model {model} runs very slowly on CPU: an hour of audio can "
                    "take several hours to process."
                ).format(model=model))
            ram = system.get("ram_gb")
            if ram and needed > ram * 0.7:
                warnings.append(self.tr(
                    "⚠ Expected load ~{needed} GB is large for {ram} GB of RAM — "
                    "the system may start swapping and hang."
                ).format(needed=i18n.format_decimal(needed), ram=i18n.format_decimal(ram)))

        if model == params.TURBO_MODEL and "hi" in (sc["language"], sc["second_language"]):
            warnings.append(self.tr(
                "⚠ Model {model} is weak on Hindi: it makes more mistakes and can skip "
                "whole sentences. For Hindi, large-v3 is better."
            ).format(model=model))

        if whisper and beam >= 8:
            warnings.append(self.tr("⚠ Beam size {beam} will noticeably slow things down.").format(beam=beam))

        offline = self.settings_tab.offline_mode()
        if not params.model_cached(model, device):
            mb = params.download_mb(model, device)
            model = params.ENGINE_NAMES.get(model, model)
            if offline:
                warnings.append(self.tr(
                    "⛔ Model {model} isn't downloaded yet, and Offline mode is on — the run will fail. "
                    "Turn off Offline mode in Settings → General to download it (~{mb} MB)."
                ).format(model=model, mb=mb))
            else:
                warnings.append(self.tr(
                    "ℹ Model {model} isn't downloaded yet — needs ~{mb} MB and an internet connection."
                ).format(model=model, mb=mb))

        # Saved settings named a summary model that has been removed from the
        # catalog (SettingsTab already switched to the automatic choice for
        # this PC's VRAM -- {new} names it -- and saved that).
        # Shown only while summaries are on: every older settings.json names
        # the old default, also for users who never summarize.
        migration = self.settings_tab.summary_model_migration()
        if migration and sc.get("generate_summary"):
            old_name, new_label = migration
            warnings.append(self.tr(
                "ℹ The summary model {old} is no longer included, for licensing reasons. "
                "Summaries now use {new}; you can choose another model in Settings → Summarization."
            ).format(old=old_name, new=new_label))

        # Same idea as the Whisper "isn't downloaded yet" note above: with the
        # VRAM-based default (qwen35_9b on a big GPU) the first summary can mean
        # a ~6.2 GB download -- say so before the run, not during it.
        pending = self.settings_tab.summary_model_pending_download() if sc.get("generate_summary") else None
        if pending and offline:
            label, gb = pending
            warnings.append(self.tr(
                "⚠ Summary model {model} isn't downloaded yet, and Offline mode is on — no summary "
                "will be made. Turn off Offline mode in Settings → General to download it (~{gb} GB)."
            ).format(model=label, gb=i18n.format_decimal(gb)))
        elif pending:
            label, gb = pending
            warnings.append(self.tr(
                "ℹ Summary model {model} isn't downloaded yet — the first summary downloads "
                "~{gb} GB and needs an internet connection."
            ).format(model=label, gb=i18n.format_decimal(gb)))

        # Exact = 1 skips diarization in the engine (`--speakers 1`), the only
        # thing the token is for -- a user who never set one (or never
        # accepted the pyannote terms) can still transcribe a solo recording.
        # hf_token: the HF_TOKEN env var or the token file `hf auth login`
        # saves -- a local check, no network (the engine reads the same).
        # This text is also what the "Run anyway?" dialog quotes.
        # Not in Offline mode: the token is only needed to DOWNLOAD the gated
        # pyannote pipeline; a cached one loads without it (the engine skips
        # its own token requirement offline too). An uncached pipeline is
        # reported by the engine as a missing model, not a token problem.
        # Structured state (hf_access.local_state, local only -- this runs on
        # every settings change and must never reach the network): Start
        # gates on it, not on this text, and the "Run anyway?" box no
        # longer quotes it (_continue_run_after_gate).
        self._token_state = hf_access.local_state(offline, self.speakers_control.single_speaker())
        self._token_warning = None
        if self._token_state.state is hf_access.AccessState.NO_TOKEN:
            self._token_warning = self.tr(
                "⛔ No Hugging Face token found — diarization won't be able to download its "
                "model. Set the HF_TOKEN environment variable or sign in with “hf auth login”.")
            warnings.append(self._token_warning)
        # A failed Start gate stops applying once speakers no longer need a
        # token (Exact = 1 / Offline) or the current token was verified
        # (e.g. in the setup dialog). Local only, like the rest of this.
        if self._hf_gate_failure is not None and (
                self._token_state.state is hf_access.AccessState.NOT_NEEDED or self._hf_session_verified()):
            self._hf_gate_failure = None
            self._clear_hf_gate_status()

        self._hw_warnings = warnings
        self._render_warning_banner()

    @property
    def hw_warnings(self):
        return self._hw_warnings

    def _render_warning_banner(self):
        tok = th.tokens(self.dark)
        # The setup action: while no token is found (the ⛔ token line), and
        # after any failed Start gate until it passes (L7) -- the batch-pause
        # line says «Fix it», so the fix must be on the page. With no
        # warning text to show, the frame carries the action alone.
        needs_setup = self._token_warning is not None or self._hf_gate_failure is not None
        if not self._hw_warnings and not needs_setup:
            self.warning_frame.setVisible(False)
            return
        has_critical = needs_setup or any(w.startswith("⛔") for w in self._hw_warnings)
        if has_critical:
            border, bg = th.rgba(tok["stop"], 0.4), th.rgba(tok["stop"], 0.08)
        else:
            border, bg = tok["warnLine"], tok["warnBg"]
        self.warning_frame.setStyleSheet(
            f"QFrame {{ border: 1px solid {border}; border-radius: 8px; background: {bg}; }}"
        )
        self.warning_label.setText("\n".join(self._hw_warnings))
        self.warning_label.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")
        self.warning_label.setVisible(bool(self._hw_warnings))
        self.hf_setup_link.setVisible(needs_setup)
        self.warning_frame.setVisible(True)

    # -------------------------------------------------------------- run / stop

    def _is_busy(self):
        """True while either stage of the pipeline (transcription or the
        summarization that follows it) is running -- used to keep the Start/
        Stop button and its "running" styling correct across both stages,
        since a new transcription must not start while summarization is
        still using the GPU (see summarize.py's VRAM-sequencing contract)."""
        return (self._worker is not None or self._summarize_worker is not None
                or self._access_check_worker is not None)

    def _update_run_button_state(self):
        enabled = bool(self.audio_path)
        active = enabled or self._is_busy()
        self.run_btn.setEnabled(active)
        self.run_btn.setCursor(Qt.CursorShape.PointingHandCursor if active else Qt.CursorShape.ArrowCursor)
        self._style_run_button()
        # Every busy/idle transition passes through here.
        self._update_clear_selection_button()

    def _style_run_button(self):
        tok = th.tokens(self.dark)
        running = self._is_busy()
        has_file = bool(self.audio_path)
        self.run_btn.setText(self.tr("■  Stop") if running else self.tr("▶  Start"))
        # One main action at a time: Open transcript once this very file is
        # done, Start for any other file, Stop while something runs.
        rerun = self._card_shown and not running and self._last_run_was(self.audio_path)
        self.done_card.set_accent(not running and (rerun or not has_file))
        if rerun:
            self.run_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                    border-radius: 6px; padding: 8px 21px; font-weight: 600; font-size: 13.5px;
                }}
                QPushButton:hover {{ background-color: {tok['btnHi']}; }}
            """)
            return
        if not has_file and not running:
            self.run_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {tok['seg']}; color: {tok['dis']};
                    border: none; border-radius: 6px; padding: 9px 22px; font-weight: 600; font-size: 13.5px;
                }}
            """)
            return
        base, hover, active_c = (tok["stop"], tok["stop_hover"], tok["stop_active"]) if running \
            else (tok["acc_solid"], tok["acc_solid_hover"], tok["acc_solid_active"])
        self.run_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {base}; color: #ffffff;
                border: none; border-radius: 6px; padding: 9px 22px; font-weight: 600; font-size: 13.5px;
            }}
            QPushButton:hover {{ background-color: {hover}; }}
            QPushButton:pressed {{ background-color: {active_c}; }}
        """)

    def _set_open_result_enabled(self, enabled):
        self.open_result_btn.setEnabled(enabled)
        self.open_result_btn.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _set_transcript_button_enabled(self, enabled):
        self.open_transcript_btn.setEnabled(enabled)
        self.open_transcript_btn.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.open_transcript_btn.setToolTip(
            "" if enabled else self.tr("No transcript available yet — finish a run first."))

    def _set_rename_button_enabled(self, enabled, no_speakers=False):
        """`no_speakers`: disabled because the finished transcript has no
        speaker labels (single speaker), not because there is no result
        yet -- the tooltip says which. Remembered for retranslate_ui()."""
        self._rename_no_speakers = bool(no_speakers) and not enabled
        self.rename_speakers_btn.setEnabled(enabled)
        self.rename_speakers_btn.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        if enabled:
            tooltip = ""
        elif self._rename_no_speakers:
            tooltip = self.tr("This transcript has no speaker labels — there are no speakers to rename.")
        else:
            tooltip = self.tr("No transcript available yet — finish a run first.")
        self.rename_speakers_btn.setToolTip(tooltip)

    def _set_export_docx_button_enabled(self, enabled):
        self.export_docx_btn.setEnabled(enabled)
        self.export_docx_btn.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.export_docx_btn.setToolTip(
            "" if enabled else self.tr("No transcript available yet — finish a run first."))

    def _set_export_pdf_button_enabled(self, enabled):
        self.export_pdf_btn.setEnabled(enabled)
        self.export_pdf_btn.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.export_pdf_btn.setToolTip(
            "" if enabled else self.tr("No transcript available yet — finish a run first."))

    def _set_export_redacted_button_enabled(self, enabled):
        self.export_redacted_btn.setEnabled(enabled)
        self.export_redacted_btn.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.export_redacted_btn.setToolTip(
            "" if enabled else self.tr("No transcript available yet — finish a run first."))

    def _update_export_redacted_visibility(self):
        """PII masking: the button itself is hidden (not merely
        disabled) unless Settings -> "PII masking" is on -- re-reads the
        setting fresh on every call (same "don't trust whatever was true
        when this tab was built" convention as _on_finished()'s sc =
        self.settings_tab.collect() re-read) so flipping the toggle while
        this tab is open takes effect immediately, without needing a
        restart or a new run. Distinct from _set_export_redacted_button_enabled()
        above, which only ever governs enabled/disabled for whenever the
        button IS visible."""
        self.export_redacted_btn.setVisible(bool(self.settings_tab.collect().get("pii_masking_enabled")))

    def _open_rename_dialog(self):
        """Opens the modal "Rename speakers" dialog against the current run's
        expected JSON/TXT/SRT/VTT
        paths. On save, refreshes this tab's own transcript state (reads the
        just-rewritten `_result.json` back via load_transcript_rows() -- NOT
        a re-parse of the regenerated .srt, which is what originally caused
        the "renamed speaker loses its colored badge/filter chip" regression
        this method used to reintroduce on every save) and, if a
        TranscriptWindow is already open, reloads it too -- otherwise it
        would keep showing the pre-rename speaker labels until the user
        closed and reopened it."""
        json_path = self._expected_json_path()
        _, txt_path, srt_path = self._expected_output_paths()
        vtt_path = self._expected_vtt_path()
        # Voice profiles -- re-read fresh rather than trusting
        # whatever was true when the run started, same rationale as
        # _on_finished()'s sc = self.settings_tab.collect() re-read before
        # deciding whether to summarize: the user may have flipped the
        # toggle after the run finished but before opening this dialog.
        speaker_id_enabled = bool(self.settings_tab.collect().get("speaker_id_enabled"))
        speakers_json_path = self._expected_speakers_json_path()
        dialog = RenameSpeakersDialog(
            json_path, txt_path, srt_path, vtt_path, self.dark, parent=self,
            speakers_json_path=speakers_json_path, speaker_id_enabled=speaker_id_enabled,
        )
        self._deferred_starts = []
        try:
            dialog.exec()
        finally:
            deferred, self._deferred_starts = self._deferred_starts, None
        if dialog.saved:
            self._transcript_rows = load_transcript_rows(json_path, srt_path)
            self._set_transcript_button_enabled(bool(self._transcript_rows))
            if self._transcript_window is not None:
                title_hint = os.path.basename(txt_path) if txt_path else None
                self._transcript_window.load_rows(self._transcript_rows, title_hint=title_hint)
        if not self.app_closing:
            for start in deferred:
                start()

    def _defer_while_renaming(self, start):
        """True if "Rename speakers" is open: `start` is then called once it
        closes. A run started under the dialog could overwrite the very files
        it is about to save names into, with no question asked."""
        if self._deferred_starts is None:
            return False
        self._deferred_starts.append(start)
        return True

    def _export_docx(self):
        """Handler for "Export as DOCX" (DOCX only -- PDF has its own
        handler below). Unlike the
        rename dialog, there's no form here: this reads the current run's
        `_result.json` and writes a `.docx` straight away, next to the
        other outputs, overwriting a previous export from an earlier click
        silently (same idempotent-on-repeat-click contract as
        transcript_export.regenerate_exports() during a rename).

        The button is gated the same way rename_speakers_btn is (disabled
        until a `_result.json` actually exists on disk -- see
        _on_finished()), so hitting the "no JSON" branch below is only
        reachable if the file was deleted/moved after the run finished, not
        during ordinary use -- same empty-state convention
        RenameSpeakersDialog already established for that same race."""
        json_path = self._expected_json_path()
        results = transcript_export.load_result_json(json_path)
        if not results:
            QMessageBox.warning(
                self, self.tr("Nothing to export"),
                self.tr(
                    "No transcript result available to export — run a "
                    "transcription first (or check that its _result.json file "
                    "still exists)."),
            )
            return
        docx_path = self._expected_docx_path()
        try:
            transcript_export.export_docx(results, docx_path)
        except OSError as e:
            QMessageBox.warning(
                self, self.tr("Couldn't export DOCX"),
                self.tr(
                    "Export failed while writing to disk: {error}\n\n"
                    "Check that the destination isn't open in another program "
                    "and is writable, then try again.").format(error=e),
            )
            return
        # Display-time bidi stripping of the user-chosen path (strip_bidi_controls).
        self.status_label.setText(self.tr("Exported {filename}").format(
            filename=transcript_export.strip_bidi_controls(os.path.basename(docx_path))))
        self._append_log_line(f"✓ Exported DOCX to {transcript_export.strip_bidi_controls(docx_path)}",
                              success=True)

    def _export_pdf(self):
        """Handler for "Export as PDF". Identical shape to _export_docx()
        above -- same gating, same
        "no form, just read JSON and write the file" flow, same silent-
        overwrite-on-repeat-click contract -- the only difference is which
        transcript_export function and path it calls. See
        transcript_export.export_pdf()'s docstring for the PDF-specific
        parts (Cyrillic font embedding, OSError on a missing/corrupt font)."""
        json_path = self._expected_json_path()
        results = transcript_export.load_result_json(json_path)
        if not results:
            QMessageBox.warning(
                self, self.tr("Nothing to export"),
                self.tr(
                    "No transcript result available to export — run a "
                    "transcription first (or check that its _result.json file "
                    "still exists)."),
            )
            return
        pdf_path = self._expected_pdf_path()
        try:
            transcript_export.export_pdf(results, pdf_path)
        except OSError as e:
            QMessageBox.warning(
                self, self.tr("Couldn't export PDF"),
                self.tr(
                    "Export failed while writing to disk: {error}\n\n"
                    "Check that the destination isn't open in another program "
                    "and is writable, then try again.").format(error=e),
            )
            return
        self.status_label.setText(self.tr("Exported {filename}").format(
            filename=transcript_export.strip_bidi_controls(os.path.basename(pdf_path))))
        self._append_log_line(f"✓ Exported PDF to {transcript_export.strip_bidi_controls(pdf_path)}",
                              success=True)

    def _export_redacted(self):
        """Handler for "Export redacted" (PII masking). Similar
        overall shape as _export_docx()/_export_pdf() above -- reads the
        current run's `_result.json`, writes a single new file next to the
        other outputs, overwrites a previous export from an earlier click
        silently. It also still resolves the current custom-pattern list
        (pii_patterns.list_patterns()) fresh on every click, same "don't
        trust a value captured earlier" reason _on_finished() re-reads
        settings_tab.collect() rather than caching it.

        Unlike DOCX/PDF export, the actual redaction pass runs on a
        background RedactionWorker instead of synchronously here: a user-added custom
        regex pattern can be catastrophically slow (classic
        backtracking blowup) on the wrong input, and running that in-process
        on this thread would freeze the whole GUI with no way to recover
        short of killing the process. RedactionWorker bounds it with a hard
        subprocess timeout instead -- see that class's own docstring for why
        a subprocess, not just a thread, is what makes the timeout able to
        actually stop a stuck regex.

        This never touches transcribe_with_speakers.py's engine, and never
        modifies or replaces the plain TXT/SRT/VTT/DOCX/PDF exports -- it
        only ever adds `_expected_redacted_path()`'s separate file."""
        json_path = self._expected_json_path()
        results = transcript_export.load_result_json(json_path)
        if not results:
            QMessageBox.warning(
                self, self.tr("Nothing to export"),
                self.tr(
                    "No transcript result available to export — run a "
                    "transcription first (or check that its _result.json file "
                    "still exists)."),
            )
            return
        if self._redaction_worker is not None:
            return  # a previous click's export is still running -- button is disabled meanwhile
        redacted_path = self._expected_redacted_path()
        custom_patterns = pii_patterns.list_patterns()
        self._set_export_redacted_button_enabled(False)
        self.status_label.setText(self.tr("Redacting…"))
        self._redaction_worker = RedactionWorker(results, custom_patterns, redacted_path)
        self._redaction_worker.finished_ok.connect(self._on_redaction_finished_ok)
        self._redaction_worker.finished_timeout.connect(self._on_redaction_timeout)
        self._redaction_worker.finished_error.connect(self._on_redaction_finished_error)
        # Released on QThread.finished, not in the handlers below -- see
        # self._finishing_threads.
        self._redaction_worker.finished.connect(self._reap_finished_threads)
        self._redaction_worker.start()

    def _on_redaction_finished_ok(self, redacted_path):
        self._redaction_worker = self._retire_thread(self._redaction_worker)
        self._set_export_redacted_button_enabled(True)
        self.status_label.setText(self.tr("Exported {filename}").format(
            filename=transcript_export.strip_bidi_controls(os.path.basename(redacted_path))))
        self._append_log_line(
            f"✓ Exported redacted transcript to {transcript_export.strip_bidi_controls(redacted_path)}",
            success=True)

    def _on_redaction_timeout(self):
        self._redaction_worker = self._retire_thread(self._redaction_worker)
        self._set_export_redacted_button_enabled(True)
        self.status_label.setText(self.tr("Redaction timed out — nothing exported"))
        # %n numerus, not str.format(): the seconds count needs a real plural
        # form per locale (ru/ar agreement differs by number), even though
        # REDACTION_TIMEOUT_SECONDS is a constant today. The location is
        # built from the on-screen labels: the "Settings" dialog, its
        # "Privacy" page, the "PII masking" section header (SettingsTab).
        QMessageBox.warning(
            self, self.tr("Redaction timed out"),
            self.tr(
                "Redaction took longer than %n second(s) and was "
                "stopped before finishing, so nothing was exported. This usually means one of "
                "the custom PII patterns in Settings → Privacy → \"PII masking\" is pathologically "
                "slow on this transcript's text — try removing or simplifying the most recently "
                "added one and export again.", "", REDACTION_TIMEOUT_SECONDS),
        )

    def _on_redaction_finished_error(self, message):
        self._redaction_worker = self._retire_thread(self._redaction_worker)
        self._set_export_redacted_button_enabled(True)
        self.status_label.setText(self.tr("Redaction failed — see message"))
        QMessageBox.warning(
            self, self.tr("Couldn't export redacted transcript"),
            self.tr(
                "Export failed: {error}\n\n"
                "Check that the destination isn't open in another program "
                "and is writable, then try again.").format(error=message),
        )

    def _open_transcript_window(self):
        if self._transcript_window is None:
            self._transcript_window = TranscriptWindow(self._mono_font, self.dark, parent=self)
        _, txt_path, _ = self._expected_output_paths()
        title_hint = os.path.basename(txt_path) if txt_path else None
        self._transcript_window.load_rows(self._transcript_rows, title_hint=title_hint)
        self._sync_transcript_window_summary()
        self._transcript_window.show()
        self._transcript_window.raise_()
        self._transcript_window.activateWindow()

    def _sync_transcript_window_summary(self):
        """Pushes the current summary state into the transcript window if
        it exists -- called both when the window is (re)opened and whenever
        the summary state itself changes while the window might already be
        open, so a visible window updates live instead of only on reopen."""
        if self._transcript_window is not None:
            self._transcript_window.set_summary(
                self._summary_enabled_this_run, self._summary_state,
                text=self._summary_text, error=self._summary_error,
            )
            self._transcript_window.set_summary_progress(self._summary_percent)

    def _speaker_args(self):
        if self._single_speaker_once:
            # D3: «Transcribe without speaker labels» for THIS run only; the
            # Speakers control (and settings.json) keep their value.
            return ["--speakers", "1"]
        mode = self.speakers_control.mode()
        v = self.speakers_control.value()
        if mode == "auto":
            return []
        if mode == "exact":
            return ["--speakers", str(v)]
        return ["--min-speakers", str(v), "--max-speakers", str(v + 2)]

    @staticmethod
    def _whisper_args(sc):
        """The options that GigaAM and Parakeet don't have: the engine
        rejects or ignores them there."""
        args = ["--language", (sc["language"] or "ru").strip() or "ru"]
        args += ["--compute-type", sc["compute_type"]]
        args += ["--beam-size", str(sc["beam_size"])]
        glossary_text = glossaries.get_glossary_text(sc["prompt_preset"])
        if glossary_text:
            args.append(f"--prompt={glossary_text}")
        # Bilingual mode: the engine rejects --second-language together with
        # --no-vad or --language auto, so never emit that combination (the
        # settings tab already forces VAD on; this is defense in depth,
        # including for queue snapshots).
        second = (sc.get("second_language") or "").strip()
        primary = (sc["language"] or "ru").strip() or "ru"
        if not second or second == primary or primary == "auto":
            second = ""
        if second:
            args += ["--second-language", second]
        elif not sc["vad"]:
            args.append("--no-vad")
        if sc.get("translate"):
            args += ["--task", "translate"]
        return args

    def _build_args(self):
        # Per-file Settings snapshot (QA, 2026-09-14): a queue-advanced
        # file (_maybe_advance_queue) stages its own queued-at-enqueue-time
        # snapshot on self._active_run_settings right before calling
        # _on_run_clicked(), which calls this method -- consume (and clear)
        # that instead of re-reading Settings live, so a toggle flipped
        # while this file was sitting in the queue can't change its args.
        # A manually-started file (Run button, self._active_run_settings
        # still None) keeps reading self.settings_tab.collect() live,
        # unchanged from before this fix -- see QueuedFile's docstring.
        if self._active_run_settings is not None:
            sc = self._active_run_settings
            self._active_run_settings = None
        else:
            sc = self.settings_tab.collect()
        # User-controlled text never stands alone where argparse could read
        # it as an option (argv-injection hardening, 2026-11-10): free-text
        # values use `--opt=value`, the audio path goes
        # last, after `--`. The output folder is made absolute (the engine
        # inherits this process's cwd, so it is the same folder): CPython
        # 3.12.0's argparse turns `--output-dir=--` into [], and an absolute
        # Windows path is never "--" nor starts with "-". Pinned by
        # tests/test_argv_injection.py here and in the engine suite.
        args = [PYTHON_EXE, SCRIPT_PATH]
        args += self._speaker_args()
        out = self.output_dir_edit.text().strip()
        if out:
            args.append(f"--output-dir={os.path.abspath(out)}")
        model = params.effective_model(sc)
        args += ["--model", model, "--device", sc["device"]]
        if model not in params.ONNX_MODELS:
            args += self._whisper_args(sc)
        # 2026-11-05: AND the live toggle -- turning voice identification
        # off must stop voiceprints at once, also for files queued while it
        # was on (the finding #5 snapshot only freezes opt-IN, never keeps
        # writing biometric data after opt-out).
        if sc.get("speaker_id_enabled") and self.settings_tab.collect().get("speaker_id_enabled"):
            # Voice profiles -- opt-in only. Without this flag the engine
            # never writes the
            # <name>_speakers.json sidecar at all, regardless of what this
            # dict says -- a second, independent gate at the point closest
            # to disk, not just a GUI-level toggle (defense in depth).
            args += ["--speaker-embeddings"]
        args += ["--", self.audio_path]
        return args

    def _on_run_clicked(self):
        if self._access_check_worker is not None:
            # Stop during the Start-time access check: cancel it, nothing
            # starts, a staged queue snapshot is dropped (no leak).
            self._cancel_access_check()
            self._active_run_settings = None
            self._update_run_button_state()
            self.status_label.setText(self.tr("Check cancelled. Nothing was started."))
            self._show_last_result()
            return
        if self._worker is not None:
            self._worker.stop()
            # Stop cancels the whole batch, not just the in-flight file
            # (batch-queue scope decision) -- any
            # not-yet-started queued files are dropped right here, before
            # the terminated worker's finished_with_code even arrives.
            self._clear_batch_queue()
            return
        if self._summarize_worker is not None:
            # Best-effort only -- see SummarizeWorker.stop()'s docstring: a
            # single in-flight llama.cpp call can't be interrupted, only the
            # next chunk prevented from starting.
            self._summarize_worker.stop()
            self.status_label.setText(self.tr("Stopping summary…"))
            self._clear_batch_queue()
            return

        self._clear_token_rollback_notice()
        if self._input_missing():
            return

        if not self._passes_hf_access_gate():
            return
        self._continue_run_after_gate()

    def _input_missing(self):
        """True (and Start is abandoned) when the selected file is gone."""
        if self.audio_path and os.path.isfile(self.audio_path):
            return False
        self.status_label.setText(self.tr("Choose an existing audio or video file"))
        # A queued file deleted before its turn: skip it, same as a
        # declined one below.
        self._skip_auto_advanced_run()
        return True

    def _continue_run_after_gate(self, single_speaker_once=False):
        """The rest of a Start once speaker identification is settled
        (directly, after the Start-time access check, or after the setup
        dialog): the GPU/CUDA "Run anyway?" box, the renamed-result check,
        then the run. `single_speaker_once` (D3) applies to this one run."""
        # Re-checked here: the access check and the setup dialog both give
        # the user time to delete/move the file after Start's first check.
        if self._input_missing():
            return
        # The token line is not part of this box any more:
        # _passes_hf_access_gate handled it (a "Run anyway" for a missing
        # token could only end in a failed run).
        blocking = [w for w in self._hw_warnings if w.startswith("⛔") and w != self._token_warning]
        if blocking:
            reply = QMessageBox.question(
                self, self.tr("Possible problems"),
                self.tr("Serious warnings were found:\n\n{warnings}\n\nRun anyway?").format(
                    warnings="\n\n".join(blocking)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                self._skip_auto_advanced_run()
                return

        if not self._confirm_replacing_renamed_result():
            # Declined: nothing starts. A queued snapshot staged for this
            # file must not leak into the next manual run, and inside a
            # batch the queue carries on with the next file instead of
            # stalling here.
            self._active_run_settings = None
            if self._batch_queue:
                self._maybe_advance_queue()
            else:
                self._refresh_result_panel()
            return

        self._single_speaker_once = bool(single_speaker_once)
        try:
            self._start_transcription_worker()
        finally:
            self._single_speaker_once = False

    # -------------------------------------------------------------- HF access gate

    def _run_single_speaker(self):
        return self._single_speaker_once or self.speakers_control.single_speaker()

    def _hf_session_verified(self):
        """The local token is the one Hugging Face accepted earlier in this
        session (in-memory SHA-256 match; local, no network)."""
        fp = hf_access.token_fingerprint(hf_token.resolve_hf_token()[0])
        return fp is not None and fp == self._hf_verified_fp

    def _passes_hf_access_gate(self):
        """True: Start may go on now. False: it was handed to the setup
        dialog or to the Start-time access check (D1), or the batch was
        paused. Speakers come from the live control (a queue snapshot holds
        no speaker setting), Offline mode from live Settings."""
        auto = self._active_run_settings is not None
        local = hf_access.local_state(self.settings_tab.offline_mode(), self._run_single_speaker())
        if local.state is hf_access.AccessState.NOT_NEEDED:
            self._set_hf_gate_failure(None)
            return True
        if local.state is hf_access.AccessState.NO_TOKEN:
            self._handle_hf_gate_failure(local, auto)
            return False
        # Found locally. No request when the pinned pipeline is already in
        # the cache (the user obviously had access) or was verified this
        # session; otherwise ONE auth_check, on this Start (D1).
        if self._hf_session_verified() or hf_access.pipeline_cached():
            self._set_hf_gate_failure(None)
            return True
        self.status_label.setText(self.tr("Checking access to the speaker model…"))
        self._start_access_check(lambda result, a=auto: self._on_start_access_result(result, a))
        # After the start: it cancels any earlier check (clearing the bar),
        # and an Offline answer arrives synchronously with no worker left.
        self._set_start_check_busy(self._access_check_worker is not None)
        self._update_run_button_state()
        return False

    def _set_start_check_busy(self, busy):
        """The page's indeterminate busy bar for the Start-time check (L6),
        in place of the idle determinate bar. Cleared on every way the
        check ends: its result, Stop, the window closing
        (_cancel_access_check) -- the worker reports errors as a result."""
        busy = bool(busy)
        if busy == self._start_check_busy:
            return
        self._start_check_busy = busy
        self._sync_busy_bar()

    def _set_download_busy(self, kind, size_mb=None):
        """The same busy bar while a model downloads (installer spec 6.7).
        kind: "speech" / "speaker" (the engine's [DOWNLOAD] lines; their
        status is set here), "summary" (the summary model; its status stays
        _on_summary_progress's own), or None = no download any more. Cleared
        on every way a run ends: done/failed, _on_finished, the summary's
        end -- a bar left running would look like a hang."""
        self._download_kind = kind
        self._download_size_mb = size_mb if kind is not None else None
        if kind in ("speech", "speaker"):
            text = self._download_status_text(kind, size_mb)
            previous = self.status_label.text()
            if self._status_before_download is not None and previous == self._status_before_download[1]:
                previous = self._status_before_download[0]  # back-to-back downloads
            # (status before the download, the download status) -- see
            # _restore_status_after_download.
            self._status_before_download = (previous, text)
            self.status_label.setText(text)
        self._sync_busy_bar()

    def _restore_status_after_download(self):
        """After `done`: put back the status shown before the download
        ("Starting…" or the current stage), but only if the download text is
        still what the label shows (a [PROGRESS] tick may have replaced it)."""
        saved, self._status_before_download = self._status_before_download, None
        if saved is not None and self.status_label.text() == saved[1]:
            self.status_label.setText(saved[0])

    def _sync_busy_bar(self):
        """check_busy_bar has two owners (Start-time check, model download):
        shown while either needs it, named after the one that does."""
        busy = self._start_check_busy or self._download_kind is not None
        self.progress_bar.setVisible(self._show_progress and not busy)
        self.check_busy_bar.setVisible(busy)
        self.check_busy_bar.setAccessibleName(self._busy_bar_name())
        if busy and not self.check_busy_bar.isStarted():
            self.check_busy_bar.start()
        elif not busy and self.check_busy_bar.isStarted():
            self.check_busy_bar.stop()

    def _busy_bar_name(self):
        if self._download_kind is not None:
            return self._download_bar_name()
        return self.tr("Checking access to the speaker model…")

    # The 5 download texts below are shared with the Live window
    # (LiveTranscriptionWindow.download_texts = _download_texts): one set of
    # TaskTab-context strings for both windows.

    def _download_bar_name(self):
        return self.tr("Downloading a model…")

    def _download_status_text(self, kind, size_mb):
        if kind == "speech" and size_mb is not None and size_mb >= 0:
            # The engine sends MB; shown as GB with one decimal (3174 -> "3.1"),
            # like the summary's "one-time download of ~{gb} GB".
            return self.tr(
                "Downloading the speech recognition model (~{gb} GB). This happens only once."
            ).format(gb=i18n.format_decimal(round(size_mb / 1024, 1)))
        if kind == "speaker":
            # No size on purpose: tens of MB, gone in seconds.
            return self.tr("Downloading the speaker identification model. This happens only once.")
        return self._download_bar_name()

    def _download_failure_text(self, failure):
        if failure == "failed_network":
            return self.tr(
                "Couldn't reach the model download server. Check your internet connection and run again.")
        # A plain `failed` is also printed after a non-network error (e.g. CUDA
        # after a finished download): no network wording.
        return self.tr("The model download didn't finish. See the details below.")

    def _gpu_failure_text(self, failure):
        """Status line for workers.classify_gpu_failure()'s "oom"/"unusable"."""
        if failure == "oom" and self._run_snapshot and self._run_snapshot.model in params.ONNX_MODELS:
            #: As the next message, for a run with GigaAM or Parakeet: they have
            #: no smaller Model or lighter Precision to choose.
            return self.tr(
                "Stopped: the GPU ran out of memory. Switch Device to CPU in Settings → Recognition, "
                "or close other GPU-heavy programs. Details are in the log below.")
        if failure == "oom":
            #: Status line after a transcription failed because the graphics card
            #: (GPU) ran out of memory. "Settings → Recognition", "Model" and
            #: "Precision" are the names of that settings page and its controls.
            return self.tr(
                "Stopped: the GPU ran out of memory. Choose a smaller Model or a lighter "
                "Precision in Settings → Recognition, or close other GPU-heavy programs. "
                "Details are in the log below.")
        #: Status line after a transcription failed because CUDA (the NVIDIA GPU
        #: runtime, keep the name) doesn't work: no GPU, a driver or library
        #: error. "Settings → Recognition" and "Device" are the names of that
        #: settings page and its control.
        return self.tr(
            "Stopped: the GPU (CUDA) isn't working on this computer. Switch Device to CPU "
            "in Settings → Recognition, or update the NVIDIA driver. Details are in the log below.")

    def _download_texts(self, kind, size_mb, failure):
        """(line text, bar accessible name) for the Live window's download row."""
        if failure is not None:
            text = self._download_failure_text(failure)
        elif kind is not None:
            text = self._download_status_text(kind, size_mb)
        else:
            text = ""
        return text, self._download_bar_name()

    def _on_download_event(self, event, kind, size_mb):
        """One parsed [DOWNLOAD] line of the batch engine (parse_download_line).
        size_mb: None or -1 = unknown."""
        size = None if size_mb is None or size_mb < 0 else size_mb
        if event == "start":
            self._download_failure = None
            self._set_download_busy(kind, size)
        elif event == "done":
            self._set_download_busy(None)
            self._restore_status_after_download()
            # The "isn't downloaded yet" banner is now stale (T16 #9).
            self._revalidate()
        elif event in ("failed", "failed_network"):
            self._set_download_busy(None)
            self._status_before_download = None
            # Kept for _on_finished: the engine exits 1 right after this.
            self._download_failure = event
            self.status_label.setText(self._download_failure_text(event))

    def _set_hf_gate_failure(self, state):
        if state is self._hf_gate_failure:
            return
        self._hf_gate_failure = state
        if state is None:
            self._clear_hf_gate_status()
        self._render_warning_banner()

    def _clear_hf_gate_status(self):
        """The gate failure no longer applies: its «Not started» line goes
        back to the idle line, unless something else replaced it."""
        if self.status_label.text() == self._hf_gate_status_text():
            self._refresh_status_idle()

    def _on_start_access_result(self, result, auto):
        self._update_run_button_state()
        if self.app_closing:
            return
        # Never leave «Checking access…» on screen once the check is over
        # (the batch pause below sets its own line).
        self._refresh_status_idle()
        if self._defer_while_renaming(lambda: self._on_start_access_result(result, auto)):
            return
        if result.state is hf_access.AccessState.VERIFIED:
            self._set_hf_gate_failure(None)
            self._continue_run_after_gate()
            return
        self._handle_hf_gate_failure(result, auto)

    def _handle_hf_gate_failure(self, result, auto):
        self._set_hf_gate_failure(result.state)
        if auto:
            # Never a modal in the middle of an unattended batch: pause it.
            # The current file stays selected, the rest stays queued, the
            # staged snapshot is dropped (a later manual Start reads live
            # Settings, like every manual Start).
            self._active_run_settings = None
            self.status_label.setText(self.tr(
                "Batch paused: speaker identification isn't set up. Fix it, then press Start."))
            self._update_run_button_state()
            self._show_last_result()
            return
        code = self._exec_hf_access_dialog(gate=True, initial=result)
        if code == HfAccessDialog.RESULT_NO_SPEAKERS:
            self._continue_run_after_gate(single_speaker_once=True)
        elif code in (int(QDialog.DialogCode.Accepted), HfAccessDialog.RESULT_TRY_ANYWAY):
            self._continue_run_after_gate()
        elif self._hf_gate_failure is not None and self.audio_path:
            # Closed without a run: say so (not «Ready to start», nor an
            # earlier run's «Done»), matching the banner's setup action.
            self.status_label.setText(self._hf_gate_status_text())
        else:
            # The dialog verified a token meanwhile (_revalidate cleared
            # the failure) or there is no file: the ordinary idle line.
            self._refresh_status_idle()

    def _hf_gate_status_text(self):
        #: TaskTab status line after Start with speaker labels failed the
        #: Hugging Face access check (no token, invalid token, no access,
        #: or Hugging Face unreachable) and the user closed the setup dialog
        #: without starting. "isn't ready" covers all of these causes, not
        #: only "not configured"; keep it that general.
        return self.tr("Not started: speaker identification isn't ready.")

    def _exec_hf_access_dialog(self, gate, initial=None, live=False):
        offline = self.settings_tab.offline_mode()
        if initial is None:
            initial = hf_access.local_state(False, False)
        dlg = HfAccessDialog(
            self.dark, gate=gate, offline=offline, initial=initial,
            cached=hf_access.pipeline_cached(),
            live_hours=live_capture.LIVE_FAILED_RETENTION_HOURS if live else None,
            start_check=self._dialog_start_check, cancel_check=self._cancel_access_check,
            parent=self)
        try:
            code = int(dlg.exec())
        finally:
            # Parented to TaskTab (for modality/centring) it would stay alive
            # for the session. Unparenting hands ownership back to Python, so
            # it is freed once the last reference (this local) goes -- not
            # deleteLater, which would also kill it under a caller still
            # holding it. done() has already cancelled any in-flight check,
            # so no result reaches it later. Already hidden: no flash.
            dlg.setParent(None)
        # A token may have been saved or found meanwhile (local re-scan only).
        self._revalidate()
        return code

    def _open_hf_access_dialog(self):
        """Setup mode, from the banner action. Starts nothing."""
        if self._access_check_worker is not None:
            return
        self._exec_hf_access_dialog(gate=False)

    def _dialog_start_check(self, on_result, token=None, save=False):
        self._start_access_check(on_result, token=token, save=save)

    def _start_access_check(self, on_result, token=None, save=False):
        """Starts the ONE HfAccessCheckWorker (user action only: Start, or a
        dialog button). Never with Offline mode on."""
        if self.settings_tab.offline_mode():
            on_result(hf_access.AccessResult(hf_access.AccessState.UNREACHABLE))
            return
        self._cancel_access_check()
        worker = HfAccessCheckWorker(offline=False, token=token, save=save)
        del token
        self._access_check_worker = worker
        worker.result_ready.connect(lambda result, w=worker: self._on_access_check_result(w, result, on_result))
        # Unlike result_ready, delivered even after this worker was cancelled
        # and retired (still alive in _finishing_threads until `finished`).
        worker.save_rollback_failed.connect(self._on_token_save_rollback_failed)
        worker.finished.connect(self._reap_finished_threads)
        worker.start()

    def _on_token_save_rollback_failed(self):
        """A pasted token's save was cancelled (dialog closed / check
        cancelled while login() was writing) and undoing it failed: the
        token may still be in the token file. Non-modal: the dialog is gone
        by now. No token or path in the text; hf_access logged the cause."""
        if self.app_closing:
            return
        #: TaskTab status line, shown after the user closed the speaker
        #: setup dialog while a pasted token was being saved and putting the
        #: token file back failed. "Hugging Face token file" as elsewhere.
        self._token_rollback_notice = self.tr(
            "Check cancelled, but the pasted token stayed in the Hugging Face token file.")
        self.status_label.setText(self._token_rollback_notice)

    def _clear_token_rollback_notice(self):
        """On the next Start: the notice goes back to the idle line, unless
        something else has replaced it meanwhile."""
        notice, self._token_rollback_notice = self._token_rollback_notice, None
        if notice is not None and self.status_label.text() == notice:
            self._refresh_status_idle()

    def _on_access_check_result(self, worker, result, on_result):
        if worker is not self._access_check_worker:
            return  # cancelled or superseded: the result is discarded
        self._access_check_worker = self._retire_thread(worker)
        self._set_start_check_busy(False)
        if result.state is hf_access.AccessState.VERIFIED:
            self._hf_verified_fp = worker.checked_fingerprint
        elif result.state in (hf_access.AccessState.INVALID_TOKEN, hf_access.AccessState.NEEDS_ACCEPT,
                              hf_access.AccessState.NO_TOKEN):
            self._hf_verified_fp = None
        on_result(result)

    def _cancel_access_check(self):
        self._set_start_check_busy(False)
        worker = self._access_check_worker
        if worker is None:
            return
        worker.stop()
        self._access_check_worker = self._retire_thread(worker)

    def _skip_auto_advanced_run(self):
        """Start was declined (or impossible) before anything started. Same
        two rules as the declined "Replace edited transcript?" branch above:
        the queued snapshot _maybe_advance_queue staged for this file must
        not leak into the next manual run, and during auto-advance the batch
        carries on with the next queued file instead of stalling here (or
        ends cleanly, resetting _batch_active, if this was the last one).
        Unlike that branch, a manual Start (nothing staged) does not
        auto-start the queue: the warnings behind "Run anyway?" apply to
        every file alike, so No on a manual click means "not now"."""
        auto_advanced = self._active_run_settings is not None
        self._active_run_settings = None
        if auto_advanced:
            self._maybe_advance_queue()

    @staticmethod
    def _has_renamed_speakers(json_path):
        results = transcript_export.load_result_json(json_path)
        if not isinstance(results, list):
            return False
        speakers = transcript_export.distinct_speakers(r for r in results if isinstance(r, dict))
        return any(not _ENGINE_SPEAKER_LABEL_RE.fullmatch(str(s)) for s in speakers)

    def _confirm_replacing_renamed_result(self):
        """Running a file again replaces its previous TXT/SRT/VTT/JSON. That
        is only destructive for the user's own edits -- speaker renames,
        written into the previous _result.json -- so only then ask first.
        Not re-applied automatically: the new run's diarization numbers
        speakers afresh, "Speaker 1" need not be the same voice as before."""
        snapshot = self._current_inputs_snapshot()
        snapshot = replace(snapshot, output_name=output_naming.resolve_output_name(
            snapshot.audio_path, snapshot.output_dir, snapshot.translate,
            lambda: output_naming.source_fingerprint(snapshot.audio_path)))
        json_path = self._expected_json_path(snapshot)
        if not self._has_renamed_speakers(json_path):
            return True
        folder, _, _ = self._expected_output_paths(snapshot)
        reply = QMessageBox.question(
            self, self.tr("Replace edited transcript?"),
            self.tr(
                "A transcript of \"{filename}\" with renamed speakers already exists in:\n{folder}\n\n"
                "Running it again replaces that transcript, and the speaker names you "
                "entered will be lost. Replace it?").format(
                    filename=os.path.basename(snapshot.audio_path), folder=folder),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        return reply == QMessageBox.StandardButton.Yes

    def _start_transcription_worker(self):
        """The common part of starting a batch transcription -- used both by
        an ordinary Run click (after the guard checks above) and by Live
        mode's finalization (_on_stop_live_clicked -> _on_live_session_finished,
        step 13 below, which already knows self.audio_path -- the path to the
        just-saved recording -- and doesn't need the file-selection guards)."""
        self._persist()

        self._start_time = time.time()
        self._current_stage = None
        self._current_stage_percent = 0.0
        self._stage_start_wall = {}
        self._stage_completed_seconds = {}
        self._set_progress(0)
        self._set_percent(0)
        self.timing_label.setText(self._timing_text(0))
        self._reset_log()
        self._download_failure = None
        self._gpu_failure = None
        self.status_label.setText(self.tr("Starting (loading the model may take a while)…"))

        # _reset_log() clears the log per run, so nothing from a previous
        # batch file's log ever leaks into this one -- but with several
        # files in flight one after another, it's still easy to lose track
        # of *which* file the now-empty, freshly-starting log belongs to.
        # Only shown once a real batch is active (self._batch_active),
        # so a plain single-file run's log looks exactly as it always has.
        if self._batch_active:
            remaining = len(self._batch_queue)
            more = self.tr("%n more file(s) queued", "", remaining) if remaining else self.tr("last file in this batch")
            self._append_log_line(self.tr("▶ Batch: {filename} — {more}").format(
                filename=transcript_export.strip_bidi_controls(os.path.basename(self.audio_path)), more=more))

        # Reset summarization state for the new run -- whether it will even
        # run this time is decided in _on_finished, once the setting can be
        # re-read fresh (the toggle could have changed since the last run).
        self._summary_enabled_this_run = False
        self._summary_state = "idle"
        self._summary_text = ""
        self._summary_error = ""
        self._summary_percent = 0.0

        # Taken right before _build_args() consumes the same inputs (a staged
        # queue snapshot or live Settings, plus the output-dir field) -- see
        # RunSnapshot.
        self._run_snapshot = self._current_inputs_snapshot()
        self._run_diarized = not self.settings_tab.offline_mode() and not self._run_single_speaker()
        self._hold_queue_after_stop = False
        # Offline mode is read live here, not from a queued file's settings
        # snapshot: switching it on must apply at once (see
        # SettingsTab.offline_mode).
        self._worker = TranscribeWorker(self._build_args(), offline=self.settings_tab.offline_mode())
        self._worker.line_received.connect(self._handle_line)
        self._worker.finished_with_code.connect(self._on_finished)
        self._worker.finished.connect(self._reap_finished_threads)
        self._worker.start()
        self._last_engine_output = time.time()
        self._last_overall = 0.0
        self._silence_hint_text = None
        self._status_before_silence = None
        self._elapsed_timer.start()
        self._update_run_button_state()
        self._refresh_result_panel()
        self._set_open_result_enabled(False)
        self._set_transcript_button_enabled(False)
        self._set_rename_button_enabled(False)
        self._set_export_docx_button_enabled(False)
        self._set_export_pdf_button_enabled(False)
        self._set_export_redacted_button_enabled(False)
        # A previous run's transcript window, if still open, now refers to a
        # stale run -- hide it rather than leave it sitting open showing
        # data from before this run started (it'll show the new run's rows
        # once the user re-opens it via the button, gated by
        # _set_transcript_button_enabled above until this run finishes).
        if self._transcript_window is not None and self._transcript_window.isVisible():
            self._transcript_window.hide()

    def _on_elapsed_tick(self):
        """_elapsed_timer, once a second during a batch run (T16 #7): moves
        Elapsed without waiting for the engine, and after
        ENGINE_SILENCE_HINT_SECONDS with no engine line says so on the
        status line. Never stops the run -- only the user's Stop does."""
        if self._worker is None or not self._start_time:
            self._elapsed_timer.stop()
            return
        self._update_timing(self._last_overall)
        if self._last_engine_output is None:
            return
        silent = time.time() - self._last_engine_output
        if silent < ENGINE_SILENCE_HINT_SECONDS:
            return
        current = self.status_label.text()
        if current != self._silence_hint_text:
            self._status_before_silence = current
        #: Status line, shown (not a dialog) when the speech engine has printed
        #: nothing for a while; the run keeps going. {time} is how long, M:SS or
        #: H:MM:SS (Latin digits). "Stop" is the Stop button.
        self._silence_hint_text = self.tr(
            "No news from the speech engine for {time}. It may still be downloading or loading the "
            "model. If this doesn't change in a few minutes, press Stop and try again."
        ).format(time=self._fmt_time(silent))
        self.status_label.setText(self._silence_hint_text)

    def _note_engine_output(self):
        """Any engine line ends a silence: put back the status line the
        silence hint replaced, unless something else replaced the hint."""
        self._last_engine_output = time.time()
        hint, self._silence_hint_text = self._silence_hint_text, None
        before, self._status_before_silence = self._status_before_silence, None
        if hint is not None and self.status_label.text() == hint:
            self.status_label.setText(before or "")

    def _handle_line(self, line):
        self._note_engine_output()
        if line.startswith("[DOWNLOAD]"):
            # Machine protocol (spec 6.7), never shown in the log; a
            # malformed line is dropped like a malformed [PROGRESS] one.
            parsed = parse_download_line(line)
            if parsed is not None:
                self._on_download_event(*parsed)
            return
        if line.startswith("[OUTPUT]"):
            self._on_output_name(line[len("[OUTPUT]"):])
            return
        if line.startswith("[PROGRESS]"):
            try:
                payload = line[len("[PROGRESS]"):].strip()
                stage, percent = payload.split("|")
                percent = float(percent)
                if not math.isfinite(percent):
                    # nan/inf/-inf: Python's float() happily accepts these
                    # spellings, but they aren't a real progress value --
                    # drop the line like any other malformed one instead of
                    # propagating a NaN/Infinity into the progress math and
                    # showing "nan%"/"inf%" in the UI.
                    raise ValueError(f"non-finite percent: {percent!r}")
                # A well-behaved engine only ever sends 0-100, but this is
                # parsing another process's stdout -- clamp defensively so a
                # bogus value (999999, -500, ...) can't make the overall %
                # label show something outside 0-100 even though the
                # progress *bar* itself was already clamped in _set_progress.
                percent = max(0.0, min(100.0, percent))
                self._update_progress(stage, percent)
            except Exception:
                pass
            return
        if self._gpu_failure != "oom":
            self._gpu_failure = classify_gpu_failure(line) or self._gpu_failure
        # Engine output quotes user-chosen paths/names: strip bidi controls at
        # display time (engine lines are English, so no translator isolates).
        self._append_log_line(transcript_export.strip_bidi_controls(line.rstrip("\n")))

    def _on_output_name(self, payload):
        try:
            name = json.loads(payload)
        except ValueError:
            return
        # A bare file name only: exports are written to paths built from it.
        if self._run_snapshot is not None and isinstance(name, str) and os.path.basename(name) == name:
            self._run_snapshot = replace(self._run_snapshot, output_name=name)

    def _stage_title(self, base_stage):
        """Translated display title for a STAGE_WEIGHTS/STAGE_TITLES key.
        Deliberately a literal self.tr("...") call per branch, not
        self.tr(STAGE_TITLES[base_stage]) -- pyside6-lupdate only extracts
        string *literals* passed directly to tr(), not the result of a
        dict lookup on a variable, so the dict-lookup form silently
        produced zero translatable entries for these three titles (found
        during the UI-localization string-extraction pass)."""
        if base_stage == "transcribe":
            return self.tr("Speech recognition")
        if base_stage == "diarize":
            return self.tr("Speaker detection")
        if base_stage == "merge":
            return self.tr("Assembling result")
        return base_stage

    def _update_progress(self, stage, percent):
        base_stage = stage.split(":")[0]
        overall = percent
        for name, start, end in STAGE_WEIGHTS:
            if base_stage == name:
                overall = start + (end - start) * percent / 100.0
                break
        self._last_overall = overall
        self._set_progress(overall)
        self._set_percent(overall)
        title = self._stage_title(base_stage)
        sub = stage.split(":", 1)[1] if ":" in stage else ""
        self.status_label.setText(self.tr("{title}{sub_suffix}: {percent:.0f}%").format(
            title=title, sub_suffix=(" — " + sub) if sub else "", percent=percent))
        self._track_stage_timing(base_stage, percent)
        self._update_timing(overall)

    def _track_stage_timing(self, base_stage, percent):
        """Records real wall-clock timing per stage, for `_estimate_remaining`
        below -- keeps the raw measurement separate from the (unchanged)
        overall-% bar math above. No-op outside a real run (_start_time is
        None in every unit test that drives _update_progress()/_handle_line()
        directly, per tests/test_progress_math.py)."""
        if self._start_time is None:
            return
        now = time.time()
        if base_stage != self._current_stage:
            # Stage transition (or the very first line): bank the wall time
            # actually spent in the stage we're leaving. transcribe_with_
            # speakers.py doesn't guarantee a trailing 100% line for every
            # stage before moving to the next one, so "a different stage
            # name showed up" is the transition signal, not "percent hit 100".
            if self._current_stage is not None and self._current_stage in self._stage_start_wall:
                self._stage_completed_seconds[self._current_stage] = now - self._stage_start_wall[self._current_stage]
            self._current_stage = base_stage
            if base_stage not in self._stage_start_wall:
                # The very first stage of the run also absorbs any lag
                # between subprocess launch and its first reported percent
                # (model loading, etc: see _on_run_clicked's "Starting
                # (loading the model may take a while)..." status). Anchor
                # it to _start_time rather than "now" -- otherwise that lag
                # is invisible to every stage's measured cost and the rate
                # derived from them in _estimate_remaining() quietly runs
                # fast, underestimating every later stage's projection.
                self._stage_start_wall[base_stage] = self._start_time if not self._stage_start_wall else now
        self._current_stage_percent = percent

    def _set_progress(self, overall):
        self.progress_bar.setValue(int(round(max(0.0, min(100.0, overall)))))

    def _set_percent(self, overall):
        tok = th.tokens(self.dark)
        self.percent_label.setText(f"{overall:.0f}%")
        self.percent_label.setStyleSheet(
            f"color: {tok['fg'] if overall else tok['dis']}; font-size: 12.5px; font-weight: 600; "
            f"border: none; background: transparent;")

    def _update_timing(self, overall):
        if not self._start_time:
            return
        elapsed = time.time() - self._start_time
        self.timing_label.setText(self._timing_text(elapsed, self._estimate_remaining(overall)))

    def _timing_text(self, elapsed, remaining=None):
        """The progress timer's text -- the run's first "Elapsed: 0:00" and
        every later tick go through here, so they can't drift apart. One
        whole sentence per variant (not "Elapsed" + appended "Remaining"), so
        a translation can order/punctuate the two parts its own way (RTL)."""
        if remaining is None:
            #: Progress timer. {time} is the elapsed time, H:MM:SS or M:SS
            #: (Latin digits).
            return self.tr("Elapsed: {time}").format(time=self._fmt_time(elapsed))
        #: Progress timer with an estimate. {elapsed} and {remaining} are
        #: times, H:MM:SS or M:SS (Latin digits); the "|" only separates the
        #: two parts.
        return self.tr("Elapsed: {elapsed}   |   Remaining (approx.): {remaining}").format(
            elapsed=self._fmt_time(elapsed), remaining=self._fmt_time(remaining))

    def _linear_fallback_remaining(self, overall, elapsed):
        """The old whole-job estimate: assume progress accrues at a constant
        rate from t=0. Used (a) for the first few seconds of a run, before
        the current stage has produced enough of its own real data to be
        trustworthy, and (b) if the reported stage name is unrecognized.
        Deliberately NOT replaced with a duration/speaker-count-based initial
        guess -- see _estimate_remaining()'s docstring for why."""
        return elapsed / overall * (100 - overall) if overall >= 3 else None

    def _estimate_remaining(self, overall):
        """Remaining-time estimate that recalibrates itself from THIS run's
        own measured per-stage throughput instead of trusting the fixed
        STAGE_WEIGHTS split (60/35/5) as a time proportion for the whole job.

        Why: STAGE_WEIGHTS is a rough guess at relative *cost*, calibrated
        once on one machine. It doesn't know this job's actual audio length
        or speaker count, and it can't know how THIS machine's GPU/CPU
        splits its time between recognition and diarization -- a slower GPU
        can make diarization proportionally far more expensive than the
        static split assumes, or the reverse. A fixed global weighting can't
        capture that, no matter how it's tuned.

        Design: as each stage progresses, project its own total duration
        from (elapsed-in-stage / percent-within-stage-so-far) -- the best
        estimate available for a stage using only data from itself. Once a
        stage completes, its real measured duration replaces that guess
        entirely. From whatever stages have real (measured or projected)
        data so far, derive "seconds per unit of STAGE_WEIGHTS weight" and
        use that -- not the raw static seconds -- to extrapolate the
        stages that haven't started yet. This keeps the static split doing
        the one thing it's actually good for (relative *proportion* between
        stages) while letting real wall-clock data calibrate the *scale* to
        this run's own hardware, and the estimate keeps refining itself as
        each further stage's real data arrives.

        Deliberately NOT done: seeding the initial (pre-any-real-data)
        estimate from audio duration or speaker count. Both are known before
        the job starts, but converting them into a time estimate would
        require its own unvalidated per-hardware seconds-per-minute-of-audio
        constant -- exactly the kind of fixed, hardware-blind guess this
        change is trying to get away from, and this is a single desktop app
        with no persisted calibration history to ground such a constant in.
        A few seconds of this run's own measured throughput is strictly
        better-grounded than a guess about a different metric, so instead we
        fall back to the plain linear whole-job estimate for the first few
        seconds only, then switch over."""
        if not self._start_time:
            return None
        elapsed = time.time() - self._start_time
        stage = self._current_stage
        weight = _stage_weight_fraction(stage) if stage else None
        if weight is None or stage not in self._stage_start_wall:
            return self._linear_fallback_remaining(overall, elapsed)

        stage_elapsed = max(0.0, time.time() - self._stage_start_wall[stage])
        stage_percent = self._current_stage_percent
        if stage_percent < 3.0 or stage_elapsed <= 0:
            # Too little real signal inside the current stage yet -- same
            # "don't trust it below 3%" bar the old whole-job version used.
            return self._linear_fallback_remaining(overall, elapsed)

        projected_stage_total = stage_elapsed / (stage_percent / 100.0)
        remaining_current = max(0.0, projected_stage_total - stage_elapsed)

        # Only fold in stages that actually correspond to a STAGE_WEIGHTS
        # slice. A stray/unrecognized stage name (malformed engine output,
        # or a name added to the engine before STAGE_WEIGHTS is updated to
        # match) would otherwise still contribute its measured seconds to
        # the numerator below while contributing 0 to known_weight -- that
        # mismatch silently inflates the seconds-per-weight-unit rate (and
        # therefore every future stage's projected remaining time) without
        # ever showing up as an exception. `stage` itself is already known
        # to have a real weight at this point (checked above), so this only
        # ever filters out completed-stage entries, never the current one.
        known_seconds = {
            s: secs for s, secs in self._stage_completed_seconds.items()
            if _stage_weight_fraction(s) is not None
        }
        known_seconds[stage] = projected_stage_total
        known_weight = sum(_stage_weight_fraction(s) or 0.0 for s in known_seconds)
        if known_weight <= 0:
            return self._linear_fallback_remaining(overall, elapsed)
        rate = sum(known_seconds.values()) / known_weight  # measured seconds per weight-unit, this run/hardware

        stage_idx = STAGE_ORDER.index(stage) if stage in STAGE_ORDER else None
        if stage_idx is None:
            return remaining_current
        remaining_future = sum(
            (_stage_weight_fraction(name) or 0.0) * rate for name in STAGE_ORDER[stage_idx + 1:]
        )
        return remaining_current + remaining_future

    @staticmethod
    def _fmt_time(seconds):
        seconds = int(max(0, seconds))
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    def _on_finished(self, code):
        total = time.time() - self._start_time if self._start_time else 0
        self._elapsed_timer.stop()
        self._silence_hint_text = None
        self._status_before_silence = None
        # Read BEFORE the worker is retired (T16 #8): a Stop ends the engine
        # with TerminateProcess -> exit code 1, which is not a failure.
        stop_requested = getattr(self._worker, "stop_requested", None)
        stopped_by_user = callable(stop_requested) and stop_requested() is True
        self._worker = self._retire_thread(self._worker)
        # The engine may exit (crash, Stop) between [DOWNLOAD]start and done.
        self._set_download_busy(None)
        self._status_before_download = None
        download_failure, self._download_failure = self._download_failure, None
        gpu_failure, self._gpu_failure = self._gpu_failure, None
        if code == 0:
            self._set_progress(100)
            self._set_percent(100)
            self.status_label.setText(self.tr("Done"))
            self.timing_label.setText(self.tr("Took: {time}").format(time=self._fmt_time(total)))
            self._log_done = True
            self._run_elapsed = total
            folder, txt_path, srt_path = self._expected_output_paths()
            self._append_log_line(f"✓ Done. Saved to {transcript_export.strip_bidi_controls(folder or '')}",
                                  success=True)
            # JSON-primary, SRT-fallback -- see load_transcript_rows()'s own
            # docstring; this is what makes a later speaker rename (which
            # rewrites the JSON, see _open_rename_dialog) keep working
            # correctly the next time a fresh run lands here too.
            json_path = self._expected_json_path()
            self._transcript_rows = load_transcript_rows(json_path, srt_path)
            self._set_open_result_enabled(True)
            # "actually exists" (task ask) -> gate on real parsed rows, not
            # just job success: a 0 exit code with a missing/unreadable/
            # empty .srt would otherwise open an always-empty transcript
            # window, same reasoning as open_result_btn only opening a
            # folder that's confirmed to exist (_open_output_folder below).
            self._set_transcript_button_enabled(bool(self._transcript_rows))
            # Same "actually exists" gating as the transcript button above,
            # against the JSON rather than the SRT -- the rename feature
            # reads/writes that file directly (see _open_rename_dialog).
            # A transcript without speaker labels (single speaker) has
            # nothing to rename: same distinct_speakers() the dialog lists.
            json_exists = bool(json_path and os.path.isfile(json_path))
            results = transcript_export.load_result_json(json_path) if json_exists else None
            no_speakers = isinstance(results, list) and not transcript_export.distinct_speakers(
                r for r in results if isinstance(r, dict))
            self._set_rename_button_enabled(json_exists and not no_speakers, no_speakers=no_speakers)
            # Same gating again for DOCX export (Phase A #5) -- it also
            # reads _result.json directly (see _export_docx).
            self._set_export_docx_button_enabled(bool(json_path and os.path.isfile(json_path)))
            # Same gating again for PDF export (Phase A #5) -- it also
            # reads _result.json directly (see _export_pdf).
            self._set_export_pdf_button_enabled(bool(json_path and os.path.isfile(json_path)))
            # Same gating again for the redacted export (Phase C2) -- it
            # also reads _result.json directly (see _export_redacted). The
            # button's overall visibility is separately controlled by
            # _update_export_redacted_visibility(); this only decides
            # enabled/disabled for whenever it IS visible.
            self._set_export_redacted_button_enabled(bool(json_path and os.path.isfile(json_path)))

            # Live recording's raw WAV: the consent text promises it is kept
            # only for this session's transcript, and that transcript now
            # exists. Nothing after this point reads the WAV itself -- the
            # transcript window, Rename speakers, DOCX/PDF/redacted export
            # and summarization all work from the _result.json/.srt rows
            # (all of the paths above are derived from self.audio_path's
            # *name*, which stays set). Deliberately only on success: after
            # a failed/cancelled run it stays so Start can retry it, until
            # Discard or live_capture.LIVE_FAILED_RETENTION_HOURS (enforced by
            # the startup sweep and _expire_retained_live_recordings).
            run_audio_path = self._run_snapshot.audio_path if self._run_snapshot else self.audio_path
            if self._is_live_recording_path(run_audio_path):
                live_capture.remove_live_recording(run_audio_path)

            # Summarization stage -- only after the transcription subprocess
            # has fully exited (we're in its finished_with_code handler
            # already, so that's guaranteed) and only with real rows to
            # summarize. Re-reads the setting fresh rather than trusting
            # whatever was true when this run started, in case the user
            # flipped it mid-run.
            sc = self.settings_tab.collect()
            if sc.get("generate_summary") and self._transcript_rows:
                self._start_summarization(
                    sc.get("summary_model"), sc.get("summary_template"),
                    glossaries.get_glossary_text(sc.get("prompt_preset")))
        else:
            if self._run_diarized:
                # Session memory is a convenience, not a guarantee: a failed
                # diarizing run may be a revoked token, so check again next time.
                self._hf_verified_fp = None
            run_audio_path = self._run_snapshot.audio_path if self._run_snapshot else self.audio_path
            if self._is_kept_live_recording(run_audio_path):
                # Option C (user decision 2026-11-07): the raw WAV stays for
                # a retry until a successful run, Discard, or the retention
                # limit -- say where it is and for how long.
                # Same wording rule as the "Stopped." line in _maybe_advance_queue.
                self.status_label.setText(self.tr(
                    "Stopped (code {code}). Your live recording is kept in {folder} (deleted automatically "
                    "after %n hour(s)) — press Start to retry, or ✕ to discard it.",
                    "", live_capture.LIVE_FAILED_RETENTION_HOURS).format(
                        code=code, folder=os.path.dirname(run_audio_path)))
                # The retention status wins the status line; why the run
                # failed still goes to the log.
                if gpu_failure is not None:
                    self._append_log_line(self._gpu_failure_text(gpu_failure))
                elif download_failure is not None:
                    self._append_log_line(self._download_failure_text(download_failure))
            elif stopped_by_user:
                # Same wording as the "Stopped." line in _maybe_advance_queue.
                #: Status line after the user pressed Stop during a transcription.
                self.status_label.setText(self.tr("Stopped."))
                #: Log line after the user pressed Stop during a transcription.
                self._append_log_line(self.tr("Stopped by you."))
            elif gpu_failure is not None:
                # Before download_failure: the engine also prints a plain
                # [DOWNLOAD]failed when CUDA fails right after a download.
                self.status_label.setText(self._gpu_failure_text(gpu_failure))
            elif download_failure is not None:
                # One message: the download's own (already shown by
                # _on_download_event), not the generic one on top of it.
                self.status_label.setText(self._download_failure_text(download_failure))
            else:
                self.status_label.setText(
                    self.tr("Stopped with an error (code {code}) — see the log below").format(code=code))
            self.timing_label.setText(self.tr("Stopped after: {time}").format(time=self._fmt_time(total)))
        self._start_time = None
        self._update_run_button_state()
        self._refresh_result_panel()
        # The run may have downloaded the model: the "isn't downloaded yet"
        # banner must not outlive it (T16 #9).
        self._revalidate()
        # Auto-advance (Phase A #6): a no-op unless summarization never
        # started for this run (disabled, no rows, or code != 0) -- if it
        # did start, self._summarize_worker is non-None here and
        # _maybe_advance_queue() waits for one of the _on_summary_*
        # terminal handlers below to call it instead. See that method's
        # own docstring for the full gate and why a failed transcription
        # (code != 0) still advances rather than stalling the batch.
        self._maybe_advance_queue()

    # -------------------------------------------------------------- summarization

    def _start_summarization(self, model_key, template_key=None, glossary_text=None):
        self._summary_enabled_this_run = True
        self._summary_state = "running"
        self._summary_percent = 0.0
        self._summary_stage = None
        self._sync_transcript_window_summary()
        self.status_label.setText(self.tr("Summarizing — starting…"))
        # For the "download" stage's status line (see _on_summary_progress).
        import summarize  # already loaded by settings_tab; kept local to this one use
        spec = summarize.MODEL_CATALOG.get(model_key)
        self._summary_download_gb = spec.approx_download_gb if spec is not None else None

        output_path = self._expected_summary_path()
        self._summarize_worker = SummarizeWorker(
            self._transcript_rows, model_key, output_path, self.settings_tab.system,
            template_key=template_key, glossary_text=glossary_text,
            offline=self.settings_tab.offline_mode(),
        )
        self._summarize_worker.progress.connect(self._on_summary_progress)
        self._summarize_worker.finished_ok.connect(self._on_summary_finished_ok)
        self._summarize_worker.finished_error.connect(self._on_summary_finished_error)
        self._summarize_worker.cancelled.connect(self._on_summary_cancelled)
        self._summarize_worker.finished.connect(self._reap_finished_threads)
        self._summarize_worker.start()

    _SUMMARY_STAGE_TITLES = {"download": "Downloading model", "load": "Loading model", "summarize": "Generating summary"}

    def _summary_stage_title(self, stage):
        """Same literal-tr()-per-branch reasoning as TaskTab._stage_title()
        above -- see its docstring."""
        if stage == "download":
            return self.tr("Downloading model")
        if stage == "load":
            return self.tr("Loading model")
        if stage == "summarize":
            return self.tr("Generating summary")
        return stage

    def _on_summary_progress(self, stage, percent):
        global _SUMMARY_FIRST_RUN_PENDING
        self._summary_percent = percent
        self._summary_stage = stage
        # summarize.py reports a download only as 0% then 100%: a busy bar
        # in between, so the page doesn't look stuck at 0%.
        downloading = stage == "download" and percent < 100
        if downloading != (self._download_kind == "summary"):
            self._set_download_busy("summary" if downloading else None)
        title = self._summary_stage_title(stage)
        status = self.tr("Summarizing — {title}: {percent:.0f}%").format(title=title, percent=percent)
        if stage == "summarize":
            # The first real llama.cpp call (summarize.py's prompt-size probe)
            # has returned by the time this stage is reported: the GPU
            # kernels are compiled for this process.
            _SUMMARY_FIRST_RUN_PENDING = False
        elif stage == "download" and percent < 100 and getattr(self, "_summary_download_gb", None):
            # summarize.py reports only 0% and 100% for a download (no byte
            # counter), so the size is what tells the user why it sits there.
            status = status + " — " + self.tr("one-time download of ~{gb} GB").format(
                gb=i18n.format_decimal(self._summary_download_gb))
        elif stage == "load" and _SUMMARY_FIRST_RUN_PENDING:
            # Known limitation: the llama.cpp wheel has no native
            # sm_120 kernels, so the driver JIT-compiles them on the first
            # call in a process; with a cold driver cache the status sat on
            # "Loading model: 100%" for ~26 s (36 s total vs 3.4-4.6 s warm,
            # measured 2026-11-07). Say so, once per process, instead of
            # looking hung. Appended at the END: the label elides the middle.
            status = status + " — " + self.tr(
                "the first summary after Scribby starts can take up to a minute "
                "while the graphics card gets ready; later ones are much faster.")
        self.status_label.setText(status)
        self._sync_transcript_window_summary()
        self._sync_done_card()

    def _on_summary_finished_ok(self, text):
        self._summarize_worker = self._retire_thread(self._summarize_worker)
        self._set_download_busy(None)
        self._summary_state = "ready"
        self._summary_text = text
        self._summary_percent = 100.0
        self.status_label.setText(self.tr("Done — summary ready"))
        self._append_log_line("✓ Summary generated.", success=True)
        self._sync_transcript_window_summary()
        self._update_run_button_state()
        # Auto-advance (Phase A #6): both stages of this run's pipeline are
        # now genuinely terminal (self._worker was already None going into
        # summarization, and self._summarize_worker was just cleared above)
        # -- see _maybe_advance_queue()'s docstring for the full gate.
        self._maybe_advance_queue()

    def _on_summary_finished_error(self, message):
        self._summarize_worker = self._retire_thread(self._summarize_worker)
        self._set_download_busy(None)
        self._summary_state = "error"
        self._summary_error = message
        self.status_label.setText(self.tr("Done (summary failed — see Details)"))
        # An exception's English text quotes user-chosen names: strip its bidi
        # controls. A str is the worker's already sanitized, translated text
        # (its translation may wrap {error} in isolates that must stay).
        self._append_log_line("Summary error: {}".format(
            transcript_export.strip_bidi_controls(str(message)) if isinstance(message, BaseException) else message))
        self._sync_transcript_window_summary()
        self._update_run_button_state()
        # Auto-advance (Phase A #6) -- see _on_summary_finished_ok's comment
        # above; a failed summary still advances the batch to the next
        # file, same reasoning as a failed transcription in _on_finished.
        self._maybe_advance_queue()

    def _on_summary_cancelled(self):
        self._summarize_worker = self._retire_thread(self._summarize_worker)
        self._set_download_busy(None)
        self._summary_state = "cancelled"
        self.status_label.setText(self.tr("Done (summary cancelled)"))
        self._append_log_line("Summary generation cancelled.")
        self._sync_transcript_window_summary()
        self._update_run_button_state()
        # Auto-advance (Phase A #6) -- see _on_summary_finished_ok's comment
        # above. In practice this is a no-op whenever the cancellation came
        # from Stop, since _clear_batch_queue() already emptied the queue
        # before this handler ever fires.
        self._maybe_advance_queue()

    # -------------------------------------------------------------- result panel

    def _refresh_result_panel(self):
        """Which of three pages is shown: nothing before the first run;
        progress and the log during a run, after a failure or Stop, and
        between the files of a queue; the result card after a success, in a
        queue already while the finished file is being summarized. Once
        shown, the card stays until the next run starts: files picked or
        queued meanwhile must not take away the buttons of the last result."""
        waiting = bool(self._batch_queue) or self._active_run_settings is not None
        card = self._log_done and self._worker is None and (
            self._card_shown or self._summarize_worker is not None or not waiting)
        self._card_shown = card
        has_run = self._worker is not None or self._run_snapshot is not None or bool(self._log_lines)
        self._show_progress = has_run and not card
        if card:
            self._sync_done_card()
        show_log = self._show_progress or (card and self.done_card.details_shown())
        self.result_card.setVisible(show_log)
        self.timing_label.setVisible(show_log)
        self.overall_caption.setVisible(self._show_progress)
        self.percent_label.setVisible(self._show_progress)
        self._sync_busy_bar()
        if self.done_card.isHidden() == card:
            self.done_card.setVisible(card)
            self._place_action_bar(card)
            self._style_run_button()

    def _place_action_bar(self, below_card):
        """Start goes under the result card, or above the progress bar during
        a run; keyboard order follows."""
        outer = self.layout()
        outer.removeWidget(self.action_bar)
        if below_card:
            outer.insertWidget(outer.indexOf(self.result_card) + 1, self.action_bar)
            QWidget.setTabOrder(self.log_text, self.run_btn)
        else:
            outer.insertWidget(outer.indexOf(self.progress_bar), self.action_bar)
            QWidget.setTabOrder(self.hf_setup_link, self.run_btn)

    def _show_last_result(self):
        """The queue stopped before its next file started: bring back the last
        finished file's card, which the queue holds back unless that file
        was summarized."""
        self._card_shown = self._log_done
        self._refresh_result_panel()

    def _sync_done_card(self):
        path = self._run_snapshot.audio_path if self._run_snapshot else None
        self.done_card.set_run(
            transcript_export.strip_bidi_controls(os.path.basename(path or "")),
            self.tr("Took: {time}").format(time=self._fmt_time(self._run_elapsed)),
            empty=self._transcript_rows == [])  # None: the files couldn't be read
        if self._summary_state == "running":
            # Loading the model reports its own 0-100 %, which isn't the summary's.
            percent = self._summary_percent if self._summary_stage == "summarize" else 0
            #: Line in the "Transcript ready" card while the summary is generated.
            line = self.tr("Writing the summary… {percent}%").format(percent=int(percent))
        elif self._summary_state == "ready":
            #: Line in the "Transcript ready" card: the summary file is on disk.
            line = self.tr("Summary saved")
        elif self._summary_state in ("error", "cancelled"):
            #: Line in the "Transcript ready" card: the summary failed or was
            #: stopped. "Details" is the button below that opens the log.
            line = self.tr("No summary — see Details")
        else:
            line = ""
        self.done_card.set_summary_line(line)

    # -------------------------------------------------------------- log

    def _reset_log(self):
        self._log_lines = []
        self._log_success = []
        self._log_done = False
        self.done_card.set_details_shown(False)
        self._transcript_rows = []
        self._render_log()
        self._refresh_result_panel()

    def _append_log_line(self, text, success=False):
        """`success=True` paints this line in the success colour (the "Done"
        line, "Summary generated", exports). The flag belongs to the line,
        not to "whatever is last once the run is done": a "Summary error"
        logged after "Done" used to be painted as a success (T16 #13)."""
        text = text.rstrip("\n")
        if not text.strip():
            return
        self._log_lines.append(text)
        self._log_success.append(bool(success))
        if len(self._log_lines) > 7:
            self._log_lines = self._log_lines[-7:]
            self._log_success = self._log_success[-7:]
        self._render_log()
        self._refresh_result_panel()

    def _render_log(self):
        tok = th.tokens(self.dark)
        # Aligned to the END of _log_lines: the two lists are trimmed together.
        success = list(self._log_success[-len(self._log_lines):]) if self._log_lines else []
        success = [False] * (len(self._log_lines) - len(success)) + success
        parts = []
        for line, is_success in zip(self._log_lines, success):
            escaped = html.escape(line)
            if is_success:
                parts.append(f'<div style="color:{tok["success"]};">{escaped}</div>')
            else:
                parts.append(f'<div style="color:{tok["fg4"]};">{escaped}</div>')
        self.log_text.setHtml("".join(parts))
        sb = self.log_text.verticalScrollBar()
        sb.setValue(sb.maximum())

    # -------------------------------------------------------------- status

    def _refresh_status_idle(self):
        if self._worker is not None:
            return
        # "Done" only while the current file is the one that run finished;
        # after a clear or a new pick it would describe a different file.
        run_audio = self._run_snapshot.audio_path if self._run_snapshot else None
        if self._log_done and self.audio_path and run_audio == self.audio_path:
            self.status_label.setText(self.tr("Done"))
        elif self.audio_path and self._hf_gate_failure is not None:
            # A failed Start gate still applies (banner shows the setup
            # action): Start with speakers would not run yet.
            self.status_label.setText(self._hf_gate_status_text())
        elif self.audio_path:
            self.status_label.setText(self.tr("Ready to start"))
        else:
            self.status_label.setText(self.tr("No file selected"))

    # -------------------------------------------------------------- theme

    def apply_theme(self, dark):
        self.dark = dark
        tok = th.tokens(dark)
        set_focus_ring_tokens(tok)
        # WA_StyledBackground: a plain QWidget's `background-color` QSS rule
        # is stored but never actually painted unless this attribute is on
        # (QFrame-derived widgets like Card get it implicitly; a bare
        # QWidget acting as the window's page, like this one inside
        # MainWindow's _PageScrollArea, does not). Without it, every
        # pixel not covered by an explicitly-styled child (Card,
        # warning_frame, etc.) falls through to
        # QMainWindow's own native palette -- on Windows with OS-level dark
        # mode, that default is a dark gray regardless of Scribby's own
        # light/dark toggle. Invisible in the dark theme (close enough to
        # this app's own dark bg to look coincidentally correct) but breaks
        # legibility badly in the light theme (found via this session's
        # real-display screenshot verification, not visible under the
        # QT_QPA_PLATFORM=offscreen convention used previously -- offscreen
        # doesn't inherit a real OS palette the same way).
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"background-color: {tok['bg']}; color: {tok['fg']};")

        self.page_title.setStyleSheet(f"color: {tok['fg']};")
        self.page_subtitle.setStyleSheet(f"color: {tok['fg2']}; font-size: 12.5px; margin-top: 3px;")

        for frame, label_widgets in (
            (self.live_btn, (self.live_glyph, self.live_btn_label)),
            (self.settings_btn, (self.settings_gear, self.settings_text)),
        ):
            frame.setStyleSheet(f"""
                ClickableFrame {{ background: {tok['card2']}; border: 1px solid {tok['line2']}; border-radius: 6px; }}
                ClickableFrame:hover {{ background: {tok['btn']}; }}
            """)
            frame.set_focus_colors(tok["fg"], tok["card2"])
            for w in label_widgets:
                w.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")

        self.dropzone.apply_theme(tok)
        self.queue_card.apply_theme(tok)
        self._update_queue_ui()
        self.list_card.apply_theme(tok)
        for w in self._card_fill_widgets:
            w.setStyleSheet("background: transparent;")
        for lbl, style in (
            (self.save_label, f"color: {tok['fg']}; font-size: 13px;"),
            (self.save_sub, f"color: {tok['fg2']}; font-size: 11.5px;"),
            (self.speakers_label, f"color: {tok['fg']}; font-size: 13px;"),
            (self.speakers_sub, f"color: {tok['fg2']}; font-size: 11.5px;"),
        ):
            lbl.setStyleSheet(style + " border: none; background: transparent;")
        self.speakers_control.apply_theme(tok)

        self.output_dir_edit.setStyleSheet(f"""
            QLineEdit {{ background: transparent; color: {tok['fg2']}; border: none;
                         font-size: 12px; padding: 3px 4px; }}
            QLineEdit:focus {{ background: {tok['btn']}; border-radius: 4px; color: {tok['fg']}; }}
        """)
        self.output_browse_btn.setStyleSheet(
            f"QPushButton {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']}; "
            f"border-radius: 6px; padding: 5px 14px; font-size: 12.5px; }}"
            f"QPushButton:hover {{ background: {tok['btnHi']}; }}"
        )

        self.profile_label.setStyleSheet(f"color: {tok['fg2']}; font-size: 12px;")
        self.change_settings_link.apply_theme(tok)
        self.hf_setup_link.apply_theme(tok)

        self._style_run_button()
        self.done_card.apply_theme(tok)
        self.status_label.setStyleSheet(f"color: {tok['fg2']}; font-size: 12.5px; border: none; background: transparent;")
        self.overall_caption.setStyleSheet(f"color: {tok['fg2']}; font-size: 12px; border: none; background: transparent;")
        self._set_percent(self.progress_bar.value())
        self.timing_label.setStyleSheet(f"color: {tok['fg2']}; font-size: 11.5px; border: none; background: transparent;")

        self.progress_bar.setCustomBarColor(tok["acc"], tok["acc"])
        overlay_color = QColor(tok["seg"])
        self.progress_bar.setCustomBackgroundColor(overlay_color, overlay_color)
        self.check_busy_bar.setCustomBarColor(tok["acc"], tok["acc"])

        self.result_card.apply_theme(tok)
        self._result_head_sep.setStyleSheet(f"background-color: {tok['sep']}; border: none;")
        self.result_title.setStyleSheet(f"color: {tok['fg2']}; font-size: 12px; border: none; background: transparent;")
        self.log_text.setStyleSheet(
            f"QTextEdit {{ background: transparent; color: {tok['fg4']}; border: none; padding: 12px 16px; }}"
        )

        self._update_chips()
        self._render_warning_banner()
        self._render_log()
        if self._transcript_window is not None:
            self._transcript_window.apply_theme(dark)
        if self._live_window is not None:
            self._live_window.apply_theme(dark)

    def retranslate_ui(self):
        """Re-runs this tab's static-chrome setText() calls -- see
        settings_tab.SettingsTab.retranslate_ui()'s docstring for why this
        step exists at all. Bounded scope (UI localization): covers the
        top-level page chrome, the
        Save-to/Speakers/profile rows, the action row, the result card
        and its buttons (and their state-dependent tooltips), DropZone/
        SpeakersControl, the Live window and the transcript window, if
        already built (LiveTranscriptionWindow/LivePanel/TranscriptWindow --
        each has its own retranslate_ui(), called here; a window not built
        yet is built in the new language anyway). Deliberately does NOT
        cover the diagnostic Log
        panel's own line content (mixes real subprocess stdout with any
        GUI-authored lines -- translating only the GUI-authored ones would
        look more broken, not less, than leaving the whole panel as-is).
        Also re-runs _revalidate()
        so the hardware-compatibility warning banner (built from self.tr()
        calls, not static chrome -- its content depends on live
        settings/system state) is rebuilt in the new language rather than
        staying in whatever language it was first computed in; a plain
        setText() re-run wouldn't help here since the banner's strings are
        already-formatted text, not a widget holding a static self.tr() call.
        A mid-run status_label/timing_label message is intentionally left
        showing whatever language it was already in when the switch
        happened -- it will read correctly in the new language the next
        time that label updates on its own (the next progress tick, the
        next terminal state), not necessarily instantly."""
        self.page_title.setText(self.tr("Transcription"))
        self.page_subtitle.setText(self.tr("Local transcription with speaker labels"))
        self.settings_text.setText(self.tr("Settings"))
        self.live_btn_label.setText(self.tr("Live"))
        self._update_chips()  # "Offline", "no VAD", "beam N", "Translate → EN" are translated
        self._revalidate()

        self.dropzone.retranslate_ui()
        self._update_queue_ui()

        self.save_label.setText(self.tr("Save to"))
        self.save_sub.setText(self.tr("Next to the source file by default"))
        self.output_dir_edit.setPlaceholderText(self.tr("Not selected"))
        self.output_browse_btn.setText(self.tr("Browse…"))
        self.speakers_label.setText(self.tr("Speakers"))
        self.speakers_sub.setText(self.tr("Detect automatically or set the count; 1 = no speaker labels"))
        self.speakers_control.retranslate_ui()

        self.profile_label.setText(self.tr("Profile"))
        self.change_settings_link.setText(self.tr("Change…"))
        self.hf_setup_link.setText(self.tr("Set up speaker identification…"))
        self.hf_setup_link.setAccessibleName(self.hf_setup_link.text())
        # The name of whichever owner has the bar now (check or download).
        self.check_busy_bar.setAccessibleName(self._busy_bar_name())

        self._style_run_button()
        self._refresh_status_idle()
        self.overall_caption.setText(self.tr("Overall progress"))

        self.result_title.setText(self.tr("Log"))
        self.rename_speakers_btn.setText(self.tr("Rename speakers…"))
        self.export_docx_btn.setText(self.tr("Export as DOCX"))
        self.export_pdf_btn.setText(self.tr("Export as PDF"))
        self.export_redacted_btn.setText(self.tr("Export redacted"))
        self.open_result_btn.setText(self.tr("Open folder"))
        self.open_transcript_btn.setText(self.tr("Open transcript"))
        self.done_card.retranslate_ui()
        if self._card_shown:
            self._sync_done_card()
        # Their "No transcript available yet" tooltip depends on the
        # enabled state -- re-applied for the state each button is in now.
        self._set_transcript_button_enabled(self.open_transcript_btn.isEnabled())
        self._set_rename_button_enabled(self.rename_speakers_btn.isEnabled(),
                                        no_speakers=self._rename_no_speakers)
        self._set_export_docx_button_enabled(self.export_docx_btn.isEnabled())
        self._set_export_pdf_button_enabled(self.export_pdf_btn.isEnabled())
        self._set_export_redacted_button_enabled(self.export_redacted_btn.isEnabled())

        # Built once and reused (see _on_open_live_window), so it needs its
        # own re-render; not built yet means it will be built in the new
        # language anyway.
        if self._live_window is not None:
            self._live_window.retranslate_ui()
        # Same for the transcript window: one instance per TaskTab, owned by
        # it (Qt parent) and only hidden on close, so this reference is never
        # stale -- a hidden window is retranslated too and reopens in the
        # new language.
        if self._transcript_window is not None:
            self._transcript_window.retranslate_ui()
        self._sync_accessibility()  # after every label above was re-set
