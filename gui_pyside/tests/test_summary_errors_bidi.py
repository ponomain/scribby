# coding: utf-8
"""User-chosen names in the summarization error texts lose their bidi
controls at display time (2026-11-24).

Template names and file names come from user-supplied .md files ("Add
template"), so they can carry the nine Unicode explicit directional
formatting characters (embeddings, overrides, isolates; the "Trojan Source"
set transcript_export.strip_bidi_controls() removes). The Settings template
list already strips them; these tests pin the same rule for:
- summary_errors.summary_error_text() (the Add/Export template warnings and
  the "Summary failed: {error}" text): param VALUES are stripped, the
  translation's own isolates around the placeholders are NOT (real ar
  catalog);
- its English fallback for a coded exception;
- the Export dialog's suggested file name and its "Couldn't save" warning;
- SummarizeWorker's last-resort message and the Log panel's summary line.
summarize.py's str(exc)/params stay unchanged.
"""
import os

import pytest
from PySide6.QtCore import Qt, QTranslator

import i18n
import summarize
import summary_errors
import workers
from transcript_export import strip_bidi_controls

LRE, RLE, PDF_C, LRO, RLO = "\u202a", "\u202b", "\u202c", "\u202d", "\u202e"
LRI, RLI, FSI, PDI = "\u2066", "\u2067", "\u2068", "\u2069"
ALL_BIDI_CONTROLS = (LRE, RLE, PDF_C, LRO, RLO, LRI, RLI, FSI, PDI)

# The classic extension spoof: displays as "reportexe.txt" with RLO kept.
SPOOF_NAME = f"report{RLO}txt.exe"


def _clean(text):
    return not any(ch in text for ch in ALL_BIDI_CONTROLS)


def _make(code, **params):
    cls = summarize.TemplateError if code.startswith("template") else summarize.SummarizationError
    return summarize._error(cls, code, **params)


@pytest.fixture
def install(qapp):
    installed = []

    def _install(translator):
        qapp.installTranslator(translator)
        installed.append(translator)

    yield _install
    for t in installed:
        qapp.removeTranslator(t)


@pytest.fixture
def arabic(install):
    """The real, committed ar catalog."""
    translator = QTranslator()
    assert translator.load(os.path.join(i18n.TRANSLATIONS_DIR, "scribby_ar.qm"))
    install(translator)
    return translator


# Every code whose params carry a user-chosen name, path or OS text.
NAME_CASES = [
    ("template_unreadable", {"template": "{x}", "error": "[Errno 13] '{x}'"}),
    ("template_too_large", {"template": "{x}", "size": 9000, "limit": 8192}),
    ("template_empty", {"template": "{x}"}),
    ("template_unknown", {"key": "{x}"}),
    ("template_file_not_markdown", {"name": "{x}"}),
    ("template_file_unreadable", {"path": r"C:\in\{x}", "error": "[Errno 2] '{x}'"}),
    ("template_file_too_large", {"name": "{x}", "size": 9001, "limit": 8192}),
    ("template_file_empty", {"name": "{x}"}),
    ("template_copy_failed", {"name": "{x}", "error": "disk full: '{x}'"}),
    ("model_unknown", {"model": "{x}"}),
    ("save_failed", {"path": r"C:\out\{x}", "error": "[Errno 28] '{x}'"}),
]


def _params(template, name):
    return {k: v.replace("{x}", name) if isinstance(v, str) else v for k, v in template.items()}


@pytest.mark.parametrize("control", ALL_BIDI_CONTROLS, ids=[f"U+{ord(c):04X}" for c in ALL_BIDI_CONTROLS])
@pytest.mark.parametrize("code,params", NAME_CASES, ids=[c for c, _ in NAME_CASES])
def test_every_bidi_control_is_stripped_from_the_displayed_names(qapp, code, params, control):
    name = f"evil{control}name.md"
    exc = _make(code, **_params(params, name))
    text = summary_errors.summary_error_text(exc)
    assert _clean(text), repr(text)
    assert "evilname.md" in text
    # The engine side is untouched: str(exc) and params still carry the raw name.
    assert control in str(exc)
    assert any(isinstance(v, str) and control in v for v in exc.params.values())


def test_the_rlo_extension_spoof_shows_the_real_name(qapp):
    text = summary_errors.summary_error_text(_make("template_file_not_markdown", name=SPOOF_NAME))
    assert text == "'reporttxt.exe' is not a .md (Markdown) file."


def test_mixed_controls_and_isolates_in_one_name(qapp):
    name = f"{LRI}a{RLE}b{PDF_C}{FSI}c{PDI}{LRO}d{RLI}e{PDI}{PDI}"
    text = summary_errors.summary_error_text(_make("template_empty", template=name))
    assert text == "Summary template 'abcde' is empty."


def test_rtl_script_in_a_name_is_kept(qapp):
    name = f"\u0645\u0644\u062e\u0635{RLO}"
    text = summary_errors.summary_error_text(_make("template_empty", template=name))
    assert text == "Summary template '\u0645\u0644\u062e\u0635' is empty."


@pytest.mark.parametrize("code,key,expected_isolated", [
    ("template_unknown", "key", f"{FSI}reporttxt.exe{PDI}"),
    ("template_file_not_markdown", "name", f"{FSI}reporttxt.exe{PDI}"),
])
def test_the_arabic_translation_keeps_its_own_isolates(qapp, arabic, code, key, expected_isolated):
    exc = _make(code, **{key: SPOOF_NAME})
    text = summary_errors.summary_error_text(exc)
    # Translated (not the English fallback), the translator's FSI ... PDI
    # around the placeholder intact, the name inside it clean.
    assert text != strip_bidi_controls(str(exc))
    assert expected_isolated in text
    assert RLO not in text
    assert text.count(FSI) == 1 and text.count(PDI) >= 1


def test_the_arabic_md_isolate_in_the_template_text_survives(qapp, arabic):
    # The ar text of template_file_not_markdown also isolates ".md" with LRI/PDI.
    text = summary_errors.summary_error_text(_make("template_file_not_markdown", name=f"x{LRI}y"))
    assert f"{LRI}.md{PDI}" in text
    assert f"{FSI}xy{PDI}" in text


class _FixedTranslator(QTranslator):
    def __init__(self, text):
        super().__init__()
        self.text = text

    def translate(self, context, source, disambiguation=None, n=-1):
        return self.text if context == "SummarizeErrors" else None

    def isEmpty(self):
        return False


def test_the_english_fallback_is_stripped_too(qapp, install):
    install(_FixedTranslator("broken {nope}"))
    text = summary_errors.summary_error_text(_make("template_empty", template=SPOOF_NAME))
    assert text == "Summary template 'reporttxt.exe' is empty."


def test_a_plain_string_reason_is_shown_as_is(qapp):
    # The worker's last-resort text arrives translated; its isolates stay.
    reason = f"already translated {LRI}boom{PDI}"
    assert summary_errors.summary_error_text(reason) == reason


# ---------------------------------------------------------------- display sites

def test_add_template_dialog_shows_a_clean_file_name(main_window, monkeypatch, tmp_path):
    import settings_tab

    st = main_window.settings_tab
    bad = tmp_path / f"notes{RLO}dm.txt"
    bad.write_text("x", encoding="utf-8")
    monkeypatch.setattr(settings_tab.QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), ""))
    shown = []
    monkeypatch.setattr(settings_tab.QMessageBox, "warning", lambda parent, title, text, *a: shown.append(text))

    st._on_add_template_clicked()

    assert shown == ["'notesdm.txt' is not a .md (Markdown) file."]


def test_export_template_dialogs_show_clean_names(main_window, monkeypatch, tmp_path):
    import settings_tab

    st = main_window.settings_tab
    key = f"weekly{RLO}gnp.exe"
    monkeypatch.setattr(st.summary_template_combo, "currentData", lambda *a: key)
    shown = []
    monkeypatch.setattr(settings_tab.QMessageBox, "warning", lambda parent, title, text, *a: shown.append(text))

    # Unknown template.
    monkeypatch.setattr(summarize, "read_template_file",
                        lambda k: (_ for _ in ()).throw(_make("template_unknown", key=k)))
    st._on_export_template_clicked()
    assert shown == ["Unknown summary template 'weeklygnp.exe'."]

    # The save dialog's suggested name, then a failed write.
    shown.clear()
    monkeypatch.setattr(summarize, "read_template_file", lambda k: "## Notes\n")
    suggested = []
    target = tmp_path / "missing_dir" / f"out{RLO}dm.txt.md"

    def fake_save(parent, caption, name, *a, **k):
        suggested.append(name)
        return str(target), ""

    monkeypatch.setattr(settings_tab.QFileDialog, "getSaveFileName", fake_save)
    st._on_export_template_clicked()
    # The name now sits in the remembered start folder (T16 #15).
    assert [os.path.basename(name) for name in suggested] == ["weeklygnp.exe.md"]
    assert _clean(suggested[0]), suggested
    assert len(shown) == 1 and _clean(shown[0]), shown
    assert shown[0].startswith(f"Couldn't save '{tmp_path / 'missing_dir' / 'outdm.txt.md'}': ")


def test_export_save_warning_keeps_the_arabic_isolates_of_its_translation(
        main_window, arabic, monkeypatch, tmp_path):
    """"Couldn't save" has no isolates in ar today; whatever the translation
    contains must reach the dialog unchanged around the clean values."""
    import settings_tab

    st = main_window.settings_tab
    monkeypatch.setattr(st.summary_template_combo, "currentData", lambda *a: "notes")
    monkeypatch.setattr(summarize, "read_template_file", lambda k: "## Notes\n")
    target = tmp_path / "missing_dir" / f"a{RLO}b.md"
    monkeypatch.setattr(settings_tab.QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    shown = []
    monkeypatch.setattr(settings_tab.QMessageBox, "warning", lambda parent, title, text, *a: shown.append(text))

    st._on_export_template_clicked()

    template = st.tr("Couldn't save '{path}': {error}")
    assert template != "Couldn't save '{path}': {error}"  # really translated
    (text,) = shown
    assert RLO not in text
    assert text.startswith(template.split("{path}")[0] + str(tmp_path / "missing_dir" / "ab.md"))


def test_template_list_display_is_unchanged(main_window, monkeypatch, tmp_path):
    st = main_window.settings_tab
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", tmp_path / "user")
    src = tmp_path / f"evil{RLO}resume.exe{PDI}report.md"
    src.write_text("## Overview\n", encoding="utf-8")
    info = summarize.add_user_template(src)
    st._reload_template_combo(select_key=info.key)
    idx = st.summary_template_combo.findData(info.key)
    tooltip_label = st.summary_template_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole)
    assert strip_bidi_controls(info.label) in tooltip_label
    assert _clean(st.summary_template_combo.itemText(idx))


def test_worker_last_resort_message_strips_the_value_not_the_isolates(qapp, arabic, monkeypatch):
    def raiser(*a, **k):
        raise RuntimeError(f"bad file {SPOOF_NAME}")

    monkeypatch.setattr(summarize, "summarize_transcript", raiser)
    worker = workers.SummarizeWorker([{"text": "hi"}], "vikhr1_5b", "unused.txt", system=None)
    results = []
    worker.finished_error.connect(results.append)
    worker.run()
    (message,) = results
    assert isinstance(message, str)
    assert RLO not in message
    # ar wraps {error} in LRI ... PDI; both survive around the clean value.
    assert f"{LRI}bad file reporttxt.exe{PDI}" in message


def test_summary_failed_text_and_log_line_show_clean_names(main_window):
    tt = main_window.task_tab
    exc = _make("template_empty", template=SPOOF_NAME)
    tt._transcript_rows = [{"time": "00:00:01", "speaker_idx": 0, "text": "hi"}]
    tt._summary_enabled_this_run = True
    tt._on_summary_finished_error(exc)
    tt._open_transcript_window()
    win = tt._transcript_window
    assert win.summary_label.text() == "Summary failed: Summary template 'Reporttxt.Exe' is empty." \
        or win.summary_label.text() == "Summary failed: Summary template 'reporttxt.exe' is empty."
    assert "Summary error: Summary template 'reporttxt.exe' is empty." in tt._log_lines


def test_log_line_keeps_a_translated_string_reason_as_is(main_window):
    tt = main_window.task_tab
    reason = f"translated {LRI}boom{PDI}"
    tt._on_summary_finished_error(reason)
    assert f"Summary error: {reason}" in tt._log_lines


def test_live_window_shows_a_clean_name(main_window):
    tt = main_window.task_tab
    tt._on_open_live_window()
    win = tt._live_window
    win.set_live_text("hello world")
    tt._on_live_summary_finished_error(_make("template_unknown", key=SPOOF_NAME))
    assert win.summary_label.text() == "Summary failed: Unknown summary template 'reporttxt.exe'."
