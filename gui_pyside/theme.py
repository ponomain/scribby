# coding: utf-8
"""
Design tokens for the PySide6 Scribby GUI.

Values come from design_handoff_scribby_ui/README.md's "Design Tokens"
section (the redesign that supersedes design_handoff_transcription_gui/) --
dark palette is the default, light is secondary. A handful of colors are
fixed regardless of theme (README's "Фиксированные цвета"): the primary
button (#0067c0), Stop / close-hover (#c42b1c), the dropzone file-icon
gradient, and the two speaker-badge palettes.

Keep this module's `tokens(dark)` function shape -- callers (main.py,
settings_tab.py, task_tab.py) index the returned dict by the token names
below, matching the README's `--token` names with the leading `--` dropped.
"""

# ---- fixed (theme-independent) -------------------------------------------
ACC_SOLID = "#0067c0"       # primary action button (Start / Done), fixed
ACC_SOLID_HOVER = "#0071d1"
ACC_SOLID_ACTIVE = "#00589f"
STOP = "#c42b1c"            # Stop button + titlebar close-hover, fixed
STOP_HOVER = "#d13a2b"
STOP_ACTIVE = "#a02216"
FILE_ICON_GRAD = ("#3aa0ff", "#0058c8")
SUCCESS = "#54ce7f"         # final log line on success

S1_FG_DARK, S1_FG_LIGHT = "#8ecbff", "#0a5ea8"
S2_FG_DARK, S2_FG_LIGHT = "#a6e3b8", "#1f7a45"
S1_BG = "rgba(58, 160, 255, 0.16)"
S2_BG = "rgba(84, 206, 127, 0.16)"
# Anything past S1/S2 -- the spec only defines two speaker badge colors, so
# 3+ speakers cycle through a small extra palette (fixed, tuned to sit
# between S1/S2's blue/green without reusing either) rather than crash or
# collapse to one plain color. Judgment call, not from the spec.
SN_FG_DARK = ["#e0b3ff", "#ffcf8e", "#ffb3c6"]
SN_FG_LIGHT = ["#7a3fa8", "#a05a00", "#a3223f"]
SN_BG = ["rgba(178, 102, 255, 0.16)", "rgba(255, 176, 32, 0.16)", "rgba(255, 82, 120, 0.16)"]

DARK = dict(
    desk="#0e0e11", bg="#1b1b1f", card="#212126", card2="#26262b", cardHover="#26262c",
    btn="#2e2e34", btnHi="#36363d", btnLine="#3f3f46", sep="#2f2f35", seg="#2a2a30",
    line="#35353b", line2="#3a3a40",
    fg="#f3f3f3", fg2="#a4a4ac", fg3="#c8c8d0", fg4="#9a9aa4", fg5="#7c7c85", dis="#6c6c75",
    acc="#4cc2ff", accHi="#85d5ff",
    warnIcon="#ffb900", warnBg="#2a2213", warnLine="#4d3d16", warnFg="#b9b2a0",
    warnBtn="#3a3020", warnBtnLine="#574524",
    s1=S1_FG_DARK, s2=S2_FG_DARK, sn=SN_FG_DARK,
)

LIGHT = dict(
    desk="#d9d9dd", bg="#f9f9f9", card="#ffffff", card2="#ffffff", cardHover="#f4f4f6",
    btn="#fdfdfd", btnHi="#f2f2f4", btnLine="#dcdcdf", sep="#ebebee", seg="#eaeaee",
    line="#e2e2e5", line2="#e2e2e5",
    fg="#1b1b1b", fg2="#5f6368", fg3="#3a3a3e", fg4="#6b6b70", fg5="#8a8a8f", dis="#96969c",
    acc="#0067c0", accHi="#0058c8",
    warnIcon="#8a5f00", warnBg="#fff8e6", warnLine="#f0d896", warnFg="#7a6a3f",
    warnBtn="#f7eed6", warnBtnLine="#e4d1a4",
    s1=S1_FG_LIGHT, s2=S2_FG_LIGHT, sn=SN_FG_LIGHT,
)


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(hex_color, alpha):
    """CSS-style alpha overlay as a QSS rgba() string."""
    r, g, b = _hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def tokens(dark: bool) -> dict:
    t = dict(DARK if dark else LIGHT)
    t.update(
        acc_solid=ACC_SOLID, acc_solid_hover=ACC_SOLID_HOVER, acc_solid_active=ACC_SOLID_ACTIVE,
        stop=STOP, stop_hover=STOP_HOVER, stop_active=STOP_ACTIVE,
        file_icon_grad=FILE_ICON_GRAD, success=SUCCESS,
        s1_bg=S1_BG, s2_bg=S2_BG, sn_bg=SN_BG,
    )
    t["hover"] = rgba(t["fg"], 0.06)
    t["pkg_chip_bg"] = t["seg"]
    return t


def speaker_badge_colors(speaker_index, dark):
    """speaker_index: 0-based (0 -> S1, 1 -> S2, 2+ -> extra cycled palette).
    Returns (fg, bg) for the badge. See SN_FG_*/SN_BG above for the 3+
    speaker judgment call -- the design spec only defines two colors."""
    if speaker_index == 0:
        return (S1_FG_DARK if dark else S1_FG_LIGHT), S1_BG
    if speaker_index == 1:
        return (S2_FG_DARK if dark else S2_FG_LIGHT), S2_BG
    i = (speaker_index - 2) % len(SN_BG)
    fg = (SN_FG_DARK if dark else SN_FG_LIGHT)[i]
    return fg, SN_BG[i]
