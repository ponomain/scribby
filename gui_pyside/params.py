# coding: utf-8
"""
Recognition parameter constants and the recommendation heuristic.

Originally duplicated (not imported) from the now-retired CustomTkinter GUI
(gui_transcribe.py, removed 2026-08-30) to avoid pulling its customtkinter
dependency into the PySide6 process. Kept as its own copy here rather than
folded back into a shared module -- this is pure data/logic with no UI
coupling, so a small synced copy was always cheaper than a refactor, and
that's still true now that this is the only GUI.
"""
import functools
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
from onnx_recognizer import ONNX_MODELS  # noqa: E402  -- project root, loads no heavy package


def QT_TRANSLATE_NOOP(_context, text):
    """Marker for pyside6-lupdate only (same name/shape as Qt's macro):
    returns `text` unchanged, the lookup happens in language_display_name()."""
    return text


MODELS = ["tiny", "base", "small", "medium", "large-v2", "large-v3", "large-v3-turbo"]
# Copy of the engine's table; tests/test_whisper_turbo.py compares them.
WHISPER_REPO_OVERRIDES = {"large-v3-turbo": "dropbox-dash/faster-whisper-large-v3-turbo"}
# Was not trained to translate and is weak on Hindi (CER 20.9% against 7.7% for large-v3).
TURBO_MODEL = "large-v3-turbo"
# Settings -> Recognition. Product names, the same in every UI language.
ENGINE_NAMES = {"whisper": "Whisper", **{key: spec.label for key, spec in ONNX_MODELS.items()}}
COMPUTE_TYPES = ["int8", "int8_float16", "float16", "float32"]
# The engine refuses these with --device cpu.
CPU_UNSUPPORTED_COMPUTE = ("int8_float16", "float16")
BEAM_SIZES = [1, 2, 3, 5, 8, 10]

# Spoken-language list. Code set (everything except "auto") is
# the exact 100-entry faster_whisper.tokenizer._LANGUAGE_CODES tuple from
# the installed faster-whisper 1.2.1 in venv312 -- confirmed by direct
# inspection (`python -c "from faster_whisper.tokenizer import
# _LANGUAGE_CODES; print(sorted(_LANGUAGE_CODES))"`), not typed from
# memory. This module stays stdlib-only on purpose (see the module
# docstring -- it's imported into venv_gui, which never installs
# faster-whisper/torch/ctranslate2, so the codes are hardcoded here rather
# than imported live). tests/test_gui_language_list_matches_faster_whisper.py
# (root suite, venv312 -- the only place both faster_whisper and this
# module can be imported together) cross-checks this dict's keys against
# the real installed library on every test run, so a future faster-whisper
# upgrade that changes the supported set gets caught instead of silently
# drifting.
#
# Display names are the ENGLISH SOURCE text of the "Languages" translation
# context: each value is wrapped in QT_TRANSLATE_NOOP so pyside6-lupdate
# extracts it (params.py is in the lupdate file list, see I18N-GLOSSARY.md),
# and the UI shows language_display_name(code), never this raw value, so a
# Russian UI reads "Русский", not "Russian". They are cosmetic labels only,
# never sent to the engine: what actually reaches `--language` is always the
# ISO code key, e.g. "fr", and the combos keep the code as their userData, so
# saved settings do not depend on the UI language. The wrapper is a local
# identity function (not PySide6's own) so this module stays importable in
# venv312, which has no PySide6.
LANGUAGE_NAMES = {
    "auto": QT_TRANSLATE_NOOP("Languages", "Auto-detect"),
    "af": QT_TRANSLATE_NOOP("Languages", "Afrikaans"),
    "am": QT_TRANSLATE_NOOP("Languages", "Amharic"),
    "ar": QT_TRANSLATE_NOOP("Languages", "Arabic"),
    "as": QT_TRANSLATE_NOOP("Languages", "Assamese"),
    "az": QT_TRANSLATE_NOOP("Languages", "Azerbaijani"),
    "ba": QT_TRANSLATE_NOOP("Languages", "Bashkir"),
    "be": QT_TRANSLATE_NOOP("Languages", "Belarusian"),
    "bg": QT_TRANSLATE_NOOP("Languages", "Bulgarian"),
    "bn": QT_TRANSLATE_NOOP("Languages", "Bengali"),
    "bo": QT_TRANSLATE_NOOP("Languages", "Tibetan"),
    "br": QT_TRANSLATE_NOOP("Languages", "Breton"),
    "bs": QT_TRANSLATE_NOOP("Languages", "Bosnian"),
    "ca": QT_TRANSLATE_NOOP("Languages", "Catalan"),
    "cs": QT_TRANSLATE_NOOP("Languages", "Czech"),
    "cy": QT_TRANSLATE_NOOP("Languages", "Welsh"),
    "da": QT_TRANSLATE_NOOP("Languages", "Danish"),
    "de": QT_TRANSLATE_NOOP("Languages", "German"),
    "el": QT_TRANSLATE_NOOP("Languages", "Greek"),
    "en": QT_TRANSLATE_NOOP("Languages", "English"),
    "es": QT_TRANSLATE_NOOP("Languages", "Spanish"),
    "et": QT_TRANSLATE_NOOP("Languages", "Estonian"),
    "eu": QT_TRANSLATE_NOOP("Languages", "Basque"),
    "fa": QT_TRANSLATE_NOOP("Languages", "Persian"),
    "fi": QT_TRANSLATE_NOOP("Languages", "Finnish"),
    "fo": QT_TRANSLATE_NOOP("Languages", "Faroese"),
    "fr": QT_TRANSLATE_NOOP("Languages", "French"),
    "gl": QT_TRANSLATE_NOOP("Languages", "Galician"),
    "gu": QT_TRANSLATE_NOOP("Languages", "Gujarati"),
    "ha": QT_TRANSLATE_NOOP("Languages", "Hausa"),
    "haw": QT_TRANSLATE_NOOP("Languages", "Hawaiian"),
    "he": QT_TRANSLATE_NOOP("Languages", "Hebrew"),
    "hi": QT_TRANSLATE_NOOP("Languages", "Hindi"),
    "hr": QT_TRANSLATE_NOOP("Languages", "Croatian"),
    "ht": QT_TRANSLATE_NOOP("Languages", "Haitian Creole"),
    "hu": QT_TRANSLATE_NOOP("Languages", "Hungarian"),
    "hy": QT_TRANSLATE_NOOP("Languages", "Armenian"),
    "id": QT_TRANSLATE_NOOP("Languages", "Indonesian"),
    "is": QT_TRANSLATE_NOOP("Languages", "Icelandic"),
    "it": QT_TRANSLATE_NOOP("Languages", "Italian"),
    "ja": QT_TRANSLATE_NOOP("Languages", "Japanese"),
    "jw": QT_TRANSLATE_NOOP("Languages", "Javanese"),
    "ka": QT_TRANSLATE_NOOP("Languages", "Georgian"),
    "kk": QT_TRANSLATE_NOOP("Languages", "Kazakh"),
    "km": QT_TRANSLATE_NOOP("Languages", "Khmer"),
    "kn": QT_TRANSLATE_NOOP("Languages", "Kannada"),
    "ko": QT_TRANSLATE_NOOP("Languages", "Korean"),
    "la": QT_TRANSLATE_NOOP("Languages", "Latin"),
    "lb": QT_TRANSLATE_NOOP("Languages", "Luxembourgish"),
    "ln": QT_TRANSLATE_NOOP("Languages", "Lingala"),
    "lo": QT_TRANSLATE_NOOP("Languages", "Lao"),
    "lt": QT_TRANSLATE_NOOP("Languages", "Lithuanian"),
    "lv": QT_TRANSLATE_NOOP("Languages", "Latvian"),
    "mg": QT_TRANSLATE_NOOP("Languages", "Malagasy"),
    "mi": QT_TRANSLATE_NOOP("Languages", "Maori"),
    "mk": QT_TRANSLATE_NOOP("Languages", "Macedonian"),
    "ml": QT_TRANSLATE_NOOP("Languages", "Malayalam"),
    "mn": QT_TRANSLATE_NOOP("Languages", "Mongolian"),
    "mr": QT_TRANSLATE_NOOP("Languages", "Marathi"),
    "ms": QT_TRANSLATE_NOOP("Languages", "Malay"),
    "mt": QT_TRANSLATE_NOOP("Languages", "Maltese"),
    "my": QT_TRANSLATE_NOOP("Languages", "Myanmar"),
    "ne": QT_TRANSLATE_NOOP("Languages", "Nepali"),
    "nl": QT_TRANSLATE_NOOP("Languages", "Dutch"),
    "nn": QT_TRANSLATE_NOOP("Languages", "Nynorsk"),
    "no": QT_TRANSLATE_NOOP("Languages", "Norwegian"),
    "oc": QT_TRANSLATE_NOOP("Languages", "Occitan"),
    "pa": QT_TRANSLATE_NOOP("Languages", "Punjabi"),
    "pl": QT_TRANSLATE_NOOP("Languages", "Polish"),
    "ps": QT_TRANSLATE_NOOP("Languages", "Pashto"),
    "pt": QT_TRANSLATE_NOOP("Languages", "Portuguese"),
    "ro": QT_TRANSLATE_NOOP("Languages", "Romanian"),
    "ru": QT_TRANSLATE_NOOP("Languages", "Russian"),
    "sa": QT_TRANSLATE_NOOP("Languages", "Sanskrit"),
    "sd": QT_TRANSLATE_NOOP("Languages", "Sindhi"),
    "si": QT_TRANSLATE_NOOP("Languages", "Sinhala"),
    "sk": QT_TRANSLATE_NOOP("Languages", "Slovak"),
    "sl": QT_TRANSLATE_NOOP("Languages", "Slovenian"),
    "sn": QT_TRANSLATE_NOOP("Languages", "Shona"),
    "so": QT_TRANSLATE_NOOP("Languages", "Somali"),
    "sq": QT_TRANSLATE_NOOP("Languages", "Albanian"),
    "sr": QT_TRANSLATE_NOOP("Languages", "Serbian"),
    "su": QT_TRANSLATE_NOOP("Languages", "Sundanese"),
    "sv": QT_TRANSLATE_NOOP("Languages", "Swedish"),
    "sw": QT_TRANSLATE_NOOP("Languages", "Swahili"),
    "ta": QT_TRANSLATE_NOOP("Languages", "Tamil"),
    "te": QT_TRANSLATE_NOOP("Languages", "Telugu"),
    "tg": QT_TRANSLATE_NOOP("Languages", "Tajik"),
    "th": QT_TRANSLATE_NOOP("Languages", "Thai"),
    "tk": QT_TRANSLATE_NOOP("Languages", "Turkmen"),
    "tl": QT_TRANSLATE_NOOP("Languages", "Tagalog"),
    "tr": QT_TRANSLATE_NOOP("Languages", "Turkish"),
    "tt": QT_TRANSLATE_NOOP("Languages", "Tatar"),
    "uk": QT_TRANSLATE_NOOP("Languages", "Ukrainian"),
    "ur": QT_TRANSLATE_NOOP("Languages", "Urdu"),
    "uz": QT_TRANSLATE_NOOP("Languages", "Uzbek"),
    "vi": QT_TRANSLATE_NOOP("Languages", "Vietnamese"),
    "yi": QT_TRANSLATE_NOOP("Languages", "Yiddish"),
    "yo": QT_TRANSLATE_NOOP("Languages", "Yoruba"),
    "yue": QT_TRANSLATE_NOOP("Languages", "Cantonese"),
    "zh": QT_TRANSLATE_NOOP("Languages", "Chinese"),
}

# "auto" first (maps to language=None, i.e. "let the model detect it" --
# not itself a language), the rest alphabetically by ENGLISH name. This is
# the locale-independent canonical order (code lists, tests); the Settings
# combos re-sort by the translated name for the current UI locale via
# sorted_language_codes().
LANGUAGES = ["auto"] + sorted(
    (code for code in LANGUAGE_NAMES if code != "auto"),
    key=lambda code: LANGUAGE_NAMES[code],
)

LANGUAGES_CONTEXT = "Languages"


def spoken_language_for_ui_locale(locale_name):
    """Spoken-language code that matches a UI locale ("zh_CN" -> "zh",
    "pt_BR" -> "pt", "de" -> "de"); "en" for anything unknown. The default
    spoken language while settings.json "language" is "" (automatic, see
    store.DEFAULT_SETTINGS)."""
    if not isinstance(locale_name, str):
        return "en"
    base = locale_name.split("_")[0]
    return base if base in LANGUAGE_NAMES and base != "auto" else "en"


def language_display_name(code):
    """The language's name in the current UI language (Qt "Languages"
    context); the English source name when no translator covers it or Qt is
    unavailable. Unknown codes come back as the code itself."""
    english = LANGUAGE_NAMES.get(code)
    if english is None:
        return code
    try:
        from PySide6.QtCore import QCoreApplication
    except ImportError:  # venv312 (engine) has no PySide6
        return english
    return QCoreApplication.translate(LANGUAGES_CONTEXT, english)


def sorted_language_codes(locale_name="en", include_auto=True):
    """Language codes ordered by their TRANSLATED display name using a
    QCollator for `locale_name` (a UI locale code such as "ru", "zh_CN"),
    case-insensitive. "auto" (when included) always comes first. Falls back
    to the English-name order (`LANGUAGES`) when Qt is unavailable."""
    codes = [c for c in LANGUAGES if c != "auto"]
    try:
        from PySide6.QtCore import QCollator, QLocale, Qt
    except ImportError:
        return (["auto"] if include_auto else []) + codes
    collator = QCollator(QLocale(locale_name))
    collator.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    names = {c: language_display_name(c) for c in codes}
    codes.sort(key=functools.cmp_to_key(lambda a, b: collator.compare(names[a], names[b])))
    return (["auto"] if include_auto else []) + codes

# Memory/download-size heuristics used by the Task tab's hardware-warning
# banner (ported from gui_transcribe.py's estimate_memory_gb/MODEL_DOWNLOAD_MB
# / _model_cached, same duplication rationale as above).
MODEL_PARAMS_B = {
    "tiny": 0.039, "base": 0.074, "small": 0.244,
    "medium": 0.769, "large-v3-turbo": 0.81, "large-v2": 1.55, "large-v3": 1.55,
}
BYTES_PER_PARAM = {"int8": 1.0, "int8_float16": 1.2, "float16": 2.0, "float32": 4.0}
# The Whisper model stays in GPU memory while speaker detection runs, so the
# two add up. Measured in GB on 2026-12-29 with PyTorch capped at 1750 MiB, where
# detection still passes (1500 fails): small int8_float16 2.3, large-v3 int8_float16 3.8,
# float16 5.6; without detection 0.7, 2.4 and 4.1.
MEMORY_OVERHEAD_GB = 2.5
MEMORY_OVERHEAD_NO_DETECTION_GB = 1.0
MODEL_DOWNLOAD_MB = {
    "tiny": 75, "base": 145, "small": 484,
    "medium": 1500, "large-v3-turbo": 1600, "large-v2": 3000, "large-v3": 3000,
}


# Peak use during recognition, measured on 2026-12-29. "cuda": pieces of up to
# 30 s (GigaAM 26); speaker detection starts after the model is freed and needs less (2.1).
# "cpu": RAM of the engine process (Whisper medium int8, measured the same way,
# took 3.2 GB; the formula below gives 3.3).
ONNX_MEMORY_GB = {
    "gigaam-v4": {"cuda": 2.5, "cpu": 1.3},
    "parakeet-v3": {"cuda": 2.6, "cpu": 4.1},
}
# The cuda numbers leave out what Windows and other programs already hold,
# 0.25 GB on an idle laptop and more with a browser open.
ONNX_GPU_HEADROOM_GB = 0.5


def unrecognized_language(sc):
    """The first chosen language that the selected GigaAM or Parakeet does not
    recognize, or None. "auto" is never one: the engine detects the language."""
    spec = ONNX_MODELS.get(sc.get("engine"))
    language = sc.get("language") or "auto"
    if spec is None or language == "auto":
        return None
    chosen = (language, sc.get("second_language"))
    return next((code for code in chosen if code and code not in spec.languages), None)


def effective_model(sc):
    """The --model value of a run. ``sc["model"]`` is only the Whisper size:
    it stays set while GigaAM or Parakeet is selected, and is used when that
    engine does not recognize the chosen language."""
    engine = sc.get("engine")
    return engine if engine in ONNX_MODELS and not unrecognized_language(sc) else sc["model"]


def download_mb(model, device):
    if model in ONNX_MODELS:
        return round(ONNX_MODELS[model].download_gb(device) * 1000)
    return MODEL_DOWNLOAD_MB.get(model, 0)


def estimate_memory_gb(model, compute_type, device="cuda", detect_speakers=True):
    """``detect_speakers`` matters only for Whisper on the GPU: RAM was not
    measured without detection."""
    if model in ONNX_MODELS:
        headroom = ONNX_GPU_HEADROOM_GB if device == "cuda" else 0
        return round(ONNX_MEMORY_GB[model][device] + headroom, 1)
    params = MODEL_PARAMS_B.get(model, 1.55)
    per_param = BYTES_PER_PARAM.get(compute_type, 2.0)
    alone = device == "cuda" and not detect_speakers
    return round(params * per_param + (MEMORY_OVERHEAD_NO_DETECTION_GB if alone else MEMORY_OVERHEAD_GB), 1)


def fits_memory(model, compute_type, device, system):
    """Whether a run without speaker detection fits in all of the GPU's memory,
    or in all of the RAM on the CPU. True while that amount is unknown."""
    total = (system or {}).get("vram_gb" if device == "cuda" else "ram_gb")
    if isinstance(total, bool) or not isinstance(total, (int, float)) or not total > 0:
        return True
    return estimate_memory_gb(model, compute_type, device, detect_speakers=False) <= total


def model_cached(model, device="cuda"):
    """True if the faster-whisper `model` (a MODELS name) has a downloaded
    model.bin in the Hugging Face cache; for GigaAM and Parakeet, every file
    that `device` needs. Local only, no network. The cache
    folder comes from huggingface_hub.constants.HF_HUB_CACHE, which honours
    HF_HOME/HF_HUB_CACHE (the old hardcoded ~\\.cache\\huggingface\\hub did
    not), and the repo folder is matched exactly: a substring match let
    "base" count "...-base.en" or any repo with "base" in it (T16 #9)."""
    try:
        from huggingface_hub import constants  # lazy: keeps this module light

        spec = ONNX_MODELS.get(model)
        repo_id = spec.repo_id if spec else WHISPER_REPO_OVERRIDES.get(model, f"Systran/faster-whisper-{model}")
        repo_dir = os.path.join(constants.HF_HUB_CACHE, "models--" + repo_id.replace("/", "--"))
        snapshots = os.path.join(repo_dir, "snapshots")
        if spec:
            return all(os.path.isfile(os.path.join(snapshots, spec.revision, name))
                       for name in spec.files(device))
        return any(os.path.isfile(os.path.join(snapshots, name, "model.bin"))
                   for name in os.listdir(snapshots))
    except Exception:
        return False


def recommend_settings(system):
    rec = {"device": "cpu", "model": "small", "compute_type": "int8", "beam_size": 5}
    vram = (system or {}).get("vram_gb") or 0
    if system and system.get("cuda_available") and vram >= estimate_memory_gb("base", "int8", "cuda"):
        rec["device"] = "cuda"
        if vram >= 10:
            rec.update({"model": "large-v3", "compute_type": "float16"})
        elif vram >= 7:
            rec.update({"model": "large-v3", "compute_type": "int8_float16"})
        elif vram >= 5:
            rec.update({"model": "medium", "compute_type": "int8_float16"})
        elif vram >= 3.5:
            rec.update({"model": "small", "compute_type": "int8_float16"})
        else:
            rec.update({"model": "base", "compute_type": "int8"})
    else:
        ram = (system or {}).get("ram_gb") or 8
        # Part of a 16 GB computer's RAM can be reserved by hardware.
        if ram >= 13.5:
            rec.update({"model": "small", "compute_type": "int8", "beam_size": 3})
        else:
            rec.update({"model": "base", "compute_type": "int8", "beam_size": 1})
    return rec
