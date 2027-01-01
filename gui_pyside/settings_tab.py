# coding: utf-8
"""
Settings screen content, per the UI redesign's "Окно настроек" (settings
window) layout. This module builds the *content widget*; main.py wraps
it in a modal QDialog (own titlebar "Settings", 560px wide, "Done" button)
rather than hosting the dialog-level chrome itself. The widget itself
doesn't know it's inside a dialog -- kept that way so a future agent could
still drop it into something else.

Internally the content is a SegmentedControl-driven QStackedWidget (same
pattern as task_tab.py's Result panel Transcript/Summary toggle) with four
pages -- Recognition, Privacy, Summarization, General --
rather than one long scrolling column of every section. This replaced an
earlier single-column layout once the section count grew from the original
3 (Recognition/Parameters/System) to 7 as glossaries/voice-ID/PII/
summarization were added, past the point a single scroll stayed usable.
Native QTabWidget tabs were deliberately not used -- SegmentedControl
already matches this app's own design tokens in both themes, where a
native QTabWidget tab bar would look like a foreign OS-chrome element
dropped into an otherwise fully custom-painted UI.

Recognition/System subprocess wiring (system_scan.py via workers.py,
settings.json via store.py) is unchanged from the previous tab-based build
-- only the layout, colors, English strings, and the new Appearance
day/night toggle are new here.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import Qt, QStringListModel, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFont, QFontMetrics, QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDialog,
    QFileDialog,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStyle,
    QStyleOptionComboBox,
    QStylePainter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import Slider

import dialog_dirs
import glossaries
import i18n
import params
import pii_patterns
import speaker_profiles
import store
import summary_errors
import theme as th
from transcript_export import strip_bidi_controls
from widgets import (
    Card, FocusRingButton, HelpIcon, LinkButton, SectionHeader, SegmentedControl, ThemeDayNightToggle, ToggleSwitch,
    row_divider, set_focus_ring_tokens, wrap_tooltip,
)
from workers import BASE_DIR, LIVE_MODEL, SystemScanWorker, UpdateCheckWorker

# summarize.py lives at the project root (BASE_DIR, same one workers.py
# computes for SCRIPT_PATH), parallel to transcribe_with_speakers.py, not
# inside gui_pyside/ -- it's the summarization *engine* (see its own
# docstring), imported directly here (unlike transcribe_with_speakers.py,
# which only ever runs as a venv312 subprocess) because llama-cpp-python is
# installed in this venv (venv_gui) specifically so summarization can run
# in-process. This import gives the Settings UI the model catalog's
# labels/tooltips from one source of truth instead of a duplicated list.
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
import summarize
import scribby_version  # project root: the single version source
import update_check  # project root (BASE_DIR): the update check, Qt-free
from update_check import CheckResult, Outcome

# Per-row "?" tooltip text for the 7 Recognition/Parameters settings that
# have one (Appearance/System rows don't). Kept as a single module-level
# dict of the raw (English, untranslated) source strings -- tests assert
# against these literal values (test_settings_help_icons.py), and
# SettingsTab._build_help_text() below wraps each one in a literal
# self.tr("...") call to build the actually-displayed, locale-aware
# dict (see that method's docstring for why "self.tr(HELP_TEXT[key])",
# tried first, doesn't work with pyside6-lupdate's static extraction).
# See widgets.HelpIcon's docstring for the tooltip mechanism/contrast
# rationale.
HELP_TEXT = {
    "model": (
        "Speech recognition model size. Bigger = more accurate but slower "
        "and more memory-hungry. tiny/base = rough draft, small/medium = "
        "good balance, large-v2/large-v3 = max accuracy, needs a powerful "
        "GPU. large-v3-turbo = much faster than large-v3, but it can't "
        "translate to English and is weak on Hindi. With Language on "
        "Auto-detect, Scribby can't warn you about Hindi in advance."
    ),
    "precision": (
        "Computation precision, trading quality for speed/memory. int8 = "
        "most economical, noticeable quality loss. int8_float16 = "
        "economical, minimal quality loss (usual GPU choice). float16 = "
        "more accurate, more VRAM. float32 = max accuracy, very "
        "memory-hungry. On CPU only int8 makes sense."
    ),
    "beam_size": (
        "How many transcription candidates the model considers before "
        "picking the best one. 1 = fast but more errors. 5 = default, good "
        "balance. 8-10 = slightly more accurate but noticeably slower."
    ),
    "language": (
        "Language spoken in the recording. Specifying it is more accurate "
        "than auto. auto = model detects it itself, useful when unknown in "
        "advance, but can be less accurate on mixed speech. Type to search "
        "the full list (faster-whisper's ~100 supported languages)."
    ),
    "terms": (
        "Hints the model about expected terminology, so English terms "
        "don't turn into phonetic mush. none = no hint. In a file, the hint "
        "affects only the first 30 seconds of speech, unless 'Language' is "
        "Chinese or Auto-detect and no 'Second language' is set. Also used by "
        "summarization (see 'Summary model' below) if enabled, so the "
        "summary doesn't mangle the same terms."
    ),
    "device": (
        "Where to run computation. cuda = NVIDIA GPU, several times "
        "faster. cpu = works everywhere but slowly. If cuda is "
        "unavailable, no suitable GPU was found or drivers/libraries are "
        "misconfigured."
    ),
    "vad": (
        "Cuts out silent stretches before recognition. Speeds up "
        "processing and removes hallucinated text during pauses. Usually "
        "best left on."
    ),
    "second_language": (
        "Use when the recording has speech in two languages: Scribby picks "
        "one of the two for each speech segment. Set the main language in "
        "'Language' (not auto). Needs the VAD filter (kept on "
        "automatically) and is slower, about 1.4x on large-v3, more on "
        "smaller models. Live mode uses only the main language."
    ),
    "translate": (
        "Translates the speech to English text instead of transcribing it "
        "in its original language (faster-whisper's own task=translate, "
        "not a separate translation pass). Output filenames get an '_en' "
        "suffix, so a translated run never overwrites a plain "
        "transcription of the same file."
    ),
    "speaker_id": (
        "After a run, suggests renaming a detected speaker to a name "
        "you've previously confirmed (e.g. 'Speaker 1' -> 'Nikolai'), "
        "based on voice similarity -- never automatic, always a "
        "suggestion you confirm in the Rename speakers dialog. When on, "
        "the app computes and can save a voice profile for EVERY speaker "
        "in a recording you confirm, not just your own voice -- other "
        "participants may not know this is happening. Getting their "
        "consent is your responsibility, the same way it already is for "
        "recording the conversation at all. Off by default. Saved "
        "profiles are listed below and can be deleted at any time, "
        "including after turning this off."
    ),
    "pii_masking": (
        "Regex-only first pass over common, "
        "well-structured PII shapes -- phone numbers, email addresses, "
        "credit/debit card numbers, and SSN/passport-shaped national IDs "
        "-- plus any custom patterns you add below. This is a best-effort "
        "detector, not a guarantee: it can both miss real PII in an "
        "unusual format and flag ordinary numbers (a date, a case number) "
        "that happen to look like one of these shapes -- always review a "
        "redacted export before sharing it. When on, a new 'Export "
        "redacted' button appears next to the other export buttons; it "
        "never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which "
        "always stay the full, unredacted transcript."
    ),
    "generate_summary": (
        "After transcription finishes, also generate a text summary using a "
        "local LLM (llama.cpp). Runs after speech recognition/diarization "
        "are done and their GPU memory is freed, so it doesn't compete with "
        "them for VRAM. Needs a one-time model download (see 'Summary "
        "model' below for sizes)."
    ),
    "summary_model": (
        "Which local LLM to use for the summary. Hover an item in the list "
        "for what it's best for. " + " | ".join(
            f"{spec.label}: {spec.tooltip}" for spec in summarize.MODEL_CATALOG.values()
        )
    ),
    "summary_template": (
        "The section structure the summary is written to (Overview, Key "
        "topics, Decisions, ...). 'Add template...' lets you use your own "
        "structure from a .md file; 'Export' saves the selected template's "
        "markdown so you can inspect or edit it."
    ),
    "offline_mode": (
        "Use only models that are already downloaded. Scribby will not "
        "contact Hugging Face or GitHub: no downloads, no online integrity "
        "checks and no update check. A model that isn't downloaded yet stops the run with an "
        "error until you turn this off."
    ),
}


class LabeledSlider(QWidget):
    """"Beam size" row: label + "?" icon, slider, value right-aligned bold.
    The label column is at least 96px and is widened by align_label_columns()
    to the translated label, the value column is at least 68px and fits the
    widest value."""

    LABEL_COL_WIDTH = 96
    VALUE_COL_WIDTH = 68
    # Cap in multiples of the label's line height so it scales with the font;
    # a label wider than this wraps instead of squeezing the slider.
    LABEL_COL_MAX_LINES = 14

    indexChanged = Signal(int)

    @staticmethod
    def align_label_columns(sliders):
        """Give every row the same label-column width (the widest label plus
        its icon, between LABEL_COL_WIDTH and the cap) and the same
        value-column width (the widest possible value). Call again after the
        labels' text changes (retranslate), since QLabel.setText() alone
        does not resize a fixed-width column."""
        def needed(s):
            s.label.setWordWrap(False)
            s.label.ensurePolished()
            return s._label_col.layout().sizeHint().width()

        floor = LabeledSlider.LABEL_COL_WIDTH
        cap = max(floor, LabeledSlider.LABEL_COL_MAX_LINES * sliders[0].label.fontMetrics().height())
        width = min(max([floor] + [needed(s) for s in sliders]), cap)

        def value_needed(s):
            s.value_label.ensurePolished()
            fm = s.value_label.fontMetrics()
            return max(fm.horizontalAdvance(str(v)) for v in s.display_values) + 2

        value_width = max([LabeledSlider.VALUE_COL_WIDTH] + [value_needed(s) for s in sliders])
        for s in sliders:
            s.value_label.setFixedWidth(value_width)
            s._label_col.setFixedWidth(width)
            s.label.setWordWrap(needed(s) > width)

    def __init__(self, label_text, display_values, tok, help_text, parent=None):
        super().__init__(parent)
        self.display_values = display_values
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        label_col = self._label_col = QWidget()
        label_col.setFixedWidth(self.LABEL_COL_WIDTH)
        label_lay = QHBoxLayout(label_col)
        label_lay.setContentsMargins(0, 0, 0, 0)
        label_lay.setSpacing(6)
        self.label = QLabel(label_text)
        label_lay.addWidget(self.label)
        self.help_icon = HelpIcon(help_text, tok)
        label_lay.addWidget(self.help_icon)
        label_lay.addStretch(1)
        layout.addWidget(label_col)

        self.slider = Slider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, len(display_values) - 1)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(1)
        layout.addWidget(self.slider, 1)

        self.value_label = QLabel(str(display_values[0]))
        self.value_label.setFixedWidth(self.VALUE_COL_WIDTH)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        vf = QFont()
        vf.setWeight(QFont.Weight.DemiBold)
        self.value_label.setFont(vf)
        layout.addWidget(self.value_label)

        self.slider.valueChanged.connect(self._on_change)
        self.apply_theme(tok)
        self._sync_a11y()

    def _sync_a11y(self):
        """Screen-reader name = the row label; description = the value as
        shown ("large-v3"), since QSlider itself only knows its index."""
        self.slider.setAccessibleName(self.label.text())
        self.slider.setAccessibleDescription(self.value_label.text())

    def _on_change(self, i):
        self.value_label.setText(str(self.display_values[i]))
        self._sync_a11y()
        self.indexChanged.emit(i)

    def index(self):
        return self.slider.value()

    def set_by_value(self, value):
        try:
            i = self.display_values.index(value)
        except ValueError:
            i = 0
        self.slider.blockSignals(True)
        self.slider.setValue(i)
        # qfluentwidgets.Slider only repositions its round handle widget
        # from a `valueChanged`-connected slot (`_adjustHandlePos`) -- with
        # signals blocked that slot never runs, so setValue() alone moves
        # the groove fill but leaves the handle behind. Its own resizeEvent
        # calls this same private method directly for the same reason, so
        # doing it here too is the intended correction path, not a hack.
        self.slider._adjustHandlePos()
        self.slider.blockSignals(False)
        self.value_label.setText(str(self.display_values[i]))
        self._sync_a11y()

    def set_blocked(self, reason):
        """A non-empty `reason` turns the slider off and becomes its tooltip."""
        for widget in (self.slider, self.value_label):
            widget.setEnabled(not reason)
            widget.setToolTip(reason)
        # qfluentwidgets.Slider looks the same enabled and disabled.
        dimmed = QGraphicsOpacityEffect(self.slider) if reason else None
        if dimmed:
            dimmed.setOpacity(0.4)
        self.slider.setGraphicsEffect(dimmed)

    def apply_theme(self, tok):
        self.label.setStyleSheet(f"color: {tok['fg']}; font-size: 13px; border: none; background: transparent;")
        self.value_label.setStyleSheet(
            f"QLabel {{ color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent; }}"
            f"QLabel:disabled {{ color: {tok['dis']}; }}")
        self.help_icon.apply_theme(tok)


def _combo_style(tok):
    return f"""
        QComboBox {{
            font-size: 12.5px; padding: 5px 10px; border: 1px solid {tok['btnLine']};
            border-radius: 6px; color: {tok['fg']}; background: {tok['btn']};
        }}
        QComboBox:hover {{ background: {tok['btnHi']}; }}
        QComboBox:disabled {{ color: {tok['dis']}; background: transparent; border-color: {tok['line2']}; }}
        QComboBox::drop-down {{ border: none; width: 20px; }}
        QComboBox QAbstractItemView {{
            background: {tok['card']}; color: {tok['fg']}; border: 1px solid {tok['line']};
            selection-background-color: {tok['btnHi']};
        }}
    """


# Reserve (px) subtracted from a QComboBox's own sizeHint() width to get a
# safe budget for manually eliding its *closed-state* label text -- needed
# because QComboBox's built-in current-text eliding (normally automatic,
# QCommonStyle::drawControl(CE_ComboBoxLabel) calling QFontMetrics::elidedText
# against the style's own SC_ComboBoxEditField sub-control rect) does not
# actually happen once _combo_style()'s QSS is applied: verified empirically
# (local-ai-app-ux-designer UX audit, 2026-09-16) that QStyleOptionComboBox's
# own subControlRect(SC_ComboBoxEditField) reports a wider text area (134px
# at this combo's 176px minimumContentsLength(16) sizeHint) than what
# actually paints without hard mid-glyph clipping (needed <=116px at the same
# 176px sizeHint to show a full, uncut "…" -- anything narrower than that
# clipped the ellipsis glyph itself down to what read as a stray "." or a
# bare unterminated word, e.g. "Qwen2.5-3B-Instruct (bala" with no "…" at
# all). This is a QStyleSheetStyle-with-custom-::drop-down-width quirk, not
# something this codebase can fix by adjusting the QSS box model further --
# manually pre-eliding each item's *display* text before it reaches the
# combo box sidesteps native eliding entirely rather than trying to coax it
# into working. 65px is that measured 60px gap plus a small safety margin;
# both this combo style's font-size (12.5px, fixed in the QSS above, not
# DPI-scaled text) and Qt's own device-pixel-ratio handling keep this a
# logical-pixel constant that shouldn't need to vary per monitor.
_COMBO_ELIDE_RESERVE_PX = 65


def _elide_combo_item_text(combo, text, reserve=_COMBO_ELIDE_RESERVE_PX):
    """Returns `text`, elided with a trailing "…" if it wouldn't fit this
    combo box's own closed-state display width -- see
    _COMBO_ELIDE_RESERVE_PX's comment for why this can't be left to
    QComboBox's normal built-in eliding. Only shortens the combo's own
    *label*; callers that also want the untruncated string on hover still
    need to set it explicitly via Qt.ItemDataRole.ToolTipRole (or, for
    summary_model_combo, its richer per-model tooltip text already carries
    the full name regardless)."""
    avail = combo.sizeHint().width() - reserve
    if avail <= 0:
        return text
    fm = QFontMetrics(combo.font())
    return fm.elidedText(text, Qt.TextElideMode.ElideRight, avail)


def _select_silently(combo, value):
    """Selects the item with this userData (the first item if there is none)."""
    combo.blockSignals(True)
    combo.setCurrentIndex(max(0, combo.findData(value)))
    combo.blockSignals(False)


class _WideListCombo(QComboBox):
    """Shows long items whole in the open list and elided in the closed box.
    The wheel over the closed box scrolls the page instead of changing the value."""

    popupOpening = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(16)

    def wheelEvent(self, event):
        event.ignore()

    def showPopup(self):
        self.popupOpening.emit()
        view = self.view()
        view.setMinimumWidth(view.sizeHintForColumn(0) + 2 * view.frameWidth() + 8)
        super().showPopup()

    def paintEvent(self, event):
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = self.fontMetrics().elidedText(
            option.currentText, Qt.TextElideMode.ElideRight, self.width() - _COMBO_ELIDE_RESERVE_PX)
        painter = QStylePainter(self)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)


class GlossaryEditDialog(QDialog):
    """Modal Name+Terms form for the terminology
    preset manager -- used for both "New…" (existing_id is None) and
    "Edit…" (existing_id/existing_name/existing_text pre-filled from the
    selected glossaries.GlossaryInfo). Mirrors the RenameSpeakersDialog
    pattern in task_tab.py: this class owns only the form/validation, all
    actual storage I/O is delegated to gui_pyside/glossaries.py.

    `.saved_info` is None until a successful Save -- callers check it after
    `.exec()` returns truthy to know what was created/updated (mirrors
    RenameSpeakersDialog's `.saved` flag)."""

    def __init__(self, existing_id, existing_name, existing_text, dark, parent=None):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Edit terminology preset") if existing_id else self.tr("New terminology preset"))
        self.setModal(True)
        self.setMinimumWidth(420)
        self._existing_id = existing_id
        self.saved_info = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 16)
        outer.setSpacing(10)

        self.name_lbl = QLabel(self.tr("Name"))
        outer.addWidget(self.name_lbl)
        self.name_edit = QLineEdit(existing_name or "")
        outer.addWidget(self.name_edit)

        terms_row = QHBoxLayout()
        terms_row.setSpacing(8)
        self.terms_lbl = QLabel(self.tr("Terms"))
        terms_row.addWidget(self.terms_lbl)
        terms_row.addStretch(1)
        self.prompt_btn = FocusRingButton(self.tr("Get prompt"))
        self.prompt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prompt_btn.clicked.connect(self._on_get_prompt)
        terms_row.addWidget(self.prompt_btn)
        self.prompt_help = HelpIcon(self.tr(
            "Scribby recognizes names, titles and specialized words better when it knows them in advance. "
            "Click \"Get prompt\", paste it into any chatbot (ChatGPT, Claude, Gemini and so on), copy the "
            "list of terms it returns and paste it into the Terms field. Scribby itself sends nothing "
            "anywhere. Don't put personal data in the list."), th.tokens(dark))
        self.prompt_help.setAccessibleName(self.tr("Help"))
        terms_row.addWidget(self.prompt_help)
        outer.addLayout(terms_row)
        self.text_edit = QTextEdit(existing_text or "")
        self.text_edit.setMinimumHeight(120)
        outer.addWidget(self.text_edit)
        self.name_edit.setAccessibleName(self.name_lbl.text())
        self.text_edit.setAccessibleName(self.terms_lbl.text())

        self.length_lbl = QLabel("")
        self.length_lbl.setWordWrap(True)
        outer.addWidget(self.length_lbl)
        self.copied_lbl = QLabel(self.tr("Prompt copied. Paste it into any chatbot."))
        self.copied_lbl.setVisible(False)
        outer.addWidget(self.copied_lbl)
        self.name_edit.textChanged.connect(self._sync_prompt_btn)
        self.text_edit.textChanged.connect(self._update_length_hint)
        self._sync_prompt_btn()
        self._update_length_hint()

        self.error_lbl = QLabel("")
        self.error_lbl.setWordWrap(True)
        outer.addWidget(self.error_lbl)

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

        self.apply_theme(dark)

    def _on_save(self):
        name = self.name_edit.text()
        text = self.text_edit.toPlainText()
        try:
            if self._existing_id:
                self.saved_info = glossaries.update_glossary(self._existing_id, name, text)
            else:
                self.saved_info = glossaries.create_glossary(name, text)
        except glossaries.GlossaryError as e:
            self.error_lbl.setText(str(e))
            return
        self.accept()

    def prompt_text(self):
        #: Copied to the clipboard by "Get prompt" for the user to paste into a
        #: chatbot. {name} is the preset name; keep it as is. Whisper keeps the END
        #: of a long term list, so "most important last" must stay last.
        return self.tr(
            "I use a speech-to-text app. Give me a list of terms that are likely to be spoken in recordings "
            "on this topic: {name}. Include names, product and company names, abbreviations and specialized "
            "words that a speech recognizer could get wrong. Rules: one line, terms separated by commas, no "
            "explanations, no numbering; at most 50 terms, most important last; write each term the way it "
            "should appear in the transcript (keep English terms in English). If the topic is broader than "
            "the title, I will add a few words below.").format(name=self.name_edit.text().strip())

    def _on_get_prompt(self):
        QGuiApplication.clipboard().setText(self.prompt_text())
        self.copied_lbl.setVisible(True)

    def _sync_prompt_btn(self):
        has_name = bool(self.name_edit.text().strip())
        self.prompt_btn.setEnabled(has_name)
        # Tooltips still show on a disabled button, which is when this one is needed.
        self.prompt_btn.setToolTip(
            "" if has_name else self.tr("Enter a name first: the chatbot uses it to understand the topic."))
        self.copied_lbl.setVisible(False)

    def _update_length_hint(self):
        text = self.text_edit.toPlainText()
        n = glossaries.count_terms(text)
        if not n:
            self.length_lbl.setText("")
        elif glossaries.estimate_whisper_tokens(text) <= glossaries.WHISPER_PROMPT_TOKEN_LIMIT:
            #: Under the Terms box. {n} is the number of terms typed.
            self.length_lbl.setText(self.tr("Terms: about {n}. Fits.").format(n=n))
        else:
            #: Under the Terms box; saving still works. {n} is the number of terms typed.
            self.length_lbl.setText(self.tr(
                "Terms: about {n}. Too long: Whisper only uses the last ~224 tokens, "
                "the rest will be dropped.").format(n=n))

    def apply_theme(self, dark):
        tok = th.tokens(dark)
        self.setStyleSheet(f"QDialog {{ background-color: {tok['bg']}; color: {tok['fg']}; }}")
        for lbl in (self.name_lbl, self.terms_lbl):
            lbl.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px;")
        for lbl in (self.length_lbl, self.copied_lbl):
            lbl.setStyleSheet(f"color: {tok['fg2']}; font-size: 12px;")
        self.prompt_help.apply_theme(tok)
        # th.STOP is the project's one fixed (theme-independent) red, already
        # used for the Stop button / titlebar close-hover (see theme.py's
        # module docstring) -- reused here rather than inventing a new color,
        # since theme.py's tokens() dict has no dedicated error/danger token
        # (only the amber warnIcon/warnFg pair, which reads as "caution", not
        # "rejected").
        self.error_lbl.setStyleSheet(f"color: {th.STOP}; font-size: 12px;")
        field_style = f"""
            background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
            border-radius: 6px; padding: 6px 9px; font-size: 12.5px;
        """
        self.name_edit.setStyleSheet(f"QLineEdit {{ {field_style} }} QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}")
        self.text_edit.setStyleSheet(f"QTextEdit {{ {field_style} }} QTextEdit:focus {{ border: 1px solid {tok['acc']}; }}")
        for btn in (self.cancel_btn, self.save_btn, self.prompt_btn):
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                    border-radius: 6px; padding: 6px 14px; font-size: 12.5px;
                }}
                QPushButton:hover {{ background: {tok['btnHi']}; }}
                QPushButton:disabled {{ color: {tok['dis']}; }}
            """)


class PIIPatternEditDialog(QDialog):
    """Modal Label+Pattern form for the custom-PII-
    pattern manager -- used for both "New…" (existing_id is None) and
    "Edit…" (existing_id/existing_label/existing_pattern pre-filled from
    the selected pii_patterns.PIIPatternInfo). Same shape as
    GlossaryEditDialog above (owns only the form/validation, all storage
    I/O delegated to gui_pyside/pii_patterns.py) -- the only difference is
    the second field is a single-line regex (QLineEdit), not multi-line
    prose (QTextEdit), and validation additionally rejects a pattern that
    doesn't compile as a regex (pii_patterns.create_pattern()/
    update_pattern() do that check, this dialog just surfaces the error).

    `.saved_info` is None until a successful Save -- callers check it after
    `.exec()` returns truthy, same convention as GlossaryEditDialog."""

    def __init__(self, existing_id, existing_label, existing_pattern, dark, parent=None):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Edit PII pattern") if existing_id else self.tr("New PII pattern"))
        self.setModal(True)
        self.setMinimumWidth(420)
        self._existing_id = existing_id
        self.saved_info = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 16)
        outer.setSpacing(10)

        self.label_lbl = QLabel(self.tr("Label"))
        outer.addWidget(self.label_lbl)
        self.label_edit = QLineEdit(existing_label or "")
        outer.addWidget(self.label_edit)

        self.pattern_lbl = QLabel(self.tr("Pattern (regular expression)"))
        outer.addWidget(self.pattern_lbl)
        self.pattern_edit = QLineEdit(existing_pattern or "")
        outer.addWidget(self.pattern_edit)
        self.label_edit.setAccessibleName(self.label_lbl.text())
        self.pattern_edit.setAccessibleName(self.pattern_lbl.text())

        self.error_lbl = QLabel("")
        self.error_lbl.setWordWrap(True)
        outer.addWidget(self.error_lbl)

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

        self.apply_theme(dark)

    def _on_save(self):
        label = self.label_edit.text()
        pattern = self.pattern_edit.text()
        try:
            if self._existing_id:
                self.saved_info = pii_patterns.update_pattern(self._existing_id, label, pattern)
            else:
                self.saved_info = pii_patterns.create_pattern(label, pattern)
        except pii_patterns.PIIPatternError as e:
            self.error_lbl.setText(str(e))
            return
        self.accept()

    def apply_theme(self, dark):
        tok = th.tokens(dark)
        self.setStyleSheet(f"QDialog {{ background-color: {tok['bg']}; color: {tok['fg']}; }}")
        for lbl in (self.label_lbl, self.pattern_lbl):
            lbl.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px;")
        self.error_lbl.setStyleSheet(f"color: {th.STOP}; font-size: 12px;")
        field_style = f"""
            background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
            border-radius: 6px; padding: 6px 9px; font-size: 12.5px;
        """
        self.label_edit.setStyleSheet(f"QLineEdit {{ {field_style} }} QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}")
        self.pattern_edit.setStyleSheet(f"QLineEdit {{ {field_style} }} QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}")
        for btn in (self.cancel_btn, self.save_btn):
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                    border-radius: 6px; padding: 6px 14px; font-size: 12.5px;
                }}
                QPushButton:hover {{ background: {tok['btnHi']}; }}
            """)


class SettingsTab(QWidget):
    paramsChanged = Signal()
    themeToggled = Signal(bool)  # emits the new `dark` value
    uiLanguageChanged = Signal(str)  # emits the new locale code (UI localization)
    # The start-up (auto) update check found a newer release: "X.Y.Z".
    # MainWindow shows its notice bar on it. A manual check never emits it.
    updateAvailable = Signal(str)

    def __init__(self, get_output_dir, dark=True, parent=None):
        super().__init__(parent)
        self._get_output_dir = get_output_dir
        self.dark = dark
        self.settings = store.load_settings()
        self.system = self.settings.get("system")
        self._workers = []  # keep QThread refs alive while running
        # Update check: the running UpdateCheckWorker (also in _workers, so
        # MainWindow's close waits for it), and the result the Updates block
        # shows, kept as a CheckResult so retranslate_ui() can re-render it.
        self._update_worker = None
        self._update_result = None
        self._update_checking = False  # any check runs: "Checking…"
        # Bilingual mode (second language set): VAD is forced on and its
        # switch disabled; _vad_user remembers the user's own choice so it
        # is restored (and persisted) when bilingual mode ends.
        self._vad_user = True
        self._vad_forced = False
        # Same pattern for translation, which Turbo can't do: off and disabled
        # while Turbo is selected, the user's own choice stays on disk.
        self._translate_user = False
        self._translate_blocked = False
        # And for what the CPU can't run or the memory can't hold, see _sync_limits.
        self._engine_user = "whisper"
        self._model_user = "medium"
        self._compute_user = "int8"
        self._bilingual_ready = False
        # Last second-language code picked before the switch went off; kept
        # for this session only (on disk "off" is just "").
        self._second_lang_memory = None
        # Name of a removed summary model the loaded settings still named
        # (see summary_model_migration()); None otherwise.
        self._retired_summary_model = None
        # True while the user hasn't picked a summary model: the combo then
        # follows summarize.recommended_model_key() for the scanned VRAM and
        # "summary_model" is persisted as "" (see store.DEFAULT_SETTINGS).
        # Any pick in the combo makes it False for good.
        self._summary_model_auto = True
        # Set while the code itself moves the combo to the recommendation,
        # so _on_summary_model_picked() doesn't mistake that for a pick.
        self._applying_auto_summary_model = False
        # Same pattern for the spoken language: True while the user hasn't
        # picked one, the combo then follows the UI language
        # (params.spoken_language_for_ui_locale) and "language" is persisted
        # as "" (see store.DEFAULT_SETTINGS).
        self._language_auto = False
        self._applying_auto_language = False

        self._help_texts = self._build_help_text()
        self._build_ui()
        self._load_from_settings()
        self._load_update_state()
        self._sync_accessibility()

        if not self.settings.get("first_run_done") or not self.system:
            self.start_system_scan(first_run=True)
        else:
            self._render_system(self.system)

    # -------------------------------------------------------------- build

    def _build_help_text(self):
        """Locale-aware version of the module-level HELP_TEXT dict above,
        rebuilt (not cached across a language switch -- see
        retranslate_ui()) via one literal self.tr("...") call per key.

        Deliberately NOT `{k: self.tr(v) for k, v in HELP_TEXT.items()}` or
        the `self.tr(HELP_TEXT[key])` shape this code originally used at
        each `_param_row(...)` call site: pyside6-lupdate's extraction only
        recognizes a string *literal* passed directly to tr() -- a dict
        subscript or loop variable evaluates to the right string at
        runtime, but lupdate never sees a source-code literal to extract,
        so every HELP_TEXT-sourced tooltip silently got ZERO translatable
        entries in scribby_ru.ts until this was found and fixed during the
        UI-localization string-extraction pass (see
        task_tab.TaskTab._stage_title()'s docstring for the same bug
        pattern found and fixed there). Each self.tr("...") call below
        must stay byte-identical to its corresponding HELP_TEXT[key] value
        -- test_settings_help_icons.py asserts against HELP_TEXT directly,
        and a drift between the two would silently break translation
        lookup for that key (the .ts entry's <source> would no longer
        match what's actually passed to tr() at runtime)."""
        # Each value below is a literal string passed directly to
        # self.tr(...) -- and must stay byte-identical to the
        # correspondingly-keyed value in the module-level HELP_TEXT dict
        # above (which stays the raw-English source of truth
        # test_settings_help_icons.py asserts against). Yes, this
        # duplicates that dict's text; seemingly avoidable-looking
        # shortcuts (self.tr(HELP_TEXT[key]), a comprehension over
        # HELP_TEXT.items()) both silently defeat pyside6-lupdate's
        # extraction -- see this method's own docstring above.
        return {
            "model": self.tr(
                "Speech recognition model size. Bigger = more accurate but slower "
                "and more memory-hungry. tiny/base = rough draft, small/medium = "
                "good balance, large-v2/large-v3 = max accuracy, needs a powerful "
                "GPU. large-v3-turbo = much faster than large-v3, but it can't "
                "translate to English and is weak on Hindi. With Language on "
                "Auto-detect, Scribby can't warn you about Hindi in advance."
            ),
            "precision": self.tr(
                "Computation precision, trading quality for speed/memory. int8 = "
                "most economical, noticeable quality loss. int8_float16 = "
                "economical, minimal quality loss (usual GPU choice). float16 = "
                "more accurate, more VRAM. float32 = max accuracy, very "
                "memory-hungry. On CPU only int8 makes sense."
            ),
            "beam_size": self.tr(
                "How many transcription candidates the model considers before "
                "picking the best one. 1 = fast but more errors. 5 = default, good "
                "balance. 8-10 = slightly more accurate but noticeably slower."
            ),
            "language": self.tr(
                "Language spoken in the recording. Specifying it is more accurate "
                "than auto. auto = model detects it itself, useful when unknown in "
                "advance, but can be less accurate on mixed speech. Type to search "
                "the full list (faster-whisper's ~100 supported languages)."
            ),
            "terms": self.tr(
                "Hints the model about expected terminology, so English terms "
                "don't turn into phonetic mush. none = no hint. In a file, the hint "
                "affects only the first 30 seconds of speech, unless 'Language' is "
                "Chinese or Auto-detect and no 'Second language' is set. Also used by "
                "summarization (see 'Summary model' below) if enabled, so the "
                "summary doesn't mangle the same terms."
            ),
            "device": self.tr(
                "Where to run computation. cuda = NVIDIA GPU, several times "
                "faster. cpu = works everywhere but slowly. If cuda is "
                "unavailable, no suitable GPU was found or drivers/libraries are "
                "misconfigured."
            ),
            "vad": self.tr(
                "Cuts out silent stretches before recognition. Speeds up "
                "processing and removes hallucinated text during pauses. Usually "
                "best left on."
            ),
            "second_language": self.tr(
                "Use when the recording has speech in two languages: Scribby picks "
                "one of the two for each speech segment. Set the main language in "
                "'Language' (not auto). Needs the VAD filter (kept on "
                "automatically) and is slower, about 1.4x on large-v3, more on "
                "smaller models. Live mode uses only the main language."
            ),
            "translate": self.tr(
                "Translates the speech to English text instead of transcribing it "
                "in its original language (faster-whisper's own task=translate, "
                "not a separate translation pass). Output filenames get an '_en' "
                "suffix, so a translated run never overwrites a plain "
                "transcription of the same file."
            ),
            "speaker_id": self.tr(
                "After a run, suggests renaming a detected speaker to a name "
                "you've previously confirmed (e.g. 'Speaker 1' -> 'Nikolai'), "
                "based on voice similarity -- never automatic, always a "
                "suggestion you confirm in the Rename speakers dialog. When on, "
                "the app computes and can save a voice profile for EVERY speaker "
                "in a recording you confirm, not just your own voice -- other "
                "participants may not know this is happening. Getting their "
                "consent is your responsibility, the same way it already is for "
                "recording the conversation at all. Off by default. Saved "
                "profiles are listed below and can be deleted at any time, "
                "including after turning this off."
            ),
            "pii_masking": self.tr(
                "Regex-only first pass over common, "
                "well-structured PII shapes -- phone numbers, email addresses, "
                "credit/debit card numbers, and SSN/passport-shaped national IDs "
                "-- plus any custom patterns you add below. This is a best-effort "
                "detector, not a guarantee: it can both miss real PII in an "
                "unusual format and flag ordinary numbers (a date, a case number) "
                "that happen to look like one of these shapes -- always review a "
                "redacted export before sharing it. When on, a new 'Export "
                "redacted' button appears next to the other export buttons; it "
                "never changes the existing TXT/SRT/VTT/DOCX/PDF exports, which "
                "always stay the full, unredacted transcript."
            ),
            "generate_summary": self.tr(
                "After transcription finishes, also generate a text summary using a "
                "local LLM (llama.cpp). Runs after speech recognition/diarization "
                "are done and their GPU memory is freed, so it doesn't compete with "
                "them for VRAM. Needs a one-time model download (see 'Summary "
                "model' below for sizes)."
            ),
            # Dynamic model-catalog portion (spec.label/spec.tooltip, from
            # summarize.py) deliberately stays OUTSIDE the tr() call and
            # untranslated -- same "engine/backend module, not gui_pyside UI
            # chrome" boundary the UI localization draws everywhere else.
            # Only the static
            # lead-in sentence is a real translatable UI string.
            "summary_model": self.tr(
                "Which local LLM to use for the summary. Hover an item in the list "
                "for what it's best for."
            ) + " " + " | ".join(
                f"{spec.label}: {spec.tooltip}" for spec in summarize.MODEL_CATALOG.values()
            ),
            "summary_template": self.tr(
                "The section structure the summary is written to (Overview, Key "
                "topics, Decisions, ...). 'Add template...' lets you use your own "
                "structure from a .md file; 'Export' saves the selected template's "
                "markdown so you can inspect or edit it."
            ),
            #: Tooltip of Settings -> General -> "Offline mode". Hugging Face is
            #: the model hosting site, GitHub hosts Scribby's releases (the
            #: update check); keep both names as is.
            "offline_mode": self.tr(
                "Use only models that are already downloaded. Scribby will not "
                "contact Hugging Face or GitHub: no downloads, no online integrity "
                "checks and no update check. A model that isn't downloaded yet stops the run with an "
                "error until you turn this off."
            ),
        }

    def _build_ui(self):
        tok = th.tokens(self.dark)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 16, 22, 22)
        outer.setSpacing(18)

        self.title_lbl = QLabel(self.tr("Settings"))
        tf = QFont()
        tf.setPointSize(14)
        tf.setWeight(QFont.Weight.DemiBold)
        self.title_lbl.setFont(tf)
        outer.addWidget(self.title_lbl)

        self.settings_seg = SegmentedControl(
            [("recognition", self.tr("Recognition")), ("privacy", self.tr("Privacy")),
             ("summarization", self.tr("Summarization")), ("general", self.tr("General"))], tok, tabs=True)
        self.settings_seg.currentChanged.connect(self._on_settings_page_changed)
        outer.addWidget(self.settings_seg)

        self.settings_stack = QStackedWidget()
        outer.addWidget(self.settings_stack, 1)

        self.recognition_page = QWidget()
        rec_page_lay = QVBoxLayout(self.recognition_page)
        rec_page_lay.setContentsMargins(0, 0, 0, 0)
        rec_page_lay.setSpacing(18)
        self.settings_stack.addWidget(self.recognition_page)

        self.privacy_page = QWidget()
        priv_page_lay = QVBoxLayout(self.privacy_page)
        priv_page_lay.setContentsMargins(0, 0, 0, 0)
        priv_page_lay.setSpacing(18)
        self.settings_stack.addWidget(self.privacy_page)

        self.summarization_page = QWidget()
        sum_page_lay = QVBoxLayout(self.summarization_page)
        sum_page_lay.setContentsMargins(0, 0, 0, 0)
        sum_page_lay.setSpacing(18)
        self.settings_stack.addWidget(self.summarization_page)

        self.general_page = QWidget()
        gen_page_lay = QVBoxLayout(self.general_page)
        gen_page_lay.setContentsMargins(0, 0, 0, 0)
        gen_page_lay.setSpacing(18)
        self.settings_stack.addWidget(self.general_page)

        # ---- Recognition ------------------------------------------------
        rec_col = QVBoxLayout()
        rec_col.setSpacing(8)
        self.hdr_recognition = SectionHeader(self.tr("Recognition"), tok)
        rec_col.addWidget(self.hdr_recognition)

        self.recognition_card = Card(tok)
        rec_lay = QVBoxLayout(self.recognition_card)
        rec_lay.setContentsMargins(18, 9, 18, 9)
        rec_lay.setSpacing(9)
        self.engine_seg = SegmentedControl(list(params.ENGINE_NAMES.items()), tok)
        # Before _on_param_change, which persists the pick; same for the two lists below.
        self.engine_seg.currentChanged.connect(self._on_engine_picked)
        self.engine_seg.currentChanged.connect(self._on_param_change)
        #: Settings -> Recognition: the choice between Whisper, GigaAM and Parakeet.
        self.engine_row = self._param_row(self.tr("Engine"), self.engine_seg, sub=self._engine_caption())
        self.engine_row.layout().setContentsMargins(0, 0, 0, 0)  # the card has its own
        rec_lay.addWidget(self.engine_row)
        engine_divider = row_divider(tok)
        rec_lay.addWidget(engine_divider)
        self.model_combo = _WideListCombo()
        self.compute_combo = _WideListCombo()
        for combo, values in ((self.model_combo, params.MODELS), (self.compute_combo, params.COMPUTE_TYPES)):
            for value in values:
                combo.addItem(value, userData=value)
        self.model_combo.popupOpening.connect(self._set_model_texts)
        self.model_combo.currentIndexChanged.connect(self._on_model_picked)
        self.model_combo.currentIndexChanged.connect(self._on_param_change)
        self.compute_combo.currentIndexChanged.connect(self._on_compute_picked)
        self.compute_combo.currentIndexChanged.connect(self._on_param_change)
        self.model_row = self._param_row(self.tr("Model"), self.model_combo, sub=self._turbo_note(),
                                         help_text=self._help_texts["model"])
        self.compute_row = self._param_row(self.tr("Precision"), self.compute_combo,
                                           help_text=self._help_texts["precision"])
        for row in (self.model_row, self.compute_row):
            row.layout().setContentsMargins(0, 0, 0, 0)
            # Label, spacer, list: both lists get the same two thirds of the row.
            for i, stretch in enumerate((1, 0, 2)):
                row.layout().setStretch(i, stretch)
        self.beam_slider = LabeledSlider(self.tr("Beam size"), params.BEAM_SIZES, tok, self._help_texts["beam_size"])
        self._rec_dividers = [engine_divider]
        for i, row in enumerate((self.model_row, self.compute_row, self.beam_slider)):
            if i:
                d = row_divider(tok)
                self._rec_dividers.append(d)
                rec_lay.addWidget(d)
            rec_lay.addWidget(row)
        self.beam_slider.indexChanged.connect(self._on_param_change)
        LabeledSlider.align_label_columns((self.beam_slider,))
        rec_col.addWidget(self.recognition_card)
        rec_page_lay.addLayout(rec_col)

        # ---- Parameters card (Language / Terms / Device / VAD)
        self.params_card = Card(tok)
        params_lay = QVBoxLayout(self.params_card)
        params_lay.setContentsMargins(0, 0, 0, 0)
        params_lay.setSpacing(0)

        # Spoken-language list -- params.LANGUAGES covers the full
        # faster-whisper language set (~100 entries, see that module for
        # how it's verified against the installed library), not just
        # ru/en/auto -- a plain non-searchable QComboBox is poor UX at that
        # size, so this one is editable with a filtering QCompleter over
        # the display names ("standard PySide6 pattern" per the task; no
        # searchable-combo precedent existed elsewhere in this codebase to
        # follow instead). NoInsert keeps stray typed text from being
        # added as a bogus new item -- collect() below always falls back
        # to a valid code ("auto") if the box is left on unmatched text,
        # so a bad/partial search string can never reach the engine
        # subprocess, only look visually odd until corrected.
        # Items/completers are filled by _populate_language_combos() (also
        # re-run by retranslate_ui()): names come from
        # params.language_display_name(), ordered by the translated name for
        # the current UI locale. The ISO code stays each item's userData.
        self.lang_combo = QComboBox()
        self.second_lang_combo = QComboBox()
        self._lang_completer_models = {}
        for combo in (self.lang_combo, self.second_lang_combo):
            combo.setEditable(True)
            combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
            # Fixed width: otherwise it follows the longest language name of
            # the UI locale (180 px ru, 131 px en) and goes stale on a switch.
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(15)
            model = QStringListModel(combo)
            self._lang_completer_models[combo] = model
            completer = QCompleter(model, combo)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
            completer.activated[str].connect(lambda text, c=combo: self._on_language_completion(c, text))
            combo.setCompleter(completer)
        self._populate_language_combos()
        # Connected before _on_param_change, so its persist already sees the
        # pick as explicit. `activated` also covers re-selecting the item
        # already shown.
        self.lang_combo.currentIndexChanged.connect(self._on_language_picked)
        self.lang_combo.activated.connect(self._on_language_picked)
        self.lang_combo.currentIndexChanged.connect(self._on_param_change)
        self.language_row = self._param_row(self.tr("Language"), self.lang_combo, help_text=self._help_texts["language"])
        params_lay.addWidget(self.language_row)
        params_lay.addWidget(row_divider(tok))

        # Optional second spoken language (bilingual recordings): a switch,
        # and under it a picker with the Language list minus "auto" (the
        # engine rejects auto + second language). The picker always shows a
        # real language; "off" is the switch alone.
        self.second_lang_switch = ToggleSwitch(tok)
        self.second_lang_switch.toggled.connect(self._on_second_lang_toggled)
        self.second_language_row = self._param_row(
            self.tr("Second language"), self.second_lang_switch,
            sub=self.tr("The recording has speech in two languages"),
            help_text=self._help_texts["second_language"])
        params_lay.addWidget(self.second_language_row)
        self.second_lang_combo.currentIndexChanged.connect(self._on_param_change)
        self.second_lang_picker_row = self._param_row(self.tr("Other language"), self.second_lang_combo)
        params_lay.addWidget(self.second_lang_picker_row)
        params_lay.addWidget(row_divider(tok))

        # Placed directly under Language -- it's the same knob's "and also
        # translate it" extension, not an
        # unrelated recognition parameter like Terms glossary/Device/VAD.
        self.translate_switch = ToggleSwitch(tok)
        self.translate_switch.toggled.connect(self._on_translate_toggled)
        self.translate_row = self._param_row(
            self.tr("Translate to English"), self.translate_switch,
            sub=self.tr("Output text in English instead of the spoken language"), help_text=self._help_texts["translate"])
        params_lay.addWidget(self.translate_row)
        params_lay.addWidget(row_divider(tok))

        self.preset_combo = QComboBox()
        self._reload_preset_combo()
        self.preset_combo.currentIndexChanged.connect(self._on_param_change)
        self.terms_row = self._param_row(self.tr("Terms glossary"), self.preset_combo, help_text=self._help_texts["terms"])
        params_lay.addWidget(self.terms_row)
        params_lay.addWidget(row_divider(tok))

        self.device_seg = SegmentedControl([("cuda", self.tr("GPU (cuda)")), ("cpu", self.tr("CPU"))], tok)
        self.device_seg.currentChanged.connect(lambda k: self._set_device(k))
        self.device_row = self._param_row(self.tr("Device"), self.device_seg, help_text=self._help_texts["device"])
        params_lay.addWidget(self.device_row)
        params_lay.addWidget(row_divider(tok))

        self.vad_switch = ToggleSwitch(tok)
        self.vad_switch.toggled.connect(self._on_vad_toggled)
        self.vad_row = self._param_row(
            self.tr("VAD filter"), self.vad_switch, sub=self.tr("Skip stretches without speech"), help_text=self._help_texts["vad"])
        params_lay.addWidget(self.vad_row)

        rec_page_lay.addWidget(self.params_card)

        reset_row = QHBoxLayout()
        reset_row.addStretch(1)
        self.reset_link = LinkButton(self.tr("Reset to recommended"))
        self.reset_link.clicked.connect(self.apply_recommended)
        reset_row.addWidget(self.reset_link)
        rec_page_lay.addLayout(reset_row)

        # ---- Terminology presets ----------------------------------------
        gloss_col = QVBoxLayout()
        gloss_col.setSpacing(8)
        self.hdr_glossaries = SectionHeader(self.tr("Terminology presets"), tok)
        gloss_col.addWidget(self.hdr_glossaries)

        self.glossaries_card = Card(tok)
        gloss_lay = QVBoxLayout(self.glossaries_card)
        gloss_lay.setContentsMargins(18, 12, 18, 12)
        gloss_lay.setSpacing(10)

        self.glossary_list = QListWidget()
        self.glossary_list.setFixedHeight(120)
        self.glossary_list.currentRowChanged.connect(self._on_glossary_selection_changed)
        gloss_lay.addWidget(self.glossary_list)

        gloss_btn_row = QHBoxLayout()
        gloss_btn_row.setSpacing(8)
        gloss_btn_row.addStretch(1)
        self.new_glossary_btn = FocusRingButton(self.tr("New…"))
        self.new_glossary_btn.clicked.connect(self._on_new_glossary_clicked)
        gloss_btn_row.addWidget(self.new_glossary_btn)
        self.edit_glossary_btn = FocusRingButton(self.tr("Edit…"))
        self.edit_glossary_btn.clicked.connect(self._on_edit_glossary_clicked)
        gloss_btn_row.addWidget(self.edit_glossary_btn)
        self.delete_glossary_btn = FocusRingButton(self.tr("Delete"))
        self.delete_glossary_btn.clicked.connect(self._on_delete_glossary_clicked)
        gloss_btn_row.addWidget(self.delete_glossary_btn)
        gloss_lay.addLayout(gloss_btn_row)

        gloss_col.addWidget(self.glossaries_card)
        rec_page_lay.addLayout(gloss_col)
        rec_page_lay.addStretch(1)

        self._reload_glossary_list()

        # ---- Voice identification ---------------------------------------
        # Off-by-default opt-in toggle plus a visible/deletable profile
        # list: voice embeddings are biometric data, so consent and the
        # user's ability to see and erase them come first. The profile
        # list stays visible and usable
        # (view + delete) regardless of the toggle's state, so a user can
        # always see and remove what's already been saved even after
        # turning the feature off -- this is
        # non-negotiable, not conditional on the feature being enabled.
        speaker_col = QVBoxLayout()
        speaker_col.setSpacing(8)
        self.hdr_speaker_id = SectionHeader(self.tr("Voice identification"), tok)
        speaker_col.addWidget(self.hdr_speaker_id)

        self.speaker_id_card = Card(tok)
        speaker_lay = QVBoxLayout(self.speaker_id_card)
        speaker_lay.setContentsMargins(0, 0, 0, 0)
        speaker_lay.setSpacing(0)

        self.speaker_id_switch = ToggleSwitch(tok)
        self.speaker_id_switch.toggled.connect(self._on_param_change)
        self.speaker_id_row = self._param_row(
            self.tr("Recognize speakers across recordings"), self.speaker_id_switch,
            sub=self.tr("Saves a voice profile for everyone in the recording, not just you"),
            help_text=self._help_texts["speaker_id"])
        speaker_lay.addWidget(self.speaker_id_row)
        speaker_lay.addWidget(row_divider(tok))

        profiles_widget = QWidget()
        profiles_inner = QVBoxLayout(profiles_widget)
        profiles_inner.setContentsMargins(18, 12, 18, 12)
        profiles_inner.setSpacing(10)
        # 2026-11-05 (voiceprint-retention fix): the old text promised
        # "delete a profile at any time to forget that voice", but the
        # recordings' _speakers.json sidecars keep every speaker's voice.
        # Same source string again in retranslate_ui() -- keep them equal.
        self.profiles_hint_lbl = QLabel(self.tr(
            "Saved voice profiles. These identify real people. Deleting a "
            "profile also removes that voice from the _speakers.json file it "
            "was saved from (if Scribby recorded that file). Other "
            "_speakers.json files next to your transcripts keep every "
            "speaker's voice until you delete them -- turning this feature "
            "off doesn't delete them."))
        self.profiles_hint_lbl.setWordWrap(True)
        profiles_inner.addWidget(self.profiles_hint_lbl)

        self.profiles_list = QListWidget()
        self.profiles_list.setFixedHeight(100)
        self.profiles_list.currentRowChanged.connect(self._on_profile_selection_changed)
        profiles_inner.addWidget(self.profiles_list)

        profiles_btn_row = QHBoxLayout()
        profiles_btn_row.setSpacing(8)
        profiles_btn_row.addStretch(1)
        self.rename_profile_btn = FocusRingButton(self.tr("Rename…"))
        self.rename_profile_btn.clicked.connect(self._on_rename_profile_clicked)
        profiles_btn_row.addWidget(self.rename_profile_btn)
        self.delete_profile_btn = FocusRingButton(self.tr("Delete"))
        self.delete_profile_btn.clicked.connect(self._on_delete_profile_clicked)
        profiles_btn_row.addWidget(self.delete_profile_btn)
        profiles_inner.addLayout(profiles_btn_row)

        speaker_lay.addWidget(profiles_widget)

        speaker_col.addWidget(self.speaker_id_card)
        priv_page_lay.addLayout(speaker_col)

        self._reload_profiles_list()

        # ---- PII masking ------------------------------------------------
        # Regex-only first pass, off by default -- same opt-in posture as
        # Voice identification above (see HELP_TEXT["pii_masking"] and
        # store.py's DEFAULT_SETTINGS comment for the reasoning). Unlike
        # Voice identification, the toggle here doesn't just gate a
        # suggestion UI inside another dialog -- it gates whether
        # TaskTab's Result panel shows the "Export redacted" button AT ALL
        # (hidden, not disabled, when off -- see TaskTab._on_settings_changed).
        pii_col = QVBoxLayout()
        pii_col.setSpacing(8)
        self.hdr_pii = SectionHeader(self.tr("PII masking"), tok)
        pii_col.addWidget(self.hdr_pii)

        self.pii_card = Card(tok)
        pii_lay = QVBoxLayout(self.pii_card)
        pii_lay.setContentsMargins(0, 0, 0, 0)
        pii_lay.setSpacing(0)

        self.pii_masking_switch = ToggleSwitch(tok)
        self.pii_masking_switch.toggled.connect(self._on_param_change)
        self.pii_masking_row = self._param_row(
            self.tr("Mask PII in redacted export"), self.pii_masking_switch,
            sub=self.tr("Phone/email/card/ID numbers -- built-in patterns plus your own"),
            help_text=self._help_texts["pii_masking"])
        pii_lay.addWidget(self.pii_masking_row)
        pii_lay.addWidget(row_divider(tok))

        pii_patterns_widget = QWidget()
        pii_patterns_inner = QVBoxLayout(pii_patterns_widget)
        pii_patterns_inner.setContentsMargins(18, 12, 18, 12)
        pii_patterns_inner.setSpacing(10)
        self.pii_patterns_hint_lbl = QLabel(self.tr(
            "Custom patterns (e.g. case numbers, patient IDs) applied in "
            "addition to the built-in detectors above."))
        self.pii_patterns_hint_lbl.setWordWrap(True)
        pii_patterns_inner.addWidget(self.pii_patterns_hint_lbl)

        self.pii_patterns_list = QListWidget()
        self.pii_patterns_list.setFixedHeight(100)
        self.pii_patterns_list.currentRowChanged.connect(self._on_pii_pattern_selection_changed)
        pii_patterns_inner.addWidget(self.pii_patterns_list)

        pii_patterns_btn_row = QHBoxLayout()
        pii_patterns_btn_row.setSpacing(8)
        pii_patterns_btn_row.addStretch(1)
        self.new_pii_pattern_btn = FocusRingButton(self.tr("New…"))
        self.new_pii_pattern_btn.clicked.connect(self._on_new_pii_pattern_clicked)
        pii_patterns_btn_row.addWidget(self.new_pii_pattern_btn)
        self.edit_pii_pattern_btn = FocusRingButton(self.tr("Edit…"))
        self.edit_pii_pattern_btn.clicked.connect(self._on_edit_pii_pattern_clicked)
        pii_patterns_btn_row.addWidget(self.edit_pii_pattern_btn)
        self.delete_pii_pattern_btn = FocusRingButton(self.tr("Delete"))
        self.delete_pii_pattern_btn.clicked.connect(self._on_delete_pii_pattern_clicked)
        pii_patterns_btn_row.addWidget(self.delete_pii_pattern_btn)
        pii_patterns_inner.addLayout(pii_patterns_btn_row)

        pii_lay.addWidget(pii_patterns_widget)

        pii_col.addWidget(self.pii_card)
        priv_page_lay.addLayout(pii_col)
        priv_page_lay.addStretch(1)

        self._reload_pii_patterns_list()

        # ---- Summarization (LLM, llama.cpp) -----------------------------
        sum_col = QVBoxLayout()
        sum_col.setSpacing(8)
        self.hdr_summary = SectionHeader(self.tr("Summarization"), tok)
        sum_col.addWidget(self.hdr_summary)

        self.summary_card = Card(tok)
        sum_lay = QVBoxLayout(self.summary_card)
        sum_lay.setContentsMargins(0, 0, 0, 0)
        sum_lay.setSpacing(0)

        self.summary_switch = ToggleSwitch(tok)
        self.summary_switch.toggled.connect(self._on_summary_toggle)
        self.summary_row = self._param_row(
            self.tr("Generate summary"), self.summary_switch,
            sub=self.tr("Local LLM, runs after transcription"), help_text=self._help_texts["generate_summary"])
        sum_lay.addWidget(self.summary_row)
        sum_lay.addWidget(row_divider(tok))

        self.summary_model_combo = QComboBox()
        # QComboBox.minimumSizeHint() always measures its *widest item*
        # (regardless of which one is selected), so the catalog's longest
        # label ("Vikhr-Qwen-2.5-1.5B-Instruct (fastest, RU-tuned)") alone
        # used to force this one control to ~668px -- comfortably wider
        # than SETTINGS_DIALOG_WIDTH's 560px floor on its own, before any
        # other row is even considered (test_dialog_resize.py's former
        # xfail finding, fixed 2026-09-16). minimumContentsLength caps that
        # at a character count instead, with AdjustToMinimumContentsLengthWithIcon
        # so it actually takes effect (per QComboBox docs, the default
        # AdjustToContentsOnFirstShow policy ignores minimumContentsLength).
        # Both are set *before* the addItem loop below -- with this policy,
        # sizeHint() no longer depends on item content at all, so
        # _elide_combo_item_text() can call it safely right away rather than
        # after the combo has a full item list.
        self.summary_model_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.summary_model_combo.setMinimumContentsLength(16)
        # A label longer than the cap needs a visible "…" cue, not a silent
        # mid-word cut -- QComboBox's own built-in eliding of the closed-
        # state label does not actually happen with this combo's QSS applied
        # (see _elide_combo_item_text()'s docstring/_COMBO_ELIDE_RESERVE_PX's
        # comment for why), so each item's *display* label is pre-elided by
        # hand here. Full text stays reachable via the per-item tooltip set
        # below (while the dropdown is open) and _update_summary_model_tooltip
        # (while it's closed, on the combo box itself) -- neither of those
        # reads the (now possibly-elided) item label, so nothing else needs
        # to change to keep the full name discoverable.
        for spec in summarize.MODEL_CATALOG.values():
            self.summary_model_combo.addItem(_elide_combo_item_text(self.summary_model_combo, spec.label), userData=spec.key)
        for i, spec in enumerate(summarize.MODEL_CATALOG.values()):
            self.summary_model_combo.setItemData(i, wrap_tooltip(spec.tooltip), Qt.ItemDataRole.ToolTipRole)
        # Connected before _on_param_change: that one emits paramsChanged,
        # whose TaskTab._revalidate() must already see the note cleared.
        self.summary_model_combo.currentIndexChanged.connect(self._on_summary_model_picked)
        # `activated` fires only for a user pick, also when it re-selects the
        # item already shown (choosing the recommended model explicitly).
        self.summary_model_combo.activated.connect(self._on_summary_model_picked)
        self.summary_model_combo.currentIndexChanged.connect(self._on_param_change)
        self.summary_model_combo.currentIndexChanged.connect(self._update_summary_model_tooltip)
        self._update_summary_model_tooltip()
        # The caption under "Summary model" is rewritten by
        # _update_summary_model_hint() (automatic vs. the recommendation).
        self.summary_model_row = self._param_row(
            self.tr("Summary model"), self.summary_model_combo,
            sub=self.tr("Picked automatically for this PC"), help_text=self._help_texts["summary_model"])
        sum_lay.addWidget(self.summary_model_row)
        sum_lay.addWidget(row_divider(tok))

        # Previously one QHBoxLayout (`template_row_widget`) holding the
        # combo *and* both buttons side by side, passed as _param_row's
        # single "control" -- that put "Summary template" 's own label
        # column, the combo, and two buttons' full text widths all in one
        # unbreakable horizontal row (~872px minimum), on top of the
        # combo's own unbounded-by-longest-item-text sizing (same
        # minimumSizeHint() quirk as summary_model_combo above). No amount
        # of capping the combo alone gets that under SETTINGS_DIALOG_WIDTH's
        # 560px floor -- the two buttons' own text needs real space too
        # (test_dialog_resize.py's former xfail finding, fixed 2026-09-16).
        # Restructured to match this file's own established convention for
        # "control plus several action buttons" elsewhere in the same
        # SettingsTab (Terminology presets' gloss_btn_row, Voice
        # identification's profiles_btn_row, PII masking's
        # pii_patterns_btn_row): the combo is its own row via _param_row
        # like summary_model_row above it, and Add/Export get their own
        # right-aligned row underneath instead of sharing the combo's row.
        self.summary_template_combo = QComboBox()
        # Policy set *before* the initial _reload_template_combo() populate
        # below -- see summary_model_combo's own comment above for why this
        # order matters to _elide_combo_item_text().
        self.summary_template_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.summary_template_combo.setMinimumContentsLength(16)
        self._reload_template_combo()
        self.summary_template_combo.currentIndexChanged.connect(self._on_param_change)
        self.summary_template_combo.currentIndexChanged.connect(self._update_summary_template_tooltip)
        self.summary_template_row = self._param_row(
            self.tr("Summary template"), self.summary_template_combo, help_text=self._help_texts["summary_template"])
        sum_lay.addWidget(self.summary_template_row)

        template_btn_row = QWidget()
        template_btn_lay = QHBoxLayout(template_btn_row)
        # Horizontal 18px matches _param_row's own side margins, so these
        # buttons line up with the row content above instead of the card's
        # raw edge; top 0/bottom 10 mirrors _param_row's own (18, 10, 18, 10).
        template_btn_lay.setContentsMargins(18, 0, 18, 10)
        template_btn_lay.setSpacing(8)
        template_btn_lay.addStretch(1)
        self.add_template_btn = FocusRingButton(self.tr("Add template…"))
        self.add_template_btn.clicked.connect(self._on_add_template_clicked)
        template_btn_lay.addWidget(self.add_template_btn)
        self.export_template_btn = FocusRingButton(self.tr("Export"))
        self.export_template_btn.clicked.connect(self._on_export_template_clicked)
        template_btn_lay.addWidget(self.export_template_btn)
        sum_lay.addWidget(template_btn_row)

        sum_col.addWidget(self.summary_card)
        sum_page_lay.addLayout(sum_col)
        sum_page_lay.addStretch(1)

        # ---- Appearance (theme + interface language) --------------------
        # Deliberately its own row/control, not merged into the "Language"
        # combo up in Recognition -- that one picks the *spoken/
        # transcription* language (params.LANGUAGES, faster-whisper's ~100
        # codes), a conceptually separate axis from
        # which language the GUI's own chrome is displayed in. Grouped here
        # with the day/night toggle since both are GUI-presentation
        # settings, neither is a recognition parameter.
        appearance_col = QVBoxLayout()
        appearance_col.setSpacing(8)
        self.hdr_appearance = SectionHeader(self.tr("Appearance"), tok)
        appearance_col.addWidget(self.hdr_appearance)

        self.appearance_card = Card(tok)
        appearance_lay = QVBoxLayout(self.appearance_card)
        appearance_lay.setContentsMargins(0, 0, 0, 0)
        appearance_lay.setSpacing(0)

        self.theme_toggle = ThemeDayNightToggle(self.dark, tok)
        self.theme_toggle.toggled.connect(self._on_theme_toggle)
        self.appearance_row = self._param_row(self.tr("Appearance"), self.theme_toggle)
        appearance_lay.addWidget(self.appearance_row)
        appearance_lay.addWidget(row_divider(tok))

        # Item text is each language's own endonym (i18n.SUPPORTED_UI_LOCALES),
        # never wrapped in self.tr() -- see that module's docstring.
        self.ui_lang_combo = QComboBox()
        for code, name in i18n.SUPPORTED_UI_LOCALES:
            self.ui_lang_combo.addItem(name, userData=code)
        self.ui_lang_combo.currentIndexChanged.connect(self._on_ui_language_change)
        self.ui_language_row = self._param_row(self.tr("Interface language"), self.ui_lang_combo)
        appearance_lay.addWidget(self.ui_language_row)

        appearance_col.addWidget(self.appearance_card)
        gen_page_lay.addLayout(appearance_col)

        # ---- Network (Offline mode) -------------------------------------
        # One switch: on = no Hugging Face request from any part of the app
        # (engine children get HF_HUB_OFFLINE=1, summaries pass offline=True,
        # see workers.OFFLINE_ENV). The setting's own state is the only
        # in-dialog indicator; the Task tab shows an "Offline" chip.
        network_col = QVBoxLayout()
        network_col.setSpacing(8)
        #: Settings -> General section header (the Offline mode switch).
        self.hdr_network = SectionHeader(self.tr("Network"), tok)
        network_col.addWidget(self.hdr_network)

        self.network_card = Card(tok)
        network_lay = QVBoxLayout(self.network_card)
        network_lay.setContentsMargins(0, 0, 0, 0)
        network_lay.setSpacing(0)
        self.offline_switch = ToggleSwitch(tok)
        self.offline_switch.toggled.connect(self._on_param_change)
        self.offline_row = self._param_row(
            self.tr("Offline mode"), self.offline_switch,
            #: Caption under the "Offline mode" switch.
            sub=self.tr("Use only downloaded models, never go online"),
            help_text=self._help_texts["offline_mode"])
        network_lay.addWidget(self.offline_row)
        network_col.addWidget(self.network_card)
        gen_page_lay.addLayout(network_col)
        # Offline mode decides whether the update check may go online, so the
        # Updates block follows the switch at once (also mid-check).
        self.offline_switch.toggled.connect(self._sync_update_controls)

        # ---- Updates (update_check.py; notify only, never downloads) ------
        # Installed version + "Check for updates" (caption: what is asked, or
        # why the button is off in Offline mode), the result line with the
        # fixed release-page link, and the weekly start-up check switch. The
        # three settings keys are written only here, read-modify-write
        # (_save_update_keys); _persist()/collect() never carry them.
        updates_col = QVBoxLayout()
        updates_col.setSpacing(8)
        #: Settings -> General section header: the installed version and the
        #: check for a newer Scribby release.
        self.hdr_updates = SectionHeader(self.tr("Updates"), tok)
        updates_col.addWidget(self.hdr_updates)

        self.updates_card = Card(tok)
        updates_lay = QVBoxLayout(self.updates_card)
        updates_lay.setContentsMargins(0, 0, 0, 0)
        updates_lay.setSpacing(0)

        #: Settings -> General -> Updates button: asks GitHub whether a newer
        #: Scribby release exists.
        self.update_check_button = FocusRingButton(self.tr("Check for updates"))
        self.update_check_button.clicked.connect(lambda *_: self.start_update_check())
        self.update_version_row = self._param_row(
            self._update_version_text(), self.update_check_button, sub=self._update_caption_text())
        self.update_version_label = self.update_version_row._label
        # Short ("Installed version: 0.1.0"): unwrapped, so the number never
        # drops alone onto a second line.
        self.update_version_label.setWordWrap(False)
        self.update_check_caption = self.update_version_row._sub_label
        updates_lay.addWidget(self.update_version_row)

        self.update_result_row = QWidget()
        result_lay = QHBoxLayout(self.update_result_row)
        result_lay.setContentsMargins(18, 0, 18, 10)
        result_lay.setSpacing(14)
        self.update_result_label = QLabel("")
        # Plain text only: the line shows our own sentences and a version
        # reduced to digits (update_check), never markup from anywhere.
        self.update_result_label.setTextFormat(Qt.TextFormat.PlainText)
        self.update_result_label.setWordWrap(True)
        result_lay.addWidget(self.update_result_label, 1)
        #: Settings -> General -> Updates link shown with a newer version:
        #: opens the Scribby releases page on GitHub in the browser.
        self.update_open_button = LinkButton(self.tr("Open release page"))
        self.update_open_button.clicked.connect(lambda *_: self.open_release_page())
        result_lay.addWidget(self.update_open_button)
        updates_lay.addWidget(self.update_result_row)

        self._update_divider = row_divider(tok)
        updates_lay.addWidget(self._update_divider)
        self.update_auto_switch = ToggleSwitch(tok)
        self.update_auto_switch.toggled.connect(self._on_update_auto_toggled)
        self.update_auto_row = self._param_row(
            #: Settings -> General -> Updates switch: the automatic check.
            self.tr("Check every week"), self.update_auto_switch,
            #: Caption under "Check every week".
            sub=self.tr("When Scribby starts, at most once a week. Never in Offline mode."))
        updates_lay.addWidget(self.update_auto_row)

        updates_col.addWidget(self.updates_card)
        gen_page_lay.addLayout(updates_col)

        # ---- System -------------------------------------------------
        sys_col = QVBoxLayout()
        sys_col.setSpacing(8)
        self.hdr_system = SectionHeader(
            self.tr("System"), tok, link_text=self.tr("Rescan"),
            on_link=lambda: self.start_system_scan(False))
        sys_col.addWidget(self.hdr_system)

        self.system_card = Card(tok)
        sys_lay = QVBoxLayout(self.system_card)
        sys_lay.setContentsMargins(0, 0, 0, 0)
        sys_lay.setSpacing(0)
        self.sys_rows = {}
        self._sys_dividers = []
        self._sys_row_labels = {"gpu": self.tr("GPU"), "ram": self.tr("RAM"), "cpu": self.tr("CPU"), "torch": "torch"}
        for i, key in enumerate(("gpu", "ram", "cpu", "torch")):
            if i:
                d = row_divider(tok)
                self._sys_dividers.append(d)
                sys_lay.addWidget(d)
            k_lbl = QLabel(self._sys_row_labels[key])
            v_lbl = QLabel("—")
            v_lbl.setWordWrap(True)
            v_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(18, 8, 18, 8)
            rl.setSpacing(14)
            k_lbl.setFixedWidth(82)
            rl.addWidget(k_lbl)
            rl.addWidget(v_lbl, 1)
            sys_lay.addWidget(row)
            self.sys_rows[key] = (k_lbl, v_lbl)
        sys_col.addWidget(self.system_card)
        gen_page_lay.addLayout(sys_col)

        gen_page_lay.addStretch(1)

        self.settings_stack.setCurrentWidget(self.recognition_page)
        self.apply_theme(self.dark)

    def _param_row(self, label_text, control, sub=None, help_text=None):
        tok = th.tokens(self.dark)
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(18, 10, 18, 10)
        lay.setSpacing(14)

        label_row = QHBoxLayout()
        label_row.setSpacing(6)
        lbl = QLabel(label_text)
        # Same reasoning as sub_lbl's setWordWrap(True) below -- an
        # unwrapped main label's minimumSizeHint() is its full single-line
        # width, and at least one ("Recognize speakers across recordings",
        # 38 chars) was still wide enough on its own to keep SettingsTab's
        # minimumSizeHint() over SETTINGS_DIALOG_WIDTH's 560px floor even
        # after every sub caption in this method was wrapped. At the row
        # widths this dialog actually opens at, a short label like "Device"
        # never wraps -- this only changes what happens once the row is
        # squeezed narrower than the label needs.
        lbl.setWordWrap(True)
        label_row.addWidget(lbl)
        help_icon = HelpIcon(help_text, tok) if help_text else None
        if help_icon:
            label_row.addWidget(help_icon)
        # QLabel's default size policy has GrowFlag, so with no stretch item
        # of its own, `lbl` (not the fixed-size `help_icon`) is what absorbs
        # any leftover width label_row is given -- normally invisible since
        # label_row's own sizeHint is all `lay` grants it (lay's addStretch
        # below claims the rest at the outer level), but when `sub` makes
        # the row wide, `label_row` inherits that width straight down from
        # `col` and there's nothing else to stop `lbl` from stretching into
        # it, visibly shoving the icon away from the label text (VAD filter
        # row, reported 2026-08-30). This stretch item claims that leftover
        # instead, in both branches, so `lbl`+`help_icon` always stay packed.
        label_row.addStretch(1)

        if sub:
            col = QVBoxLayout()
            col.setSpacing(1)
            col.addLayout(label_row)
            sub_lbl = QLabel(sub)
            # Word-wrap, not a single unbroken line -- an unwrapped caption's
            # minimumSizeHint() equals its full single-line width (up to
            # ~780px for the longest one in English, worse in longer-
            # translated locales), which used to force the whole row --
            # and with it SettingsTab.minimumSizeHint() -- wider than
            # SETTINGS_DIALOG_WIDTH's 560px floor (test_dialog_resize.py's
            # former xfail findings, fixed 2026-09-16). Wrapping lets a long
            # caption grow the row taller instead of forcing the dialog
            # wider, consistent with this row's existing rhythm (col's 1px
            # spacing between label and caption stays the same whether the
            # caption is one line or several).
            sub_lbl.setWordWrap(True)
            col.addWidget(sub_lbl)
            lay.addLayout(col)
            row._sub_label = sub_lbl
        else:
            lay.addLayout(label_row)
        row._label = lbl
        row._help_icon = help_icon
        lay.addStretch(1)
        lay.addWidget(control)
        if isinstance(control, ToggleSwitch):
            # A ToggleSwitch has no text of its own: without these a screen
            # reader announces an unnamed control. Name = the row's (already
            # translated) label; description = the help text, else the
            # caption. retranslate_ui() re-runs this via
            # _sync_accessibility() so both follow a language switch.
            control.setAccessibleName(label_text)
            control.setAccessibleDescription(help_text or sub or "")
        return row

    def _sync_accessibility(self):
        """Re-derives the screen-reader names/descriptions of the custom
        controls from the CURRENT (already translated) texts -- called once
        after the UI is built and again at the end of retranslate_ui().
        Switch name = its row's label, description = the row's help text (else
        its caption); the Appearance toggle is named after what it controls;
        every help icon is "Help" (its description, the help text itself, is
        kept in sync by HelpIcon.setToolTip); the segmented controls get a
        group name where a visible label exists."""
        for row, switch, help_key in (
            (self.second_language_row, self.second_lang_switch, "second_language"),
            (self.translate_row, self.translate_switch, "translate"),
            (self.vad_row, self.vad_switch, "vad"),
            (self.speaker_id_row, self.speaker_id_switch, "speaker_id"),
            (self.pii_masking_row, self.pii_masking_switch, "pii_masking"),
            (self.summary_row, self.summary_switch, "generate_summary"),
            (self.offline_row, self.offline_switch, "offline_mode"),
            (self.update_auto_row, self.update_auto_switch, None),
        ):
            switch.setAccessibleName(row._label.text())
            switch.setAccessibleDescription(self._help_texts.get(help_key) or row._sub_label.text())
        # Updates: the buttons are named after their own text; the check
        # button's description is its row (version + caption).
        self.update_check_button.setAccessibleName(self.update_check_button.text())
        self.update_check_button.setAccessibleDescription(
            self.update_version_label.text() + ". " + self.update_check_caption.text())
        self.update_open_button.setAccessibleName(self.update_open_button.text())
        #: Screen-reader name of the Appearance switch ("checked" means dark).
        self.theme_toggle.setAccessibleName(self.tr("Dark theme"))
        self.theme_toggle.setAccessibleDescription(self.appearance_row._label.text())
        self.settings_seg.setAccessibleName(self.title_lbl.text())
        self.device_seg.setAccessibleName(self.device_row._label.text())
        self.engine_seg.setAccessibleName(self.engine_row._label.text())
        self.engine_seg.setAccessibleDescription(self.engine_row._sub_label.text())
        #: Screen-reader name of the "?" help buttons next to setting labels;
        #: the button's description is the help text itself.
        help_name = self.tr("Help")
        for icon in self.findChildren(HelpIcon):
            icon.setAccessibleName(help_name)
        self.beam_slider._sync_a11y()
        # Stock widgets that have a row label next to them but no text of
        # their own: name the control, its popup list and (editable combos)
        # its line edit after that label.
        for combo in (self.model_combo, self.compute_combo, self.lang_combo, self.second_lang_combo,
                      self.preset_combo, self.summary_model_combo, self.summary_template_combo, self.ui_lang_combo):
            name = combo.parent()._label.text()
            combo.setAccessibleName(name)
            combo.view().setAccessibleName(name)
            if combo.lineEdit() is not None:
                combo.lineEdit().setAccessibleName(name)
        # The list widgets sit under a section header (same strings as the headers).
        self.glossary_list.setAccessibleName(self.tr("Terminology presets"))
        self.profiles_list.setAccessibleName(self.tr("Voice identification"))
        self.pii_patterns_list.setAccessibleName(self.tr("PII masking"))

    def _on_settings_page_changed(self, key):
        page = {
            "recognition": self.recognition_page,
            "privacy": self.privacy_page,
            "summarization": self.summarization_page,
            "general": self.general_page,
        }[key]
        self.settings_stack.setCurrentWidget(page)

    # -------------------------------------------------------------- settings I/O

    def _populate_language_combos(self):
        """(Re)builds the Language and Second language combos and their
        completers for the current UI locale, keeping each selection BY CODE.
        Signals are blocked for the whole rebuild: this is a display refresh,
        not a user edit, so it must not persist settings or run
        _sync_bilingual() (the VAD / same-language side effects)."""
        codes = params.sorted_language_codes(i18n.current_locale(), include_auto=False)
        names = {c: params.language_display_name(c) for c in params.LANGUAGES}
        for combo, lead in ((self.lang_combo, [("auto", names["auto"])]),
                            (self.second_lang_combo, [])):
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for code, text in lead + [(c, names[c]) for c in codes]:
                combo.addItem(text, userData=code)
            idx = combo.findData(current if current is not None else combo.itemData(0))
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            combo.blockSignals(False)
            # Completer: the translated names first, then the English names
            # that differ -- a user on a Russian UI who types "English" (or
            # reads the language's name in the docs/engine log) still finds
            # it; _on_language_completion() maps either text back to the code.
            shown = [combo.itemText(i) for i in range(combo.count())]
            english = [params.LANGUAGE_NAMES[c] for c in codes]
            extra = [e for e in english if e not in shown]
            self._lang_completer_models[combo].setStringList(shown + extra)

    def _on_language_completion(self, combo, text):
        """A completer popup entry was chosen. Translated names are real
        combo items (the combo selects them itself); an English-name entry
        isn't, so map it to its code here."""
        needle = text.strip().casefold()
        for code, english in params.LANGUAGE_NAMES.items():
            if code == "auto" or english.casefold() != needle:
                continue
            idx = combo.findData(code)
            if idx >= 0 and combo.currentIndex() != idx:
                combo.setCurrentIndex(idx)
            return

    def _load_from_settings(self):
        s = self.settings
        self._bilingual_ready = False  # no persisting from half-loaded widgets, see _on_param_change
        # These three are shown by _set_device below.
        engine = s.get("engine")
        self._engine_user = engine if engine in params.ENGINE_NAMES else "whisper"
        model = s.get("model", "medium")
        self._model_user = model if model in params.MODELS else params.MODELS[0]
        compute = s.get("compute_type", "int8_float16")
        self._compute_user = compute if compute in params.COMPUTE_TYPES else "int8"
        beam = s.get("beam_size", 5)
        self.beam_slider.set_by_value(beam if beam in params.BEAM_SIZES else 5)
        # findData(), not a hardcoded {"ru": 0, "en": 1, "auto": 2} index
        # map -- that map broke the instant the combo grew past 3 fixed
        # entries. params.LANGUAGES still contains every code an old
        # settings.json could have on disk (old installs only ever wrote
        # "ru"/"en"/"auto"), so this keeps loading them correctly; an
        # unrecognized value (hand-edited file, a future code this list
        # doesn't have yet) falls back to "auto" rather than silently
        # landing on whatever item happens to be at index 0.
        lang = s.get("language", "")
        self._language_auto = lang == ""
        if self._language_auto:
            lang = params.spoken_language_for_ui_locale(s.get("ui_language", i18n.DEFAULT_UI_LOCALE))
        lang_idx = self.lang_combo.findData(lang)
        if lang_idx < 0:
            lang_idx = self.lang_combo.findData("auto")
        self.lang_combo.setCurrentIndex(lang_idx)
        # "" or a code the list doesn't have (hand-edited file) loads as off;
        # _sync_bilingual() then puts the default pick in the idle picker.
        second = s.get("second_language", "")
        second_idx = self.second_lang_combo.findData(second) if isinstance(second, str) and second else -1
        self.second_lang_switch.setChecked(second_idx >= 0)
        if second_idx >= 0:
            self.second_lang_combo.setCurrentIndex(second_idx)
        self._translate_user = bool(s.get("translate", False))
        self._translate_blocked = False
        self.translate_switch.setEnabled(True)
        self.translate_switch.setChecked(self._translate_user)
        ui_lang_idx = self.ui_lang_combo.findData(s.get("ui_language", i18n.DEFAULT_UI_LOCALE))
        self.ui_lang_combo.setCurrentIndex(ui_lang_idx if ui_lang_idx >= 0 else 0)
        self._reload_preset_combo(select_key=s.get("prompt_preset", "none"))
        # The persisted "vad" is the user's own choice (see _persist), so
        # load it as such and let _sync_bilingual() re-apply the forcing.
        self._vad_user = bool(s.get("vad", True))
        self._vad_forced = False
        self.vad_switch.setEnabled(True)
        self.vad_switch.setChecked(self._vad_user)
        self._set_device(s.get("device", "cuda"), persist=False)
        self.speaker_id_switch.setChecked(bool(s.get("speaker_id_enabled", False)))
        self.pii_masking_switch.setChecked(bool(s.get("pii_masking_enabled", False)))
        # store._coerce() already turned a non-bool into False; `is True`
        # keeps a hand-made dict passed in by a test just as strict.
        self.offline_switch.setChecked(s.get("offline_mode", False) is True)

        self.summary_switch.setChecked(bool(s.get("generate_summary", False)))
        # A catalog key is the user's explicit pick and is kept. Anything else
        # -- "" (automatic), missing, the removed "qwen3b", a hand-edited
        # value -- means automatic: the model recommended for the scanned
        # VRAM (never combo item 0 by accident). A non-"" value of that kind
        # is rewritten as "" below so the next start loads it cleanly.
        saved_model = s.get("summary_model", "")
        if not isinstance(saved_model, str):
            saved_model = ""
        explicit = saved_model in summarize.MODEL_CATALOG
        self._summary_model_auto = not explicit
        model_key = saved_model if explicit else self.recommended_summary_model()
        self.summary_model_combo.setCurrentIndex(self.summary_model_combo.findData(model_key))
        self.summary_model_combo.setEnabled(self.summary_switch.isChecked())
        self._retired_summary_model = None if explicit else summarize.RETIRED_MODEL_KEYS.get(saved_model)
        self._update_summary_model_hint()

        self._reload_template_combo(select_key=s.get("summary_template", summarize.DEFAULT_TEMPLATE_KEY))

        self._bilingual_ready = True
        self._sync_bilingual()
        if not explicit and saved_model != "":
            self._persist()

    def _selected_model(self):
        return self.model_combo.currentData()

    def _turbo_note(self):
        #: Settings -> Recognition, under "Model" while large-v3-turbo is selected.
        return self.tr("Can't translate to English; on Hindi it can skip sentences.")

    def _set_model_texts(self):
        """Also re-reads which models are downloaded (local cache only)."""
        #: Follows a model name in the "Model" list: "tiny — rough draft · 75 MB".
        draft = self.tr("rough draft")
        #: Follows a model name in the "Model" list: "small — balanced · 484 MB"
        #: (between speed and accuracy).
        balanced = self.tr("balanced")
        notes = {
            "tiny": draft, "base": draft, "small": balanced, "medium": balanced,
            #: Follows the model name "large-v2" in the "Model" list.
            "large-v2": self.tr("previous large version"),
            #: Follows the model name "large-v3" in the "Model" list.
            "large-v3": self.tr("most accurate"),
            #: Follows the model name "large-v3-turbo" in the "Model" list. Keep it short.
            "large-v3-turbo": self.tr("fast, no translation, weak on Hindi"),
        }
        for i, model in enumerate(params.MODELS):
            mb = params.MODEL_DOWNLOAD_MB[model]
            if mb < 1000:
                #: Download size of a model, e.g. "484 MB".
                size = self.tr("{mb} MB").format(mb=mb)
            else:
                #: Download size of a model, e.g. "1.5 GB".
                size = self.tr("{gb} GB").format(
                    gb=i18n.format_decimal(mb / 1000 if mb % 1000 else mb // 1000))
            text = f"{model} — {notes[model]} · {size}"
            if params.model_cached(model):
                #: Last part of an item in the "Model" list: this model is already on this computer.
                text += " · " + self.tr("downloaded")
            if not self._model_fits(model):
                text += " · " + self._wont_fit_note(model, "int8")
            self.model_combo.setItemText(i, text)

    def _set_compute_texts(self):
        texts = (
            #: Item of the "Precision" list. Keep the value in brackets as is.
            self.tr("Economy (int8)"),
            #: Item of the "Precision" list. Keep the value in brackets as is.
            self.tr("Balanced (int8_float16)"),
            #: Item of the "Precision" list. Keep the value in brackets as is.
            self.tr("High (float16)"),
            #: Item of the "Precision" list. Keep the value in brackets as is.
            self.tr("Maximum (float32)"),
        )
        for i, (value, text) in enumerate(zip(params.COMPUTE_TYPES, texts)):
            if value not in self._cpu_unsupported() and not self._compute_fits(value):
                text += " · " + self._wont_fit_note(self._precision_model(), value)
            self.compute_combo.setItemText(i, text)

    def _wont_fit_note(self, model, compute_type):
        #: Settings -> Recognition: why a model or a precision can't be picked, e.g.
        #: "won't fit (~4.1 GB)". {gb} is the video memory it needs, or the RAM on the CPU.
        return self.tr("won't fit (~{gb} GB)").format(
            gb=i18n.format_decimal(params.estimate_memory_gb(model, compute_type, self._device(), False)))

    def _on_engine_picked(self, key):
        self._engine_user = key

    def _on_model_picked(self, *_args):
        self._model_user = self.model_combo.currentData()

    def _on_compute_picked(self, *_args):
        self._compute_user = self.compute_combo.currentData()

    def _device(self):
        return self.device_seg.currentKey() or "cpu"

    def _cpu_unsupported(self):
        return () if self._device() == "cuda" else params.CPU_UNSUPPORTED_COMPUTE

    def _precision_model(self):
        """The Whisper model that "Precision" applies to."""
        return self._selected_model() if self._run_uses_whisper() else LIVE_MODEL

    def _model_fits(self, model):
        return model == params.MODELS[0] or params.fits_memory(model, "int8", self._device(), self.system)

    def _compute_fits(self, compute_type):
        return compute_type == "int8" or params.fits_memory(
            self._precision_model(), compute_type, self._device(), self.system)

    def _sync_limits(self):
        """Greys out what this computer can't run and shows the nearest option
        that works in place of a greyed one. The user's own choice stays in
        _engine_user, _model_user and _compute_user and is back once it fits."""
        fitting = [key for key in params.ENGINE_NAMES
                   if key == "whisper" or params.fits_memory(key, "", self._device(), self.system)]
        self.engine_seg.setCurrent(self._engine_user if self._engine_user in fitting else "whisper")
        for key, name in params.ENGINE_NAMES.items():
            self.engine_seg.setKeyEnabled(key, key in fitting)
            self.engine_seg.setKeyToolTip(key, "" if key in fitting else f"{name} — {self._wont_fit_note(key, '')}")

        self._limit_combo(self.model_combo, params.MODELS, self._model_user, self._model_fits)
        self._set_model_texts()

        off = self._cpu_unsupported()
        self._limit_combo(self.compute_combo, params.COMPUTE_TYPES, self._compute_user,
                          lambda value: value not in off and self._compute_fits(value))
        self._set_compute_texts()
        for i, value in enumerate(params.COMPUTE_TYPES):
            self.compute_combo.setItemData(
                i, self.tr("Not supported on CPU.") if value in off else "", Qt.ItemDataRole.ToolTipRole)

    @staticmethod
    def _limit_combo(combo, values, wanted, allowed):
        """The first of `values` must always be allowed: it is the last resort."""
        for i, value in enumerate(values):
            combo.model().item(i).setEnabled(allowed(value))
        _select_silently(combo, next(v for v in reversed(values[:values.index(wanted) + 1]) if allowed(v)))

    def _sync_recognition(self):
        self._sync_limits()
        self._sync_engine()
        self._sync_bilingual()
        self._sync_translate()

    def _unrecognized_language(self):
        return params.unrecognized_language({
            "engine": self.engine_seg.currentKey(),
            "language": self.lang_combo.currentData(),
            "second_language": self._effective_second_language(),
        })

    def _run_uses_whisper(self):
        """Also true for GigaAM or Parakeet with a language they don't
        recognize, so the Whisper settings of that run can be changed."""
        return self.engine_seg.currentKey() == "whisper" or self._unrecognized_language() is not None

    def whisper_fallback_note(self):
        """Why the next run uses Whisper and not the chosen engine, or ""."""
        code = self._unrecognized_language()
        if code is None:
            return ""
        #: Shown before a run, on the Task tab and in Settings. {engine} is GigaAM
        #: or Parakeet, {language} a name from the "Languages" context.
        return self.tr("{engine} doesn't recognize {language}, so this run uses Whisper.").format(
            engine=params.ENGINE_NAMES[self.engine_seg.currentKey()],
            language=params.language_display_name(code))

    def _engine_caption(self):
        if self.engine_seg.currentKey() == "whisper":
            return self.tr("About 100 languages.")
        #: Under the choice of recognition model in Settings -> Recognition.
        gigaam = self.tr("Russian and English. No terms glossary or translation.")
        parakeet = self.tr(
            "25 European languages; no Chinese, Hindi or Arabic. No terms glossary or translation.")
        text = gigaam if self.engine_seg.currentKey() == "gigaam-v4" else parakeet
        return text + "\n" + (self.whisper_fallback_note() or self._whisper_and_live_note())

    def _whisper_and_live_note(self):
        #: Shown while GigaAM or Parakeet is selected; {engine} is its name.
        #: "Language" and "Precision" are the names of two settings on the
        #: same page; "Live mode" is the live microphone transcription.
        return self.tr(
            "With {engine}, Language and Precision affect only Live mode. If {engine} doesn't recognize "
            "the chosen language, Whisper is used instead.").format(
            engine=params.ENGINE_NAMES[self.engine_seg.currentKey()])

    def _sync_engine(self):
        """Turns off the controls GigaAM and Parakeet don't use. Their values
        stay, so they are back with Whisper. Language and Precision stay on:
        Live mode uses them, and Language can switch the run to Whisper. The
        second language, VAD and translation switches are handled in
        _sync_bilingual/_sync_translate."""
        blocked = not self._run_uses_whisper()
        engine = params.ENGINE_NAMES[self.engine_seg.currentKey()]

        def tip(text):
            return wrap_tooltip(text.format(engine=engine)) if blocked else ""

        #: Tooltip of a turned-off setting. {engine} is GigaAM or Parakeet.
        unused = tip(self.tr("{engine} doesn't use this setting."))
        self.model_combo.setEnabled(not blocked)
        # The closed box can cut its text short.
        self.model_combo.setToolTip(unused or self.model_combo.currentText())
        turbo = not blocked and self._selected_model() == params.TURBO_MODEL
        self.model_row._sub_label.setText(self._turbo_note() if turbo else "")
        self.model_row._sub_label.setVisible(turbo)
        self.model_combo.setAccessibleDescription(self.model_row._sub_label.text())
        self.beam_slider.set_blocked(unused)
        note = tip(self._whisper_and_live_note())
        self.compute_combo.setToolTip(note)
        self.lang_combo.setToolTip(note)
        self.preset_combo.setEnabled(not blocked)
        self.preset_combo.setToolTip(tip(self.tr("{engine} doesn't use the glossary. Summaries still do.")))
        self.engine_row._sub_label.setText(self._engine_caption())
        self.engine_seg.setAccessibleDescription(self._engine_caption())

    def collect(self):
        return {
            "engine": self.engine_seg.currentKey(),
            "model": self._selected_model(),
            "compute_type": self.compute_combo.currentData(),
            "beam_size": self.beam_slider.display_values[self.beam_slider.index()],
            "language": self.lang_combo.currentData() or "auto",
            "second_language": self._effective_second_language(),
            "translate": (self._run_uses_whisper() and self._selected_model() != params.TURBO_MODEL
                          and self.translate_switch.isChecked()),
            "prompt_preset": self.preset_combo.currentData() or "none",
            "device": self.device_seg.currentKey() or "cpu",
            "vad": (not self._run_uses_whisper() or bool(self._effective_second_language())
                    or self.vad_switch.isChecked()),
            "speaker_id_enabled": self.speaker_id_switch.isChecked(),
            "pii_masking_enabled": self.pii_masking_switch.isChecked(),
            "generate_summary": self.summary_switch.isChecked(),
            "summary_model": self.summary_model_combo.currentData() or summarize.DEFAULT_MODEL_KEY,
            "summary_template": self.summary_template_combo.currentData() or summarize.DEFAULT_TEMPLATE_KEY,
            "offline_mode": self.offline_switch.isChecked(),
        }

    def offline_mode(self):
        """Settings -> General -> Offline mode, as it is RIGHT NOW. TaskTab
        reads this (not a queued run's settings snapshot) when it starts an
        engine child or a summary, so switching it on applies at once, also
        to files already waiting in the queue."""
        return self.offline_switch.isChecked()

    def _effective_second_language(self):
        """Second-language code, or "" when the switch is off / Language is
        Auto / same as the primary language (the engine rejects all three)."""
        primary = self.lang_combo.currentData() or "auto"
        second = self.second_lang_combo.currentData() or ""
        if not self.second_lang_switch.isChecked() or primary == "auto" or second == primary:
            return ""
        return second

    def _default_second_language(self, primary):
        """What the picker shows when the switch goes on: the session's last
        pick, else English (Russian when the primary is English)."""
        remembered = self._second_lang_memory
        if remembered and remembered != primary and self.second_lang_combo.findData(remembered) >= 0:
            return remembered
        return "ru" if primary == "en" else "en"

    def _select_second_language(self, code):
        self.second_lang_combo.blockSignals(True)
        self.second_lang_combo.setCurrentIndex(self.second_lang_combo.findData(code))
        self.second_lang_combo.blockSignals(False)

    def _on_second_lang_toggled(self, checked):
        if checked:
            self._select_second_language(
                self._default_second_language(self.lang_combo.currentData() or "auto"))
        else:
            self._second_lang_memory = self.second_lang_combo.currentData() or None
        self._on_param_change()

    def _on_vad_toggled(self, checked):
        if not self._vad_forced:
            self._vad_user = bool(checked)
        self._on_param_change()

    def _on_translate_toggled(self, checked):
        if not self._translate_blocked:
            self._translate_user = bool(checked)
        self._on_param_change()

    def _sync_translate(self):
        """Turns the translation switch off and disables it while Turbo,
        GigaAM or Parakeet is selected; then restores the user's choice."""
        whisper = self._run_uses_whisper()
        blocked = not whisper or self._selected_model() == params.TURBO_MODEL
        if blocked != self._translate_blocked:
            self._translate_blocked = blocked
            self.translate_switch.blockSignals(True)
            self.translate_switch.setChecked(False if blocked else self._translate_user)
            self.translate_switch.blockSignals(False)
            self.translate_switch.setEnabled(not blocked)
        if not whisper:
            #: Tooltip. "Engine" is the name of the choice above.
            tip = self.tr("{engine} can't translate. Set Engine to Whisper.").format(
                engine=params.ENGINE_NAMES[self.engine_seg.currentKey()])
        else:
            tip = self.tr("The large-v3-turbo model can't translate. Pick another model, for example large-v3.")
        self.translate_switch.setToolTip(wrap_tooltip(tip) if blocked else "")

    def _sync_bilingual(self):
        """Keeps the Second language switch/picker and the VAD switch
        consistent with Language: both disabled on Auto (the switch keeps its
        state), same-as-primary turns the switch off and forgets that pick,
        and VAD forced on (user's own choice remembered) while bilingual.
        GigaAM and Parakeet disable all three and also force VAD on."""
        if not self._bilingual_ready:
            return
        whisper = self._run_uses_whisper()
        primary = self.lang_combo.currentData() or "auto"
        auto = primary == "auto"
        if not auto and (self.second_lang_combo.currentData() or "") == primary:
            self._second_lang_memory = None
            self.second_lang_switch.setChecked(False)
        if not self.second_lang_switch.isChecked():
            # The idle picker previews what switching on will select.
            self._select_second_language(self._default_second_language(primary))
        self.second_lang_switch.setEnabled(whisper and not auto)
        self.second_lang_combo.setEnabled(whisper and not auto and self.second_lang_switch.isChecked())
        forced = not whisper or bool(self._effective_second_language())
        if forced != self._vad_forced:
            self._vad_forced = forced
            self.vad_switch.blockSignals(True)
            self.vad_switch.setChecked(True if forced else self._vad_user)
            self.vad_switch.blockSignals(False)
            self.vad_switch.setEnabled(not forced)
        self._apply_bilingual_tooltips()

    def _apply_bilingual_tooltips(self):
        if not self._run_uses_whisper():
            engine = params.ENGINE_NAMES[self.engine_seg.currentKey()]
            tip = wrap_tooltip(self.tr("{engine} doesn't use this setting.").format(engine=engine))
            self.second_lang_switch.setToolTip(tip)
            self.second_lang_combo.setToolTip(tip)
            #: Tooltip of the VAD filter switch. {engine} is GigaAM or Parakeet.
            self.vad_switch.setToolTip(wrap_tooltip(self.tr("Always on with {engine}.").format(engine=engine)))
            return
        auto = (self.lang_combo.currentData() or "auto") == "auto"
        tip = wrap_tooltip(
            self.tr("Pick a specific Language first: two languages can't be combined with Auto-detect.")
            if auto else
            self.tr("A second language spoken in the recording. VAD filter stays on."))
        self.second_lang_switch.setToolTip(tip)
        self.second_lang_combo.setToolTip(tip)
        self.vad_switch.setToolTip(
            wrap_tooltip(self.tr("Always on while a second language is set.")) if self._vad_forced else "")

    def _persist(self):
        # Read-modify-write against the file rather than the long-lived
        # self.settings cache -- mirrors TaskTab._persist(). TaskTab and
        # SettingsTab are independent components each free to save at any
        # time, and each only ever *sets* the keys it owns here (everything
        # except output_dir/speaker_mode/speakers, which are TaskTab's), so
        # writing self.settings back verbatim would
        # silently clobber whatever another component saved last with this
        # tab's stale in-memory copy of those fields. self.settings is
        # refreshed to the merged result afterwards so this tab's own reads
        # (system, ...) stay accurate and pick up the other components'
        # latest fields too.
        s = store.load_settings()
        s.update(self.collect())
        s["vad"] = self._vad_user  # the user's own VAD choice, not the forced-on value
        s["translate"] = self._translate_user  # likewise, not the value Turbo forces off
        # Likewise, not what _sync_limits shows in place of a greyed option.
        s["engine"] = self._engine_user
        s["model"] = self._model_user
        s["compute_type"] = self._compute_user
        # collect() reports the model a run uses; on disk, automatic stays ""
        # so it keeps following the hardware (see store.DEFAULT_SETTINGS).
        if self._summary_model_auto:
            s["summary_model"] = ""
        if self._language_auto:
            s["language"] = ""
        s["system"] = self.system
        s["first_run_done"] = self.settings.get("first_run_done", False)
        s["theme"] = self.settings.get("theme", "dark")
        s["ui_language"] = self.settings.get("ui_language", i18n.DEFAULT_UI_LOCALE)
        store.save_settings(s)
        self.settings = s

    def _on_param_change(self, *_args):
        if not self._bilingual_ready:
            return  # still inside _load_from_settings(): widgets are half-populated, don't persist that
        self._sync_recognition()
        self._persist()
        self.paramsChanged.emit()

    def _on_summary_model_picked(self, *_args):
        # A real user choice: not _load_from_settings(), not the automatic
        # re-selection after a system scan.
        if not self._bilingual_ready or self._applying_auto_summary_model:
            return
        self._retired_summary_model = None
        if self._summary_model_auto:
            self._summary_model_auto = False
            self._update_summary_model_hint()
            # `activated` on the item already shown changes no index, so
            # _on_param_change won't run -- persist the explicit pick here.
            self._persist()

    def _on_language_picked(self, *_args):
        """A real pick in the Language combo ends automatic mode for good.
        Not a pick: _load_from_settings() (not ready yet), the combo rebuild
        on a UI switch (signals blocked), the automatic follow itself."""
        if not self._bilingual_ready or self._applying_auto_language or not self._language_auto:
            return
        self._language_auto = False
        # `activated` on the item already shown changes no index, so
        # _on_param_change won't run -- persist the explicit pick here.
        self._persist()

    def _apply_auto_language(self):
        """While automatic, moves the Language combo to the UI language's
        match. Its currentIndexChanged persists ("" stays on disk) and emits
        paramsChanged as usual."""
        if not self._language_auto:
            return
        code = params.spoken_language_for_ui_locale(self.settings.get("ui_language", i18n.DEFAULT_UI_LOCALE))
        idx = self.lang_combo.findData(code)
        if idx >= 0 and idx != self.lang_combo.currentIndex():
            self._applying_auto_language = True
            try:
                self.lang_combo.setCurrentIndex(idx)
            finally:
                self._applying_auto_language = False

    def recommended_summary_model(self):
        """summarize.recommended_model_key() for the last system scan's VRAM
        (the small fallback while there is no scan or no CUDA GPU)."""
        return summarize.recommended_model_key((self.system or {}).get("vram_gb"))

    def summary_model_is_auto(self):
        return self._summary_model_auto

    def _apply_auto_summary_model(self):
        """While automatic, moves the combo to the current recommendation
        (e.g. after a rescan found a different GPU) without counting as a
        user pick. Its currentIndexChanged persists/emits as usual."""
        if self._summary_model_auto:
            idx = self.summary_model_combo.findData(self.recommended_summary_model())
            if idx >= 0 and idx != self.summary_model_combo.currentIndex():
                self._applying_auto_summary_model = True
                try:
                    self.summary_model_combo.setCurrentIndex(idx)
                finally:
                    self._applying_auto_summary_model = False
        self._update_summary_model_hint()

    def _update_summary_model_hint(self):
        if self._summary_model_auto:
            text = self.tr("Picked automatically for this PC")
        else:
            # Catalog labels are untranslated data (see _build_help_text).
            label = summarize.MODEL_CATALOG[self.recommended_summary_model()].label
            text = self.tr("Recommended for this PC: {model}").format(model=label)
        self.summary_model_row._sub_label.setText(text)

    def summary_model_pending_download(self):
        """(label, approx GB) when the summary model a run would use is not
        in the local Hugging Face cache yet, else None. Local cache lookup
        only (summarize.is_model_cached), never the network. TaskTab turns it
        into an info note in its warning banner."""
        spec = summarize.MODEL_CATALOG.get(self.summary_model_combo.currentData())
        if spec is None or summarize.is_model_cached(spec):
            return None
        return spec.label, spec.approx_download_gb

    def summary_model_migration(self):
        """(removed model name, label of the model now used) when this
        session's settings named a summary model that has since been removed
        from the catalog and the user hasn't picked another one yet; else
        None. TaskTab turns it into an info note in its warning banner."""
        if not self._retired_summary_model:
            return None
        current = summarize.MODEL_CATALOG[summarize.resolve_model_key(self.summary_model_combo.currentData())]
        return self._retired_summary_model, current.label

    def _update_summary_model_tooltip(self, *_args):
        """Mirrors the currently selected item's own ToolTipRole text onto
        the combo box widget itself, so hovering the *closed* box (its
        label may be elided -- see summary_model_combo's minimumContentsLength
        cap above) still surfaces the full description, not just while the
        dropdown list itself is open."""
        idx = self.summary_model_combo.currentIndex()
        tip = self.summary_model_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole) if idx >= 0 else ""
        self.summary_model_combo.setToolTip(tip or "")

    def _update_summary_template_tooltip(self, *_args):
        """Same reasoning as _update_summary_model_tooltip above -- reads
        the item's own ToolTipRole (the full, un-elided label,
        set by _reload_template_combo()), not combo.currentText() --
        currentText() now returns the possibly hand-elided *display* string
        (see _elide_combo_item_text()), which would otherwise just mirror
        the truncated text back as its own tooltip."""
        idx = self.summary_template_combo.currentIndex()
        tip = self.summary_template_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole) if idx >= 0 else ""
        self.summary_template_combo.setToolTip(tip or "")

    def _set_device(self, device, persist=True):
        self.device_seg.setCurrent(device)
        self._sync_recognition()
        if persist:
            self._persist()
        self.paramsChanged.emit()

    def _on_summary_toggle(self, checked):
        self.summary_model_combo.setEnabled(checked)
        self._on_param_change()

    def _reload_preset_combo(self, select_key=None):
        """(Re)populates preset_combo from glossaries.list_glossaries() plus
        a trailing "None" item (userData "none") -- same
        repopulate-without-triggering-_on_param_change pattern as
        _reload_template_combo, kept as a separate method because
        terminology presets and summary templates are unrelated lists with
        unrelated fallback keys."""
        combo = self.preset_combo
        current = select_key if select_key is not None else (combo.currentData() or "none")
        combo.blockSignals(True)
        combo.clear()
        for info in glossaries.list_glossaries():
            combo.addItem(info.name, userData=info.id)
        combo.addItem(self.tr("None"), userData="none")
        idx = combo.findData(current)
        combo.setCurrentIndex(idx if idx >= 0 else combo.count() - 1)
        combo.blockSignals(False)

    def _reload_glossary_list(self, select_id=None):
        lst = self.glossary_list
        current = select_id if select_id is not None else self._current_glossary_id()
        lst.blockSignals(True)
        lst.clear()
        for info in glossaries.list_glossaries():
            item = QListWidgetItem(info.name)
            item.setData(Qt.ItemDataRole.UserRole, info.id)
            lst.addItem(item)
        lst.blockSignals(False)
        row_to_select = -1
        if current:
            for i in range(lst.count()):
                if lst.item(i).data(Qt.ItemDataRole.UserRole) == current:
                    row_to_select = i
                    break
        lst.setCurrentRow(row_to_select)
        self._update_glossary_buttons_enabled()

    def _current_glossary_id(self):
        item = self.glossary_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_glossary_buttons_enabled(self):
        enabled = self._current_glossary_id() is not None
        self.edit_glossary_btn.setEnabled(enabled)
        self.delete_glossary_btn.setEnabled(enabled)

    def _on_glossary_selection_changed(self, _row):
        self._update_glossary_buttons_enabled()

    def _on_new_glossary_clicked(self):
        dialog = GlossaryEditDialog(None, "", "", self.dark, parent=self)
        if dialog.exec():
            self._reload_preset_combo(select_key=dialog.saved_info.id)
            self._reload_glossary_list(select_id=dialog.saved_info.id)
            self._on_param_change()

    def _on_edit_glossary_clicked(self):
        preset_id = self._current_glossary_id()
        if not preset_id:
            return
        current_item = self.glossary_list.currentItem()
        current_text = glossaries.get_glossary_text(preset_id) or ""
        dialog = GlossaryEditDialog(preset_id, current_item.text(), current_text, self.dark, parent=self)
        if dialog.exec():
            self._reload_preset_combo(select_key=self.preset_combo.currentData())
            self._reload_glossary_list(select_id=dialog.saved_info.id)
            self._on_param_change()

    def _on_delete_glossary_clicked(self):
        preset_id = self._current_glossary_id()
        if not preset_id:
            return
        name = self.glossary_list.currentItem().text()
        reply = QMessageBox.question(
            self, self.tr("Delete terminology preset"),
            self.tr('Delete "{name}"? This can\'t be undone.').format(name=name),
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        was_current = self.preset_combo.currentData() == preset_id
        glossaries.delete_glossary(preset_id)
        self._reload_glossary_list()
        self._reload_preset_combo(select_key="none" if was_current else None)
        self._on_param_change()

    # ---------------------------------------------------------- voice profiles (B2)

    def _reload_profiles_list(self, select_id=None):
        """Same reload/reselect pattern as _reload_glossary_list() above --
        called on initial build and after Rename/Delete, so the list
        always reflects what's actually on disk in
        speaker_profiles.SPEAKER_PROFILES_DIR."""
        lst = self.profiles_list
        current = select_id if select_id is not None else self._current_profile_id()
        lst.blockSignals(True)
        lst.clear()
        for info in speaker_profiles.list_profiles():
            created_date = info.created.split("T")[0] if info.created else "?"
            # Display-time bidi stripping of the user-chosen profile name.
            item = QListWidgetItem(self.tr("{name}  ·  saved {date}").format(
                name=strip_bidi_controls(info.name), date=created_date))
            item.setData(Qt.ItemDataRole.UserRole, info.id)
            lst.addItem(item)
        lst.blockSignals(False)
        row_to_select = -1
        if current:
            for i in range(lst.count()):
                if lst.item(i).data(Qt.ItemDataRole.UserRole) == current:
                    row_to_select = i
                    break
        lst.setCurrentRow(row_to_select)
        self._update_profile_buttons_enabled()

    def _current_profile_id(self):
        item = self.profiles_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_profile_buttons_enabled(self):
        enabled = self._current_profile_id() is not None
        self.rename_profile_btn.setEnabled(enabled)
        self.delete_profile_btn.setEnabled(enabled)

    def _on_profile_selection_changed(self, _row):
        self._update_profile_buttons_enabled()

    def _on_rename_profile_clicked(self):
        profile_id = self._current_profile_id()
        if not profile_id:
            return
        current = next((p for p in speaker_profiles.list_profiles() if p.id == profile_id), None)
        if current is None:
            self._reload_profiles_list()
            return
        new_name, ok = QInputDialog.getText(self, self.tr("Rename voice profile"), self.tr("Name"), text=current.name)
        if not ok:
            return
        try:
            renamed = speaker_profiles.rename_profile(profile_id, new_name)
        except speaker_profiles.SpeakerProfileError as e:
            QMessageBox.warning(self, self.tr("Couldn't rename profile"), str(e))
            return
        self._reload_profiles_list(select_id=renamed.id)

    def _on_delete_profile_clicked(self):
        profile_id = self._current_profile_id()
        if not profile_id:
            return
        item = self.profiles_list.currentItem()
        name = item.text().split("  ·  ")[0] if item else profile_id
        reply = QMessageBox.question(
            self, self.tr("Delete voice profile"),
            self.tr(
                'Delete the saved voice profile "{name}"? This can\'t be undone -- the app will no '
                'longer suggest this name for that voice in future recordings.').format(name=name),
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        # Also strips this voice from the _speakers.json sidecar(s) the
        # profile was saved from (2026-11-05). The returned list of sidecars
        # that could not be cleaned (locked/unreadable) is not shown yet --
        # that needs a new translated message (open item).
        speaker_profiles.delete_profile(profile_id)
        self._reload_profiles_list()

    # ---------------------------------------------------------- custom PII patterns (C2)

    def _reload_pii_patterns_list(self, select_id=None):
        """Same reload/reselect pattern as _reload_glossary_list() above --
        rebuilds pii_patterns_list from pii_patterns.list_patterns() and
        restores the previous selection (or `select_id`) by id if it still
        exists."""
        lst = self.pii_patterns_list
        current = select_id if select_id is not None else self._current_pii_pattern_id()
        lst.blockSignals(True)
        lst.clear()
        for info in pii_patterns.list_patterns():
            item = QListWidgetItem(info.label)
            item.setData(Qt.ItemDataRole.UserRole, info.id)
            lst.addItem(item)
        lst.blockSignals(False)
        row_to_select = -1
        if current:
            for i in range(lst.count()):
                if lst.item(i).data(Qt.ItemDataRole.UserRole) == current:
                    row_to_select = i
                    break
        lst.setCurrentRow(row_to_select)
        self._update_pii_pattern_buttons_enabled()

    def _current_pii_pattern_id(self):
        item = self.pii_patterns_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_pii_pattern_buttons_enabled(self):
        enabled = self._current_pii_pattern_id() is not None
        self.edit_pii_pattern_btn.setEnabled(enabled)
        self.delete_pii_pattern_btn.setEnabled(enabled)

    def _on_pii_pattern_selection_changed(self, _row):
        self._update_pii_pattern_buttons_enabled()

    def _on_new_pii_pattern_clicked(self):
        dialog = PIIPatternEditDialog(None, "", "", self.dark, parent=self)
        if dialog.exec():
            self._reload_pii_patterns_list(select_id=dialog.saved_info.id)

    def _on_edit_pii_pattern_clicked(self):
        pattern_id = self._current_pii_pattern_id()
        if not pattern_id:
            return
        current_item = self.pii_patterns_list.currentItem()
        current = next((p for p in pii_patterns.list_patterns() if p.id == pattern_id), None)
        current_pattern = current.pattern if current else ""
        dialog = PIIPatternEditDialog(pattern_id, current_item.text(), current_pattern, self.dark, parent=self)
        if dialog.exec():
            self._reload_pii_patterns_list(select_id=dialog.saved_info.id)

    def _on_delete_pii_pattern_clicked(self):
        pattern_id = self._current_pii_pattern_id()
        if not pattern_id:
            return
        name = self.pii_patterns_list.currentItem().text()
        reply = QMessageBox.question(
            self, self.tr("Delete PII pattern"),
            self.tr('Delete "{name}"? This can\'t be undone.').format(name=name),
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        pii_patterns.delete_pattern(pattern_id)
        self._reload_pii_patterns_list()

    def _reload_template_combo(self, select_key=None):
        """(Re)populates summary_template_combo from summarize.list_templates()
        -- called on initial build, after settings load, and after a new
        template is added, so the combo always reflects what's actually on
        disk (builtin + %APPDATA%\\Scribby\\summary_templates\\) instead of
        drifting from it. blockSignals so a repopulate never fires
        _on_param_change on its own -- only an actual user selection should."""
        combo = self.summary_template_combo
        current = select_key if select_key is not None else combo.currentData()
        combo.blockSignals(True)
        combo.clear()
        for info in summarize.list_templates():
            # info.label is derived from a user-chosen filename for
            # non-builtin templates ("Add template...", see
            # summarize.add_user_template()/_prettify_template_name()) --
            # unlike this app's other combo sources (MODEL_CATALOG's
            # hardcoded labels, glossaries/pii_patterns' own already-plain
            # QListWidget rendering), this is the one combo-item label in
            # this file whose text a user actually controls end to end. Two
            # defensive passes before it reaches any widget, matching this
            # codebase's existing discipline elsewhere (the
            # strip_bidi_controls() scope decision applied to
            # transcript export/display, and wrap_tooltip()'s own
            # html.escape() below): strip_bidi_controls()
            # so a filename crafted with Trojan-Source-class bidi-override
            # characters can't spoof the displayed label/tooltip text, and
            # routing the tooltip (but not the plain combo-item label, which
            # QComboBox never interprets as rich text) through wrap_tooltip()
            # so a filename containing "<...>"-shaped text can't be
            # misinterpreted by QToolTip's own rich-text auto-detection --
            # see wrap_tooltip()'s escape() call. Impact was already bounded
            # to a cosmetic display glitch even unfixed (tooltips aren't
            # clickable, so this was never an <a href> navigation risk the
            # way the 2026-09-05 QLabel finding was) -- fixed anyway for
            # consistency with this codebase's established handling of any
            # user-controlled text that reaches a rendering surface.
            label = strip_bidi_controls(info.label)
            combo.addItem(_elide_combo_item_text(combo, label), userData=info.key)
            combo.setItemData(combo.count() - 1, wrap_tooltip(label), Qt.ItemDataRole.ToolTipRole)
        idx = combo.findData(current) if current else -1
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        combo.blockSignals(False)
        # blockSignals() above means currentIndexChanged never fires here,
        # even across a real selection change -- update the tooltip
        # explicitly so it can't go stale after a reload, the same reason
        # _load_from_settings/_on_add_template_clicked don't need their own
        # separate call.
        self._update_summary_template_tooltip()

    def _on_add_template_clicked(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self.tr("Add summary template"), dialog_dirs.start_dir(), self.tr("Markdown files (*.md)"))
        if not path:
            return
        dialog_dirs.remember(path)
        try:
            info = summarize.add_user_template(path)
        except summarize.TemplateError as e:
            QMessageBox.warning(self, self.tr("Add template"), summary_errors.summary_error_text(e))
            return
        self._reload_template_combo(select_key=info.key)
        self._on_param_change()

    def _on_export_template_clicked(self):
        key = self.summary_template_combo.currentData()
        if not key:
            return
        try:
            content = summarize.read_template_file(key)
        except summarize.TemplateError as e:
            QMessageBox.warning(self, self.tr("Export template"), summary_errors.summary_error_text(e))
            return
        # The suggested name is the user-chosen template file name: bidi
        # controls stripped, like the template list itself shows it.
        path, _ = QFileDialog.getSaveFileName(
            self, self.tr("Export summary template"),
            str(Path(dialog_dirs.start_dir()) / f"{strip_bidi_controls(key)}.md"),
            self.tr("Markdown files (*.md)"))
        if not path:
            return
        dialog_dirs.remember(path)
        if not path.lower().endswith(".md"):
            path += ".md"
        try:
            Path(path).write_text(content, encoding="utf-8")
        except OSError as e:
            # Strip the VALUES only: a translation's own isolates around the
            # placeholders must survive (see summary_errors' docstring).
            QMessageBox.warning(self, self.tr("Export template"), self.tr("Couldn't save '{path}': {error}").format(
                path=strip_bidi_controls(path), error=strip_bidi_controls(str(e))))

    def _on_ui_language_change(self, _index):
        locale = self.ui_lang_combo.currentData() or i18n.DEFAULT_UI_LOCALE
        self.settings["ui_language"] = locale
        self._apply_auto_language()
        self._persist()
        self.uiLanguageChanged.emit(locale)

    def _on_theme_toggle(self, dark):
        self.settings["theme"] = "dark" if dark else "light"
        self._persist()
        self.themeToggled.emit(dark)

    def apply_recommended(self):
        if not self.system:
            return
        rec = params.recommend_settings(self.system)
        # Shown by _set_device below.
        self._engine_user = "whisper"
        self._model_user = rec["model"]
        self._compute_user = rec["compute_type"]
        beam = rec["beam_size"]
        self.beam_slider.set_by_value(beam if beam in params.BEAM_SIZES else params.BEAM_SIZES[0])
        self._set_device(rec["device"])
        self._persist()
        self.paramsChanged.emit()

    # -------------------------------------------------------------- system scan

    def start_system_scan(self, first_run=False):
        gpu_lbl, gpu_val = self.sys_rows["gpu"]
        gpu_val.setText(self.tr("Scanning (first run, ~10s)…") if first_run else self.tr("Scanning…"))
        self.hdr_system.link.setEnabled(False)
        worker = SystemScanWorker()
        worker.done.connect(lambda result: self._on_scan_done(result, first_run, worker))
        # Released on its own QThread.finished, not in _on_scan_done: done
        # is emitted from inside run(), so the thread is still running when
        # that handler executes (dropping the last reference there destroys
        # a running QThread -- same rule as TaskTab._release_finished_thread).
        worker.finished.connect(lambda: self._release_finished_worker(worker))
        self._workers.append(worker)
        worker.start()

    def _release_finished_worker(self, worker):
        worker.wait()
        # The lambdas connected above capture `worker` itself, so the
        # connections would keep the finished QThread alive forever after
        # it leaves self._workers -- disconnecting is what actually frees it.
        worker.done.disconnect()
        worker.finished.disconnect()
        if worker in self._workers:
            self._workers.remove(worker)

    def _on_scan_done(self, result, first_run, worker):
        self.hdr_system.link.setEnabled(True)
        self.system = result
        self._render_system(result)
        self._sync_recognition()
        if first_run:
            self.apply_recommended()
        # A new scan (first run, Rescan, a GPU change) may change which
        # summary model is recommended -- followed only while automatic.
        self._apply_auto_summary_model()
        self.settings["first_run_done"] = True
        self._persist()
        self.paramsChanged.emit()

    def _render_system(self, s):
        s = s or {}
        if s.get("error"):
            # workers._run_json_script() tags the two errors it makes up itself
            # (error_kind), so they follow the UI language; anything else is
            # the scan script's own English output, shown as is.
            kind = s.get("error_kind")
            if kind == "failed_to_run":
                #: Settings -> System, the GPU row after the hardware scan could
                #: not be started. {error} is the operating system's error text.
                error = self.tr("Failed to run: {error}").format(error=s.get("error_detail", ""))
            elif kind == "empty_output":
                #: Settings -> System, the GPU row after the hardware scan ended
                #: without printing a result. Shown after "Error: ".
                error = self.tr("empty output")
            else:
                error = s['error']
            self.sys_rows["gpu"][1].setText(self.tr("Error: {error}").format(error=error))
            for key in ("ram", "cpu", "torch"):
                self.sys_rows[key][1].setText("—")
            return

        if s.get("cuda_available"):
            # The GB amount reuses the RAM row's translated "{gb} GB".
            gpu_text = f"{s.get('gpu_name', '?')} · " + self.tr("{gb} GB").format(
                gb=i18n.format_decimal(s.get('vram_gb', '?')))
        elif s.get("gpu_name"):
            gpu_text = self.tr("{gpu} · CUDA not working").format(gpu=s['gpu_name'])
        else:
            gpu_text = self.tr("No CUDA detected")
        self.sys_rows["gpu"][1].setText(gpu_text)
        self.sys_rows["ram"][1].setText(
            self.tr("{gb} GB").format(gb=i18n.format_decimal(s['ram_gb'])) if s.get("ram_gb") else "—")
        #: Settings -> System, the CPU row: the number of logical processor threads.
        self.sys_rows["cpu"][1].setText(self.tr("%n thread(s)", "", s['cpu_count']) if s.get("cpu_count") else "—")
        self.sys_rows["torch"][1].setText(s.get("torch_version") or "—")

        cuda_ok = bool(s.get("cuda_available"))
        self.device_seg.setKeyEnabled("cuda", cuda_ok)
        self.device_seg.setKeyToolTip("cuda", "" if cuda_ok else self.tr("CUDA not detected"))
        if not cuda_ok and self.device_seg.currentKey() == "cuda":
            # The saved profile came from a GPU machine, or the driver stopped
            # working: _set_device() also swaps a precision the CPU refuses,
            # or the task page would open with a critical warning.
            self._set_device("cpu", persist=False)
            self._persist()
            self.paramsChanged.emit()

    # -------------------------------------------------------------- update check

    def _update_version_text(self):
        #: Settings -> General -> Updates, first row. {version} is the
        #: installed Scribby version, digits and dots like 0.1.0.
        return self.tr("Installed version: {version}").format(version=scribby_version.__version__)

    def _update_caption_text(self):
        if self.offline_switch.isChecked():
            #: Caption under the installed version while Offline mode is on
            #: (the "Check for updates" button is disabled then).
            return self.tr("Turn off Offline mode to check for updates.")
        #: Caption under the installed version: what the check sends.
        #: GitHub is the site that hosts Scribby, keep the name as is. Must
        #: stay literally true: the request carries the IP address (as every
        #: connection does) and a fixed "Scribby" User-Agent, nothing else.
        return self.tr("Asks GitHub for the latest version number. GitHub sees your IP address "
                       "and that the request is from Scribby; no files or settings are sent.")

    def _update_result_text(self, result):
        outcome = result.outcome
        if outcome is Outcome.NEWER:
            #: Settings -> General -> Updates result. {version} is the newer
            #: version, digits and dots like 0.2.0.
            return self.tr("Version {version} is available.").format(version=result.latest)
        if outcome is Outcome.CURRENT:
            #: Settings -> General -> Updates result: nothing newer exists.
            return self.tr("You have the latest version.")
        if outcome is Outcome.NO_RELEASES:
            #: Settings -> General -> Updates result: the project has not
            #: published any release on GitHub yet.
            return self.tr("No releases have been published yet.")
        #: Settings -> General -> Updates result: no network, GitHub did not
        #: answer, or the answer could not be read.
        return self.tr("Couldn't check for updates. Try again later.")

    def _found_update_version(self):
        """The newer version the block offers to open: the last result if it
        was NEWER, else the stored one -- only through newer_seen(), so a
        hand-edited or outdated value is never shown."""
        result = self._update_result
        if result is not None and result.outcome is Outcome.NEWER and result.latest:
            return result.latest
        return update_check.newer_seen(self.settings.get("update_latest_seen", ""))

    def _load_update_state(self):
        """Start-up state of the Updates block, from settings.json only (no
        request): the switch, and a newer version an earlier check found."""
        self.update_auto_switch.setChecked(self.settings.get("update_check_auto", True) is True)
        seen = update_check.newer_seen(self.settings.get("update_latest_seen", ""))
        self._update_result = CheckResult(Outcome.NEWER, seen) if seen else None
        self._update_checking = False
        self._sync_update_controls()

    def _sync_update_controls(self, *_args):
        """Button enabled only online and with no check running; caption
        explains Offline mode; then the result line and the link."""
        offline = self.offline_switch.isChecked()
        self.update_check_button.setEnabled(not offline and self._update_worker is None)
        self.update_check_caption.setText(self._update_caption_text())
        self.update_check_button.setAccessibleDescription(
            self.update_version_label.text() + ". " + self.update_check_caption.text())
        self._render_update_state()

    def _render_update_state(self):
        if self._update_checking:
            #: Settings -> General -> Updates, while a check the user started runs.
            text = self.tr("Checking for updates…")
            found = None
        else:
            text = self._update_result_text(self._update_result) if self._update_result is not None else ""
            found = self._found_update_version()
            if (found is not None and self._update_result is not None
                    and self._update_result.outcome is Outcome.FAILED):
                # A failed check keeps an earlier finding: say which version
                # the "Open release page" link next to the failure is about.
                text += "\n" + self._update_result_text(CheckResult(Outcome.NEWER, found))
        self.update_result_label.setText(text)
        self.update_result_label.setHidden(not text)
        self.update_open_button.setHidden(found is None)
        self.update_result_row.setHidden(not text and found is None)

    def _save_update_keys(self, **values):
        """Writes only the given update-check keys: read-modify-write against
        the file (like dialog_dirs.remember()), so no other component's keys
        are clobbered; self.settings follows."""
        s = store.load_settings()
        s.update(values)
        store.save_settings(s)
        self.settings.update(values)

    def _on_update_auto_toggled(self, checked):
        self._save_update_keys(update_check_auto=bool(checked))

    def start_update_check(self, auto=False):
        """Starts one check in an UpdateCheckWorker. Returns False without
        starting anything when a check is already running, in Offline mode,
        and -- for the start-up check (`auto`) -- when the weekly switch is off
        or the check isn't due (update_check.auto_check_wanted). main() calls
        it with auto=True after the window exists; MainWindow() never does,
        so constructing a window (tests) makes no request."""
        if self._update_worker is not None or self.offline_switch.isChecked():
            return False
        if auto and not update_check.auto_check_wanted(store.load_settings(), datetime.now(timezone.utc)):
            return False
        worker = UpdateCheckWorker(auto=auto)
        # Bound methods (no lambda capturing the worker): queued to this
        # thread. Released only on its own QThread.finished.
        worker.result_ready.connect(self._on_update_result)
        worker.finished.connect(self._on_update_worker_finished)
        self._update_worker = worker
        self._workers.append(worker)
        # Any running check (the start-up one too) shows "Checking…": the
        # disabled button needs an explanation. A failed automatic check
        # then restores the previous line (_on_update_result keeps the old
        # result), so it stays silent.
        self._update_checking = True
        worker.start()
        self._sync_update_controls()
        return True

    def _on_update_result(self, result):
        worker = self._update_worker
        auto = worker.auto if worker is not None else False
        if not isinstance(result, CheckResult):
            result = CheckResult(Outcome.FAILED)
        self._update_checking = False
        values = {}
        # Every answer moves the next start-up check a week out, a failed
        # start-up check one day; a failed manual check changes nothing.
        if result.outcome is not Outcome.FAILED or auto:
            values["update_next_check"] = update_check.next_check_after(result.outcome, datetime.now(timezone.utc))
        if result.outcome is Outcome.NEWER:
            values["update_latest_seen"] = result.latest
        elif result.outcome in (Outcome.CURRENT, Outcome.NO_RELEASES):
            values["update_latest_seen"] = ""
        if values:
            self._save_update_keys(**values)
        if not (auto and result.outcome is Outcome.FAILED):  # a failed auto check shows nothing
            self._update_result = result
        self._render_update_state()
        # The result above is still stored: the request was already made
        # while Offline mode was off, and dropping it would only repeat it.
        # But Offline mode switched on meanwhile means no notice bar.
        if auto and result.outcome is Outcome.NEWER and not self.offline_switch.isChecked():
            self.updateAvailable.emit(result.latest)

    def _on_update_worker_finished(self):
        worker = self._update_worker
        if worker is None:
            return
        worker.wait()
        worker.result_ready.disconnect(self._on_update_result)
        worker.finished.disconnect(self._on_update_worker_finished)
        if worker in self._workers:
            self._workers.remove(worker)
        self._update_worker = None
        self._update_checking = False
        self._sync_update_controls()

    def open_release_page(self):
        """Opens the fixed releases page (never a URL from GitHub's reply)."""
        QDesktopServices.openUrl(QUrl(update_check.RELEASES_PAGE_URL))

    # -------------------------------------------------------------- theme

    def apply_theme(self, dark):
        self.dark = dark
        tok = th.tokens(dark)
        set_focus_ring_tokens(tok)
        # The "*" fill also reaches the plain QWidget rows inside a Card, whose
        # square corners would cover its rounded ones. ".QWidget" matches that
        # exact class only, not controls or the labels' tooltips.
        self.setStyleSheet(
            f"* {{ background-color: {tok['bg']}; color: {tok['fg']}; }}"
            "Card .QWidget { background-color: transparent; }")
        self.title_lbl.setStyleSheet(f"color: {tok['fg']};")

        self.settings_seg.apply_theme(tok)
        for header in (self.hdr_recognition, self.hdr_appearance, self.hdr_system, self.hdr_summary,
                       self.hdr_glossaries, self.hdr_speaker_id, self.hdr_pii, self.hdr_network,
                       self.hdr_updates):
            header.apply_theme(tok)
        self.beam_slider.apply_theme(tok)
        for d in self._rec_dividers + self._sys_dividers + [self._update_divider]:
            d.setStyleSheet(f"background-color: {tok['sep']}; border: none;")
        for card in (self.recognition_card, self.params_card, self.appearance_card, self.system_card,
                     self.summary_card, self.glossaries_card, self.speaker_id_card, self.pii_card,
                     self.network_card, self.updates_card):
            card.apply_theme(tok)

        for row in (self.engine_row, self.model_row, self.compute_row, self.lang_combo.parent(),
                    self.second_language_row, self.second_lang_picker_row,
                    self.translate_switch.parent(), self.preset_combo.parent(),
                    self.device_seg.parent(), self.vad_switch.parent(), self.theme_toggle.parent(),
                    self.ui_lang_combo.parent(),
                    self.summary_switch.parent(), self.summary_model_combo.parent(),
                    self.summary_template_combo.parent(), self.speaker_id_switch.parent(),
                    self.pii_masking_switch.parent(), self.offline_switch.parent(),
                    self.update_version_row, self.update_auto_row):
            row._label.setStyleSheet(f"color: {tok['fg']}; font-size: 13px; border: none; background: transparent;")
            if hasattr(row, "_sub_label"):
                row._sub_label.setStyleSheet(f"color: {tok['fg2']}; font-size: 11.5px; border: none; background: transparent;")
            if getattr(row, "_help_icon", None):
                row._help_icon.apply_theme(tok)

        for combo in (self.model_combo, self.compute_combo, self.lang_combo, self.second_lang_combo,
                      self.preset_combo, self.summary_model_combo, self.summary_template_combo, self.ui_lang_combo):
            combo.setStyleSheet(_combo_style(tok))
        self.device_seg.apply_theme(tok)
        self.engine_seg.apply_theme(tok)
        self.vad_switch.apply_theme(tok)
        self.translate_switch.apply_theme(tok)
        self.second_lang_switch.apply_theme(tok)
        self.theme_toggle.apply_theme(tok, dark)
        self.summary_switch.apply_theme(tok)
        self.speaker_id_switch.apply_theme(tok)
        self.pii_masking_switch.apply_theme(tok)
        self.offline_switch.apply_theme(tok)
        self.update_auto_switch.apply_theme(tok)
        self.update_open_button.apply_theme(tok)
        self.update_result_label.setStyleSheet(
            f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")

        for lst in (self.glossary_list, self.profiles_list, self.pii_patterns_list):
            lst.setStyleSheet(f"""
                QListWidget {{
                    background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                    border-radius: 6px; font-size: 12.5px;
                }}
                QListWidget::item {{ padding: 5px 8px; }}
                QListWidget::item:selected {{ background: {tok['btnHi']}; color: {tok['fg']}; }}
            """)
        for lbl in (self.profiles_hint_lbl, self.pii_patterns_hint_lbl):
            lbl.setStyleSheet(f"color: {tok['fg2']}; font-size: 11.5px; border: none; background: transparent;")
        for btn in (self.add_template_btn, self.export_template_btn,
                    self.new_glossary_btn, self.edit_glossary_btn, self.delete_glossary_btn,
                    self.rename_profile_btn, self.delete_profile_btn,
                    self.new_pii_pattern_btn, self.edit_pii_pattern_btn, self.delete_pii_pattern_btn,
                    self.update_check_button):
            btn.setStyleSheet(
                f"QPushButton {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']}; "
                f"border-radius: 6px; padding: 4px 10px; font-size: 12px; }}"
                f"QPushButton:hover {{ background: {tok['btnHi']}; }}"
                f"QPushButton:disabled {{ color: {tok['dis']}; }}"
            )

        for key in self.sys_rows:
            k_lbl, v_lbl = self.sys_rows[key]
            k_lbl.setStyleSheet(f"color: {tok['fg4']}; font-size: 12.5px; border: none; background: transparent;")
            v_lbl.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")

        self.reset_link.apply_theme(tok)

    # -------------------------------------------------------------- UI language

    def retranslate_ui(self):
        """Re-runs every setText(self.tr(...))/setToolTip(self.tr(...)) call
        this tab made at build time, against whatever translator is now
        installed -- see i18n.py's module docstring for why this can't
        happen automatically. Covers this module's own static chrome
        (section headers, row labels/help text, dialog-trigger buttons,
        System's dynamic value labels get re-rendered via their normal
        _render_system()/start_system_scan() calls, not here) -- it does
        NOT retranslate GlossaryEditDialog/PIIPatternEditDialog (transient,
        built fresh on every "New…"/"Edit…" click, so they already pick up
        the current locale at construction time with no separate step
        needed)."""
        self._help_texts = self._build_help_text()
        self.title_lbl.setText(self.tr("Settings"))
        for key, text in (
            ("recognition", self.tr("Recognition")), ("privacy", self.tr("Privacy")),
            ("summarization", self.tr("Summarization")), ("general", self.tr("General")),
        ):
            if key in self.settings_seg._buttons:
                self.settings_seg._buttons[key].setText(text)
        self.hdr_recognition.title.setText(self.tr("Recognition").upper())
        self.engine_row._label.setText(self.tr("Engine"))
        self._sync_limits()
        self._sync_engine()
        self.model_row._label.setText(self.tr("Model"))
        self.model_row._help_icon.setToolTip(self._help_texts["model"])
        self.compute_row._label.setText(self.tr("Precision"))
        self.compute_row._help_icon.setToolTip(self._help_texts["precision"])
        self.beam_slider.label.setText(self.tr("Beam size"))
        self.beam_slider.help_icon.setToolTip(self._help_texts["beam_size"])
        LabeledSlider.align_label_columns((self.beam_slider,))

        self.language_row._label.setText(self.tr("Language"))
        self.language_row._help_icon.setToolTip(self._help_texts["language"])
        self.second_language_row._label.setText(self.tr("Second language"))
        self.second_language_row._sub_label.setText(self.tr("The recording has speech in two languages"))
        self.second_language_row._help_icon.setToolTip(self._help_texts["second_language"])
        self.second_lang_picker_row._label.setText(self.tr("Other language"))
        self._populate_language_combos()
        self._apply_bilingual_tooltips()
        self._sync_translate()
        self.translate_row._label.setText(self.tr("Translate to English"))
        self.translate_row._sub_label.setText(self.tr("Output text in English instead of the spoken language"))
        self.translate_row._help_icon.setToolTip(self._help_texts["translate"])
        self.terms_row._label.setText(self.tr("Terms glossary"))
        self.terms_row._help_icon.setToolTip(self._help_texts["terms"])
        self.device_row._label.setText(self.tr("Device"))
        self.device_row._help_icon.setToolTip(self._help_texts["device"])
        self.device_seg.setKeyToolTip("cuda", "" if self.device_seg._buttons["cuda"].isEnabled() else self.tr("CUDA not detected"))
        self.vad_row._label.setText(self.tr("VAD filter"))
        self.vad_row._sub_label.setText(self.tr("Skip stretches without speech"))
        self.vad_row._help_icon.setToolTip(self._help_texts["vad"])
        self.reset_link.setText(self.tr("Reset to recommended"))

        self.hdr_glossaries.title.setText(self.tr("Terminology presets").upper())
        self.new_glossary_btn.setText(self.tr("New…"))
        self.edit_glossary_btn.setText(self.tr("Edit…"))
        self.delete_glossary_btn.setText(self.tr("Delete"))
        self._reload_preset_combo(select_key=self.preset_combo.currentData())

        self.hdr_speaker_id.title.setText(self.tr("Voice identification").upper())
        self.speaker_id_row._label.setText(self.tr("Recognize speakers across recordings"))
        self.speaker_id_row._sub_label.setText(self.tr("Saves a voice profile for everyone in the recording, not just you"))
        self.speaker_id_row._help_icon.setToolTip(self._help_texts["speaker_id"])
        self.profiles_hint_lbl.setText(self.tr(
            "Saved voice profiles. These identify real people. Deleting a "
            "profile also removes that voice from the _speakers.json file it "
            "was saved from (if Scribby recorded that file). Other "
            "_speakers.json files next to your transcripts keep every "
            "speaker's voice until you delete them -- turning this feature "
            "off doesn't delete them."))
        self.rename_profile_btn.setText(self.tr("Rename…"))
        self.delete_profile_btn.setText(self.tr("Delete"))
        self._reload_profiles_list()

        self.hdr_pii.title.setText(self.tr("PII masking").upper())
        self.pii_masking_row._label.setText(self.tr("Mask PII in redacted export"))
        self.pii_masking_row._sub_label.setText(self.tr("Phone/email/card/ID numbers -- built-in patterns plus your own"))
        self.pii_masking_row._help_icon.setToolTip(self._help_texts["pii_masking"])
        self.pii_patterns_hint_lbl.setText(self.tr(
            "Custom patterns (e.g. case numbers, patient IDs) applied in "
            "addition to the built-in detectors above."))
        self.new_pii_pattern_btn.setText(self.tr("New…"))
        self.edit_pii_pattern_btn.setText(self.tr("Edit…"))
        self.delete_pii_pattern_btn.setText(self.tr("Delete"))

        self.hdr_summary.title.setText(self.tr("Summarization").upper())
        self.summary_row._label.setText(self.tr("Generate summary"))
        self.summary_row._sub_label.setText(self.tr("Local LLM, runs after transcription"))
        self.summary_row._help_icon.setToolTip(self._help_texts["generate_summary"])
        self.summary_model_row._label.setText(self.tr("Summary model"))
        self.summary_model_row._help_icon.setToolTip(self._help_texts["summary_model"])
        self._update_summary_model_hint()
        self.summary_template_row._label.setText(self.tr("Summary template"))
        self.summary_template_row._help_icon.setToolTip(self._help_texts["summary_template"])
        self.add_template_btn.setText(self.tr("Add template…"))
        self.export_template_btn.setText(self.tr("Export"))

        self.hdr_appearance.title.setText(self.tr("Appearance").upper())
        self.appearance_row._label.setText(self.tr("Appearance"))
        self.ui_language_row._label.setText(self.tr("Interface language"))

        self.hdr_network.title.setText(self.tr("Network").upper())
        self.offline_row._label.setText(self.tr("Offline mode"))
        self.offline_row._sub_label.setText(self.tr("Use only downloaded models, never go online"))
        self.offline_row._help_icon.setToolTip(self._help_texts["offline_mode"])

        self.hdr_updates.title.setText(self.tr("Updates").upper())
        self.update_version_label.setText(self._update_version_text())
        self.update_check_button.setText(self.tr("Check for updates"))
        self.update_open_button.setText(self.tr("Open release page"))
        self.update_auto_row._label.setText(self.tr("Check every week"))
        self.update_auto_row._sub_label.setText(self.tr("When Scribby starts, at most once a week. Never in Offline mode."))
        self._sync_update_controls()  # caption and the result line, in the new language

        self.hdr_system.title.setText(self.tr("System").upper())
        self.hdr_system.link.setText(self.tr("Rescan"))
        self._sys_row_labels = {"gpu": self.tr("GPU"), "ram": self.tr("RAM"), "cpu": self.tr("CPU"), "torch": "torch"}
        for key, (k_lbl, _v_lbl) in self.sys_rows.items():
            k_lbl.setText(self._sys_row_labels[key])
        self._render_system(self.system)
        self._sync_accessibility()
