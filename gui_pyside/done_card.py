# coding: utf-8
"""The "Transcript ready" card TaskTab shows after a successful run. TaskTab
owns the state and the action buttons; this module only lays them out."""
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from widgets import Card, LinkButton, TrailingFlowLayout


class _LeadingFlowLayout(TrailingFlowLayout):
    """TrailingFlowLayout's wrapping, with every line at the leading edge."""

    def _do_layout(self, rect, apply):
        height = super()._do_layout(rect, apply)
        if apply:
            rtl = self.parentWidget().layoutDirection() == Qt.LayoutDirection.RightToLeft
            for line in self._lines(rect.width()):
                first = line[0].geometry()
                dx = rect.right() - first.right() if rtl else rect.left() - first.left()
                for item in line:
                    item.setGeometry(item.geometry().translated(dx, 0))
        return height


class DoneCard(Card):
    detailsToggled = Signal(bool)

    def __init__(self, tok, name_label, parent=None):
        """`name_label`: an empty task_tab.ElidingLabel, passed in because
        task_tab imports this module."""
        super().__init__(tok, parent)
        self._primary = None
        self._others = []
        self._accent = True
        self._empty = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(0)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.check_label = QLabel("✓")
        self.title_label = QLabel()
        title_row.addWidget(self.check_label)
        title_row.addWidget(self.title_label)
        title_row.addStretch(1)
        lay.addLayout(title_row)
        lay.addSpacing(4)

        run_row = QHBoxLayout()
        run_row.setSpacing(6)
        self.name_label = name_label
        self.separator_label = QLabel("·")
        self.elapsed_label = QLabel()
        for w in (self.name_label, self.separator_label, self.elapsed_label):
            run_row.addWidget(w)
        run_row.addStretch(1)
        lay.addLayout(run_row)
        lay.addSpacing(12)

        self._primary_row = QHBoxLayout()
        lay.addLayout(self._primary_row)
        lay.addSpacing(10)
        self._others_row = _LeadingFlowLayout(h_spacing=8, v_spacing=6)
        lay.addLayout(self._others_row)
        lay.addSpacing(12)

        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.summary_label.setContentsMargins(0, 0, 0, 8)
        self.summary_label.setVisible(False)
        lay.addWidget(self.summary_label)

        self.details_btn = LinkButton("")
        self.details_btn.setCheckable(True)  # screen readers get the open/closed state
        self.details_btn.toggled.connect(self._on_details_toggled)
        lay.addWidget(self.details_btn, 0, Qt.AlignmentFlag.AlignLeading)

        self.retranslate_ui()
        self.apply_theme(tok)

    def set_run(self, file_name, elapsed, empty=False):
        """`empty`: the run succeeded but the transcript has no rows."""
        self.name_label.setText(file_name)
        self.elapsed_label.setText(elapsed)
        self._empty = empty
        self._update_title()

    def _update_title(self):
        if self._empty:
            #: Title of the result card: the run succeeded, but no speech was
            #: found, so the transcript has no text.
            title = self.tr("The transcript is empty")
        else:
            #: Title of the card shown after a transcription finished successfully.
            title = self.tr("Transcript ready")
        self.title_label.setText(title)

    def set_summary_line(self, text):
        self.summary_label.setText(text)
        self.summary_label.setVisible(bool(text))

    def adopt_actions(self, primary, others):
        self._primary, self._others = primary, list(others)
        self._primary_row.addWidget(primary)
        self._primary_row.addStretch(1)
        for btn in self._others:
            self._others_row.addWidget(btn)
        self._style_actions()

    def set_accent(self, accent):
        """False while Start or Stop is the page's main action instead."""
        if accent != self._accent:
            self._accent = accent
            self._style_actions()

    def details_shown(self):
        return self.details_btn.isChecked()

    def set_details_shown(self, shown):
        self.details_btn.setChecked(shown)

    def _on_details_toggled(self, shown):
        self._update_details_text()
        self.detailsToggled.emit(shown)

    def _update_details_text(self):
        closed = "◂" if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else "▸"
        name = self.tr("Details")
        self.details_btn.setText(f"{'▾' if self.details_shown() else closed}  {name}")
        self.details_btn.setAccessibleName(name)

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.Type.LayoutDirectionChange:
            self._update_details_text()

    def retranslate_ui(self):
        self._update_title()
        self._update_details_text()

    def _style_actions(self):
        tok = self._tok
        outline = f"""
            QPushButton {{
                background: transparent; color: {tok['acc']}; border: 1px solid {tok['btnLine']};
                border-radius: 6px; padding: 5px 12px; font-size: 12px; font-weight: 600;
            }}
            QPushButton:hover {{ background: {tok['btn']}; }}
            QPushButton:disabled {{ color: {tok['dis']}; border-color: {tok['line2']}; }}
        """
        for btn in self._others:
            btn.setStyleSheet(outline)
        if self._primary is None:
            return
        # The same 1 px border in both looks, so the button keeps its size.
        size = "border-radius: 6px; padding: 8px 22px; font-size: 13.5px; font-weight: 600;"
        if self._accent:
            look = f"""
                QPushButton {{ background: {tok['acc_solid']}; color: #ffffff;
                               border: 1px solid {tok['acc_solid']}; {size} }}
                QPushButton:hover {{ background: {tok['acc_solid_hover']}; }}
                QPushButton:pressed {{ background: {tok['acc_solid_active']}; }}
            """
        else:
            look = f"""
                QPushButton {{ background: {tok['btn']}; color: {tok['fg']};
                               border: 1px solid {tok['btnLine']}; {size} }}
                QPushButton:hover {{ background: {tok['btnHi']}; }}
            """
        self._primary.setStyleSheet(look + f"""
            QPushButton:disabled {{ background: {tok['seg']}; color: {tok['dis']}; border-color: {tok['seg']}; }}
        """)

    def apply_theme(self, tok):
        super().apply_theme(tok)
        self._tok = tok
        if not hasattr(self, "details_btn"):
            return  # Card.__init__ calls this before the widgets exist
        plain = "border: none; background: transparent;"
        self.check_label.setStyleSheet(f"color: {tok['success']}; font-size: 16px; font-weight: 700; {plain}")
        self.title_label.setStyleSheet(f"color: {tok['fg']}; font-size: 15px; font-weight: 600; {plain}")
        for lbl in (self.name_label, self.separator_label, self.elapsed_label, self.summary_label):
            lbl.setStyleSheet(f"color: {tok['fg2']}; font-size: 12.5px; {plain}")
        self.details_btn.apply_theme(tok)
        self._style_actions()
