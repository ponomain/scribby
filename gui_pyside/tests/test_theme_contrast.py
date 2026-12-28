# coding: utf-8
"""Secondary and success text stays readable (WCAG AA) in both themes."""
import pytest
import theme as th

from test_focus_ring_buttons import _contrast


@pytest.mark.parametrize("dark", [True, False], ids=["dark", "light"])
@pytest.mark.parametrize("fg", ["fg2", "success"])
@pytest.mark.parametrize("surface", ["bg", "card"])
def test_text_contrast(dark, fg, surface):
    tok = th.tokens(dark)
    assert _contrast(tok[fg], tok[surface]) >= 4.5
