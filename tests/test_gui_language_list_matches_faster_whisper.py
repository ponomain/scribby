# coding: utf-8
"""feature-roadmap.md Phase C4(b) -- live cross-check that
gui_pyside/params.py's hardcoded LANGUAGE_NAMES dict (the source the
Settings language picker is built from) actually matches the set of
language codes the installed faster-whisper accepts, instead of trusting a
hand-typed list to stay correct forever.

Runs under venv312, the only venv with faster-whisper installed --
gui_pyside/params.py itself stays stdlib-only (imported into venv_gui,
which never installs faster-whisper/torch, see that module's own comment)
and gui_pyside's own test suite (venv_gui) has no faster_whisper to check
against. Same cross-venv-import-for-comparison pattern as
tests/test_export_parity.py (see that file's docstring for the rationale)
-- gui_pyside is added to sys.path purely so this one test file can pull in
the stdlib-only params.py, not because params.py depends on anything here.
"""
import os
import sys

GUI_PYSIDE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui_pyside")
if GUI_PYSIDE_DIR not in sys.path:
    sys.path.insert(0, GUI_PYSIDE_DIR)

import params  # noqa: E402  (path setup must happen first)

from faster_whisper.tokenizer import _LANGUAGE_CODES  # noqa: E402


def test_language_names_cover_exactly_the_installed_faster_whisper_codes():
    """The only thing standing between params.LANGUAGE_NAMES silently
    drifting out of sync with a future faster-whisper upgrade (a code
    removed, or a new one added that the GUI picker doesn't offer yet)."""
    mine = set(params.LANGUAGE_NAMES) - {"auto"}
    real = set(_LANGUAGE_CODES)
    assert mine == real, f"missing={real - mine} extra={mine - real}"


def test_auto_is_not_a_real_faster_whisper_code():
    """"auto" is Scribby's own sentinel for language=None (see
    transcribe_with_speakers.py: `language = None if args.language ==
    "auto" else args.language`) -- it must never collide with a real
    faster-whisper language code."""
    assert "auto" not in _LANGUAGE_CODES


def test_languages_list_has_no_duplicates_and_starts_with_auto():
    assert params.LANGUAGES[0] == "auto"
    assert len(params.LANGUAGES) == len(set(params.LANGUAGES))
    assert set(params.LANGUAGES) == set(params.LANGUAGE_NAMES)


def test_every_language_name_is_non_empty_string():
    for code, name in params.LANGUAGE_NAMES.items():
        assert isinstance(name, str) and name.strip(), f"bad display name for {code!r}"
