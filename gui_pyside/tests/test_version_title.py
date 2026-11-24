"""The main window title carries the version from the single source,
scribby_version.py (engine half: tests/test_version.py at the project root).
The title is the product name plus a number, never a tr() string, so it stays
the same in every UI language."""
import i18n
import scribby_version


def test_main_window_title_is_name_and_version(main_window):
    assert main_window.windowTitle() == scribby_version.version_text()
    assert main_window.windowTitle() == f"Scribby {scribby_version.__version__}"


def test_main_window_title_does_not_change_with_the_ui_language(main_window):
    before = main_window.windowTitle()
    main_window._on_ui_language_changed("ru")
    try:
        assert main_window.windowTitle() == before
    finally:
        main_window._on_ui_language_changed(i18n.DEFAULT_UI_LOCALE)
