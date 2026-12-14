# coding: utf-8
"""Decimal numbers shown in the UI follow the app's UI locale (Settings ->
Interface language, i18n.install_locale), not Python's "." -- ru/de/es/fr/
pt_BR users saw "4.7 GB" instead of "4,7 GB".

Digits stay Latin (ASCII) in every locale, consistent with the rest of the
app: every other number on screen (%n plurals, percentages, codes, hours) is
formatted by Python/Qt's plain %n and is Latin in "ar" too (see e.g.
test_live_retention_adversarial's ar run asserting "24"). Qt's own "ar"
locale (ar_EG) would give Arabic-Indic "٤٫٧"; for a locale whose digits are
not Latin, i18n.format_decimal() therefore uses the C locale ("4.7").
"""
import re

import pytest

import i18n
import summarize

EXPECTED_4_7 = {
    "en": "4.7", "ru": "4,7", "zh_CN": "4.7", "hi": "4.7", "es": "4,7",
    "fr": "4,7", "ar": "4.7", "pt_BR": "4,7", "de": "4,7",
}


@pytest.mark.parametrize("locale,expected", sorted(EXPECTED_4_7.items()))
def test_format_decimal_per_ui_locale(monkeypatch, locale, expected):
    monkeypatch.setattr(i18n, "_current_locale", locale)
    assert i18n.format_decimal(4.7) == expected
    assert re.fullmatch(r"[0-9.,]+", i18n.format_decimal(1234.5)), "Latin digits, no grouping"


def test_every_supported_locale_is_covered():
    assert set(EXPECTED_4_7) == set(i18n.SUPPORTED_UI_LOCALE_CODES)


@pytest.mark.parametrize("locale", ["en", "ru", "ar"])
def test_format_decimal_edge_values(monkeypatch, locale):
    monkeypatch.setattr(i18n, "_current_locale", locale)
    assert i18n.format_decimal(12) == "12"            # an int stays an int
    assert i18n.format_decimal(1234.5) in ("1234.5", "1234,5")  # no group separator
    assert i18n.format_decimal("12") == "12"          # hand-edited settings.json: shown as is
    assert i18n.format_decimal(None) == "None"
    assert i18n.format_decimal(True) == "True"
    assert isinstance(i18n.format_decimal(4.7), str)


def _switch(main_window, locale):
    st = main_window.settings_tab
    st.ui_lang_combo.setCurrentIndex(st.ui_lang_combo.findData(locale))


@pytest.fixture
def pending_qwen7b(monkeypatch, main_window):
    monkeypatch.setattr(summarize, "is_model_cached", lambda spec: False)
    monkeypatch.setattr(main_window.settings_tab, "summary_model_pending_download",
                        lambda: (summarize.MODEL_CATALOG["qwen7b"].label, 4.7))
    original = main_window.settings_tab.collect
    monkeypatch.setattr(main_window.settings_tab, "collect", lambda: {**original(), "generate_summary": True})
    yield main_window
    _switch(main_window, "en")


@pytest.mark.parametrize("locale", ["en", "ru", "de", "ar"])
def test_download_banner_uses_the_ui_locale(pending_qwen7b, locale):
    tt = pending_qwen7b.task_tab
    _switch(pending_qwen7b, locale)
    tt._revalidate()
    label = summarize.MODEL_CATALOG["qwen7b"].label
    (note,) = [w for w in tt.hw_warnings if label in w]
    assert EXPECTED_4_7[locale] in note
    if EXPECTED_4_7[locale] == "4,7":
        assert "4.7" not in note
    assert "{" not in note


@pytest.mark.parametrize("locale", ["en", "ru", "fr", "ar"])
def test_download_status_suffix_uses_the_ui_locale(pending_qwen7b, locale):
    tt = pending_qwen7b.task_tab
    _switch(pending_qwen7b, locale)
    tt._summary_download_gb = 4.7
    tt._on_summary_progress("download", 0.0)
    status = tt.status_label.text()
    assert EXPECTED_4_7[locale] in status
    assert "{" not in status


def test_memory_warnings_use_the_ui_locale(main_window, monkeypatch):
    tt = main_window.task_tab
    st = main_window.settings_tab
    monkeypatch.setattr(st, "system", {**(st.system or {}), "cuda_available": True, "vram_gb": 3.5, "ram_gb": 15.6})
    original = st.collect
    monkeypatch.setattr(st, "collect", lambda: {**original(), "device": "cuda", "model": "large-v3",
                                                  "compute_type": "float16"})
    try:
        _switch(main_window, "ru")
        tt._revalidate()
        vram_lines = [w for w in tt.hw_warnings if w.startswith(("⛔", "⚠")) and "3,5" in w]
        assert vram_lines, tt.hw_warnings
        assert not any(re.search(r"\d\.\d", w) for w in tt.hw_warnings), tt.hw_warnings
    finally:
        _switch(main_window, "en")


def test_system_info_rows_use_the_ui_locale(main_window):
    st = main_window.settings_tab
    system = {"cuda_available": True, "gpu_name": "Test GPU", "vram_gb": 11.9, "ram_gb": 31.7,
              "cpu_count": 24, "torch_version": "2.13.0"}
    try:
        _switch(main_window, "ru")
        st._render_system(system)
        assert "11,9" in st.sys_rows["gpu"][1].text()
        assert "31,7" in st.sys_rows["ram"][1].text()
        assert st.sys_rows["cpu"][1].text() == "24 потока"  # ru "few" form, not «24 потоков»
        _switch(main_window, "en")
        st._render_system(system)
        assert "11.9" in st.sys_rows["gpu"][1].text()
        assert "31.7" in st.sys_rows["ram"][1].text()
        assert st.sys_rows["cpu"][1].text() == "24 threads"
    finally:
        _switch(main_window, "en")
