# coding: utf-8
"""The summarization engine's error messages in the UI language.

summarize.py is a Qt-free engine module: its exceptions
(SummarizationError, TemplateError) keep their English str() for logs and
tests, and carry `code` plus `params` (see summarize.ERROR_MESSAGES). This
module turns that pair into display text at DISPLAY time, through literal
self.tr() calls in the QObject subclass SummarizeErrors (= the Qt context),
which lupdate can extract (this file is in the lupdate file list,
test_i18n.SOURCE_FILES). A class with self.tr(), not module-level
QCoreApplication.translate(): PySide6's lupdate does not mark a
QCoreApplication.translate(..., n) call as a plural (numerus) message, and
does not extract it at all when `n` is an expression; self.tr("...", "", n)
gets both right.

Because the translation happens when the text is shown, a window that keeps
the exception object (TranscriptWindow, LiveTranscriptionWindow) shows the
reason in the new language after a language switch.

The English source of every message here must equal
summarize.ERROR_MESSAGES[code] (with %n standing for the count;
gui_pyside/tests/test_summary_errors.py checks it). OS and library text inside a message
(`{error}`) stays as the library wrote it.

Anything this module can't translate falls back to str(error): an error
without a code (raised by a caller or a test), an unknown code, a missing or
malformed param, or a translation whose placeholders don't fit. It never
raises and never returns an empty string for an exception.

Bidi controls: the string params carry user-chosen names (template names and
file names from "Add template", a template key, a saved model id, paths) and
OS/library text that can quote them. Each string param VALUE goes through
transcript_export.strip_bidi_controls() before it is formatted in, the same
display-time rule the Settings template list applies to the same names, so a
file name crafted with an override (e.g. RLO U+202E) can't reorder the
message around it. Only the values are stripped, never the formatted result:
translations wrap placeholders in isolates (ar uses FSI/LRI ... PDI) and
those must survive. The English fallback (str(exc) of a coded exception) is
stripped as a whole: its template is ERROR_MESSAGES (no bidi controls) and the
rest is the same untrusted values. A plain str (the worker's already
translated last-resort text) is shown as is; the worker strips its own value.
summarize.py's str(exc)/params stay unchanged (logs, tests).
"""
from PySide6.QtCore import QObject

import i18n
from transcript_export import strip_bidi_controls


class SummarizeErrors(QObject):
    """One method per summarize.ERROR_MESSAGES code: params dict -> text in
    the UI language. The class name is the translation context; don't
    rename it without renaming the context in every .ts file."""

    def template_default_missing(self, p):
        #: The bundled summary template file is missing (a broken installation).
        #: {path} is the full path where it was expected; keep it as is.
        return self.tr(
            "The built-in default summary template is missing from the installation "
            "(expected at '{path}').").format(path=p["path"])

    def template_unreadable(self, p):
        #: A summary template file could not be read while making a summary or
        #: exporting the template. {template} is the template's name as shown in
        #: Settings; {error} is the operating system's error text (usually English).
        return self.tr(
            "Couldn't read summary template '{template}': {error}").format(
                template=p["template"], error=p["error"])

    def template_too_large(self, p):
        #: A summary template in the templates folder is too large to use.
        #: %n is the file size in bytes; {template} is the template's name as shown
        #: in Settings; {limit} is the maximum size in bytes (a whole number).
        return self.tr(
            "Summary template '{template}' is %n byte(s), over the "
            "{limit}-byte limit for a summary template.", "", _count(p["size"])).format(
                template=p["template"], limit=_count(p["limit"]))

    def template_empty(self, p):
        #: The chosen summary template file has no text. {template} is the
        #: template's name as shown in Settings.
        return self.tr(
            "Summary template '{template}' is empty.").format(template=p["template"])

    def template_unknown(self, p):
        #: Settings -> Export template: the selected template no longer exists.
        #: {key} is the template's file name without ".md".
        return self.tr(
            "Unknown summary template '{key}'.").format(key=p["key"])

    def template_file_not_markdown(self, p):
        #: Settings -> Add template: the file the user picked is not a Markdown file.
        #: {name} is the file name. Keep ".md" as is.
        return self.tr(
            "'{name}' is not a .md (Markdown) file.").format(name=p["name"])

    def template_file_unreadable(self, p):
        #: Settings -> Add template: the file the user picked could not be read.
        #: {path} is its full path; {error} is the operating system's error text
        #: (usually English).
        return self.tr(
            "Couldn't read '{path}': {error}").format(path=p["path"], error=p["error"])

    def template_file_too_large(self, p):
        #: Settings -> Add template: the file the user picked is too large to be a
        #: summary template. %n is its size in bytes; {name} is the file name;
        #: {limit} is the maximum size in bytes (a whole number).
        return self.tr(
            "'{name}' is %n byte(s) -- summary templates are short "
            "structural instructions (section headings + brief notes), not full "
            "documents. The limit is {limit} bytes.", "", _count(p["size"])).format(
                name=p["name"], limit=_count(p["limit"]))

    def template_file_empty(self, p):
        #: Settings -> Add template: the file the user picked has no text.
        #: {name} is the file name.
        return self.tr("'{name}' is empty.").format(name=p["name"])

    def template_copy_failed(self, p):
        #: Settings -> Add template: the picked file could not be copied into
        #: Scribby's own templates folder. {name} is the file name; {error} is the
        #: operating system's error text (usually English).
        return self.tr(
            "Couldn't copy '{name}' into the templates folder: {error}").format(
                name=p["name"], error=p["error"])

    def model_hash_mismatch(self, p):
        #: A downloaded summary model file failed its integrity check. {filename}
        #: is the model file name; {model} is the model's name as shown in
        #: Settings; {expected} and {actual} are SHA256 checksums (keep the two
        #: aligned lines and the indentation). Keep `hf cache delete` as is: it is
        #: a command.
        return self.tr(
            "The downloaded summary model file '{filename}' ({model}) does not match "
            "the SHA256 Hugging Face publishes for it.\n"
            "  expected: {expected}\n"
            "  actual:   {actual}\n"
            "This means a corrupted download or a modified file in the Hugging Face cache. "
            "Delete the cached copy (for example with `hf cache delete`) and let Scribby "
            "download it again.").format(
                filename=p["filename"], model=p["model"], expected=p["expected"], actual=p["actual"])

    def model_missing_offline(self, p):
        #: Offline mode is on and the summary model has never been downloaded.
        #: {model} is the model's name as shown in Settings; {repo} is its Hugging
        #: Face repository id (keep as is); {gb} is the download size in gigabytes,
        #: already formatted for your language. "Offline mode", "Settings" and
        #: "General" are the names of the switch, the window and its section: use
        #: the same words as there.
        return self.tr(
            "Offline mode is on, and the summary model '{model}' ({repo}) is not "
            "downloaded yet, so no summary was made. Turn off Offline mode in Settings -> General "
            "to download it (~{gb} GB) with the next summary. You can "
            "turn Offline mode back on afterwards.").format(
                model=p["model"], repo=p["repo"], gb=_decimal(p["gb"]))

    def model_download_failed(self, p):
        #: Downloading the summary model failed. {model} is the model's name as
        #: shown in Settings; {repo} is its Hugging Face repository id (keep as
        #: is); {error} is the download library's error text (English).
        return self.tr(
            "Couldn't download the summary model '{model}' from Hugging Face "
            "({repo}): {error}. Check your internet connection and try again.").format(
                model=p["model"], repo=p["repo"], error=p["error"])

    def model_download_unexpected(self, p):
        #: Downloading the summary model failed for a reason that is NOT a
        #: connection problem (e.g. a bug). {model} is the model's name as shown
        #: in Settings; {repo} is its Hugging Face repository id (keep as is);
        #: {error} is the error's type and text (English, keep as is).
        return self.tr(
            "Couldn't download the summary model '{model}' from Hugging Face "
            "({repo}) because of an unexpected error: {error}. Try again; if it "
            "happens again, please report this message.").format(
                model=p["model"], repo=p["repo"], error=p["error"])

    def cuda_runtime_missing(self, p):
        #: Summaries need NVIDIA libraries that are not installed. Keep the file
        #: names (cublas64_13.dll, cublasLt64_13.dll, setup.ps1) as is. {command}
        #: is a command line the user can copy and run: keep it as is.
        return self.tr(
            "Summaries need NVIDIA's CUDA 13 cuBLAS libraries (cublas64_13.dll and "
            "cublasLt64_13.dll), and they were not found. To fix it, run setup.ps1 "
            "again, or reinstall them from the Scribby folder with: "
            "{command} -- then restart Scribby. Alternatively, install the NVIDIA CUDA "
            "Toolkit 13.x and restart Scribby. Transcription doesn't need them and "
            "still works.").format(command=p["command"])

    def runtime_start_failed(self, p):
        #: The local summary runtime (llama.cpp, keep the name) could not start.
        #: {error} is the library's error text (English).
        return self.tr(
            "Couldn't start the summary runtime (llama.cpp): {error}").format(error=p["error"])

    def model_load_failed(self, p):
        #: The summary model could not be loaded, neither on the graphics card
        #: (GPU) nor on the processor (CPU). {error} is the library's error text
        #: (English).
        return self.tr(
            "Couldn't load the summary model on GPU or CPU: {error}. "
            "The GPU may be out of memory (close other GPU-heavy apps and try again), "
            "or the downloaded file may be corrupted (delete it from the Hugging Face "
            "cache and let it re-download).").format(error=p["error"])

    def generation_failed(self, p):
        #: The summary model failed while writing the summary. {error} is the
        #: library's error text (English).
        return self.tr("Summary generation failed: {error}").format(
            error=p["error"])

    def context_too_small(self, p):
        #: The summary instructions do not leave room for the transcript in the
        #: model's context window. %n is the window size in tokens (for example
        #: 4096). "template" and "terminology preset" are the summary template and
        #: the terminology preset chosen in Settings.
        return self.tr(
            "The transcript can't be summarized within this model's %n-token context window: "
            "the summary instructions (template and terminology) leave too little room. "
            "Try a shorter summary template or terminology preset, or free GPU memory "
            "so the model can load with its full context.", "", _count(p["tokens"]))

    def model_unknown(self, p):
        #: The summary model saved in the settings is not one Scribby knows.
        #: {model} is the saved model id (keep as is).
        return self.tr("Unknown summary model '{model}'.").format(
            model=p["model"])

    def transcript_empty(self, p):
        #: Summary requested for a transcript with no text in it.
        return self.tr("The transcript is empty -- nothing to summarize.")

    def save_failed(self, p):
        #: The summary was made but writing the summary file failed. {path} is the
        #: file's full path; {error} is the operating system's error text (usually
        #: English).
        return self.tr(
            "Summary was generated but couldn't be saved to '{path}': {error}").format(
                path=p["path"], error=p["error"])


# summarize.ERROR_MESSAGES' codes -> display text in the UI language.
MESSAGES = {
    "template_default_missing": SummarizeErrors.template_default_missing,
    "template_unreadable": SummarizeErrors.template_unreadable,
    "template_too_large": SummarizeErrors.template_too_large,
    "template_empty": SummarizeErrors.template_empty,
    "template_unknown": SummarizeErrors.template_unknown,
    "template_file_not_markdown": SummarizeErrors.template_file_not_markdown,
    "template_file_unreadable": SummarizeErrors.template_file_unreadable,
    "template_file_too_large": SummarizeErrors.template_file_too_large,
    "template_file_empty": SummarizeErrors.template_file_empty,
    "template_copy_failed": SummarizeErrors.template_copy_failed,
    "model_hash_mismatch": SummarizeErrors.model_hash_mismatch,
    "model_missing_offline": SummarizeErrors.model_missing_offline,
    "model_download_failed": SummarizeErrors.model_download_failed,
    "model_download_unexpected": SummarizeErrors.model_download_unexpected,
    "cuda_runtime_missing": SummarizeErrors.cuda_runtime_missing,
    "runtime_start_failed": SummarizeErrors.runtime_start_failed,
    "model_load_failed": SummarizeErrors.model_load_failed,
    "generation_failed": SummarizeErrors.generation_failed,
    "context_too_small": SummarizeErrors.context_too_small,
    "model_unknown": SummarizeErrors.model_unknown,
    "transcript_empty": SummarizeErrors.transcript_empty,
    "save_failed": SummarizeErrors.save_failed,
}


def _count(value):
    """A param used as a %n count or a whole-number placeholder: an int, or
    TypeError (-> the English fallback)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"not a count: {value!r}")
    return value


def _decimal(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"not a number: {value!r}")
    return i18n.format_decimal(value)


def _english(error) -> str:
    text = str(error)
    if isinstance(error, BaseException):
        # English text built from untrusted values (see the module docstring).
        text = strip_bidi_controls(text)
        if not text:
            return type(error).__name__
    return text


def _display_params(params: dict) -> dict:
    """`params` with every str value passed through strip_bidi_controls();
    numbers (counts, sizes) are left as they are."""
    return {k: strip_bidi_controls(v) if isinstance(v, str) else v for k, v in params.items()}


def summary_error_text(error) -> str:
    """Display text for `error` in the current UI language.

    `error` is normally a summarize.SummarizationError (or TemplateError)
    with `code`/`params`. Anything else -- a plain str (the worker's own,
    already translated last-resort message, or a test's), an exception without
    a code -- is shown as str(error)."""
    code = getattr(error, "code", None) if isinstance(error, BaseException) else None
    render = MESSAGES.get(code) if isinstance(code, str) else None
    params = getattr(error, "params", None)
    if render is None or not isinstance(params, dict):
        return _english(error)
    try:
        text = render(SummarizeErrors(), _display_params(params))
    except (KeyError, IndexError, ValueError, TypeError, AttributeError):
        # A missing/malformed param, or a translation whose {placeholders}
        # don't match the source: the English text is still correct.
        return _english(error)
    return text if isinstance(text, str) and text.strip() else _english(error)
