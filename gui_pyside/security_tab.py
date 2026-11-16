# coding: utf-8
"""
Security & Updates screen content -- split out of settings_tab.py (see that
module's own docstring for why: "Security & Updates" doesn't conceptually
belong under Settings). Mirrors settings_tab.py's SettingsTab shape: this
module builds the *content widget*; main.py wraps it in its own modal
QDialog ("Security & Updates", parallel to the Settings dialog) rather than
hosting it as a tab or a sub-section of Settings. The widget itself doesn't
know it's inside a dialog, same reasoning as SettingsTab.

Subprocess wiring (security_check.py via workers.py, settings.json via
store.py) is unchanged from the previous settings_tab.py-hosted build --
only the module boundary moved.

"Offline mode" switch (settings key `security_offline`, default off): ONE switch
for the whole check, not per host. When on, every security_check.py run this tab
starts -- "Check now", the 24 h auto-check, the re-scan after a fix, the re-scan
triggered by flipping the switch itself -- gets `--offline`, which makes the
script skip every network check (see security_check.py's module docstring). The
result carries `"offline": true`, which _render_security() uses to avoid ever
showing "All clear" for a run that skipped its network checks; results cached
by older builds have no such key and are treated as online runs.
"""
import os
import subprocess
import time
import webbrowser

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import store
import theme as th
from widgets import Card, HelpIcon, SectionHeader, ToggleSwitch
from workers import SecurityCheckWorker

SECURITY_CHECK_INTERVAL_SEC = 24 * 3600


class FindingCard(QFrame):
    """Security finding -- warning cards in the mockup (`--warnBg`/
    `--warnLine`/`--warnIcon`). "critical" findings (this app's own
    severity level; the spec's two example cards are both "warning") get a
    red variant built from the fixed Stop color instead -- the spec is
    silent on a distinct critical style, and collapsing critical into the
    same amber look as a plain warning would lose a real signal the old
    build had, so this keeps that distinction rather than dropping it."""

    def __init__(self, finding, tok, on_fix, on_manual, parent=None):
        super().__init__(parent)
        self.finding = finding
        severity = finding.get("severity", "warning")
        self.setFrameShape(QFrame.Shape.NoFrame)

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 12, 16, 12)
        row.setSpacing(11)

        icon = QLabel("▲")
        icon.setFixedWidth(16)
        icon.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        row.addWidget(icon)

        body = QVBoxLayout()
        body.setSpacing(3)
        title = QLabel(finding.get("title", "Untitled finding"))
        title.setWordWrap(True)
        tf = QFont()
        tf.setPointSize(9)
        tf.setWeight(QFont.Weight.DemiBold)
        title.setFont(tf)
        body.addWidget(title)

        # security_check.py tags pip-audit findings with which venv they
        # came from ("venv312" the CUDA/engine env, or "venv_gui" the
        # PySide6 GUI env) — same package name can be independently
        # vulnerable in both, so this label is the only thing telling them
        # apart once merged into one findings list.
        venv_badge = None
        venv = finding.get("venv")
        if venv:
            venv_badge = QLabel(venv)
            vbf = QFont()
            vbf.setPointSize(8)
            venv_badge.setFont(vbf)
            body.addWidget(venv_badge)

        expl = QLabel(finding.get("explanation", ""))
        expl.setWordWrap(True)
        body.addWidget(expl)

        btn = None
        if finding.get("fix_type") == "auto" and finding.get("fix_command"):
            btn = QPushButton(finding.get("fix_label") or self.tr("Fix"))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda: on_fix(finding))
        elif finding.get("manual_action"):
            btn = QPushButton(self.tr("How to fix →"))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda: on_manual(finding))
        if btn is not None:
            body.addWidget(btn, 0, Qt.AlignmentFlag.AlignLeft)

        row.addLayout(body, 1)

        if severity == "critical":
            bg, line, icon_color, expl_color = th.rgba(th.STOP, 0.10), th.rgba(th.STOP, 0.4), th.STOP, th.rgba(th.STOP, 0.85)
        else:
            bg, line, icon_color, expl_color = tok["warnBg"], tok["warnLine"], tok["warnIcon"], tok["warnFg"]
        self.setStyleSheet(f"FindingCard {{ border: 1px solid {line}; border-radius: 8px; background: {bg}; }}")
        icon.setStyleSheet(f"color: {icon_color}; border: none; background: transparent; font-size: 12px;")
        title.setStyleSheet(f"color: {tok['fg']}; border: none; background: transparent; font-size: 12.5px;")
        if venv_badge is not None:
            venv_badge.setStyleSheet(
                f"color: {expl_color}; background: transparent; border: none; "
                f"font-family: 'Cascadia Mono', Consolas; font-size: 10px; letter-spacing: 0.3px;"
            )
        expl.setStyleSheet(f"color: {expl_color}; font-size: 11.5px; border: none; background: transparent;")
        if btn is not None:
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: 1px solid {tok['warnBtnLine']}; border-radius: 5px; padding: 4px 11px;
                    font-size: 11.5px; color: {tok['fg']}; background: {tok['warnBtn']};
                }}
                QPushButton:hover {{ background: {tok['btnHi']}; }}
            """)


class FixWorker(QThread):
    """Runs a user-confirmed fix command (`pip install ...`, see
    confirm_and_fix).

    Deliberately NOT started through workers._spawn_child(), so closing the
    app (terminate_child_processes()) or the GUI dying (kill-on-close job)
    never kills it (SYSTEM-BOUNDARY.md section 2a, 2026-11-05). pip moves
    the old version of a package aside, installs the new one, and only then
    commits or rolls back -- in Python code (pip/_internal/req/__init__.py,
    StashedUninstallPathSet in req_uninstall.py). A process kill skips both
    steps and can leave venv312 with the package half-installed and its
    stash ("~name" folders) in site-packages, which breaks transcription.
    A fix the user asked for is therefore left to finish on its own, even
    after the app has closed."""
    done = Signal(int, str)

    def __init__(self, fix_command, parent=None):
        super().__init__(parent)
        self.fix_command = fix_command

    def run(self):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        try:
            proc = subprocess.run(
                self.fix_command, capture_output=True, text=True,
                encoding="utf-8", errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW, env=env,
            )
            self.done.emit(proc.returncode, (proc.stdout or "") + (proc.stderr or ""))
        except Exception as e:
            self.done.emit(-1, f"Failed to start: {e}")


class SecurityTab(QWidget):
    securityChanged = Signal()

    def __init__(self, get_output_dir, dark=True, parent=None):
        super().__init__(parent)
        self._get_output_dir = get_output_dir
        self.dark = dark
        self.settings = store.load_settings()
        self._workers = []  # keep QThread refs alive while running

        self._build_ui()

        self._render_security(self.settings.get("security_result"))
        last_check = self.settings.get("security_last_check")
        if last_check is None or (time.time() - last_check > SECURITY_CHECK_INTERVAL_SEC):
            self.start_security_check()

    # -------------------------------------------------------------- build

    def _build_ui(self):
        tok = th.tokens(self.dark)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 2, 22, 22)
        outer.setSpacing(18)

        self.title_lbl = QLabel(self.tr("Security & Updates"))
        tf = QFont()
        tf.setPointSize(14)
        tf.setWeight(QFont.Weight.DemiBold)
        self.title_lbl.setFont(tf)
        outer.addWidget(self.title_lbl)

        # ---- Offline mode ---------------------------------------------
        self.offline_card = Card(tok)
        offline_lay = QHBoxLayout(self.offline_card)
        offline_lay.setContentsMargins(18, 10, 18, 10)
        offline_lay.setSpacing(14)

        offline_col = QVBoxLayout()
        offline_col.setSpacing(1)
        offline_label_row = QHBoxLayout()
        offline_label_row.setSpacing(6)
        self.offline_label = QLabel(self.tr("Offline mode"))
        self.offline_label.setWordWrap(True)
        offline_label_row.addWidget(self.offline_label)
        self.offline_help = HelpIcon(self._offline_help_text(), tok)
        offline_label_row.addWidget(self.offline_help)
        offline_label_row.addStretch(1)
        offline_col.addLayout(offline_label_row)
        self.offline_sub = QLabel(self.tr("Don't contact any server during the security check"))
        self.offline_sub.setWordWrap(True)
        offline_col.addWidget(self.offline_sub)
        offline_lay.addLayout(offline_col, 1)

        self.offline_switch = ToggleSwitch(tok)
        self.offline_switch.setChecked(self._offline_enabled())
        self.offline_switch.toggled.connect(self._on_offline_toggled)
        offline_lay.addWidget(self.offline_switch)
        outer.addWidget(self.offline_card)

        # ---- Security -------------------------------------------------
        sec_col = QVBoxLayout()
        sec_col.setSpacing(8)
        self.hdr_security = SectionHeader(
            self.tr("Security & updates"), tok, link_text=self.tr("Check now"),
            on_link=self.start_security_check)
        sec_col.addWidget(self.hdr_security)

        self.security_inner = QVBoxLayout()
        self.security_inner.setSpacing(8)
        sec_col.addLayout(self.security_inner)
        outer.addLayout(sec_col)

        outer.addStretch(1)

        self.apply_theme(self.dark)

    # -------------------------------------------------------------- offline mode

    def _offline_help_text(self):
        # A plain literal inside self.tr() (not a dict lookup) so
        # pyside6-lupdate extracts it, same rule as settings_tab.py's help texts.
        return self.tr(
            "When on, the security check makes no network requests at all: the "
            "vulnerability scan (osv.dev), the outdated-packages check (PyPI), the "
            "FFmpeg CVE lookup (NVD) and the Hugging Face token/model-access checks "
            "are skipped and shown as \"skipped\". Only local checks run, so this is "
            "NOT a full security check. Turn it off to run every check."
        )

    def _offline_enabled(self):
        return self.settings.get("security_offline", False) is True

    def _on_offline_toggled(self, checked):
        self.settings["security_offline"] = bool(checked)
        self._persist()
        # Re-run right away so the panel reflects the new mode instead of
        # showing a stale result from the other one for up to 24 h. A check
        # still running in the old mode is dropped in _on_security_done().
        self.start_security_check()

    # -------------------------------------------------------------- settings I/O

    def _persist(self):
        # Read-modify-write against the file rather than the long-lived
        # self.settings cache -- same reasoning as SettingsTab._persist()/
        # TaskTab._persist(): TaskTab, SettingsTab and SecurityTab are three
        # independent components each free to save at any time, and each
        # only ever *sets* the keys it owns here (security_last_check/
        # security_result/security_offline -- everything else belongs to one
        # of the other two), so writing self.settings back verbatim would silently
        # clobber whatever another component saved last with this tab's
        # stale in-memory copy of those fields. self.settings is refreshed
        # to the merged result afterwards so this tab's own reads stay
        # accurate and pick up the other components' latest fields too.
        s = store.load_settings()
        s["security_last_check"] = self.settings.get("security_last_check")
        s["security_result"] = self.settings.get("security_result")
        s["security_offline"] = self._offline_enabled()
        store.save_settings(s)
        self.settings = s

    # -------------------------------------------------------------- security

    def start_security_check(self):
        self.hdr_security.set_extra(self.tr("Checking dependencies and environment… (may take a minute)"), th.tokens(self.dark))
        self.hdr_security.link.setEnabled(False)
        worker = SecurityCheckWorker(self._get_output_dir() or "", offline=self._offline_enabled())
        worker.done.connect(lambda result: self._on_security_done(result, worker))
        # Released on its own QThread.finished, not in the done handler:
        # done is emitted from inside run(), so the thread is still running
        # when that handler executes (see TaskTab._release_finished_thread).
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

    def _on_security_done(self, result, worker):
        if worker.offline != self._offline_enabled():
            # Started before the user flipped the offline switch: its result
            # describes the other mode. The re-check the flip started replaces
            # it, so it is neither saved nor rendered.
            return
        self.hdr_security.link.setEnabled(True)
        self.settings["security_last_check"] = time.time()
        self.settings["security_result"] = result
        self._persist()
        self._render_security(result)
        self.securityChanged.emit()

    def _clear_security(self):
        while self.security_inner.count():
            item = self.security_inner.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _render_security(self, result):
        tok = th.tokens(self.dark)
        self._clear_security()

        if result is None:
            lbl = QLabel(self.tr("Check hasn't run yet"))
            lbl.setStyleSheet(f"color: {tok['fg5']}; font-size: 12.5px;")
            self.security_inner.addWidget(lbl)
            self.hdr_security.set_extra("", tok)
            return

        if result.get("error"):
            lbl = QLabel(self.tr("Check failed: {error}").format(error=result['error']))
            lbl.setStyleSheet(f"color: {tok['stop']}; font-size: 12.5px;")
            self.security_inner.addWidget(lbl)
            self.hdr_security.set_extra(self.tr("check failed"), tok)
            return

        findings = result.get("findings", [])
        n_critical = sum(1 for f in findings if f.get("severity") == "critical")
        n_warning = sum(1 for f in findings if f.get("severity") == "warning")

        if not findings:
            lbl = QLabel(self.tr("✓ No issues found"))
            lbl.setStyleSheet(f"color: {tok['success']}; font-size: 12.5px;")
            self.security_inner.addWidget(lbl)
        else:
            for finding in findings:
                self.security_inner.addWidget(
                    FindingCard(finding, tok, self.confirm_and_fix, self.show_manual_fix))

        if result.get("outdated_count", 0):
            self.security_inner.addWidget(self._build_outdated_card(result, tok))
        # venv_gui's outdated-packages info lives under its own key (see
        # security_check.py's main()) rather than being merged into the
        # venv312 numbers above — kept as a separate card so it isn't
        # silently folded into a single, misleading count.
        venv_gui_outdated = result.get("venv_gui")
        if not isinstance(venv_gui_outdated, dict):
            venv_gui_outdated = {}
        if venv_gui_outdated.get("outdated_count", 0):
            self.security_inner.addWidget(
                self._build_outdated_card(venv_gui_outdated, tok, label="venv_gui"))

        last_check = self.settings.get("security_last_check")
        # %n-based plurals (feature-roadmap.md C4a -- see i18n.py/
        # ui-localization-plan.md for how Qt resolves these per-locale:
        # English's one/other vs Russian's one/few/many) rather than a
        # naive count==1 ternary, which would be wrong for Russian.
        ago = self.tr(" (checked %n hour(s) ago)", "", int((time.time() - last_check) / 3600)) if last_check else ""
        if n_critical or n_warning:
            summary = self.tr("%n finding(s)", "", len(findings))
        elif result.get("offline") is True:
            # Never "All clear" for a run whose network checks were skipped:
            # those are info findings, so the counts above can't tell.
            summary = self.tr("Offline — network checks skipped")
        else:
            summary = self.tr("All clear")
        if n_critical:
            summary += self.tr(", %n critical", "", n_critical)
        if n_warning:
            summary += self.tr(", %n warning(s)", "", n_warning)
        self.hdr_security.set_extra(summary + ago, tok)

    def _build_outdated_card(self, outdated_info, tok, label=None):
        """`outdated_info` is a dict shaped like {"outdated_count",
        "outdated_sample", "outdated_fix_command", "outdated_fragile"} —
        either the top-level `result` (venv312) or `result["venv_gui"]`,
        which mirror the same shape by design (see security_check.py's
        _build_outdated_section())."""
        count = outdated_info.get("outdated_count", 0)
        packages = outdated_info.get("outdated_sample", []) or []

        card = Card(tok)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(9)

        head = QHBoxLayout()
        title_text = (self.tr("Outdated packages ({label}) — {count}").format(label=label, count=count)
                      if label else self.tr("Outdated packages — {count}").format(count=count))
        title = QLabel(title_text)
        title.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; font-weight: 600; border: none; background: transparent;")
        head.addWidget(title)
        head.addStretch(1)

        fix_command = outdated_info.get("outdated_fix_command")
        if fix_command:
            n_safe = max(len(fix_command) - 5, 0)
            btn = QPushButton(self.tr("Update {n}").format(n=n_safe))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: 1px solid {tok['btnLine']}; border-radius: 5px; padding: 4px 11px;
                    font-size: 11.5px; color: {tok['fg']}; background: {tok['btn']};
                }}
                QPushButton:hover {{ background: {tok['btnHi']}; }}
            """)
            btn.clicked.connect(lambda: self.confirm_and_fix({
                "title": self.tr("Update outdated packages"),
                "explanation": self.tr(
                    "Updates packages whose versions in this project aren't pinned to a specific GPU/CUDA configuration."),
                "fix_command": fix_command,
                "fix_label": self.tr("Update"),
                "risky": False,
            }))
            head.addWidget(btn)
        lay.addLayout(head)

        if packages:
            from qfluentwidgets import FlowLayout
            chips_wrap = QWidget()
            flow = FlowLayout(chips_wrap, needAni=False)
            flow.setContentsMargins(0, 0, 0, 0)
            flow.setHorizontalSpacing(5)
            flow.setVerticalSpacing(5)
            for pkg in packages:
                if isinstance(pkg, dict):
                    text = f"{pkg.get('name', '?')} {pkg.get('version', '?')} → {pkg.get('latest_version', '?')}"
                else:
                    text = str(pkg)
                chip = QLabel(text)
                chip.setStyleSheet(
                    f"background: {tok['seg']}; color: {tok['fg4']}; border-radius: 4px; "
                    f"padding: 3px 8px; font-family: 'Cascadia Mono', Consolas; font-size: 10.5px;"
                )
                flow.addWidget(chip)
            lay.addWidget(chips_wrap)

        fragile = outdated_info.get("outdated_fragile") or []
        note_text = self.tr("Pinned to GPU/CUDA — update one at a time via “How to fix”.")
        if fragile:
            note_text += " (" + ", ".join(fragile) + ")"
        note = QLabel(note_text)
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {tok['fg5']}; font-size: 11px; border: none; background: transparent;")
        lay.addWidget(note)

        return card

    def confirm_and_fix(self, finding):
        cmd_text = " ".join(finding["fix_command"])
        msg = self.tr("This will run:\n\n{command}\n\n{explanation}").format(
            command=cmd_text, explanation=finding.get('explanation', ''))
        if finding.get("risky"):
            msg += self.tr(
                "\n\n⚠ This package's version was pinned deliberately for GPU/CUDA "
                "compatibility. After updating, click “Rescan” under “System” "
                "in Settings and confirm the GPU is still detected."
            )
        reply = QMessageBox.question(
            self, self.tr("Confirm fix"), msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return

        worker = FixWorker(finding["fix_command"])
        worker.done.connect(lambda code, output, w=worker: self._on_fix_done(code, output, w))
        worker.finished.connect(lambda w=worker: self._release_finished_worker(w))
        self._workers.append(worker)
        worker.start()

    def _on_fix_done(self, code, output, worker):
        if code != 0:
            QMessageBox.warning(
                self, self.tr("Fix failed"), output[-2000:] or self.tr("Exit code {code}").format(code=code))
        self.start_security_check()

    def show_manual_fix(self, finding):
        text = finding.get("manual_action", "")
        url = finding.get("manual_url")
        if url:
            reply = QMessageBox.question(
                self, self.tr("Manual action required"), text + self.tr("\n\nOpen {url} in your browser?").format(url=url),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                webbrowser.open(url)
        else:
            QMessageBox.information(self, self.tr("Manual action required"), text)

    # -------------------------------------------------------------- theme

    def apply_theme(self, dark):
        self.dark = dark
        tok = th.tokens(dark)
        self.setStyleSheet(f"background-color: {tok['bg']}; color: {tok['fg']};")
        self.title_lbl.setStyleSheet(f"color: {tok['fg']};")
        self.offline_card.apply_theme(tok)
        self.offline_label.setStyleSheet(f"color: {tok['fg']}; font-size: 12.5px; border: none; background: transparent;")
        self.offline_sub.setStyleSheet(f"color: {tok['fg5']}; font-size: 11px; border: none; background: transparent;")
        self.offline_help.apply_theme(tok)
        self.offline_switch.apply_theme(tok)
        self.hdr_security.apply_theme(tok)
        self._render_security(self.settings.get("security_result"))

    def retranslate_ui(self):
        """Re-runs this tab's static-chrome setText() calls -- see
        settings_tab.SettingsTab.retranslate_ui()'s docstring for why this
        step exists at all. FindingCard/outdated-package cards are rebuilt
        fresh by _render_security() below (same rebuild-on-every-render
        pattern _render_security already uses for a data refresh), so their
        own self.tr() calls just pick up the new locale automatically --
        they don't need a separate retranslate step. finding.get("title"/
        "explanation") text itself comes from security_check.py (a
        venv312/root module producing plain English strings, not gui_pyside
        UI chrome) and is intentionally NOT covered by this mechanism in
        this iteration -- see ui-localization-plan.md's scope section."""
        self.title_lbl.setText(self.tr("Security & Updates"))
        self.offline_label.setText(self.tr("Offline mode"))
        self.offline_sub.setText(self.tr("Don't contact any server during the security check"))
        self.offline_help.setToolTip(self._offline_help_text())
        self.hdr_security.title.setText(self.tr("Security & updates").upper())
        self.hdr_security.link.setText(self.tr("Check now"))
        self._render_security(self.settings.get("security_result"))
