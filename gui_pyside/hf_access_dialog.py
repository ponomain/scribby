# coding: utf-8
"""
«Set up speaker identification»: the first-run / missing-token dialog
(release step 7; user decisions D1-D3 of 2026-11-24).

TaskTab opens it in two modes:

- gate mode: Start on a run that identifies speakers found no token, or the
  Start-time access check (D1) failed. Nothing was started. Exits:
  «Start transcription» (Accepted, only once access is verified),
  «Transcribe without speaker labels» (RESULT_NO_SPEAKERS: one run with
  Exact = 1, saved settings untouched, D3), «Try anyway» (RESULT_TRY_ANYWAY:
  only when Hugging Face could not be reached AND the model is cached),
  Close/Esc (Rejected: nothing starts).
- setup mode: from the banner action. «Done» once verified, Close otherwise.

What it may do on the network: nothing on its own. A check runs only on a
click (`Check my setup` / `Save and check`), through the `start_check`
callback TaskTab passes in (TaskTab owns the QThread, see
workers.HfAccessCheckWorker), never with Offline mode on.

Token rules (pinned by tests/test_hf_access_dialog.py): the dialog never
shows any part of a token, its length or a hash; it shows the SOURCE only
(environment variable / token file). The paste field (D2) is a password-mode
QLineEdit; its value goes to the worker only after a local plausibility check
and an explicit overwrite confirmation when a token file already exists; the
field is cleared as soon as the check starts. Links are constants
(hf_access.*_URL) opened only from their button; the copied command contains
no token.

Not a QMessageBox (its height is uncapped; see consent_dialog.py): the same
screen-capped height and scrolled content as ConsentDialog (helpers copied,
not shared, so the consent dialog's tested behaviour stays untouched), buttons
always on screen in a wrapping TrailingFlowLayout row. Owns its own tr()
strings (context HfAccessDialog).
"""
import math
import os

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QRect, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QAccessible, QAccessibleEvent, QDesktopServices, QFont, QFontDatabase, QGuiApplication, QTextCursor, QTextOption,
)
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QSizePolicy, QStyle, QTextEdit,
    QToolButton, QVBoxLayout, QWidget,
)

from qfluentwidgets import IndeterminateProgressBar, SmoothScrollDelegate

import hf_access  # project root, on sys.path via workers (BASE_DIR)
import hf_token
import theme as th
from hf_access import AccessResult, AccessState
from widgets import FocusRingButton, LinkButton, SectionHeader, TrailingFlowLayout
from workers import BASE_DIR

# Licence names the «About the models» text states; tests compare them with
# NOTICE.md's model table (the source of truth).
PYANNOTE_LICENCE = "CC-BY-4.0"
WHISPER_LICENCE = "MIT"
SUMMARY_LICENCE = "Apache-2.0"

_FAILURE_STATES = (AccessState.INVALID_TOKEN, AccessState.NEEDS_ACCEPT,
                   AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN)

# Failed checks that say nothing certain about the steps: they keep the
# previous step labels (6.2) and, with the model cached, offer «Try anyway».
# FORBIDDEN is here too: a 403 may come from a proxy, not from the token.
_INCONCLUSIVE_STATES = (AccessState.UNREACHABLE, AccessState.OTHER_HTTP, AccessState.FORBIDDEN)

# Step states (6.2 of the design): "done", "todo", "unknown".
_STEP_TABLE = {
    AccessState.NO_TOKEN: ("unknown", "unknown", "unknown", "todo"),
    AccessState.TOKEN_UNCHECKED: ("unknown", "unknown", "unknown", "done"),
    AccessState.INVALID_TOKEN: ("unknown", "unknown", "todo", "todo"),
    AccessState.NEEDS_ACCEPT: ("done", "todo", "done", "done"),
    AccessState.VERIFIED: ("done", "done", "done", "done"),
}


def default_login_command():
    """`& '<project>\\venv312\\Scripts\\hf.exe' auth login` (PowerShell),
    built from the project's own folder; None if that hf.exe is missing.
    Contains no token, by construction.

    Single quotes on purpose (security review 2026-11-25): the user pastes
    this into PowerShell, and inside DOUBLE quotes PowerShell expands `$`
    and `$(...)` -- a folder name such as `Scribby$(...)` (legal on
    Windows) would run as a command. In a single-quoted string nothing is
    expanded; the only special character is `'` itself, doubled here."""
    exe = os.path.join(BASE_DIR, "venv312", "Scripts", "hf.exe")
    if not os.path.isfile(exe):
        return None
    return "& '" + exe.replace("'", "''") + "' auth login"


class _FitTextView(QTextEdit):
    """Read-only, wrapping text whose height follows its content through
    heightForWidth() (no fixed pixel height, no inner scroll bar)."""

    def __init__(self, focusable=True, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)
        if not focusable:
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        # Vertical Preferred, not Fixed: for a Fixed policy QWidgetItem caps
        # the height at sizeHint(), which is computed from the widget's
        # previous (stale) width and clipped the last lines of the status
        # block in every locale. The box layouts give the hfw height anyway.
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.document().contentsChanged.connect(self.updateGeometry)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        doc = self.document().clone()
        frame = 2 * self.frameWidth() + 2  # + the 1 px focus border either side
        doc.setTextWidth(max(1, width - frame))
        height = int(math.ceil(doc.size().height())) + frame
        doc.deleteLater()
        return height

    def sizeHint(self):
        w = max(self.width(), 200)
        return QSize(super().sizeHint().width(), self.heightForWidth(w))

    def minimumSizeHint(self):
        return QSize(40, self.heightForWidth(max(self.width(), 200)))


class HfAccessDialog(QDialog):
    WIDTH = 540
    MARGIN_H = 20
    MARGIN_TOP = 14
    MARGIN_BOTTOM = 12
    SPACING = 10
    ICON_SIZE = 32
    SCROLLBAR_INSET = 14
    MIN_SCROLL_HEIGHT = 60
    FRAME_ESTIMATE = 36
    FRAME_SIDES = 16
    SCREEN_AIR = 6

    RESULT_NO_SPEAKERS = 2
    RESULT_TRY_ANYWAY = 3

    def __init__(self, dark, *, gate=False, offline=False, initial=None, cached=False,
                 live_hours=None, start_check=None, cancel_check=None, login_command=None,
                 parent=None):
        super().__init__(parent)
        self.setModal(True)
        self._gate = bool(gate)
        self._offline = bool(offline)
        self._cached = bool(cached)
        self._live_hours = live_hours
        self._start_check = start_check
        self._cancel_check = cancel_check
        self._login_command = login_command if login_command is not None else default_login_command()
        self._tok = th.tokens(dark)
        self._frame_extra = None
        self._finished = False
        self._checked_now = False       # the current result came from this dialog's own check
        self._last_check_was_paste = False
        self._paste_rejected = False    # the pasted text isn't plausible (local, nothing sent)
        self._replace_confirmed = False
        if initial is None:
            initial = hf_access.local_state(False, False)
        self._result = initial
        self._checking = False
        # The inconclusive states keep the previous labels (6.2); opened in one
        # of them (a failed Start-time check), the previous state was "a token
        # was found locally", not "no token".
        if initial.state in _INCONCLUSIVE_STATES:
            self._steps = _STEP_TABLE[AccessState.TOKEN_UNCHECKED]
        else:
            self._steps = _STEP_TABLE.get(initial.state, _STEP_TABLE[AccessState.NO_TOKEN])

        self._build_ui()
        self.retranslate_ui()
        self.apply_theme(dark)
        self._dialog_width = self._fit_width()
        self.setFixedWidth(self._dialog_width)
        self._fit()
        self.status_view.setFocus()

    def __repr__(self):  # nothing the user typed, ever
        return f"<HfAccessDialog state={self.state().value}>"

    # ------------------------------------------------------------------ build

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(self.MARGIN_H, self.MARGIN_TOP, self.MARGIN_H, self.MARGIN_BOTTOM)
        outer.setSpacing(self.SPACING)

        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll_delegate = SmoothScrollDelegate(self.scroll)
        # The overlay bar's arrow buttons are unnamed Tab stops; the wheel
        # and keyboard scroll the area anyway (same as main._PageScrollArea).
        for arrow in self.scroll.findChildren(QToolButton):
            arrow.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.content = QWidget()
        self.content.setObjectName("hfAccessContent")
        lay = QVBoxLayout(self.content)
        # Fixed right inset for the overlay bar (physical side, as in
        # ConsentDialog): the text never reflows when the bar appears.
        lay.setContentsMargins(0, 0, self.SCROLLBAR_INSET, 0)
        lay.setSpacing(12)
        self.scroll.setWidget(self.content)
        outer.addWidget(self.scroll, 1)

        # ---- status block
        self.status_frame = QFrame()
        self.status_frame.setObjectName("hfStatus")
        sl = QHBoxLayout(self.status_frame)
        sl.setContentsMargins(10, 10, 10, 10)
        sl.setSpacing(12)
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(self.ICON_SIZE, self.ICON_SIZE)
        self.icon_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        sl.addWidget(self.icon_label, 0, Qt.AlignmentFlag.AlignTop)
        self.status_view = _FitTextView(focusable=True)
        self.status_view.setObjectName("hfStatusView")
        sl.addWidget(self.status_view, 1)
        lay.addWidget(self.status_frame)

        self.progress = IndeterminateProgressBar(start=False)
        self.progress.setVisible(False)
        lay.addWidget(self.progress)

        # ---- steps
        self.steps_header = SectionHeader("", self._tok)
        lay.addWidget(self.steps_header)
        self.step_rows = []
        for n, url in ((1, hf_access.SIGNUP_URL), (2, hf_access.MODEL_URL), (3, hf_access.TOKENS_URL), (4, None)):
            self.step_rows.append(self._build_step_row(lay, n, url))

        # Step 4 options (inside the content, under step 4's body).
        opt = QVBoxLayout()
        opt.setContentsMargins(34, 0, 0, 0)
        opt.setSpacing(6)
        # Option A (D2): paste the token here.
        self.opt_paste_title = self._label(bold=True)
        self.opt_paste_body = self._label()
        opt.addWidget(self.opt_paste_title)
        opt.addWidget(self.opt_paste_body)
        paste_row = QHBoxLayout()
        paste_row.setSpacing(8)
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_edit.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        # No autocompletion, no input-method history, no drag out of it.
        self.token_edit.setInputMethodHints(
            Qt.InputMethodHint.ImhHiddenText | Qt.InputMethodHint.ImhSensitiveData
            | Qt.InputMethodHint.ImhNoPredictiveText | Qt.InputMethodHint.ImhNoAutoUppercase)
        self.token_edit.setDragEnabled(False)
        self.token_edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.token_edit.installEventFilter(self)
        self.token_edit.textEdited.connect(self._on_token_edited)
        paste_row.addWidget(self.token_edit, 1)
        self.save_btn = FocusRingButton("")
        self.save_btn.setAutoDefault(False)
        self.save_btn.clicked.connect(self._on_save_clicked)
        paste_row.addWidget(self.save_btn)
        opt.addLayout(paste_row)
        self.paste_note = self._label(small=True)
        self.paste_note.setVisible(False)
        opt.addWidget(self.paste_note)
        # Overwrite confirmation, inline (no QMessageBox in this flow).
        self.confirm_frame = QFrame()
        self.confirm_frame.setObjectName("hfConfirm")
        cl = QVBoxLayout(self.confirm_frame)
        cl.setContentsMargins(10, 8, 10, 8)
        cl.setSpacing(6)
        self.confirm_label = self._label()
        cl.addWidget(self.confirm_label)
        confirm_btns = QWidget()
        self.confirm_btn_lay = TrailingFlowLayout(confirm_btns, h_spacing=8, v_spacing=6)
        self.replace_btn = FocusRingButton("")
        self.replace_btn.setAutoDefault(False)
        self.replace_btn.clicked.connect(self._on_replace_confirmed)
        self.keep_btn = FocusRingButton("")
        self.keep_btn.setAutoDefault(False)
        self.keep_btn.clicked.connect(self._on_keep_existing)
        self.confirm_btn_lay.addWidget(self.replace_btn)
        self.confirm_btn_lay.addWidget(self.keep_btn)
        cl.addWidget(confirm_btns)
        self.confirm_frame.setVisible(False)
        opt.addWidget(self.confirm_frame)

        # Option B: hf auth login from PowerShell.
        self.opt_cli_title = self._label(bold=True)
        self.opt_cli_body = self._label()
        opt.addWidget(self.opt_cli_title)
        opt.addWidget(self.opt_cli_body)
        cmd_row = QHBoxLayout()
        cmd_row.setSpacing(8)
        self.command_view = _FitTextView(focusable=False)
        self.command_view.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.command_view.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        mono = QFont("Cascadia Mono" if "Cascadia Mono" in QFontDatabase.families() else "Consolas")
        self.command_view.setFont(mono)
        self.command_view.setPlainText(self._login_command or "")
        cmd_row.addWidget(self.command_view, 1)
        self.copy_btn = FocusRingButton("")
        self.copy_btn.setAutoDefault(False)
        self.copy_btn.clicked.connect(self._on_copy_clicked)
        cmd_row.addWidget(self.copy_btn, 0, Qt.AlignmentFlag.AlignTop)
        opt.addLayout(cmd_row)
        self.copied_label = self._label(small=True)
        self.copied_label.setVisible(False)
        opt.addWidget(self.copied_label)
        has_cmd = bool(self._login_command)
        self.command_view.setVisible(has_cmd)
        self.copy_btn.setVisible(has_cmd)

        # Option C: an environment variable.
        self.opt_env_title = self._label(bold=True)
        self.opt_env_body = self._label()
        opt.addWidget(self.opt_env_title)
        opt.addWidget(self.opt_env_body)
        lay.addLayout(opt)

        # ---- about the models
        self.about_header = SectionHeader("", self._tok)
        lay.addWidget(self.about_header)
        self.about_labels = [self._label(small=True) for _ in range(3)]
        for lbl in self.about_labels:
            lay.addWidget(lbl)
        lay.addStretch(1)

        # ---- outside the scroll area: hairline, caption, buttons
        self.footer_line = QFrame()
        self.footer_line.setFrameShape(QFrame.Shape.NoFrame)
        self.footer_line.setFixedHeight(1)
        outer.addWidget(self.footer_line)
        self.caption = self._label(small=True)
        outer.addWidget(self.caption)
        self.button_bar = QWidget()
        self.button_lay = TrailingFlowLayout(self.button_bar, h_spacing=8, v_spacing=6)
        self.primary_btn = FocusRingButton("")
        self.primary_btn.clicked.connect(self._on_primary_clicked)
        self.no_speakers_btn = FocusRingButton("")
        # Bound methods, not lambdas: a lambda capturing self is held
        # strongly by the C++ connection, a cycle that keeps the closed
        # dialog alive (BUG-2, QA 2026-11-25).
        self.no_speakers_btn.clicked.connect(self._on_no_speakers_clicked)
        self.try_anyway_btn = FocusRingButton("")
        self.try_anyway_btn.clicked.connect(self._on_try_anyway_clicked)
        self.close_btn = FocusRingButton("")
        self.close_btn.clicked.connect(self.reject)
        for b in (self.primary_btn, self.no_speakers_btn, self.try_anyway_btn, self.close_btn):
            b.setAutoDefault(False)
            self.button_lay.addWidget(b)
        # Enter = the primary (read-only/reversible, and the caption above it
        # says what it contacts); Esc and the window close reject.
        self.primary_btn.setDefault(True)
        self.no_speakers_btn.setVisible(self._gate)
        outer.addWidget(self.button_bar)

        self._set_tab_order()

    def _label(self, bold=False, small=False):
        lbl = QLabel()
        lbl.setWordWrap(True)
        lbl.setTextFormat(Qt.TextFormat.PlainText)
        if bold:
            f = lbl.font()
            f.setWeight(QFont.Weight.DemiBold)
            lbl.setFont(f)
        lbl.setProperty("hfSmall", bool(small))
        return lbl

    def _build_step_row(self, lay, n, url):
        row = QHBoxLayout()
        row.setSpacing(10)
        badge = QLabel(str(n))  # Latin digit in every locale, like the rest of the app
        badge.setObjectName("hfBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedSize(24, 24)
        row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(3)
        head = QHBoxLayout()
        head.setSpacing(8)
        title = self._label(bold=True)
        state = QLabel()
        state.setTextFormat(Qt.TextFormat.PlainText)
        head.addWidget(title, 1)
        head.addWidget(state, 0, Qt.AlignmentFlag.AlignTop)
        col.addLayout(head)
        body = self._label()
        col.addWidget(body)
        link = url_label = None
        if url:
            link = LinkButton("")
            link.setAutoDefault(False)
            link.setProperty("hfUrl", url)
            link.clicked.connect(self._on_link_clicked)   # bound method: see _on_no_speakers_clicked
            url_label = QLabel(url)
            url_label.setTextFormat(Qt.TextFormat.PlainText)
            url_label.setProperty("hfSmall", True)
            url_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            url_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute)
            url_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            col.addWidget(link, 0, Qt.AlignmentFlag.AlignLeading)
            col.addWidget(url_label)
        row.addLayout(col, 1)
        lay.addLayout(row)
        return {"n": n, "url": url, "badge": badge, "title": title, "state": state,
                "body": body, "link": link, "url_label": url_label}

    def _set_tab_order(self):
        chain = [self.status_view]
        chain += [r["link"] for r in self.step_rows if r["link"] is not None]
        chain += [self.token_edit, self.save_btn, self.replace_btn, self.keep_btn, self.copy_btn,
                  self.primary_btn, self.no_speakers_btn, self.try_anyway_btn, self.close_btn]
        for a, b in zip(chain, chain[1:]):
            QWidget.setTabOrder(a, b)
        self._scroll_pending = None
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.setInterval(0)
        self._scroll_timer.timeout.connect(self._show_pending_in_scroll)   # bound method (BUG-2)
        self._scroll_focus_targets = [w for w in chain if self.content.isAncestorOf(w)]
        for w in self._scroll_focus_targets:
            w.installEventFilter(self)

    # ------------------------------------------------------------------ text

    def retranslate_ui(self):
        self.setWindowTitle(self.tr("Set up speaker identification"))
        self.steps_header.title.setText(self.tr("What to do").upper())
        self.about_header.title.setText(self.tr("About the models").upper())
        titles = (
            self.tr("Create a free Hugging Face account"),
            self.tr("Accept the model's conditions"),
            self.tr("Create a Read token"),
            self.tr("Make the token available to Scribby"),
        )
        bodies = (
            self.tr("Skip this if you already have one."),
            self.tr("Open the model page while signed in and fill in the form. It asks for some details "
                    "about you and how you plan to use the model; read it before you submit. Only you can "
                    "accept it: Scribby can't do it for you."),
            #: "New token" and "Read" are the labels on the Hugging Face tokens page. Do not translate "Read".
            self.tr("On the tokens page choose New token, set its type to Read, give it any name and create "
                    "it. Copy it when it is shown: Hugging Face shows it only once."),
            self.tr("Pick one of the options below."),
        )
        links = (
            self.tr("Open the sign-up page"),
            self.tr("Open the model page"),
            self.tr("Open the tokens page"),
        )
        self._step_titles = titles
        for i, r in enumerate(self.step_rows):
            r["title"].setText(titles[i])
            r["body"].setText(bodies[i])
            if r["link"] is not None:
                r["link"].setText(links[i])
                r["link"].setAccessibleName(links[i])
                r["link"].setAccessibleDescription(r["url"])

        self.opt_paste_title.setText(self.tr("Option A (recommended): paste it here"))
        #: “hf auth login” is a command name. Do not translate it.
        self.opt_paste_body.setText(self.tr(
            "Paste the token into the field and press Save and check. Scribby first checks it with "
            "Hugging Face, then saves it in the Hugging Face token file, the same file “hf auth login” "
            "writes. It isn't stored anywhere else and is never shown."))
        self.token_edit.setAccessibleName(self.tr("Hugging Face token"))
        self.token_edit.setPlaceholderText(self.tr("Hugging Face token"))
        self.save_btn.setText(self.tr("Save and check"))
        self.save_btn.setAccessibleName(self.save_btn.text())
        self.confirm_label.setText(self.tr(
            "A Hugging Face token file already exists on this PC. Replace the token in it with the one "
            "you pasted?"))
        self.replace_btn.setText(self.tr("Replace it"))
        self.replace_btn.setAccessibleName(self.replace_btn.text())
        self.keep_btn.setText(self.tr("Keep the existing token"))
        self.keep_btn.setAccessibleName(self.keep_btn.text())

        self.opt_cli_title.setText(self.tr("Option B: sign in from PowerShell"))
        if self._login_command:
            #: “n” is the answer the hf command expects. Do not translate it.
            self.opt_cli_body.setText(self.tr(
                "Open PowerShell, paste the command below and press Enter. When it asks for the token, "
                "paste it and press Enter; nothing is shown while you paste. If it asks about git "
                "credentials, answer n. Never type the token into the command itself."))
        else:
            #: “hf auth login” is a command name. Do not translate it.
            self.opt_cli_body.setText(self.tr(
                "Sign in with the “hf auth login” command of Scribby's engine environment, as described "
                "in the README. Never type the token into the command itself."))
        self.copy_btn.setText(self.tr("Copy command"))
        self.copy_btn.setAccessibleName(self.tr("Copy command"))
        self.copy_btn.setAccessibleDescription(self._login_command or "")
        self.copied_label.setText(self.tr("Command copied"))

        self.opt_env_title.setText(self.tr("Option C: an environment variable"))
        #: HF_TOKEN is a variable name. Do not translate it. The quoted text is the Windows Start-menu search entry.
        self.opt_env_body.setText(self.tr(
            "Press Start, type “Edit environment variables for your account”, open it, choose New under "
            "User variables, enter HF_TOKEN as the name and paste the token as the value. Then close and "
            "reopen Scribby: a running program doesn't see new variables."))

        #: Model, licence and format names (pyannote, speaker-diarization-community-1, CC-BY-4.0) stay as they are.
        self.about_labels[0].setText(self.tr(
            "Speaker identification uses pyannote's speaker-diarization-community-1 model, released by "
            "pyannote under the CC-BY-4.0 licence. Hugging Face lists it as “gated”: you accept its "
            "conditions with your own account and Scribby downloads it from Hugging Face to your PC. "
            "Scribby doesn't include or redistribute it."))
        #: Model, licence and format names (Whisper, MIT, faster-whisper, GigaAM, Parakeet, CC-BY-4.0, Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct, Vikhr-Qwen-2.5-1.5B-Instruct, Apache-2.0) stay as they are.
        self.about_labels[1].setText(self.tr(
            "Speech recognition uses Whisper models (MIT licence) in the faster-whisper format, or GigaAM "
            "(MIT licence) or Parakeet (CC-BY-4.0 licence) if you choose them in Settings. The optional "
            "summaries use Qwen3.5-9B, Qwen3.5-4B, Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct model "
            "files (Apache-2.0 licence). These download without any token."))
        self.about_labels[2].setText(self.tr(
            "Your audio and transcripts stay on this PC. The only thing Scribby sends to Hugging Face for "
            "this setup is your token: when you press Check my setup or Save and check, when you press "
            "Start on a run that identifies speakers while the model isn't downloaded yet, and when a run "
            "downloads the gated model."))
        self.caption.setText(self.tr(
            "Checking contacts huggingface.co and sends your token to Hugging Face only. No audio and no "
            "file names are sent."))
        self.no_speakers_btn.setText(self.tr("Transcribe without speaker labels"))
        self.no_speakers_btn.setToolTip(self.tr(
            "Runs this file once without identifying speakers, the same as setting Speakers to Exact = 1. "
            "Your Speakers setting isn't changed."))
        self.no_speakers_btn.setAccessibleName(self.no_speakers_btn.text())
        self.no_speakers_btn.setAccessibleDescription(self.no_speakers_btn.toolTip())
        self.try_anyway_btn.setText(self.tr("Try anyway"))
        self.try_anyway_btn.setAccessibleName(self.try_anyway_btn.text())
        self.close_btn.setText(self.tr("Close"))
        self.close_btn.setAccessibleName(self.close_btn.text())
        self.progress.setAccessibleName(self.tr("Checking with Hugging Face"))
        self._render_state()

    def _step_state_text(self, key):
        if key == "done":
            return "✓ " + self.tr("Done")
        if key == "todo":
            # The arrow points at the word: mirrored in RTL (U+2192 isn't
            # bidi-mirrored, so in Arabic it pointed away from it).
            rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            return ("← " if rtl else "→ ") + self.tr("To do")
        return "• " + self.tr("Not checked")

    def _step_state_word(self, key):
        return {"done": self.tr("Done"), "todo": self.tr("To do")}.get(key, self.tr("Not checked"))

    def _status_texts(self):
        """(headline, [detail paragraphs]) for the current state. Whole
        sentences only; two messages where the source differs."""
        r = self._result
        s = r.state
        env = r.source == hf_token.SOURCE_ENV
        if self._offline:
            return (self.tr("Offline mode is on"), [self.tr(
                "Scribby can't check your access while Offline mode is on. Turn it off in Settings → "
                "General to check.")])
        if self._checking:
            return self.tr("Checking with Hugging Face…"), [self.tr("This takes a few seconds.")]
        if s is AccessState.NO_TOKEN:
            #: HF_TOKEN is a variable name. Do not translate it.
            details = [self.tr(
                "Speaker identification uses a model that Hugging Face gives only to signed-in users who "
                "accepted its conditions. Scribby looked for a token in the HF_TOKEN environment variable "
                "and in the Hugging Face token file, and found neither. It takes about five minutes and "
                "is free.")]
            if self._paste_rejected:
                details.insert(0, self.tr(
                    "What you pasted doesn't look like a Hugging Face token, so nothing was sent or saved. "
                    "Copy it again from the tokens page."))
            if self._gate:
                details.append(self.tr("Nothing was started and no audio was processed."))
            return self.tr("No Hugging Face token found"), details
        if s is AccessState.TOKEN_UNCHECKED or s is AccessState.NOT_NEEDED:
            #: HF_TOKEN is a variable name. Do not translate it.
            detail = (self.tr("It is in the HF_TOKEN environment variable. Scribby hasn't checked it with "
                              "Hugging Face yet.") if env else
                      self.tr("It is in the Hugging Face token file. Scribby hasn't checked it with "
                              "Hugging Face yet."))
            details = [detail]
            if self._paste_rejected:
                details.insert(0, self.tr(
                    "What you pasted doesn't look like a Hugging Face token, so nothing was sent or saved. "
                    "Copy it again from the tokens page."))
            return self.tr("A token was found"), details
        if s is AccessState.INVALID_TOKEN:
            if self._last_check_was_paste:
                detail = self.tr(
                    "Hugging Face rejected the token you pasted, so it wasn't saved. It may be mistyped, "
                    "expired or deleted, or it may not be a Read token.")
            elif env:
                #: HF_TOKEN is a variable name. Do not translate it.
                detail = self.tr(
                    "The token in the HF_TOKEN environment variable was rejected. It may be mistyped, "
                    "expired or deleted, or it may not be a Read token. This variable takes priority over "
                    "the Hugging Face token file.")
            else:
                detail = self.tr(
                    "The token in the Hugging Face token file was rejected. It may be mistyped, expired or "
                    "deleted, or it may not be a Read token.")
            return self.tr("Hugging Face didn't accept the token"), [detail]
        if s is AccessState.NEEDS_ACCEPT:
            details = [self.tr(
                "Your token works, but its Hugging Face account hasn't accepted the conditions for the "
                "speaker model yet. Accept them on the model page while signed in to that same account, "
                "then check again. A fine-grained token must also be allowed to read gated repositories.")]
            details += self._save_notes()
            return self.tr("One step left: accept the model's conditions"), details
        if s is AccessState.UNREACHABLE:
            detail = (self.tr("Scribby couldn't check your access, but the speaker model is already on this "
                              "PC, so a run may still work.") if self._cached else
                      self.tr("Scribby couldn't check your access. Check your internet connection and try "
                              "again. The first speaker-identification run needs the internet to download "
                              "the model."))
            return self.tr("Couldn't reach Hugging Face"), [detail]
        if s is AccessState.OTHER_HTTP:
            if r.http_status is not None:
                #: {code} is an HTTP status number, e.g. 429 or 503.
                detail = self.tr("Hugging Face answered with an unexpected error (code {code}). Try again in "
                                 "a few minutes.").format(code=int(r.http_status))
            else:
                detail = self.tr("Hugging Face answered with an unexpected error. Try again in a few minutes.")
            return self.tr("Hugging Face returned an error"), [detail]
        if s is AccessState.FORBIDDEN:
            # "may": a filtering proxy can send a plain 403 too.
            if self._last_check_was_paste:
                detail = self.tr(
                    "Hugging Face refused the token you pasted (code 403), so it wasn't saved. A fine-grained "
                    "token may not be allowed to read gated repositories: allow that in the token's settings, "
                    "or use a Read token, then paste it again.")
            else:
                detail = self.tr(
                    "Hugging Face refused the request (code 403). A fine-grained token may not be allowed to "
                    "read gated repositories: allow that in the token's settings, or use a Read token, then "
                    "check again.")
            return self.tr("This token can't read the speaker model"), [detail]
        # VERIFIED
        if self._checked_now:
            detail = self.tr("Your token works and its account can download the speaker model. Checked just "
                             "now with Hugging Face.")
        else:
            detail = self.tr("Your token works and its account was able to download the speaker model when "
                             "Scribby last checked.")
        if self._last_check_was_paste and not self.ready():
            # Accepted but not usable as is (not saved, or HF_TOKEN wins):
            # the notes say why; "ready" would be untrue.
            return self.tr("The token you pasted works"), [detail] + self._save_notes()
        return self.tr("Speaker identification is ready"), [detail] + self._save_notes()

    def _save_notes(self):
        r = self._result
        notes = []
        if r.saved:
            notes.append(self.tr("The token was saved in the Hugging Face token file."))
            if r.source == hf_token.SOURCE_ENV:
                #: HF_TOKEN is a variable name. Do not translate it.
                notes.append(self.tr(
                    "The HF_TOKEN environment variable is also set and takes priority over the file, so "
                    "Scribby keeps using the variable's token."))
        elif r.save_failed:
            notes.append(self.tr(
                "Hugging Face accepted the token, but Scribby couldn't save it. Try again, or use option B "
                "or C."))
        return notes

    def _live_note(self):
        if self._live_hours is None:
            return []
        #: %n is live_capture.LIVE_FAILED_RETENTION_HOURS.
        return [self.tr("Your recording was saved and is kept for %n hour(s), so you can start the "
                        "transcription as soon as this is set up.", "", int(self._live_hours))]

    # ------------------------------------------------------------------ state

    def state(self):
        return AccessState.CHECKING if self._checking else self._result.state

    def access_result(self):
        """The last AccessResult (QDialog.result() stays Qt's own)."""
        return self._result

    def ready(self):
        """VERIFIED for the token a run will actually use. Not after a pasted
        token Hugging Face accepted but Scribby couldn't save (no local token
        for the engine), nor after one saved while HF_TOKEN is set (the
        variable's token wins and was not the one checked): then the primary
        stays «Check my setup», which checks the token in use."""
        r = self._result
        if self._checking or r.state is not AccessState.VERIFIED:
            return False
        if self._last_check_was_paste and (r.save_failed or r.source == hf_token.SOURCE_ENV):
            return False
        return True

    @staticmethod
    def _local_token_found():
        """A token a run could use exists locally (env or file; no network)."""
        return hf_access.local_state(False, False).state is AccessState.TOKEN_UNCHECKED

    def _render_state(self):
        if not hasattr(self, "_step_titles"):
            return
        headline, details = self._status_texts()
        if self._gate:
            details = details + self._live_note()
        self.status_view.clear()
        cursor = self.status_view.textCursor()
        bold = cursor.charFormat()
        bold.setFontWeight(QFont.Weight.DemiBold)
        plain = cursor.charFormat()
        plain.setFontWeight(QFont.Weight.Normal)
        cursor.insertText(headline, bold)
        for d in details:
            cursor.insertBlock()
            cursor.insertText(d, plain)
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.status_view.setTextCursor(cursor)
        self.status_view.setAccessibleName(headline)
        self.status_view.setAccessibleDescription(" ".join(details))
        self._headline = headline

        state = self.state()
        failure = state in _FAILURE_STATES and not self._offline
        icon = QStyle.StandardPixmap.SP_MessageBoxWarning if failure else QStyle.StandardPixmap.SP_MessageBoxInformation
        self.icon_label.setPixmap(self.style().standardIcon(icon).pixmap(QSize(self.ICON_SIZE, self.ICON_SIZE)))

        if state in _STEP_TABLE:
            self._steps = _STEP_TABLE[state]
            if self._last_check_was_paste and self._result.save_failed:
                # Accepted but not saved: the token isn't available yet.
                self._steps = self._steps[:3] + ("todo",)
        for i, r in enumerate(self.step_rows):
            key = self._steps[i]
            r["state"].setText(self._step_state_text(key))
            #: {n} is the step number, {total} the number of steps, {title} the step title, {state} Done/To do/Not checked.
            r["title"].setAccessibleName(self.tr("Step {n} of {total}, {title}, {state}").format(
                n=r["n"], total=len(self.step_rows), title=self._step_titles[i],
                state=self._step_state_word(key)))

        self.progress.setVisible(self._checking)
        if self._checking:
            self.progress.start()
        else:
            self.progress.stop()

        if self._checking:
            self.primary_btn.setText(self.tr("Checking…"))
        elif self.ready():
            self.primary_btn.setText(self.tr("Start transcription") if self._gate else self.tr("Done"))
        else:
            self.primary_btn.setText(self.tr("Check my setup"))
        self.primary_btn.setAccessibleName(self.primary_btn.text())
        can_check = not self._offline and not self._checking
        self.primary_btn.setEnabled(can_check or self.ready())
        self.token_edit.setEnabled(can_check)
        self.save_btn.setEnabled(can_check)
        self.replace_btn.setEnabled(can_check)
        self.keep_btn.setEnabled(not self._checking)
        # «Try anyway» only if the run has a token to try with: a pasted token
        # is saved only once Hugging Face accepted it, so after an unreachable
        # check of a pasted token there may be none, and the engine would stop
        # at once for the missing token.
        self.try_anyway_btn.setVisible(
            self._gate and self._cached and not self._checking
            and state in _INCONCLUSIVE_STATES
            and self._local_token_found())
        self.paste_note.setVisible(False)
        self._style_emphasis()
        self._style_status_frame()
        if getattr(self, "_dialog_width", None):
            self._fit()

    def _on_token_edited(self, _text):
        if self._paste_rejected:
            self._paste_rejected = False
            self._render_state()
        self._replace_confirmed = False
        self.confirm_frame.setVisible(False)

    def eventFilter(self, obj, event):
        # Enter in the paste field means «Save and check», not the dialog's
        # default button (QLineEdit lets Return through to the dialog).
        if obj is self.token_edit and event.type() == QEvent.Type.KeyPress \
                and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.save_btn.isEnabled():
                self._on_save_clicked()
            return True
        if event.type() == QEvent.Type.FocusIn and obj in getattr(self, "_scroll_focus_targets", ()):
            self._show_in_scroll(self.confirm_frame if obj in (self.replace_btn, self.keep_btn) else obj)
        return super().eventFilter(obj, event)

    def _show_in_scroll(self, widget):
        """Scroll the content so `widget` is in view. Focus that lands inside
        the scroll area from outside it (Tab from Close back to the status
        block, the programmatic moves to the status block after a check and
        to «Replace it» when the overwrite question appears) is otherwise not
        followed by QScrollArea, and on a short screen it lands off view."""
        # A just-shown frame has no geometry yet and the scroll range still
        # reflects the old content height: flush the pending layout requests
        # (content -> viewport -> scroll area) first.
        for _ in range(3):
            QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        self._scroll_vertically_to(widget)
        # Wrapping rows (the TrailingFlowLayout under the question) settle
        # one pass later: repeat once the event loop has run.
        self._scroll_pending = widget
        self._scroll_timer.start()

    def _show_pending_in_scroll(self):
        widget, self._scroll_pending = self._scroll_pending, None
        if widget is not None and widget.isVisible():
            self._scroll_vertically_to(widget)

    def _scroll_vertically_to(self, widget, margin=12):
        """Vertical only (ensureWidgetVisible also scrolls sideways, and the
        horizontal bar is off): show the whole widget, or its top if it is
        taller than the viewport."""
        if not self.content.isAncestorOf(widget):
            return
        top = widget.mapTo(self.content, QPoint(0, 0)).y() - margin
        bottom = top + widget.height() + 2 * margin
        bar, view = self.scroll.verticalScrollBar(), self.scroll.viewport().height()
        if top < bar.value() or bottom - top > view:
            bar.setValue(top)
        elif bottom > bar.value() + view:
            bar.setValue(bottom - view)

    # ------------------------------------------------------------------ actions

    def _open_url(self, url):
        # Only the three module constants ever reach here (via _on_link_clicked; allow-listed again here).
        if url in (hf_access.SIGNUP_URL, hf_access.MODEL_URL, hf_access.TOKENS_URL):
            QDesktopServices.openUrl(QUrl(url))

    def _on_copy_clicked(self):
        if not self._login_command:
            return
        QGuiApplication.clipboard().setText(self._login_command)
        self.copied_label.setVisible(True)
        self.status_view.setAccessibleDescription(self.copied_label.text())
        self._fit()
        self._show_in_scroll(self.copied_label)

    def _on_primary_clicked(self):
        if self._checking:
            return
        if self.ready():
            self.accept()
            return
        self._run_check()

    def _run_check(self):
        """«Check my setup»: local re-scan first (instant); the network only
        if a token is found now, never with Offline mode on."""
        if self._offline or self._start_check is None:
            return
        self._paste_rejected = False
        local = hf_access.local_state(False, False)
        if local.state is AccessState.NO_TOKEN:
            self._result = local
            self._checked_now = False
            self._render_state()
            self._focus_status()
            return
        self._last_check_was_paste = False
        self._begin_checking()
        self._start_check(self._on_check_result)

    def _on_save_clicked(self):
        if self._offline or self._checking or self._start_check is None:
            return
        token = hf_access.plausible_token(self.token_edit.text())
        if token is None:
            self.token_edit.clear()
            self._paste_rejected = True
            if self._result.state not in (AccessState.NO_TOKEN, AccessState.TOKEN_UNCHECKED):
                self._result = hf_access.local_state(False, False)
            self._render_state()
            self._focus_status()
            return
        if hf_access.token_file_exists() and not self._replace_confirmed:
            # Asked first, before anything is sent. The account the existing
            # file belongs to is not named: finding out would need another
            # request (auth_check doesn't return it).
            self.confirm_frame.setVisible(True)
            self._fit()
            self.replace_btn.setFocus()
            return
        self._start_save(token)

    def _on_replace_confirmed(self):
        self._replace_confirmed = True
        self.confirm_frame.setVisible(False)
        token = hf_access.plausible_token(self.token_edit.text())
        if token is None:
            self._on_save_clicked()
            return
        self._start_save(token)

    def _on_keep_existing(self):
        self.confirm_frame.setVisible(False)
        self.token_edit.clear()
        self._replace_confirmed = False
        self._fit()
        self.token_edit.setFocus()

    def _start_save(self, token):
        # The field is emptied before the request; the worker holds the only
        # reference until it is done with it.
        self.token_edit.clear()
        self._replace_confirmed = False
        self._last_check_was_paste = True
        self._begin_checking()
        self._start_check(self._on_check_result, token=token, save=True)
        del token

    def _begin_checking(self):
        self._checking = True
        self._render_state()
        self._focus_status()

    def _on_check_result(self, result):
        """Called by TaskTab with the worker's AccessResult. Ignored once
        the dialog is closed (closing discards the result)."""
        if self._finished:
            return
        self._checking = False
        if result.state is AccessState.NO_TOKEN:
            result = hf_access.local_state(False, False)
        self._result = result
        self._checked_now = result.state is AccessState.VERIFIED
        self._render_state()
        self._focus_status()
        try:
            QAccessible.updateAccessibility(QAccessibleEvent(self.status_view, QAccessible.Event.NameChanged))
        except Exception:  # noqa: BLE001 -- best effort, never verified with Narrator [VERIFY]
            pass

    def _on_no_speakers_clicked(self):
        self.done(self.RESULT_NO_SPEAKERS)

    def _on_try_anyway_clicked(self):
        self.done(self.RESULT_TRY_ANYWAY)

    def _on_link_clicked(self):
        url = self.sender().property("hfUrl") if self.sender() is not None else None
        if url:
            self._open_url(url)

    def _focus_status(self):
        self.status_view.setFocus(Qt.FocusReason.OtherFocusReason)

    def done(self, r):
        if self._checking and self._cancel_check is not None:
            self._cancel_check()
        self._checking = False
        self._finished = True
        self.token_edit.clear()
        super().done(r)

    # ------------------------------------------------------------------ theme

    def apply_theme(self, dark):
        tok = self._tok = th.tokens(dark)
        self.setStyleSheet(f"""
            HfAccessDialog {{ background-color: {tok['bg']}; }}
            QWidget#hfAccessContent {{ background: transparent; }}
            QScrollArea {{ background: transparent; border: none; }}
            QLabel {{ background: transparent; border: none; color: {tok['fg']}; }}
            QLabel[hfSmall="true"] {{ color: {tok['fg2']}; font-size: 11.5px; }}
            QLabel#hfBadge {{ background: {tok['seg']}; color: {tok['fg']}; border-radius: 12px; font-weight: 600; }}
            QTextEdit {{ background: transparent; color: {tok['fg']}; border: 1px solid transparent;
                         border-radius: 4px; padding: 0px; }}
            QTextEdit#hfStatusView:focus {{ border: 1px solid {tok['acc']}; }}
            QLineEdit {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                         border-radius: 4px; padding: 4px 6px; }}
            QLineEdit:focus {{ border: 1px solid {tok['acc']}; }}
            QFrame#hfConfirm {{ background: {tok['warnBg']}; border: 1px solid {tok['warnLine']}; border-radius: 6px; }}
            QPushButton {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']};
                           border-radius: 6px; padding: 5px 16px; }}
            QPushButton:hover {{ background: {tok['btnHi']}; }}
            QPushButton:disabled {{ color: {tok['dis']}; }}
        """)
        self.footer_line.setStyleSheet(f"background: {tok['line']};")
        self.steps_header.apply_theme(tok)
        self.about_header.apply_theme(tok)
        for r in self.step_rows:
            if r["link"] is not None:
                r["link"].apply_theme(tok)
        self._style_emphasis()
        self._style_status_frame()

    def _style_primary(self):
        tok = self._tok
        self.primary_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {tok['acc_solid']}; color: #ffffff; border: none;
                           border-radius: 6px; padding: 6px 18px; font-weight: 600; }}
            QPushButton:hover {{ background-color: {tok['acc_solid_hover']}; }}
            QPushButton:pressed {{ background-color: {tok['acc_solid_active']}; }}
            QPushButton:disabled {{ background-color: {tok['seg']}; color: {tok['dis']}; }}
        """)

    def _style_emphasis(self):
        """NEEDS_ACCEPT: the model-page link (step 2) is the step to do; it
        gets bold accent text. Colour is never the only cue: the step state
        says «To do»."""
        if not hasattr(self, "step_rows"):
            return
        self._style_primary()
        link = self.step_rows[1]["link"]
        link.apply_theme(self._tok)
        if self.state() is AccessState.NEEDS_ACCEPT:
            f = link.font()
            f.setWeight(QFont.Weight.Bold)
            link.setFont(f)
        else:
            f = link.font()
            f.setWeight(QFont.Weight.Normal)
            link.setFont(f)

    def status_colors(self):
        """(background, border) of the status block -- exposed for the
        contrast test. Text on it is always the `fg` token."""
        tok = self._tok
        state = self.state()
        if self._offline:
            return tok["card"], tok["line"]
        if state in (AccessState.NO_TOKEN, AccessState.INVALID_TOKEN):
            return th.rgba(tok["stop"], 0.08), th.rgba(tok["stop"], 0.4)
        if state is AccessState.NEEDS_ACCEPT or state in _INCONCLUSIVE_STATES:
            return tok["warnBg"], tok["warnLine"]
        return tok["card"], tok["line"]

    def _style_status_frame(self):
        if not hasattr(self, "status_frame"):
            return
        bg, border = self.status_colors()
        self.status_frame.setStyleSheet(
            f"QFrame#hfStatus {{ background: {bg}; border: 1px solid {border}; border-radius: 8px; }}")

    # ------------------------------------------------------------------ sizing (as ConsentDialog)

    def _screen_available_rect(self):
        """availableGeometry() of the parent's screen (else the primary). A
        seam: tests substitute a small screen here."""
        parent = self.parentWidget()
        screen = None
        if parent is not None:
            screen = parent.screen()
            if parent.window() is not None and parent.window().isVisible():
                screen = QGuiApplication.screenAt(parent.window().frameGeometry().center()) or screen
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        return screen.availableGeometry() if screen is not None else QRect(0, 0, 1024, 768)

    def max_height(self):
        frame = max(self._frame_extra or 0, self.FRAME_ESTIMATE)
        return self._screen_available_rect().height() - frame - self.SCREEN_AIR

    def _fit_width(self):
        room = self._screen_available_rect().width() - self.FRAME_SIDES
        return max(1, min(self.WIDTH, room))

    def _inner_width(self):
        return max(1, self._dialog_width - 2 * self.MARGIN_H)

    def _content_height(self):
        return self.content.layout().totalHeightForWidth(self._inner_width())

    def _other_height(self):
        w = self._inner_width()
        return (self.MARGIN_TOP + self.MARGIN_BOTTOM + 3 * self.SPACING + self.footer_line.height()
                + self.caption.heightForWidth(w) + self.button_lay.heightForWidth(w))

    def _fit(self):
        content = self._content_height()
        room = self.max_height() - self._other_height()
        scroll_h = max(self.MIN_SCROLL_HEIGHT, min(content, room))
        self.scroll.setFixedHeight(scroll_h)
        self.setFixedHeight(self._other_height() + scroll_h)

    def needs_scroll(self):
        return self._content_height() > self.scroll.height()

    def showEvent(self, event):
        super().showEvent(event)
        if self._frame_extra is None and self.isWindow():
            real = self.frameGeometry().height() - self.geometry().height()
            if real > 0:
                self._frame_extra = real
                self._fit()
        self._keep_inside_screen()

    def _keep_inside_screen(self):
        if not self.isWindow():
            return
        avail = self._screen_available_rect()
        frame = self.frameGeometry()
        x = max(avail.left(), min(frame.left(), avail.right() - frame.width() + 1))
        y = max(avail.top(), min(frame.top(), avail.bottom() - frame.height() + 1))
        if (x, y) != (frame.left(), frame.top()):
            self.move(x, y)

