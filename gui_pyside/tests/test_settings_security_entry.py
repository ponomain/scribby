# coding: utf-8
"""Security & Updates entry point. The header's security_btn is hidden
(product feedback 2026-09-23, see test_live_window.py's
test_security_button_is_hidden), which left MainWindow._show_security()
with no UI path at all even though the HF_TOKEN banner and the "Run
anyway?" dialog send the user there. Settings -> General now carries the
entry point; these tests pin that it exists, is visible, opens the one
shared SecurityDialog (not a second copy), and that the banner names the
new location."""


def test_settings_general_page_has_a_visible_security_updates_button(main_window):
    st = main_window.settings_tab
    st._on_settings_page_changed("general")
    assert st.security_updates_btn.text() == "Security & Updates…"
    assert st.security_updates_btn.isVisibleTo(st) is True
    assert st.security_updates_btn.isEnabled() is True


def test_settings_security_button_opens_the_shared_security_dialog(main_window, monkeypatch):
    opened = []
    monkeypatch.setattr(main_window.security_dialog, "exec", lambda: opened.append(1) or 0)

    main_window.settings_tab.security_updates_btn.click()

    assert opened == [1]


def test_header_security_button_stays_hidden(main_window):
    tt = main_window.task_tab
    assert tt.security_btn.isVisibleTo(tt) is False


def test_hf_token_banner_points_at_the_settings_entry_point(main_window, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    tt = main_window.task_tab
    tt._revalidate()
    hf = [w for w in tt.hw_warnings if "HF_TOKEN" in w]
    assert len(hf) == 1
    assert "Settings → General → Security & Updates…" in hf[0]
