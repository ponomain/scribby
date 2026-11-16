# coding: utf-8
"""Regression test for a QA finding: TaskTab._on_run_clicked() builds its
"Serious warnings were found" confirmation message with
`f["title"] for f in sec.get("findings", []) if f.get("severity") == "critical"`
-- a critical finding dict missing a "title" key (same class of malformed
security_result data covered by test_malformed_settings_startup.py, but this
one lives entirely in `security_tab.settings` in memory -- e.g. left there by
a live SecurityCheckWorker result, not just a hand-edited settings.json --
and only crashes when the user actually clicks Start) used to raise KeyError
before reaching QMessageBox.question(), i.e. clicking Start with such a
finding present would crash the GUI instead of showing the warning dialog.
"""
import os

from PySide6.QtWidgets import QMessageBox


def test_run_clicked_with_critical_finding_missing_title_does_not_crash(main_window, monkeypatch, tmp_path):
    win = main_window
    tt = win.task_tab

    audio = tmp_path / "interview.wav"
    audio.write_bytes(b"")  # _on_run_clicked only checks os.path.isfile
    tt.audio_path = str(audio)

    tt.security_tab.settings["security_result"] = {
        "findings": [{"severity": "critical", "explanation": "no title field at all"}]
    }

    seen_messages = []

    def fake_question(self_, title, text, *a, **k):
        seen_messages.append(text)
        return QMessageBox.StandardButton.No  # decline -> don't actually launch a worker

    monkeypatch.setattr(QMessageBox, "question", fake_question)

    tt._on_run_clicked()  # must not raise KeyError

    assert seen_messages, "the blocking-warnings dialog should still have been shown"
    assert "Unknown issue" in seen_messages[0]
    assert tt._worker is None, "declining the warning must not start a worker"
