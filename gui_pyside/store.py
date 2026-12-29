# coding: utf-8
"""
Settings persistence — same file, same schema as the retired CustomTkinter
GUI used (SETTINGS_PATH/DEFAULT_SETTINGS there), inherited so an existing
settings.json on disk from before the migration stays readable.
"""
import json
import os
import tempfile

SETTINGS_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Scribby")
SETTINGS_PATH = os.path.join(SETTINGS_DIR, "settings.json")

DEFAULT_SETTINGS = {
    # A params.ENGINE_NAMES key. Anything else means "whisper".
    "engine": "whisper",
    # The Whisper size, kept while another engine is selected; a run uses
    # params.effective_model().
    "model": "medium",
    # Spoken language: "" = automatic, follows the UI language
    # (params.spoken_language_for_ui_locale(ui_language)) and keeps following
    # it across UI language switches; an ISO code (or "auto" = detect) = the
    # user's explicit pick, kept forever. Same pattern as "summary_model".
    # Was "ru" before 2026-11-12: a settings.json written then has a code
    # here and keeps it. The language a run uses is
    # SettingsTab.collect()["language"], never this raw value.
    "language": "",
    # Optional second spoken language ("" = none = single-language run).
    # Ignored by collect()/_build_args() when language is "auto" or equal to
    # "language"; forces VAD on (see settings_tab._sync_bilingual).
    "second_language": "",
    # CPU until the first system scan says otherwise: any save before its
    # result (TaskTab._persist at close, a folder pick) writes these, and a
    # GPU-less machine must never get "cuda"/float16 on disk. A GPU machine
    # gets params.recommend_settings() once the scan finishes.
    "compute_type": "int8",
    "beam_size": 5,
    # Id of a user-created terminology preset (glossaries.py), or "none".
    "prompt_preset": "none",
    "device": "cpu",
    "vad": True,
    # faster-whisper's task=translate,
    # surfaced as a "Translate to English" toggle next to Language in
    # Settings (see settings_tab.py's translate_switch).
    "translate": False,
    # Voice profiles: off by default, opt-in only (voice embeddings are
    # biometric data) --
    # gates both whether task_tab.py's _build_args() adds
    # --speaker-embeddings to the engine subprocess (so voice embeddings
    # are never computed-to-disk without this) and whether
    # RenameSpeakersDialog shows any identity-suggestion UI at all, even
    # if a stale <name>_speakers.json sidecar from a previous run happens
    # to still be on disk.
    "speaker_id_enabled": False,
    # PII masking: off by default, explicit opt-in, same
    # conservative posture as speaker_id_enabled above -- a different risk
    # category (protecting OTHER people's PII findable in the transcript
    # text, not the user's own biometric data), but the same "don't turn
    # this on for anyone silently" reasoning applies. Gates whether
    # task_tab.py's Result panel shows an "Export redacted" button at all
    # (hidden entirely when off, not just disabled -- see
    # TaskTab._on_settings_changed()) -- never changes what the existing
    # TXT/SRT/VTT/DOCX/PDF exports contain.
    "pii_masking_enabled": False,
    # UI redesign: a single "speaker_mode"
    # ('auto'|'exact'|'range') plus one "speakers" int (1-12) drive the
    # stepper -- Range derives its N-(N+2) window from that same int rather
    # than separate min/max steppers. min_speakers/max_speakers are kept
    # (unused by the new UI, never written going forward) purely so an
    # older settings.json doesn't lose fields a rollback might still read.
    "speaker_mode": "auto",
    "speakers": "2",
    "min_speakers": "",
    "max_speakers": "",
    "output_dir": "",
    # LLM-based post-transcription summarization (summarize.py, in-process in
    # this venv -- see that module's docstring for why it's not a subprocess
    # like transcribe_with_speakers.py). "generate_summary" gates the whole
    # stage. "summary_model" is the user's EXPLICIT pick -- one of
    # summarize.MODEL_CATALOG's keys -- or "" = automatic: SettingsTab then
    # uses summarize.recommended_model_key() for the scanned VRAM ("system"
    # below) and re-evaluates it after every system scan (user decision
    # 2026-11-07). Anything that isn't a catalog key (the removed "qwen3b",
    # a hand-edited value, a missing key in an older file) also means
    # automatic and is rewritten as "" by SettingsTab. Every settings.json
    # from before this release names "qwen3b" (the old default) unless the
    # user picked another model, so a saved "qwen7b"/"vikhr1_5b" there is a
    # real choice and stays explicit. The model a run actually uses is
    # SettingsTab.collect()["summary_model"], never this raw value.
    "generate_summary": False,
    "summary_model": "",
    # One of summarize.list_templates()'s keys ("default" is the bundled
    # built-in -- see summarize.DEFAULT_TEMPLATE_KEY, kept as a literal
    # string here rather than imported so this module doesn't gain a
    # dependency on summarize.py, same reasoning as "summary_model" above).
    "summary_template": "default",
    "system": None,
    "first_run_done": False,
    "theme": "dark",
    # UI localization: UI display language, independent of
    # "language" above (which is the transcription/spoken-audio language).
    # Default "en" matches i18n.DEFAULT_UI_LOCALE and every literal actually
    # written in gui_pyside's source -- a settings.json written before this
    # key existed merges in "en" here via DEFAULT_SETTINGS, so an upgrade
    # never silently changes what language an existing installation's GUI
    # displays in. store.py itself doesn't import i18n.py (keeps this
    # module dependency-free, same reasoning as "summary_template" above
    # not importing summarize.py) -- the two "en" defaults are kept in sync
    # by convention, checked by tests/test_i18n.py.
    "ui_language": "en",
    # Live transcription -- show the
    # warning about recording other people's voices ONCE, on first use of
    # Live mode (user decision from 2026-09-22: implementation is not blocked
    # on a separate legal
    # consultation, an explicit in-UI warning stands in for it instead).
    # Wording -- TaskTab._live_consent_title()/_live_consent_text() in
    # task_tab.py, marked there as a draft pending legal review.
    "live_consent_acknowledged": False,
    # Which version of that wording was acknowledged (task_tab.
    # LIVE_CONSENT_VERSION, an int >= 1). 0 = none recorded: a settings.json
    # from before 2026-11-07 has only the boolean above, so its user sees the
    # rewritten text once. A non-int value is coerced back to 0 by _coerce().
    "live_consent_version": 0,
    # Settings -> General -> Offline mode (2026-11-22). True = no Hugging Face
    # request from any part of the app: every engine child gets
    # HF_HUB_OFFLINE=1 (workers.OFFLINE_ENV) and summaries run with
    # offline=True (cache only). A model that isn't cached then fails with
    # an explicit message. Off by default: a first run must be able to
    # download its models. A non-bool value (hand-edited "true", 1, null)
    # falls back to False via _coerce(); a settings.json without the key
    # (every file from before this setting) merges in False.
    "offline_mode": False,
    # Start folder of the file dialogs (dialog_dirs.py, T16 #15): the folder
    # the user last picked a file/folder in. "" = never yet -> Documents.
    "last_open_dir": "",
    # Update check (update_check.py, design 2026-12-12): notify only, never
    # downloads. "update_check_auto" = the weekly check at start-up, on by
    # default (Settings -> General -> Updates switch); it never runs in
    # Offline mode. "update_next_check" = when the next start-up check is
    # due, ISO 8601 UTC ("+00:00"); "" or anything unreadable = due now
    # (update_check.is_due, which also treats a date more than 7 days ahead
    # as due, so a bad value can't silence the check for good).
    # "update_latest_seen" = the newer version a check found, stored as plain
    # "X.Y.Z" so Settings can show it after a restart without a request; shown
    # only through update_check.newer_seen(), never as raw text. Written only
    # by the update check, read-modify-write like dialog_dirs.remember().
    "update_check_auto": True,
    "update_next_check": "",
    "update_latest_seen": "",
}


# DEFAULT_SETTINGS' own value tells us the expected JSON type for most
# keys, but a key that defaults to None doesn't -- spelled out here so a
# corrupted or hand-edited settings.json carrying the wrong JSON type for
# it (e.g. a list for "system") gets coerced back to None at load time
# instead of reaching a `.get()` call downstream (SettingsTab.__init__ ->
# _render_system) and crashing the GUI at startup with an
# AttributeError/TypeError before any of its own error handling can run.
#
# Keys that are no longer in DEFAULT_SETTINGS (e.g. the removed security
# check's "security_last_check"/"security_result"/"security_offline") are
# dropped by load_settings() and so disappear on the next save; no
# migration step is needed.
_NULLABLE_KEY_TYPES = {
    "system": dict,
}


def _coerce(key, value):
    """Best-effort type-sanitize one loaded value against DEFAULT_SETTINGS'
    schema. On a type mismatch, fall back to that key's default rather than
    passing the wrong-typed value through -- consumers (SettingsTab/TaskTab)
    assume the schema's types and aren't expected to re-validate on every
    read."""
    if key in _NULLABLE_KEY_TYPES:
        expected = _NULLABLE_KEY_TYPES[key]
        if value is None or (isinstance(value, expected) and not isinstance(value, bool)):
            return value
        return None

    default = DEFAULT_SETTINGS[key]
    if isinstance(default, bool):
        return value if isinstance(value, bool) else default
    if isinstance(default, str):
        return value if isinstance(value, str) else default
    if isinstance(default, int):  # beam_size
        return value if (isinstance(value, int) and not isinstance(value, bool)) else default
    return value


def load_settings():
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return dict(DEFAULT_SETTINGS)
        merged = dict(DEFAULT_SETTINGS)
        merged.update({k: _coerce(k, v) for k, v in data.items() if k in DEFAULT_SETTINGS})
        return merged
    except Exception:
        return dict(DEFAULT_SETTINGS)


def save_settings(settings):
    # Write to a sibling temp file and os.replace() it over the real path
    # instead of truncating SETTINGS_PATH in place. A plain `open(path, "w")`
    # is visible to any other reader (this GUI's own next load_settings()
    # call, a second copy of this GUI launched by accident, ...) the instant
    # it truncates -- if
    # anything goes wrong mid-json.dump (or two writers interleave, see
    # test_store.py's concurrent-writer test) the file left on disk can be
    # truncated/interleaved and literally unparseable, not just stale.
    # os.replace() is an atomic rename on both Windows and POSIX: a
    # concurrent reader always sees either the fully-old or fully-new file,
    # never a partial one, and a writer that raises mid-dump leaves the real
    # file untouched (only the abandoned temp file is malformed).
    try:
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=SETTINGS_DIR, prefix=".settings-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, SETTINGS_PATH)
        except Exception:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    except Exception:
        pass
