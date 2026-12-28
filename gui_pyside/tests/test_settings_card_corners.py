# coding: utf-8
import pytest
import theme as th

from settings_tab import SettingsTab


@pytest.mark.parametrize("dark", [True, False], ids=["dark", "light"])
def test_rows_do_not_paint_over_the_card(qapp, dark):
    tab = SettingsTab(lambda: "", dark=dark)
    tab.resize(680, 900)
    tab.settings_stack.setCurrentWidget(tab.general_page)
    tab.show()
    qapp.processEvents()
    card = tab.appearance_card
    image = card.grab().toImage()
    fill = image.pixelColor(int(9 * image.devicePixelRatio()), image.height() // 4)
    tab.close()
    assert fill.name() == th.tokens(dark)["card"]
