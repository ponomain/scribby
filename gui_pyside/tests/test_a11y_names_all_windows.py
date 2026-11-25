# coding: utf-8
"""Screen-reader names for every keyboard-reachable widget in every app
window (a11y pass of 2026-11-23). Stock widgets (sliders, combo boxes and
their popup lists, line edits, list widgets, text edits, scroll areas) have no
text of their own, so each one is named from the already-translated label next
to it. The generic audit below fails for ANY Tab-focusable widget without a
name, so a widget added later cannot slip through unnamed.
"""
import json

import theme
from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QToolButton, QWidget

import settings_tab
import task_tab
from task_tab import LiveTranscriptionWindow, RenameSpeakersDialog, TranscriptWindow


def _name(w):
    iface = QAccessible.queryAccessibleInterface(w)
    return iface.text(QAccessible.Text.Name) if iface else ""


def _unnamed_tab_stops(root):
    out = []
    for w in [root] + root.findChildren(QWidget):
        if w.focusPolicy() & Qt.TabFocus and not _name(w):
            out.append(f"{type(w).__name__} text={getattr(w, 'text', lambda: '')() if hasattr(w, 'text') and callable(w.text) else ''!r}")
    return out


def _en(win):
    st = win.settings_tab
    st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("en"))


def _transcript(win):
    tw = TranscriptWindow(win.task_tab._mono_font, dark=True)
    tw.load_rows([{"time": "00:00:0%d" % i, "speaker_idx": i if i < 3 else None, "text": "t%d" % i, "words": []}
                  for i in range(4)])
    return tw


# ---------------------------------------------------------------- the generic audit

def test_no_unnamed_tab_stop_in_any_app_window(main_window, tmp_path):
    win = main_window
    result = tmp_path / "c_result.json"
    result.write_text(json.dumps([{"start": 0, "end": 1, "speaker": "Speaker 1", "text": "hi", "words": []},
                                  {"start": 1, "end": 2, "speaker": "Speaker 2", "text": "yo", "words": []}]))
    windows = {
        "main window": win,
        "settings dialog": win.settings_dialog,
        "transcript window": _transcript(win),
        "live window": LiveTranscriptionWindow(theme.tokens(True), True),
        "rename dialog": RenameSpeakersDialog(str(result), str(tmp_path / "a.txt"), str(tmp_path / "a.srt"),
                                              str(tmp_path / "a.vtt"), dark=True),
        "glossary dialog": settings_tab.GlossaryEditDialog(None, "n", "t", True),
        "pii dialog": settings_tab.PIIPatternEditDialog(None, "l", "p", True),
    }
    for label, root in windows.items():
        assert _unnamed_tab_stops(root) == [], label


def _hf_access_dialogs():
    """HfAccessDialog in every state and variant (design §13 item 13), plus
    the transient sub-states: checking, overwrite confirmation shown,
    command copied, a rejected paste, the save notes."""
    from hf_access import AccessResult, AccessState
    from hf_access_dialog import HfAccessDialog

    out = {}
    for state in AccessState:
        for source in (None, "env", "file"):
            for gate, offline, cached, live in ((True, False, True, 24), (False, False, False, None),
                                                (True, True, False, None)):
                status = 503 if state is AccessState.OTHER_HTTP else None
                dlg = HfAccessDialog(True, gate=gate, offline=offline, cached=cached, live_hours=live,
                                     initial=AccessResult(state, source=source, http_status=status),
                                     start_check=lambda cb, token=None, save=False: None,
                                     cancel_check=lambda: None, login_command="& 'C:\\x\\hf.exe' auth login")
                out[f"{state.value}/{source}/gate={gate}/offline={offline}"] = dlg
    base = dict(start_check=lambda cb, token=None, save=False: None, cancel_check=lambda: None,
                login_command="& 'C:\\x\\hf.exe' auth login")
    checking = HfAccessDialog(True, gate=True, initial=AccessResult(AccessState.TOKEN_UNCHECKED, source="env"),
                              **base)
    checking._begin_checking()
    out["checking"] = checking
    confirm = HfAccessDialog(True, gate=True, initial=AccessResult(AccessState.NO_TOKEN), **base)
    confirm.confirm_frame.setVisible(True)
    confirm.copy_btn.click()
    out["confirm+copied"] = confirm
    rejected = HfAccessDialog(True, gate=False, initial=AccessResult(AccessState.NO_TOKEN), **base)
    rejected.token_edit.setText("not a token")
    rejected.save_btn.click()
    out["rejected paste"] = rejected
    for saved, failed, source in ((True, False, "env"), (False, True, None), (True, False, "file")):
        d = HfAccessDialog(True, gate=True, initial=AccessResult(AccessState.NO_TOKEN), **base)
        d._last_check_was_paste = True
        d._on_check_result(AccessResult(AccessState.VERIFIED, source=source, saved=saved, save_failed=failed))
        out[f"after paste saved={saved} failed={failed} source={source}"] = d
    return out


def test_no_unnamed_tab_stop_in_the_hf_access_dialog_in_any_state(qapp):
    """Design first-run-token-flow-design.md §13 item 13: every
    Tab-reachable widget of the «Set up speaker identification» dialog has
    an accessible name, in every state (QA 2026-11-25)."""
    dialogs = _hf_access_dialogs()
    try:
        for label, dlg in dialogs.items():
            assert _unnamed_tab_stops(dlg) == [], label
            # Visible, enabled tab stops are named by their visible text where they have one.
            for b in (dlg.primary_btn, dlg.no_speakers_btn, dlg.try_anyway_btn, dlg.close_btn, dlg.save_btn,
                      dlg.copy_btn):
                assert _name(b) == b.text() != "", (label, b.text())
            assert _name(dlg.status_view) != "", label
    finally:
        for dlg in dialogs.values():
            dlg.deleteLater()


def test_scrollbar_arrow_buttons_are_not_tab_stops(main_window):
    arrows = [b for b in main_window.page_scroll.findChildren(QToolButton)]
    assert arrows
    assert all(not (b.focusPolicy() & Qt.TabFocus) for b in arrows)


# ---------------------------------------------------------------- Settings stock widgets

def test_sliders_named_after_label_and_describe_the_shown_value(main_window):
    st = main_window.settings_tab
    for s in (st.model_slider, st.compute_slider, st.beam_slider):
        assert s.slider.accessibleName() == s.label.text() != ""
        assert s.slider.accessibleDescription() == s.value_label.text()
    st.model_slider.slider.setValue(st.model_slider.slider.maximum())
    assert st.model_slider.slider.accessibleDescription() == st.model_slider.value_label.text() == str(
        st.model_slider.display_values[-1])
    st.beam_slider.set_by_value(st.beam_slider.display_values[0])
    assert st.beam_slider.slider.accessibleDescription() == str(st.beam_slider.display_values[0])


def test_combos_their_popup_lists_and_editors_are_named_after_the_row_label(main_window):
    st = main_window.settings_tab
    for combo in (st.lang_combo, st.second_lang_combo, st.preset_combo, st.summary_model_combo,
                  st.summary_template_combo, st.ui_lang_combo):
        label = combo.parent()._label.text()
        assert label
        assert combo.accessibleName() == label
        assert combo.view().accessibleName() == label
        assert _name(combo) == label
        if combo.lineEdit() is not None:
            assert combo.lineEdit().accessibleName() == label


def test_list_widgets_named_like_their_section_headers(main_window):
    st = main_window.settings_tab
    assert st.glossary_list.accessibleName() == st.tr("Terminology presets") != ""
    assert st.profiles_list.accessibleName() == st.tr("Voice identification") != ""
    assert st.pii_patterns_list.accessibleName() == st.tr("PII masking") != ""


def test_settings_names_follow_a_language_switch(main_window):
    win = main_window
    st = win.settings_tab
    try:
        st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData("ru"))
        for s in (st.model_slider, st.compute_slider, st.beam_slider):
            assert s.slider.accessibleName() == s.label.text()
        assert st.model_slider.slider.accessibleName() != "Model"
        assert st.lang_combo.accessibleName() == st.lang_combo.parent()._label.text() != "Language"
        assert st.ui_lang_combo.view().accessibleName() == st.ui_lang_combo.parent()._label.text()
        assert st.glossary_list.accessibleName() == st.tr("Terminology presets")
        assert st.glossary_list.accessibleName() != "Terminology presets"
        assert win.settings_dialog._scroll.accessibleName() == win.settings_dialog.windowTitle() != "Settings"
        assert win.page_scroll.accessibleName() == win.task_tab.page_title.text() != "Transcription"
    finally:
        _en(win)
    assert win.settings_dialog._scroll.accessibleName() == "Settings"


def test_settings_dialog_scroll_area_and_page_scroll_named(main_window):
    win = main_window
    assert win.settings_dialog._scroll.accessibleName() == win.settings_dialog.windowTitle() == "Settings"
    assert win.page_scroll.accessibleName() == win.task_tab.page_title.text() != ""


# ---------------------------------------------------------------- main window page

def test_save_to_field_and_log_are_named_after_their_labels(main_window):
    tt = main_window.task_tab
    try:
        assert tt.output_dir_edit.accessibleName() == tt.save_label.text() != ""
        assert tt.log_text.accessibleName() == tt.result_title.text() != ""
        main_window.settings_tab.ui_lang_combo.setCurrentIndex(main_window.settings_tab.ui_lang_combo.findData("ru"))
        assert tt.output_dir_edit.accessibleName() == tt.save_label.text() != "Save to"
        assert tt.log_text.accessibleName() == tt.result_title.text() != "Log"
    finally:
        _en(main_window)


# ---------------------------------------------------------------- Stepper (speaker count)

def test_stepper_buttons_named_by_action_and_describe_the_value(main_window):
    st = main_window.task_tab.speakers_control.stepper
    assert st.dec_btn.accessibleName() == st.tr("Decrease") != ""
    assert st.inc_btn.accessibleName() == st.tr("Increase") != ""
    st.set_locked(False)
    st.set_value(4)
    assert st.inc_btn.accessibleDescription() == st.dec_btn.accessibleDescription() == "4"
    st.inc_btn.click()
    assert st.inc_btn.accessibleDescription() == st.dec_btn.accessibleDescription() == "5"
    st.set_locked(True, display_text="Auto")
    assert st.inc_btn.accessibleDescription() == "Auto"


# ---------------------------------------------------------------- Transcript window

def test_transcript_window_controls(main_window, qapp):
    tw = _transcript(main_window)
    assert tw.search_edit.accessibleName() == tw.search_edit.placeholderText() != ""
    assert tw.scroll.accessibleName() == "Transcript"
    assert tw.summary_scroll.accessibleName() == "Summary"
    # Speaker filter chips: real buttons, named by their text, reachable by Tab, and their
    # selected state is exposed to assistive tech.
    chips = tw._speaker_buttons
    assert len(chips) > 2
    tw._on_speaker_clicked("1")
    for key, chip in chips.items():
        assert chip.focusPolicy() & Qt.TabFocus
        iface = QAccessible.queryAccessibleInterface(chip)
        assert iface.text(QAccessible.Text.Name) == chip.text()
        assert iface.state().checkable
        assert iface.state().checked == (key == "1"), key


def test_transcript_window_action_buttons_are_keyboard_buttons(main_window):
    tt = main_window.task_tab
    for b in (tt.rename_speakers_btn, tt.export_docx_btn, tt.export_pdf_btn, tt.export_redacted_btn,
              tt.open_transcript_btn, tt.open_result_btn, tt.run_btn):
        assert b.focusPolicy() & Qt.TabFocus
        assert _name(b) == b.text() != ""


# ---------------------------------------------------------------- Live window

def test_live_window_names_follow_a_language_switch(main_window):
    win = main_window
    tt = win.task_tab
    tt._on_open_live_window()
    live = tt._live_window
    try:
        assert live.search_edit.accessibleName() == live.search_edit.placeholderText() != ""
        assert live.live_panel.live_text.accessibleName() == "Live"
        assert live.summary_scroll.accessibleName() == "Summary"
        assert _name(live.live_panel.start_stop_btn) == live.live_panel.start_stop_btn.text()
        win.settings_tab.ui_lang_combo.setCurrentIndex(win.settings_tab.ui_lang_combo.findData("ru"))
        assert live.live_panel.live_text.accessibleName() == live.view_seg._buttons["live"].text() != "Live"
        assert live.summary_scroll.accessibleName() == live.view_seg._buttons["summary"].text() != "Summary"
        assert live.search_edit.accessibleName() == live.search_edit.placeholderText()
    finally:
        _en(win)
        live.close()


# ---------------------------------------------------------------- dialogs

def test_rename_dialog_fields_named_after_the_speaker(main_window, tmp_path):
    result = tmp_path / "c_result.json"
    result.write_text(json.dumps([{"start": 0, "end": 1, "speaker": "Speaker 1", "text": "hi", "words": []},
                                  {"start": 1, "end": 2, "speaker": "Speaker 2", "text": "yo", "words": []}]))
    dlg = RenameSpeakersDialog(str(result), str(tmp_path / "a.txt"), str(tmp_path / "a.srt"),
                               str(tmp_path / "a.vtt"), dark=True)
    assert {k: f.accessibleName() for k, f in dlg._fields.items()} == {"Speaker 1": "Speaker 1", "Speaker 2": "Speaker 2"}


def test_glossary_and_pii_dialog_fields_named_after_their_labels(main_window):
    g = settings_tab.GlossaryEditDialog(None, "n", "t", True)
    assert g.name_edit.accessibleName() == g.name_lbl.text() != ""
    assert g.text_edit.accessibleName() == g.terms_lbl.text() != ""
    p = settings_tab.PIIPatternEditDialog(None, "l", "p", True)
    assert p.label_edit.accessibleName() == p.label_lbl.text() != ""
    assert p.pattern_edit.accessibleName() == p.pattern_lbl.text() != ""
