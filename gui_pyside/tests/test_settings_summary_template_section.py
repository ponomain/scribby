# coding: utf-8
"""Qt tests (offscreen) for SettingsTab's "Summary template" combo
(settings_tab.py's `_reload_template_combo()`), a companion file to
test_settings_glossary_section.py/test_settings_pii_section.py -- same
main_window/no_live_workers fixtures, same nothing-touches-real-%APPDATA%
discipline, scoped to this one combo instead of getting folded into an
unrelated section file.

Regression coverage for the 2026-09-1x security-audit finding fixed in
`_reload_template_combo()`: a summary template's display label is derived
from a user-chosen filename ("Add template..."), which before the fix
reached both the combo's visible item text and its tooltip with no
sanitization -- no strip_bidi_controls() (this app's established fix for
Trojan-Source-style display spoofing, see transcript_export.py and its own
test coverage in test_transcript_export.py) and a tooltip built by raw
string interpolation instead of the wrap_tooltip() html-escaping helper
that the neighboring summary_model_combo already uses (see
test_settings_help_icons.py). The fix runs info.label through
strip_bidi_controls() before it reaches the combo, and builds the tooltip
via wrap_tooltip() instead.

Two adversarial label shapes, exercised separately because they reach this
code path differently in practice:

1. Bidi-override/isolate control characters in a *real* filename, added
   through the actual summarize.add_user_template() plumbing (same
   monkeypatch-USER_TEMPLATES_DIR convention test_summarize_engine.py uses,
   e.g. its test_render_system_prompts_end_to_end_with_a_hostile_user_
   template) -- NTFS itself accepts these codepoints in a filename
   (confirmed empirically: writing a file named with U+202E/U+2069 embedded
   succeeds on this machine), so this is a genuinely reachable path.

2. HTML/script-injection-shaped text ("<script>...</script>"), constructed
   by monkeypatching summarize.list_templates() directly rather than
   through add_user_template()/a real file. Confirmed empirically (see this
   file's git history / the session that added it) that Windows' own
   filesystem API rejects '<' and '>' in a filename ([Errno 22] Invalid
   argument), so this exact byte shape can never actually reach
   USER_TEMPLATES_DIR as a *filename* on this platform -- the fix in
   _reload_template_combo() operates on info.label regardless of how it got
   there, though, so exercising it directly via a crafted
   SummaryTemplateInfo is the honest way to pin the escaping behavior
   itself without overclaiming a filesystem-level repro that doesn't exist
   on Windows.
"""
from pathlib import Path

from PySide6.QtCore import Qt

import summarize
from settings_tab import _elide_combo_item_text
from transcript_export import strip_bidi_controls
from widgets import wrap_tooltip

# Same nine Unicode bidi-override/embedding/isolate control characters
# test_transcript_export.py's own strip_bidi_controls() coverage exercises
# (LRE, RLE, PDF_C, LRO, RLO, LRI, RLI, FSI, PDI) -- kept in sync with that
# file's character set for consistency across the codebase's bidi tests.
LRE, RLE, PDF_C, LRO, RLO = "‪", "‫", "‬", "‭", "‮"
LRI, RLI, FSI, PDI = "⁦", "⁧", "⁨", "⁩"
ALL_BIDI_CONTROLS = (LRE, RLE, PDF_C, LRO, RLO, LRI, RLI, FSI, PDI)


def _combo_index_for_key(combo, key):
    idx = combo.findData(key)
    assert idx >= 0, f"no combo item with userData={key!r}"
    return idx


# ---------------------------------------------------------------- bidi-override filename

def test_reload_template_combo_strips_bidi_controls_from_user_template_label(
    main_window, monkeypatch, tmp_path,
):
    """A template added via "Add template..." (add_user_template()) whose
    source filename embeds bidi-override/isolate control characters must
    not carry those control characters into either the combo's displayed
    item text or its tooltip after _reload_template_combo() runs."""
    st = main_window.settings_tab
    user_templates_dir = tmp_path / "user_templates"
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    adversarial_stem = f"evil{RLO}resume.exe{PDI}report"
    template_src = tmp_path / f"{adversarial_stem}.md"
    template_src.write_text("## Overview\nSome content.\n", encoding="utf-8")
    info = summarize.add_user_template(template_src)

    # The raw label summarize.py hands back is exactly what a naive combo
    # population would have shown pre-fix -- still carries the control
    # characters (add_user_template()/_prettify_template_name() don't
    # sanitize; that's _reload_template_combo()'s job).
    assert any(ch in info.label for ch in ALL_BIDI_CONTROLS), (
        "test setup didn't actually produce a bidi-control-bearing label -- "
        "adjust adversarial_stem"
    )

    st._reload_template_combo(select_key=info.key)
    idx = _combo_index_for_key(st.summary_template_combo, info.key)

    displayed_text = st.summary_template_combo.itemText(idx)
    tooltip = st.summary_template_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole)

    for ch in ALL_BIDI_CONTROLS:
        assert ch not in displayed_text, (
            f"bidi control character {ch!r} leaked into the combo's displayed "
            f"item text: {displayed_text!r}"
        )
        assert ch not in tooltip, (
            f"bidi control character {ch!r} leaked into the combo's tooltip: {tooltip!r}"
        )

    # Assert the fix, not just its absence -- the displayed text/tooltip
    # must match what strip_bidi_controls()+wrap_tooltip() actually produce
    # from the raw label, not merely "doesn't contain a bidi char" by
    # accident of some other transformation. The item's displayed text goes
    # through _elide_combo_item_text() after stripping (see
    # _reload_template_combo()), so compare against that, not the raw
    # stripped label -- the combo box's own closed-state width can truncate
    # even a short label with a trailing "...".
    stripped_label = strip_bidi_controls(info.label)
    assert displayed_text == _elide_combo_item_text(st.summary_template_combo, stripped_label)
    assert tooltip == wrap_tooltip(stripped_label)


def test_reload_template_combo_bidi_stripped_label_survives_a_second_reload(
    main_window, monkeypatch, tmp_path,
):
    """_reload_template_combo() is called repeatedly (initial build, after
    settings load, after every "Add template...") -- the sanitized label
    must stay sanitized across a repopulate, not just on the first pass."""
    st = main_window.settings_tab
    user_templates_dir = tmp_path / "user_templates"
    monkeypatch.setattr(summarize, "USER_TEMPLATES_DIR", user_templates_dir)

    template_src = tmp_path / f"{LRO}spoofed{PDF_C}.md"
    template_src.write_text("## Overview\nSome content.\n", encoding="utf-8")
    info = summarize.add_user_template(template_src)

    st._reload_template_combo(select_key=info.key)
    st._reload_template_combo()  # second pass, e.g. as triggered by settings load

    idx = _combo_index_for_key(st.summary_template_combo, info.key)
    displayed_text = st.summary_template_combo.itemText(idx)
    for ch in ALL_BIDI_CONTROLS:
        assert ch not in displayed_text


# ---------------------------------------------------------------- HTML/script-shaped label

# Windows' own filesystem API rejects '<'/'>' in a filename (confirmed
# empirically: shutil.copyfile()/Path.write_text() into a destination
# containing them raises OSError, "[Errno 22] Invalid argument") -- so this
# label shape can never reach _reload_template_combo() through a *real*
# add_user_template() filename on this platform. Exercised instead via a
# hand-built SummaryTemplateInfo (monkeypatching summarize.list_templates()),
# which is the honest way to pin _reload_template_combo()'s own handling of
# info.label without claiming filesystem-level reachability that doesn't
# exist here.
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


def test_reload_template_combo_escapes_html_like_label_in_tooltip(main_window, monkeypatch):
    """The tooltip is rendered as rich text (wrap_tooltip() wraps it in a
    <div>), so an HTML/script-shaped label must come out with its own
    '<'/'>' escaped -- confirmed structurally (no raw '<script>' substring
    survives), not just "doesn't crash"."""
    st = main_window.settings_tab
    monkeypatch.setattr(summarize, "list_templates", _fake_list_templates_with_hostile_label(_HOSTILE_LABEL))

    st._reload_template_combo(select_key="hostile")
    idx = _combo_index_for_key(st.summary_template_combo, "hostile")
    tooltip = st.summary_template_combo.itemData(idx, Qt.ItemDataRole.ToolTipRole)

    assert "<script>" not in tooltip, f"raw, unescaped <script> tag survived into the tooltip: {tooltip!r}"
    assert "</script>" not in tooltip
    assert "&lt;script&gt;" in tooltip
    assert "&lt;/script&gt;" in tooltip
    # The only literal '<'/'>' left must be wrap_tooltip()'s own wrapper
    # markup (<div ...> ... </div>), never anything from the label itself.
    assert tooltip == wrap_tooltip(_HOSTILE_LABEL)
    assert tooltip.count("<div") == 1
    assert tooltip.count("</div>") == 1


def test_reload_template_combo_html_like_label_is_not_interpreted_in_the_item_text(main_window, monkeypatch):
    """QComboBox's own item text is never rendered as rich text (unlike the
    tooltip), so the displayed label is expected to carry the raw
    '<script>...' text literally -- this pins that the *item text* path
    stays plain-text while the *tooltip* path (tested above) is the one
    that must escape, matching the design decision documented in
    settings_tab.py's _reload_template_combo() comment."""
    st = main_window.settings_tab
    monkeypatch.setattr(summarize, "list_templates", _fake_list_templates_with_hostile_label(_HOSTILE_LABEL))

    st._reload_template_combo(select_key="hostile")
    idx = _combo_index_for_key(st.summary_template_combo, "hostile")
    displayed_text = st.summary_template_combo.itemText(idx)

    # Elided (see _elide_combo_item_text()) but otherwise untouched -- no
    # HTML escaping applied to the plain item text, only to the tooltip.
    assert displayed_text == _elide_combo_item_text(st.summary_template_combo, _HOSTILE_LABEL)
    assert "&lt;" not in displayed_text
    assert displayed_text.startswith("<script>")
