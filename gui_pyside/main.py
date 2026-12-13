# coding: utf-8
"""
Window shell -- the UI redesign's window structure: a single main window
(Transcription, formerly the "Задача" tab, now the *only* content of
MainWindow) plus a separate modal Settings dialog, replacing the old
QTabWidget + corner health-dot approach entirely. Titlebar chrome (icon,
"Scribby" / "Settings" title, min/max/close) is the native OS titlebar now
-- the mockup's in-content header row doesn't exist; only the page heading
("Transcription" + subtitle + Live/settings buttons) lives inside
MainWindow's content, and that heading is built by TaskTab itself (it's
part of the same padding/gap rhythm as the rest of its content).

output_dir ownership: TaskTab's output-dir field is the single source of
truth for where results are saved, but SettingsTab needs a
`get_output_dir` *callback* during its own __init__. Constructing it first
and having its callback reach into `self.task_tab` doesn't work -- TaskTab
doesn't exist yet at that point, and TaskTab's own constructor needs the
already-built SettingsTab instance (for `.collect()`/`.system`). Resolved by
having MainWindow itself hold a small cached string (`self._output_dir`),
seeded from store.load_settings() before either component exists, and kept
in sync afterwards via TaskTab.outputDirChanged. Both components end up
depending only on MainWindow, not on each other, which breaks the cycle. A
future agent changing this: keep it this way rather than reaching for a
direct task_tab/settings_tab back-reference.
"""
import logging
import os
import sys
import tempfile


def _ensure_std_streams():
    """Under pythonw.exe (the installed app's shortcut) there is no console:
    sys.stdout and sys.stderr are None, and any library that writes to them
    (tqdm progress bars, warnings, logging's last-resort handler) raises
    AttributeError -- T16 finding #13, the summary model download failed
    that way. Point a missing stream at os.devnull. Runs before the imports
    below, so a module that keeps a reference to the stream gets the
    replacement, not None."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))


_ensure_std_streams()

# huggingface_hub's optional usage telemetry (the agent-harness request to
# https://huggingface.co/api/agent-harnesses and the torch version in the user
# agent) is off unless the user set HF_HUB_DISABLE_TELEMETRY themselves. The
# library reads the variable ONCE, at import, and summarize.py imports it in
# this process -- so this must run before any project import below. Children
# inherit it, and workers.venv312_child_env() sets it as well.
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
# Same timing for huggingface_hub's "cache can't use symlinks" warning on
# Windows without Developer Mode (summary model downloads in this process,
# T16 #10): noise the user can't act on. Unless the user set it themselves.
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtCore import QEvent, QMargins, QRect, QSize, QThread, QTimer, Qt
from PySide6.QtGui import QAccessible, QAccessibleEvent, QFont, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import SingleDirectionScrollArea, Theme, setTheme

import i18n
import live_capture
import store
import theme as th
from settings_tab import SettingsTab
from task_tab import LIVE_RECORDINGS_TEMP_DIR, TaskTab
from widgets import FocusRingButton

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# scribby_version.py lives in the project root. workers.py (imported through
# task_tab above) already puts BASE_DIR on sys.path; repeated here so this
# import does not depend on that side effect.
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
from scribby_version import version_text  # noqa: E402
import update_check  # noqa: E402  -- project root, Qt-free

ICON_ICO_PATH = os.path.join(BASE_DIR, "assets", "icon", "scribby.ico")

# Scribby's Windows taskbar identity. Windows groups the running window with a
# pinned or Start menu shortcut only when both carry the same AppUserModelID
# (T16 finding 21): setup.ps1 writes this same text into the
# System.AppUserModel.ID property of the Scribby.lnk shortcuts it creates
# ($ScribbyAppUserModelId). The two cannot import each other, so
# tests/test_setup_shortcuts.py pins them equal. Fixed text, no user name,
# path or release version; changing it splits existing pins from the window.
APP_USER_MODEL_ID = "Scribby.GUI.1"

# 560 was the mockup's originally-documented width
# (the redesign's "Окно настроек (560 px)" settings-window spec),
# from before SettingsTab grew its own Recognition/Privacy/Summarization/
# General page-switcher tab bar (that doc still describes Settings as one
# continuous scrolling page with no page tabs at all -- the tab bar is a
# later addition the mockup predates). Widened to fit that tab bar's own
# real minimum width in English (~652px measured directly, not estimated --
# settings_tab.py's SegmentedControl sizes each segment to its own label
# text, none of which can reasonably word-wrap inside a pill button) plus a
# ~30px buffer for font-metric variance across Windows installs
# (test_dialog_resize.py's former xfail finding, fixed 2026-09-16 -- see
# that file's comment for the other three contributors this alone doesn't
# cover, which were fixed by wrapping/capping content instead of by
# widening).
SETTINGS_DIALOG_WIDTH = 680

logger = logging.getLogger(__name__)


class _ScrollableModalDialog(QDialog):
    """Shape of the Settings modal (kept as a base class): own
    titlebar, a minimum width (freely resizable wider -- see below), content
    widget wrapped in a QScrollArea (either tab's content can run taller
    than a typical screen at that width), plus a non-scrolling "Done" button
    row. The subclass below just supplies the title, size, and embedded
    content widget and stashes the content widget under a name-appropriate
    attribute for callers that want it back.

    `width` is a minimum, not a fixed size (`setMinimumWidth`, not
    `setFixedWidth` -- the dialog was horizontally unresizable before this
    fix, which cramped languages whose translated labels run longer than
    English/Russian, e.g. German; nothing here pins the design to exactly
    `width` px, that value is just this dialog's original/smallest
    comfortable size, per its own subclass's docstring below)."""

    def __init__(self, content, title, width, height, dark, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        if os.path.isfile(ICON_ICO_PATH):
            self.setWindowIcon(QIcon(ICON_ICO_PATH))
        self.setMinimumWidth(width)
        self.resize(width, height)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(content)
        # A keyboard-focusable scroll area (arrow keys scroll it): name it
        # after the dialog so a screen reader does not announce a blank pane.
        scroll.setAccessibleName(title)
        self._scroll = scroll
        outer.addWidget(scroll, 1)

        done_row = QWidget()
        dl = QHBoxLayout(done_row)
        dl.setContentsMargins(22, 12, 22, 18)
        dl.addStretch(1)
        self.done_btn = FocusRingButton(self.tr("Done"))
        self.done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.done_btn.clicked.connect(self.accept)
        f = QFont()
        f.setWeight(QFont.Weight.DemiBold)
        self.done_btn.setFont(f)
        dl.addWidget(self.done_btn)
        outer.addWidget(done_row)

        self.apply_theme(dark)

    def retranslate_ui(self):
        self.done_btn.setText(self.tr("Done"))

    def apply_theme(self, dark):
        tok = th.tokens(dark)
        self.setStyleSheet(f"QDialog {{ background-color: {tok['bg']}; }}")
        self.done_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {tok['acc_solid']}; color: #ffffff; border: none;
                border-radius: 6px; padding: 8px 26px; font-size: 13px;
            }}
            QPushButton:hover {{ background-color: {tok['acc_solid_hover']}; }}
            QPushButton:pressed {{ background-color: {tok['acc_solid_active']}; }}
        """)


class SettingsDialog(_ScrollableModalDialog):
    """Modal "Settings" window -- SETTINGS_DIALOG_WIDTH px minimum width
    (horizontally resizable, see _ScrollableModalDialog and that
    constant's own comment for why it's wider than the mockup's original
    560px), own titlebar ("Settings"), primary "Done" button bottom-right.
    Wraps SettingsTab's existing content widget, internally a
    SegmentedControl-driven
    QStackedWidget with four pages (Recognition / Privacy / Summarization /
    General) -- see settings_tab.py's module docstring."""

    def __init__(self, settings_tab, dark, parent=None):
        self.settings_tab = settings_tab
        super().__init__(settings_tab, self.tr("Settings"), SETTINGS_DIALOG_WIDTH, 780, dark, parent)

    def retranslate_ui(self):
        self.setWindowTitle(self.tr("Settings"))
        self._scroll.setAccessibleName(self.windowTitle())
        super().retranslate_ui()


class _PageScrollArea(SingleDirectionScrollArea):
    """Vertical-only scroll container for MainWindow's page (TaskTab).

    Why it exists: the page's natural height (~790-810 px, more with the
    hardware banner or the batch queue) is taller than a 1366x768 laptop at
    125 % scaling can show (~537 px of client area). Before this, the
    window pinned a 620 px minimum height, so its bottom -- the Log card --
    sat under the taskbar, and below ~800 px Qt squeezed the cards under
    their own minimums (the Log card was cut to half). Now the page always
    gets at least its own height and the window scrolls instead.

    qfluentwidgets' overlay scrollbar (12 px, painted on top of the
    viewport, theme from qfluentwidgets' setTheme(), which
    MainWindow._on_theme_toggled already calls) rather than a native one: it
    sits inside TaskTab's 26 px right margin, so the viewport keeps its
    full width and the window's minimum width doesn't grow when a scrollbar
    appears.

    A QScrollArea's own minimumSizeHint() ignores its widget, which would
    drop the page's per-locale minimum width (see TaskTab.minimumSizeHint)
    and let Qt clip buttons again; it is passed through here, and every
    layout change of the page re-reads it (eventFilter)."""

    def __init__(self, page, parent=None):
        super().__init__(parent, Qt.Orientation.Vertical)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setWidget(page)
        # The overlay scrollbar's 10 px arrow buttons are Tab stops with no
        # name and no focus indicator; the keyboard already scrolls this area
        # (arrows, PageUp/Down), so keep them out of the Tab order.
        for arrow in self.findChildren(QToolButton):
            arrow.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        page = self.widget()
        if page is None:
            return hint
        return QSize(page.minimumSizeHint().width() + 2 * self.frameWidth(), hint.height())

    def eventFilter(self, obj, event):
        # A language switch or a shown/hidden button re-lays out the page;
        # QScrollArea itself only updates its scroll range then, so the
        # window would keep a stale minimum width. Both layouts are
        # activated right here rather than through posted LayoutRequests:
        # the scroll area adds a hop between page and window, and without
        # this the window's minimum trailed the page's by an extra event
        # loop pass on every change.
        if obj is self.widget() and event.type() == QEvent.Type.LayoutRequest:
            if obj.layout() is not None:
                obj.layout().activate()
            self.updateGeometry()
            # Every layout between here and the window, innermost first (the
            # central widget is a container: update notice bar + this area).
            widget = self.parentWidget()
            while widget is not None:
                if widget.layout() is not None:
                    widget.layout().activate()
                if widget.isWindow():
                    break
                widget = widget.parentWidget()
        return super().eventFilter(obj, event)


class UpdateNoticeBar(QFrame):
    """Non-blocking notice above the page when the START-UP update check
    found a newer release (SettingsTab.updateAvailable; a manual check only
    updates Settings). Text + "Open release page" (SettingsTab.
    open_release_page: the fixed RELEASES_PAGE_URL) + "Close". Closing only
    hides it and writes nothing; it comes back with the next automatic
    check, never from the stored finding at start-up (Settings shows that).

    Showing it never takes focus or activates the window, so a running
    transcription or a typed field is not disturbed. The text wraps instead
    of widening the window (long locales); in ar the version number is
    isolated by the translation itself (LRI/PDI)."""

    def __init__(self, on_open, dark, parent=None):
        super().__init__(parent)
        self._version = ""
        self.setObjectName("UpdateNoticeBar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 8, 22, 8)
        lay.setSpacing(12)
        self.text_label = QLabel("")
        # Plain text only; the version is reduced to digits before it gets here.
        self.text_label.setTextFormat(Qt.TextFormat.PlainText)
        self.text_label.setWordWrap(True)
        lay.addWidget(self.text_label, 1)
        self.open_button = FocusRingButton("")
        self.open_button.clicked.connect(lambda *_: on_open())
        lay.addWidget(self.open_button)
        self.close_button = FocusRingButton("")
        self.close_button.clicked.connect(lambda *_: self.hide())
        lay.addWidget(self.close_button)
        self.retranslate_ui()
        self.apply_theme(dark)
        self.hide()

    def show_version(self, version):
        """Shows the bar for `version` ("X.Y.Z"); anything else is ignored."""
        if update_check.parse_version(version) is None:
            return
        self._version = version
        self.retranslate_ui()
        self.show()
        # Screen readers: the bar's accessible name is its message (set in
        # retranslate_ui); an Alert event makes it announced without moving
        # keyboard focus (focus stays where the user was).
        try:
            QAccessible.updateAccessibility(QAccessibleEvent(self, QAccessible.Event.Alert))
        except Exception:  # noqa: BLE001 -- best effort, never verified with Narrator [VERIFY]
            pass

    def retranslate_ui(self):
        #: Notice bar at the top of the main window after the weekly check.
        #: {version} is the new version, digits and dots like 0.2.0.
        message = self.tr("Scribby {version} is available.").format(version=self._version)
        self.text_label.setText(message)
        self.setAccessibleName(message)
        #: Notice bar button: opens the Scribby releases page on GitHub.
        self.open_button.setText(self.tr("Open release page"))
        self.open_button.setAccessibleName(self.open_button.text())
        #: Notice bar button: hides the notice (it returns after the next weekly check).
        self.close_button.setText(self.tr("Close"))
        #: Screen-reader name of the notice bar's "Close" button.
        self.close_button.setAccessibleName(self.tr("Close the update notice"))

    def apply_theme(self, dark):
        self._dark = dark
        tok = th.tokens(dark)
        # The accent stripe marks where the text starts: QSS sides are
        # physical, not mirrored, so in RTL (ar) it goes on the right.
        side = "right" if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else "left"
        self.setStyleSheet(
            f"QFrame#UpdateNoticeBar {{ background: {tok['card']}; border: none; "
            f"border-bottom: 1px solid {tok['line']}; border-{side}: 3px solid {tok['acc']}; }}"
            f"QLabel {{ color: {tok['fg']}; font-size: 13px; border: none; background: transparent; }}"
            f"QPushButton {{ background: {tok['btn']}; color: {tok['fg']}; border: 1px solid {tok['btnLine']}; "
            f"border-radius: 6px; padding: 4px 10px; font-size: 12px; }}"
            f"QPushButton:hover {{ background: {tok['btnHi']}; }}")

    def changeEvent(self, event):
        # A language switch to/from ar flips the app's layout direction.
        if event.type() == QEvent.Type.LayoutDirectionChange and hasattr(self, "_dark"):
            self.apply_theme(self._dark)
        super().changeEvent(event)


class MainWindow(QMainWindow):
    # Smallest client height. TaskTab scrolls (_PageScrollArea), so this is
    # only a usability floor, sized to fit the smallest common laptop setup,
    # 1366x768 at 150 % (~425 px of client area under the title bar).
    MIN_HEIGHT = 400

    # Upper bound on how long the hidden window keeps the process alive after
    # a close, waiting for background threads that can't be interrupted (see
    # closeEvent). Generous next to the normal case (a llama.cpp step, a
    # system scan: seconds), short enough that an app the user closed is
    # never left running for long.
    DEFERRED_CLOSE_TIMEOUT_MS = 60_000

    def __init__(self):
        super().__init__()
        self._deferred_close_timer = None
        settings = store.load_settings()
        self.dark = settings.get("theme", "dark") == "dark"
        self._output_dir = settings.get("output_dir", "")

        # Locale must be installed BEFORE any tab/dialog below is
        # constructed -- every self.tr("...") call in their __init__ paths
        # resolves against whatever translator is installed at the moment
        # it runs, not retroactively. self._installed_translators is the
        # list i18n.install_locale() handed back, passed straight into the
        # next call so it can uninstall exactly those before installing the
        # next locale's -- see i18n.install_locale()'s docstring.
        self._installed_translators = i18n.install_locale(
            QApplication.instance(), settings.get("ui_language", i18n.DEFAULT_UI_LOCALE))

        # "Scribby 0.1.0": the product name and the version from the single
        # source (scribby_version.py); not translatable, so no tr().
        self.setWindowTitle(version_text())
        # Height only: the minimum *width* is left to Qt's layout system,
        # which takes it from TaskTab.minimumSizeHint() (the content's real
        # minimum, 700 px floor; passed through _PageScrollArea) and keeps it
        # current across language switches. An explicit width here would
        # override that and let the window shrink below what long locales
        # need (see that method).
        self.setMinimumHeight(self.MIN_HEIGHT)
        if os.path.isfile(ICON_ICO_PATH):
            self.setWindowIcon(QIcon(ICON_ICO_PATH))

        setTheme(Theme.DARK if self.dark else Theme.LIGHT)

        self.settings_tab = SettingsTab(self._get_output_dir, dark=self.dark)
        self.settings_tab.themeToggled.connect(self._on_theme_toggled)
        self.settings_tab.uiLanguageChanged.connect(self._on_ui_language_changed)
        self.settings_dialog = SettingsDialog(self.settings_tab, self.dark, parent=self)

        self.task_tab = TaskTab(self.settings_tab, self._show_settings, dark=self.dark)
        self.task_tab.outputDirChanged.connect(self._on_output_dir_changed)

        self.page_scroll = _PageScrollArea(self.task_tab)
        self.page_scroll.setAccessibleName(self.task_tab.page_title.text())
        # The update notice sits above the scrolling page, hidden until the
        # start-up check (started by main(), never here) finds a newer
        # release; the container adds no margins of its own.
        self.update_bar = UpdateNoticeBar(self.settings_tab.open_release_page, self.dark)
        self.settings_tab.updateAvailable.connect(self.update_bar.show_version)
        central = QWidget()
        central_lay = QVBoxLayout(central)
        central_lay.setContentsMargins(0, 0, 0, 0)
        central_lay.setSpacing(0)
        central_lay.addWidget(self.update_bar)
        central_lay.addWidget(self.page_scroll, 1)
        self.setCentralWidget(central)

    # -------------------------------------------------------------- output dir plumbing

    def _get_output_dir(self):
        return self._output_dir

    def _on_output_dir_changed(self, text):
        self._output_dir = text

    def _show_settings(self):
        self.settings_dialog.apply_theme(self.dark)
        self.settings_dialog.exec()

    # -------------------------------------------------------------- UI language

    def _on_ui_language_changed(self, locale):
        # See i18n.install_locale()'s and this module's own docstring for
        # why a translator swap alone doesn't touch anything already on
        # screen -- every widget's own retranslate_ui() below re-runs its
        # setText(self.tr(...)) calls against the newly-installed
        # translator. Order doesn't matter between these calls (each only
        # touches its own widgets), but all of them must run -- a
        # forgotten one would leave that surface silently stuck in the
        # previous language until the app restarts.
        self._installed_translators = i18n.install_locale(
            QApplication.instance(), locale, self._installed_translators)
        self.settings_tab.retranslate_ui()
        self.task_tab.retranslate_ui()
        self.settings_dialog.retranslate_ui()
        self.update_bar.retranslate_ui()
        self.page_scroll.setAccessibleName(self.task_tab.page_title.text())

    # -------------------------------------------------------------- theme

    def _on_theme_toggled(self, dark):
        self.dark = dark
        setTheme(Theme.DARK if dark else Theme.LIGHT)
        self.settings_tab.apply_theme(dark)
        self.task_tab.apply_theme(dark)
        self.settings_dialog.apply_theme(dark)
        self.update_bar.apply_theme(dark)
        tok = th.tokens(dark)
        self.setStyleSheet(f"background-color: {tok['bg']};")

    # -------------------------------------------------------------- shutdown

    def closeEvent(self, event):
        # A Live recording in progress is never stopped silently (the user
        # must decide). Asked FIRST, before the prompts below call stop() on anything,
        # so answering No here leaves every running job untouched. Yes only
        # records the decision: the live threads are stopped further down, as
        # before (session_finished disconnected first, WAV kept, no batch
        # run). Default No: an accidental close keeps recording.
        if self._live_recording_in_progress():
            reply = QMessageBox.question(
                self, self.tr("Stop recording?"),
                self.tr(
                    "Scribby is still recording from your microphone. Closing Scribby stops the "
                    "recording. What was recorded so far is not transcribed: it stays in the temp "
                    "folder and is deleted automatically after %n hour(s).\n\n"
                    "Stop recording and close Scribby?",
                    "", live_capture.LIVE_FAILED_RETENTION_HOURS),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

        worker = self.task_tab._worker
        if worker is not None and worker.isRunning():
            reply = QMessageBox.question(
                self, self.tr("Transcription running"),
                self.tr("Transcription is still running. Stop it and close?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            worker.stop()

        summarize_worker = self.task_tab._summarize_worker
        if summarize_worker is not None and summarize_worker.isRunning():
            reply = QMessageBox.question(
                self, self.tr("Summary running"),
                self.tr(
                    "Summary generation is still running. Stop it and close?\n\n"
                    "It may take a few seconds to actually stop -- a single "
                    "in-progress generation step can't be interrupted instantly "
                    "(see SummarizeWorker.stop())."),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            summarize_worker.stop()

        # The close is decided from here on (no more prompts that could
        # cancel it). Set before any worker is stopped, so a queued signal
        # delivered after this method returns can't start new work (see
        # TaskTab._on_live_session_finished).
        self.task_tab.app_closing = True

        # ReDoS guard (QA, 2026-09-14) -- unlike
        # transcription/summarization above, redaction is a short, bounded
        # (RedactionWorker's own hard timeout) one-click export, not a
        # multi-minute job the user would expect a "still running, stop it?"
        # prompt for -- so this just stops it (best-effort kill of the child
        # process) rather than asking. Without this, closing the window
        # while a pathological custom pattern is still being redacted in the
        # child process would leave that process running as an orphan after
        # the GUI itself is gone, until its own timeout in the (now
        # nonexistent) parent thread would have fired.
        redaction_worker = self.task_tab._redaction_worker
        if redaction_worker is not None and redaction_worker.isRunning():
            redaction_worker.stop()
        # The Hugging Face access check (one bounded request, no child
        # process): cancel it, nothing starts after it. Its thread is waited
        # for below like the others (it returns within CHECK_TIMEOUT_SECONDS).
        self.task_tab._cancel_access_check()

        # C6 Phase 1 -- the same best-effort stop() calls already made above
        # for _worker/_summarize_worker/_redaction_worker, plus a bounded
        # wait: both live threads wind down within a fraction of a second
        # after stop() (process terminate / one 0.25 s capture block), and
        # exiting while either is still running would abort the process
        # ("QThread: Destroyed while thread is still running").
        live_transcribe_worker = self.task_tab._live_transcribe_worker
        if live_transcribe_worker is not None and live_transcribe_worker.isRunning():
            live_transcribe_worker.stop()
            live_transcribe_worker.wait(5000)
        live_capture_worker = self.task_tab._live_capture_worker
        if live_capture_worker is not None and live_capture_worker.isRunning():
            # Disconnected BEFORE stop() (2026-11-05, batch 4): once stopped,
            # the capture thread emits session_finished, which reaches the GUI
            # thread as a queued call -- after this method has already decided
            # to close -- and _on_live_session_finished() then started a batch
            # transcription (QThread + engine) in a closing app. A queued call
            # that was already posted is still delivered after disconnect(),
            # which is why this must come first. The WAV stays where it is
            # (kept, like after a cancelled run; swept at a later startup).
            try:
                live_capture_worker.session_finished.disconnect(self.task_tab._on_live_session_finished)
            except (RuntimeError, TypeError, AttributeError) as e:
                logger.debug("session_finished was not connected: %s", e)
            live_capture_worker.stop()
            live_capture_worker.wait(5000)

        # Live window's own one-off summary worker (product feedback
        # 2026-09-23) -- same best-effort stop, no confirmation prompt, as
        # redaction_worker above: a short, bounded action, not a multi-
        # minute job worth a "still running, stop it?" prompt.
        live_summarize_worker = self.task_tab._live_summarize_worker
        if live_summarize_worker is not None and live_summarize_worker.isRunning():
            live_summarize_worker.stop()

        # 2026-11-05 (child processes must not outlive the app): end every child
        # process the workers still own -- with their whole process trees --
        # including the system scan, which used to be left running. Their
        # threads then return within moments without reporting a result.
        # Done only here, after the "Stop it and close?" prompts, so
        # answering No never ends anything.
        try:
            import workers
            workers.terminate_child_processes()
        except Exception:  # noqa: BLE001 -- must not block the close
            logger.exception("Could not end child processes at close.")

        # Threads that exit within moments once stopped (engine terminated /
        # redaction child killed) -- a bounded wait, like the live ones above.
        for stopped in (self.task_tab._worker, self.task_tab._redaction_worker):
            if isinstance(stopped, QThread) and stopped.isRunning():
                stopped.wait(5000)

        self.task_tab._persist()

        # 2026-11-03 (defect F): what is STILL running can't be interrupted
        # -- an in-flight llama.cpp call (summaries; stop() only prevents the
        # next chunk) or a system-scan thread still returning after its child
        # process was ended above. Exiting now would destroy those QThreads under
        # the running thread ("QThread: Destroyed while thread is still
        # running", abnormal exit). Instead the window disappears at once and
        # the process quits by itself as soon as the last one finishes,
        # bounded by DEFERRED_CLOSE_TIMEOUT_MS. Not a second "are you sure"
        # prompt: the user has already decided to close.
        still_running = self._running_background_threads()
        if still_running:
            event.ignore()
            self._defer_close_until_finished(still_running)
            return
        event.accept()

    def _live_recording_in_progress(self):
        """The microphone is being recorded right now: the capture thread
        runs and no Stop is already settling (after Stop the WAV is being
        closed and the session handed over -- nothing left to ask about)."""
        tt = self.task_tab
        capture = tt._live_capture_worker
        return capture is not None and capture.isRunning() and not tt._live_stopping

    def _running_background_threads(self):
        """Every QThread this window's components may still own. Only real
        QThreads count -- they are what Qt aborts on when destroyed while
        running."""
        tt = self.task_tab
        candidates = [
            tt._worker, tt._summarize_worker, tt._redaction_worker,
            tt._live_transcribe_worker, tt._live_capture_worker, tt._live_summarize_worker,
            tt._access_check_worker,
        ]
        # Batch workers whose result already arrived (no longer busy, so no
        # "still running, stop it?" prompt above) but whose thread is still
        # returning from run() -- see TaskTab._finishing_threads.
        candidates += list(tt._finishing_threads)
        candidates += list(self.settings_tab._workers)
        return [t for t in candidates if isinstance(t, QThread) and t.isRunning()]

    def _defer_close_until_finished(self, threads):
        if self._deferred_close_timer is None:
            for widget in QApplication.topLevelWidgets():
                if widget is not self and widget.isVisible():
                    widget.hide()
            self.hide()
            logger.info("Window closed; waiting for %d background thread(s) before exiting.", len(threads))
            self._deferred_close_timer = QTimer(self)
            self._deferred_close_timer.setSingleShot(True)
            self._deferred_close_timer.timeout.connect(self._on_deferred_close_timeout)
            self._deferred_close_timer.start(self.DEFERRED_CLOSE_TIMEOUT_MS)
        for thread in threads:
            thread.finished.connect(self._finish_deferred_close)
        # A thread may have finished between the check and the connect.
        self._finish_deferred_close()

    def _finish_deferred_close(self):
        if self._deferred_close_timer is None or self._running_background_threads():
            return
        self._deferred_close_timer.stop()
        self._quit_application()

    def _on_deferred_close_timeout(self):
        running = self._running_background_threads()
        if not running:
            self._quit_application()
            return
        logger.warning(
            "%d background thread(s) still running %d s after the window was closed -- exiting anyway.",
            len(running), self.DEFERRED_CLOSE_TIMEOUT_MS // 1000)
        self._force_exit()

    def _quit_application(self):
        QApplication.quit()

    def _force_exit(self):
        # os._exit, not sys.exit/quit: normal interpreter shutdown would
        # destroy the still-running QThread objects and abort with Qt's
        # fatal error anyway. Settings were already persisted above.
        # Child processes are ended first (2026-11-05): os._exit would
        # otherwise orphan any that were spawned after closeEvent() or that
        # could not be put in a kill-on-close job (see workers.py).
        try:
            import workers
            workers.terminate_child_processes()
        except Exception:  # noqa: BLE001 -- nothing may stop the exit itself
            logger.exception("Could not end child processes before exiting.")
        os._exit(0)


# ------------------------------------------------------------------ initial window geometry

# Client-area size the window opens at when the screen has room for it.
DEFAULT_WINDOW_SIZE = QSize(932, 800)
# Frame allowance (title bar + resize borders, logical px) for the first
# placement, made before the native frame exists. Windows 11's own frame
# is ~31/8/8/8 px at any scale factor once Qt converts to logical pixels.
FALLBACK_FRAME_MARGINS = QMargins(8, 31, 8, 8)


def fit_window_geometry(available, preferred, minimum, frame):
    """Client-area rect for a top-level window: `preferred` shrunk to fit
    `available` (a screen's availableGeometry(), i.e. without the taskbar)
    together with its `frame`, but never below `minimum`, centred. If even
    the minimum doesn't fit, the frame is pinned to the available area's
    top-left so the title bar stays reachable (the overflow goes off the
    bottom/right edge, where it can still be dragged back from).

    The bug this replaces: main() opened a fixed 932x800 client area, whose
    bottom -- the Log card -- landed under the taskbar on a 1366x768 laptop
    (~728 px available height)."""
    room_w = available.width() - frame.left() - frame.right()
    room_h = available.height() - frame.top() - frame.bottom()
    w = max(minimum.width(), min(preferred.width(), room_w))
    h = max(minimum.height(), min(preferred.height(), room_h))
    outer_w = w + frame.left() + frame.right()
    outer_h = h + frame.top() + frame.bottom()
    x = available.left() + max(0, (available.width() - outer_w) // 2)
    y = available.top() + max(0, (available.height() - outer_h) // 2)
    return QRect(x + frame.left(), y + frame.top(), w, h)


def place_on_screen(win, preferred=DEFAULT_WINDOW_SIZE, available=None):
    """Sizes and positions `win` with fit_window_geometry() on its screen.
    `available` overrides the screen's availableGeometry() (tests). The
    window doesn't persist its geometry between sessions (nothing in
    store.DEFAULT_SETTINGS), so `preferred` is always the default size."""
    if available is None:
        screen = win.screen() or QGuiApplication.primaryScreen()
        available = screen.availableGeometry()
    outer, inner = win.frameGeometry(), win.geometry()
    frame = QMargins(inner.left() - outer.left(), inner.top() - outer.top(),
                     outer.right() - inner.right(), outer.bottom() - inner.bottom())
    if frame.isNull():
        frame = FALLBACK_FRAME_MARGINS
    # Per dimension, an explicit minimum (MainWindow's setMinimumHeight)
    # wins over the layout's hint, exactly as Qt itself resolves it; an
    # unset one (0, the width) falls back to the content's real minimum.
    hint = win.minimumSizeHint()
    minimum = QSize(win.minimumWidth() or hint.width(), win.minimumHeight() or hint.height())
    client = fit_window_geometry(available, preferred, minimum, frame)
    win.resize(client.size())
    # move() positions a top-level window's *frame*, resize() its client area.
    win.move(client.left() - frame.left(), client.top() - frame.top())


def set_process_app_user_model_id(app_id: str = APP_USER_MODEL_ID) -> bool:
    """Give this process its taskbar identity; call before any window exists.

    True when Windows accepted it. Off Windows, or when the call fails, it
    returns False and changes nothing: the only cost is a separate taskbar
    icon, so a failure must never stop the app from starting.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        result = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception as exc:  # noqa: BLE001 -- cosmetic, must never block startup
        logger.debug("AppUserModelID not set: %s", type(exc).__name__)
        return False
    # An HRESULT: negative means failure.
    if isinstance(result, int) and result < 0:
        logger.debug("AppUserModelID not set: HRESULT %#010x", result & 0xFFFFFFFF)
        return False
    return True


def main():
    # Before any window exists: the same ID as the Scribby.lnk shortcuts, so
    # the window groups with them on the taskbar (T16 finding 21).
    set_process_app_user_model_id()
    app = QApplication(sys.argv)
    # Previous sessions' raw live audio (consent text: kept only to produce
    # that session's transcript, or up to LIVE_FAILED_RETENTION_HOURS after
    # a failed/cancelled run) -- a WAV past that limit, or anything left by
    # a crash. Only Scribby's own leftover names, best-effort; see
    # live_capture.sweep_stale_live_leftovers(). Here rather than in
    # MainWindow so constructing a window in tests never touches the real
    # %TEMP%; for the same reason the in-app periodic check is started here.
    live_capture.sweep_stale_live_leftovers(LIVE_RECORDINGS_TEMP_DIR, tempfile.gettempdir())
    win = MainWindow()
    win.task_tab.start_live_retention_checks()
    # Twice: before show() the native frame doesn't exist yet, so the first
    # pass reserves FALLBACK_FRAME_MARGINS and the window is mapped inside
    # the screen from the start; after show() the real frame is known and
    # the second pass makes the fit exact -- still before the first paint.
    place_on_screen(win)
    win.show()
    place_on_screen(win)
    # The weekly update check (update_check.py): here, not in MainWindow, so
    # constructing a window in tests makes no request. Runs in a worker
    # thread, never delays the window; off switch, Offline mode and the due
    # date are checked inside (nothing is started then).
    win.settings_tab.start_update_check(auto=True)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
