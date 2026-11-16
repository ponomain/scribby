# coding: utf-8
"""Strings reviewers found bypassing tr(): the "Export redacted" dialogs and
status texts, the queue's "Remove from queue" tooltip, and the "No
transcript available yet" tooltips on the result-panel buttons. A
prefixing QTranslator ("XX <source>") proves each one goes through tr()
without depending on any .ts file's current content."""
import pytest
from PySide6.QtCore import QTranslator
from PySide6.QtWidgets import QMessageBox, QPushButton

import task_tab

NO_TRANSCRIPT = "XX No transcript available yet — finish a run first."


class _PrefixingTranslator(QTranslator):
    def translate(self, context, source, disambiguation=None, n=-1):
        return "XX " + source

    def isEmpty(self):
        return False


@pytest.fixture
def prefixing_translator(qapp):
    translator = _PrefixingTranslator()
    qapp.installTranslator(translator)
    yield translator
    qapp.removeTranslator(translator)


@pytest.fixture
def warnings_shown(monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text, *a, **k: shown.append((title, text)))
    return shown


def _result_buttons(tt):
    return [tt.open_transcript_btn, tt.rename_speakers_btn, tt.export_docx_btn,
            tt.export_pdf_btn, tt.export_redacted_btn]


def _disable_result_buttons(tt):
    tt._set_transcript_button_enabled(False)
    tt._set_rename_button_enabled(False)
    tt._set_export_docx_button_enabled(False)
    tt._set_export_pdf_button_enabled(False)
    tt._set_export_redacted_button_enabled(False)


def test_no_transcript_tooltips_go_through_tr(main_window, prefixing_translator):
    tt = main_window.task_tab
    _disable_result_buttons(tt)
    assert [b.toolTip() for b in _result_buttons(tt)] == [NO_TRANSCRIPT] * 5


def test_no_transcript_tooltips_follow_a_language_switch(main_window, qapp):
    tt = main_window.task_tab
    _disable_result_buttons(tt)
    tt._set_export_pdf_button_enabled(True)
    translator = _PrefixingTranslator()
    qapp.installTranslator(translator)
    try:
        tt.retranslate_ui()
        tips = [b.toolTip() for b in _result_buttons(tt)]
    finally:
        qapp.removeTranslator(translator)
    assert tips == [NO_TRANSCRIPT, NO_TRANSCRIPT, NO_TRANSCRIPT, "", NO_TRANSCRIPT]
    assert tt.export_pdf_btn.isEnabled() is True, "retranslate must not change enabled state"


def test_remove_from_queue_tooltip_goes_through_tr(main_window, prefixing_translator, tmp_path):
    tt = main_window.task_tab
    paths = []
    for name in ("a.wav", "b.wav"):
        p = tmp_path / name
        p.write_bytes(b"")
        paths.append(str(p))
    tt._on_files_chosen(paths)
    remove_buttons = [b for b in tt.queue_card.findChildren(QPushButton) if b.text() == "✕"]
    assert remove_buttons
    assert all(b.toolTip() == "XX Remove from queue" for b in remove_buttons)


def test_export_redacted_without_a_result_warns_through_tr(main_window, prefixing_translator, warnings_shown, monkeypatch):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab.transcript_export, "load_result_json", lambda path: None)
    tt._export_redacted()
    assert warnings_shown and warnings_shown[0][0] == "XX Nothing to export"
    assert warnings_shown[0][1].startswith("XX No transcript result available to export")


def test_redacting_status_goes_through_tr(main_window, prefixing_translator, monkeypatch):
    class _Sig:
        def connect(self, _slot):
            pass

    class FakeRedactionWorker:
        def __init__(self, *a, **k):
            self.finished_ok = self.finished_timeout = self.finished_error = self.finished = _Sig()

        def start(self):
            pass

        def isRunning(self):
            return False

    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "RedactionWorker", FakeRedactionWorker)
    monkeypatch.setattr(task_tab.transcript_export, "load_result_json", lambda path: [{"text": "hi"}])
    tt._export_redacted()
    assert tt.status_label.text() == "XX Redacting…"
    tt._redaction_worker = None


def test_redaction_finished_ok_status_goes_through_tr(main_window, prefixing_translator):
    tt = main_window.task_tab
    tt._on_redaction_finished_ok(r"C:\out\clip_transcript_speakers.redacted.txt")
    assert tt.status_label.text() == "XX Exported clip_transcript_speakers.redacted.txt"


def test_redaction_timeout_texts_go_through_tr(main_window, prefixing_translator, warnings_shown):
    tt = main_window.task_tab
    tt._on_redaction_timeout()
    assert tt.status_label.text() == "XX Redaction timed out — nothing exported"
    title, text = warnings_shown[0]
    assert title == "XX Redaction timed out"
    # %n numerus message: the prefixing translator returns the raw source
    # form, so Qt substitutes the count into "second(s)" verbatim.
    assert text.startswith(f"XX Redaction took longer than {task_tab.REDACTION_TIMEOUT_SECONDS} second(s)")
    assert 'Settings → Privacy → "PII masking"' in text


def test_redaction_error_texts_go_through_tr(main_window, prefixing_translator, warnings_shown):
    tt = main_window.task_tab
    tt._on_redaction_finished_error("disk full")
    assert tt.status_label.text() == "XX Redaction failed — see message"
    title, text = warnings_shown[0]
    assert title == "XX Couldn't export redacted transcript"
    assert text.startswith("XX Export failed: disk full")
