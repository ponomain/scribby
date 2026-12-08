# coding: utf-8
"""summarize.py's error messages are translatable (2026-11-24).

summarize.py stays Qt-free: its SummarizationError/TemplateError keep their
English str() and carry `code` + `params`. gui_pyside/summary_errors.py turns
them into text in the UI language at display time (context SummarizeErrors).

Checks:
- every error summarize.py raises has a known code and the right params, and
  its str() is the English text it always was;
- summary_errors has one message per code, and with no translator its text
  equals str(exc) (so the two English copies can't drift apart);
- a tagging translator proves each message is looked up under
  SummarizeErrors, with its placeholders and %n filled in;
- anything it can't translate falls back to str(exc), never raises, never
  returns an empty text;
- every display site (the transcript window, the Live window, the two
  Settings template dialogs) goes through it, and the windows re-translate on
  a language switch;
- summarize.py still imports with PySide6 unavailable.
"""
import copy
import os
import re
import subprocess
import sys

import pytest
from PySide6.QtCore import QTranslator

import summarize
import summary_errors
import workers

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CTX = "SummarizeErrors"

# Representative params per code (the shapes summarize.py passes: str, and
# int/float for counts and sizes).
PARAMS = {
    "template_default_missing": {"path": r"C:\Scribby\summary_templates\default.md"},
    "template_unreadable": {"template": "Weekly Sync", "error": "[Errno 13] Permission denied"},
    "template_too_large": {"template": "Huge", "size": 9000, "limit": 8192},
    "template_empty": {"template": "Blank"},
    "template_unknown": {"key": "gone"},
    "template_file_not_markdown": {"name": "notes.txt"},
    "template_file_unreadable": {"path": r"C:\x\a.md", "error": "[Errno 2] No such file"},
    "template_file_too_large": {"name": "big.md", "size": 9001, "limit": 8192},
    "template_file_empty": {"name": "empty.md"},
    "template_copy_failed": {"name": "a.md", "error": "disk full"},
    "model_hash_mismatch": {"filename": "m.gguf", "model": "Model X", "expected": "aa" * 32, "actual": "bb" * 32},
    "model_missing_offline": {"model": "Model X", "repo": "org/repo", "gb": 4.7},
    "model_download_failed": {"model": "Model X", "repo": "org/repo", "error": "timed out"},
    "model_download_unexpected": {"model": "Model X", "repo": "org/repo", "error": "AttributeError: boom"},
    "cuda_runtime_missing": {"command": r"venv_gui\Scripts\python.exe -m pip install a==1 b==2"},
    "runtime_start_failed": {"error": "llama.dll missing"},
    "model_load_failed": {"error": "out of memory"},
    "generation_failed": {"error": "ValueError: boom"},
    "context_too_small": {"tokens": 4096},
    "model_unknown": {"model": "qwen3b"},
    "transcript_empty": {},
    "save_failed": {"path": r"C:\out\s.txt", "error": "[Errno 28] No space left"},
}
NUMERUS_CODES = {"template_too_large", "template_file_too_large", "context_too_small"}


def _make(code, params=None):
    cls = summarize.TemplateError if code.startswith("template") else summarize.SummarizationError
    return summarize._error(cls, code, **(PARAMS[code] if params is None else params))


class _TaggingTranslator(QTranslator):
    """"<context> source"; numerus lookups "<context>[n] source" (Qt then
    substitutes %n itself)."""

    def translate(self, context, source, disambiguation=None, n=-1):
        if n is not None and n >= 0:
            return f"<{context}>[n] {source}"
        return f"<{context}> {source}"

    def isEmpty(self):
        return False


class _FixedTranslator(QTranslator):
    """Returns `text` for every SummarizeErrors lookup."""

    def __init__(self, text):
        super().__init__()
        self.text = text

    def translate(self, context, source, disambiguation=None, n=-1):
        return self.text if context == CTX else None

    def isEmpty(self):
        return False


@pytest.fixture
def install(qapp):
    installed = []

    def _install(translator):
        qapp.installTranslator(translator)
        installed.append(translator)

    yield _install
    for t in installed:
        qapp.removeTranslator(t)


# ---------------------------------------------------------------- engine side: codes, params, English str()

def test_the_two_tables_cover_the_same_codes():
    assert set(summarize.ERROR_MESSAGES) == set(summary_errors.MESSAGES) == set(PARAMS)


def test_every_raise_in_summarize_uses_a_known_code():
    """No message reaches the user without a code: every SummarizationError/
    TemplateError is built through _error() (only the cancellation, which is
    never shown, is raised directly), and every code is used."""
    with open(os.path.join(PROJECT_ROOT, "summarize.py"), encoding="utf-8") as f:
        source = f.read()
    direct = re.findall(r"raise (\w+)\(", source)
    assert set(direct) <= {"SummarizationCancelled", "_error", "_no_room_error"}, direct
    used = set(re.findall(r'_error\(\s*\w+,\s*"(\w+)"', source))
    used |= {"context_too_small", "model_missing_offline"} & set(re.findall(r'"(\w+)"', source))
    assert used == set(summarize.ERROR_MESSAGES), sorted(set(summarize.ERROR_MESSAGES) ^ used)


def test_error_keeps_english_str_and_carries_code_and_params():
    e = summarize._error(summarize.SummarizationError, "generation_failed", error=ValueError("boom"))
    assert str(e) == "Summary generation failed: boom"
    assert e.code == "generation_failed"
    assert e.params == {"error": "boom"}  # an exception param is stored as its text
    assert isinstance(e.params["error"], str)


def test_plain_construction_is_unchanged():
    e = summarize.SummarizationError("clear, user-facing message")
    assert str(e) == "clear, user-facing message" and e.args == ("clear, user-facing message",)
    assert e.code is None and e.params == {}
    assert str(summarize.SummarizationError()) == ""


def test_a_shallow_copy_keeps_code_and_params_but_not_the_traceback():
    try:
        raise _make("template_too_large")
    except summarize.TemplateError as e:
        original = e
    clone = copy.copy(original)
    assert type(clone) is summarize.TemplateError
    assert (str(clone), clone.code, clone.params) == (str(original), original.code, original.params)
    assert clone.__traceback__ is None


@pytest.fixture
def template_dirs(monkeypatch, tmp_path):
    user = tmp_path / "user"
    user.mkdir()
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user)
    monkeypatch.setattr(summarize, "BUILTIN_TEMPLATES_DIR", tmp_path / "no_builtin")
    return tmp_path, user


def _raised(fn, *args, **kwargs):
    with pytest.raises(summarize.SummarizationError) as excinfo:
        fn(*args, **kwargs)
    return excinfo.value


def test_template_errors_carry_codes_and_the_old_english_text(template_dirs):
    tmp, user = template_dirs
    (tmp / "a.txt").write_text("x")
    (tmp / "empty.md").write_text("  ")
    (tmp / "big.md").write_text("x" * 9000)
    (user / "blank.md").write_text(" ")
    (user / "huge.md").write_text("y" * 9000)

    cases = [
        (_raised(summarize.validate_template_file, tmp / "a.txt"),
         "template_file_not_markdown", {"name": "a.txt"},
         "'a.txt' is not a .md (Markdown) file."),
        (_raised(summarize.validate_template_file, tmp / "empty.md"),
         "template_file_empty", {"name": "empty.md"}, "'empty.md' is empty."),
        (_raised(summarize.validate_template_file, tmp / "big.md"),
         "template_file_too_large", {"name": "big.md", "size": 9000, "limit": 8192},
         "'big.md' is 9000 bytes -- summary templates are short structural instructions "
         "(section headings + brief notes), not full documents. The limit is 8192 bytes."),
        (_raised(summarize.read_template_file, "nope"),
         "template_unknown", {"key": "nope"}, "Unknown summary template 'nope'."),
        (_raised(summarize.load_template_body, "blank"),
         "template_empty", {"template": "Blank"}, "Summary template 'Blank' is empty."),
        (_raised(summarize.load_template_body, "huge"),
         "template_too_large", {"template": "Huge", "size": 9000, "limit": 8192},
         "Summary template 'Huge' is 9000 bytes, over the 8192-byte limit for a summary template."),
    ]
    for exc, code, params, text in cases:
        assert isinstance(exc, summarize.TemplateError)
        assert (exc.code, exc.params, str(exc)) == (code, params, text)

    missing = _raised(summarize.validate_template_file, tmp / "missing.md")
    assert missing.code == "template_file_unreadable"
    assert missing.params["path"] == str(tmp / "missing.md")
    assert str(missing) == f"Couldn't read '{tmp / 'missing.md'}': {missing.params['error']}"

    no_default = _raised(summarize.load_template_body, "nope")
    assert no_default.code == "template_default_missing"
    assert str(no_default).startswith("The built-in default summary template is missing")


def test_summarize_transcript_errors_carry_codes():
    e = _raised(summarize.summarize_transcript, [], "zzz", "o.txt")
    assert (e.code, e.params, str(e)) == ("model_unknown", {"model": "zzz"}, "Unknown summary model 'zzz'.")
    e = _raised(summarize.summarize_transcript, [{"text": " "}], summarize.DEFAULT_MODEL_KEY, "o.txt")
    assert (e.code, e.params, str(e)) == (
        "transcript_empty", {}, "The transcript is empty -- nothing to summarize.")


def test_offline_missing_model_error_carries_the_size_as_a_number(monkeypatch):
    import huggingface_hub

    monkeypatch.setattr(huggingface_hub, "try_to_load_from_cache", lambda **k: None)
    spec = summarize.MODEL_CATALOG["qwen7b"]
    e = _raised(summarize.download_model, spec, offline=True)
    assert e.code == "model_missing_offline"
    assert e.params == {"model": spec.label, "repo": spec.repo_id, "gb": spec.approx_download_gb}
    assert str(e) == summarize.offline_missing_model_message(spec)
    assert "(~4.7 GB)" in str(e)


def test_download_failure_error_carries_the_library_text(monkeypatch):
    import huggingface_hub

    def raising_download(*a, **k):
        # A connection failure (an OSError subclass); other OSErrors get
        # model_download_unexpected (test_summary_download_no_console.py).
        raise ConnectionError("simulated: no route")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", raising_download)
    monkeypatch.setattr(summarize, "_is_fully_cached", lambda spec: False)
    spec = summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    e = _raised(summarize.download_model, spec)
    assert e.code == "model_download_failed"
    assert e.params == {"model": spec.label, "repo": spec.repo_id, "error": "simulated: no route"}


def test_no_room_error_keeps_the_old_message():
    e = summarize._no_room_error(4096)
    assert e.code == "context_too_small" and e.params == {"tokens": 4096}
    assert str(e) == summarize._no_room_message(4096)
    assert "this model's 4096-token context window" in str(e)


# ---------------------------------------------------------------- GUI side: English parity, lookups, fallback

@pytest.mark.parametrize("code", sorted(PARAMS))
def test_without_a_translator_the_text_is_the_english_str(qapp, code):
    """The English source in summary_errors.py equals summarize.ERROR_MESSAGES
    (a plural message shows Qt's untranslated "byte(s)" until scribby_en.qm
    has its numerus entry)."""
    exc = _make(code)
    text = summary_errors.summary_error_text(exc)
    if code in NUMERUS_CODES:
        text = text.replace("byte(s)", "bytes")
    assert text == str(exc)


@pytest.mark.parametrize("code", sorted(PARAMS))
def test_each_message_is_looked_up_under_summarize_errors(qapp, install, code):
    install(_TaggingTranslator())
    exc = _make(code)
    text = summary_errors.summary_error_text(exc)
    tag = f"<{CTX}>[n] " if code in NUMERUS_CODES else f"<{CTX}> "
    assert text.startswith(tag)
    english = text[len(tag):]
    if code in NUMERUS_CODES:
        english = english.replace("byte(s)", "bytes")
    # Every placeholder was filled in with the exception's params (and %n
    # with the count).
    assert english == str(exc)
    assert "{" not in english and "%n" not in english


def test_numerus_messages_pass_the_count(qapp, install):
    seen = []

    class _Recorder(QTranslator):
        def translate(self, context, source, disambiguation=None, n=-1):
            if context == CTX:
                seen.append((source, n))
            return None

        def isEmpty(self):
            return False

    install(_Recorder())
    for code in sorted(NUMERUS_CODES):
        summary_errors.summary_error_text(_make(code))
    assert sorted(n for _src, n in seen) == [4096, 9000, 9001]
    assert all("%n" in src for src, _n in seen), seen


def test_decimal_size_uses_the_ui_locale(qapp, install, monkeypatch):
    import i18n

    monkeypatch.setattr(i18n, "_current_locale", "ru")
    install(_TaggingTranslator())
    text = summary_errors.summary_error_text(_make("model_missing_offline"))
    assert "(~4,7 GB)" in text


@pytest.mark.parametrize("error", [
    summarize.SummarizationError("no code at all"),
    summarize.SummarizationError("unknown code", code="not_a_code", params={}),
    summarize.SummarizationError("unhashable code", code=["template_empty"], params={}),
    summarize.SummarizationError("missing params", code="template_empty", params={}),
    summarize.SummarizationError("bad count", code="context_too_small", params={"tokens": "lots"}),
    summarize.SummarizationError("params not a dict", code="template_empty", params={}),
    ValueError("some other exception"),
])
def test_anything_untranslatable_falls_back_to_str(qapp, error):
    if str(error) == "params not a dict":
        error.params = None
    assert summary_errors.summary_error_text(error) == str(error)


def test_a_plain_string_is_shown_as_is(qapp, install):
    install(_TaggingTranslator())
    # The worker's last-resort message arrives already translated.
    assert summary_errors.summary_error_text("already translated") == "already translated"


def test_an_exception_without_text_is_never_shown_empty(qapp):
    assert summary_errors.summary_error_text(summarize.SummarizationError()) == "SummarizationError"


@pytest.mark.parametrize("bad", ["Unbekannt {nope}.", "{", "", "   "])
def test_a_broken_translation_falls_back_to_english(qapp, install, bad):
    install(_FixedTranslator(bad))
    exc = _make("template_empty")
    assert summary_errors.summary_error_text(exc) == str(exc)


# ---------------------------------------------------------------- display sites

def test_worker_emits_the_structured_error(qapp, monkeypatch):
    def raiser(*a, **k):
        raise _make("context_too_small")

    monkeypatch.setattr(summarize, "summarize_transcript", raiser)
    worker = workers.SummarizeWorker([{"text": "hi"}], "vikhr1_5b", "unused.txt", system=None)
    results = []
    worker.finished_error.connect(results.append)
    worker.run()
    assert len(results) == 1
    (err,) = results
    assert isinstance(err, summarize.SummarizationError)
    assert err.code == "context_too_small" and err.params == {"tokens": 4096}
    assert err.__traceback__ is None


def _switch(tt, install):
    install(_TaggingTranslator())
    tt.retranslate_ui()


def test_transcript_window_translates_and_retranslates_the_reason(main_window, install):
    tt = main_window.task_tab
    exc = _make("template_empty")
    tt._transcript_rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "hi"}]
    tt._summary_enabled_this_run = True
    tt._on_summary_finished_error(exc)
    tt._open_transcript_window()
    win = tt._transcript_window
    assert win.summary_label.text() == "Summary failed: " + str(exc)
    # The Log panel line stays English.
    assert "Summary error: " + str(exc) in tt._log_lines

    _switch(tt, install)

    assert win.summary_label.text() == (
        "<TranscriptWindow> Summary failed: <SummarizeErrors> Summary template 'Blank' is empty.")


def test_live_window_translates_and_retranslates_the_reason(main_window, install):
    tt = main_window.task_tab
    tt._on_open_live_window()
    win = tt._live_window
    win.set_live_text("hello world")
    tt._on_live_summary_finished_error(_make("transcript_empty"))
    assert win.summary_label.text() == "Summary failed: The transcript is empty -- nothing to summarize."

    _switch(tt, install)

    assert win.summary_label.text() == (
        "<LiveTranscriptionWindow> Summary failed: "
        "<SummarizeErrors> The transcript is empty -- nothing to summarize.")


def test_add_template_dialog_shows_the_translated_reason(main_window, install, monkeypatch, tmp_path):
    import settings_tab

    st = main_window.settings_tab
    bad = tmp_path / "notes.txt"
    bad.write_text("x")
    monkeypatch.setattr(settings_tab.QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), ""))
    shown = []
    monkeypatch.setattr(settings_tab.QMessageBox, "warning", lambda parent, title, text, *a: shown.append(text))
    install(_TaggingTranslator())

    st._on_add_template_clicked()

    assert shown == ["<SummarizeErrors> 'notes.txt' is not a .md (Markdown) file."]


def test_export_template_dialog_shows_the_translated_reason(main_window, install, monkeypatch):
    import settings_tab

    st = main_window.settings_tab
    monkeypatch.setattr(st.summary_template_combo, "currentData", lambda *a: "gone")
    monkeypatch.setattr(summarize, "read_template_file",
                        lambda key: (_ for _ in ()).throw(_make("template_unknown")))
    shown = []
    monkeypatch.setattr(settings_tab.QMessageBox, "warning", lambda parent, title, text, *a: shown.append(text))
    install(_TaggingTranslator())

    st._on_export_template_clicked()

    assert shown == ["<SummarizeErrors> Unknown summary template 'gone'."]


def test_lupdate_extracts_every_message_with_its_translator_comment(tmp_path):
    """summary_errors.py is in the lupdate file list (test_i18n.SOURCE_FILES)
    and every message is a literal lupdate can see."""
    import xml.etree.ElementTree as ET

    from test_i18n import _LUPDATE, GUI_PYSIDE_DIR, SOURCE_FILES
    if not os.path.isfile(_LUPDATE):
        pytest.skip("lupdate binary not found")
    assert "summary_errors.py" in SOURCE_FILES
    ts = str(tmp_path / "probe.ts")
    result = subprocess.run([_LUPDATE] + SOURCE_FILES + ["-ts", ts, "-source-language", "en"],
                            cwd=GUI_PYSIDE_DIR, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    messages = [m for c in ET.parse(ts).getroot().findall("context") if c.find("name").text == CTX
                for m in c.findall("message")]
    assert len(messages) == len(summary_errors.MESSAGES)
    assert sum(m.get("numerus") == "yes" for m in messages) == len(NUMERUS_CODES)
    assert all((m.findtext("extracomment") or "").strip() for m in messages)
    sources = {m.findtext("source") for m in messages}
    english = {summarize.ERROR_MESSAGES[c].replace("{gb:.1f}", "{gb}") for c in PARAMS if c not in NUMERUS_CODES}
    assert english <= sources, sorted(english - sources)


# ---------------------------------------------------------------- summarize.py stays Qt-free

def test_summarize_imports_without_pyside6():
    code = (
        "import sys\n"
        "class _Block:\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name.split('.')[0] in ('PySide6', 'shiboken6', 'qfluentwidgets'):\n"
        "            raise ImportError('blocked: ' + name)\n"
        "        return None\n"
        "sys.meta_path.insert(0, _Block())\n"
        f"sys.path.insert(0, {PROJECT_ROOT!r})\n"
        "import summarize\n"
        "e = summarize._error(summarize.TemplateError, 'template_empty', template='T')\n"
        "assert str(e) == \"Summary template 'T' is empty.\" and e.code == 'template_empty'\n"
        "assert not any(m.split('.')[0] in ('PySide6', 'shiboken6') for m in sys.modules)\n"
        "print('ok')\n"
    )
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True,
                            cwd=PROJECT_ROOT, timeout=120)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"
