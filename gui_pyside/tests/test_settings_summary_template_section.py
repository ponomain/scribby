# coding: utf-8
"""SettingsTab's "Summary template" combo (`_reload_template_combo()`), fixed
after a security audit: a template's label comes from a user-chosen filename,
so bidi controls are stripped from the item text and tooltip, and the
rich-text tooltip is HTML-escaped via wrap_tooltip()."""
from pathlib import Path

import pytest
from PySide6.QtCore import Qt

import summarize
from settings_tab import _elide_combo_item_text
from transcript_export import strip_bidi_controls
from widgets import wrap_tooltip

# The nine bidi override/embedding/isolate controls strip_bidi_controls() removes.
LRE, RLE, PDF_C, LRO, RLO = "‪", "‫", "‬", "‭", "‮"
LRI, RLI, FSI, PDI = "⁦", "⁧", "⁨", "⁩"
ALL_BIDI_CONTROLS = (LRE, RLE, PDF_C, LRO, RLO, LRI, RLI, FSI, PDI)


def _combo_index_for_key(combo, key):
    idx = combo.findData(key)
    assert idx >= 0, f"no combo item with userData={key!r}"
    return idx


# ---------------------------------------------------------------- bidi-override filename

@pytest.mark.parametrize("stem", [f"evil{RLO}resume.exe{PDI}report", f"{LRO}spoofed{PDF_C}"],
                         ids=["rlo_pdi", "lro_pdf"])
def test_reload_template_combo_strips_bidi_controls_from_user_template_label(
    main_window, monkeypatch, tmp_path, stem,
):
    """NTFS accepts these codepoints in a filename, so this goes through the
    real add_user_template(). The label must stay clean across a second
    reload too (the combo is rebuilt on settings load and every add)."""
    st = main_window.settings_tab
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", tmp_path / "user_templates")

    template_src = tmp_path / f"{stem}.md"
    template_src.write_text("## Overview\nSome content.\n", encoding="utf-8")
    info = summarize.add_user_template(template_src)
    # add_user_template() keeps the controls; sanitizing is the combo's job.
    assert any(ch in info.label for ch in ALL_BIDI_CONTROLS), "setup produced no bidi-control label"

    stripped_label = strip_bidi_controls(info.label)
    st._reload_template_combo(select_key=info.key)
    for _pass in ("first", "second"):
        idx = _combo_index_for_key(st.summary_template_combo, info.key)
        displayed_text = st.summary_template_combo.itemText(idx)
        tooltip = st.summary_template_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole)
        for ch in ALL_BIDI_CONTROLS:
            assert ch not in displayed_text, (_pass, ch, displayed_text)
            assert ch not in tooltip, (_pass, ch, tooltip)
        # The fix itself, not just the absence: the item text is the stripped
        # label after the combo's own elision.
        assert displayed_text == _elide_combo_item_text(st.summary_template_combo, stripped_label)
        assert tooltip == wrap_tooltip(stripped_label)
        st._reload_template_combo()


# ---------------------------------------------------------------- HTML/script-shaped label

# Windows rejects '<'/'>' in a filename, so this label cannot come from a real
# add_user_template(); list_templates() is faked to reach the combo directly.
_HOSTILE_LABEL = "<script>alert(document.cookie)</script>"


def _fake_list_templates_with_hostile_label(label):
    def _fake():
        return [
            summarize.SummaryTemplateInfo(
                key="default", label="Default (structured)",
                path=Path("unused-default.md"), is_builtin=True,
            ),
            summarize.SummaryTemplateInfo(
                key="hostile", label=label,
                path=Path("unused-hostile.md"), is_builtin=False,
            ),
        ]
    return _fake


def test_reload_template_combo_escapes_html_like_label_in_tooltip_only(main_window, monkeypatch):
    """The tooltip is rich text and must escape the label; the combo item
    text is plain text and must show it literally."""
    st = main_window.settings_tab
    monkeypatch.setattr(summarize, "list_templates", _fake_list_templates_with_hostile_label(_HOSTILE_LABEL))

    st._reload_template_combo(select_key="hostile")
    idx = _combo_index_for_key(st.summary_template_combo, "hostile")
    tooltip = st.summary_template_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole)
    displayed_text = st.summary_template_combo.itemText(idx)

    assert "<script>" not in tooltip, f"raw, unescaped <script> tag survived into the tooltip: {tooltip!r}"
    assert "</script>" not in tooltip
    assert "&lt;script&gt;" in tooltip
    assert "&lt;/script&gt;" in tooltip
    # The only literal '<'/'>' left are wrap_tooltip()'s own <div> wrapper.
    assert tooltip == wrap_tooltip(_HOSTILE_LABEL)
    assert tooltip.count("<div") == 1
    assert tooltip.count("</div>") == 1

    # Elided but otherwise untouched: no escaping in the plain item text.
    assert displayed_text == _elide_combo_item_text(st.summary_template_combo, _HOSTILE_LABEL)
    assert "&lt;" not in displayed_text
    assert displayed_text.startswith("<script>")
