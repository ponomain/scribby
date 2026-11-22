# coding: utf-8
"""Argv-injection hardening (2026-11-10): user-controlled
text must never be read as an OPTION by a child process's argparse.

transcribe_with_speakers.py: the audio path goes after `--` (last), and the
free-text values (--output-dir, --prompt) use the `--opt=value` form, which
argparse never re-reads as a flag.

The engine imports torch, so the check is split: the shape is pinned here
and the real engine parser is fed that exact shape in
tests/test_argv_injection.py (venv312).
"""
import os

import pytest


# ---------------------------------------------------------------- engine command line

def _set_glossary(tt, monkeypatch, text):
    original_collect = tt.settings_tab.collect
    monkeypatch.setattr(tt.settings_tab, "collect", lambda: {**original_collect(), "prompt_preset": "x"})
    monkeypatch.setattr("glossaries.get_glossary_text", lambda preset_id: text)


def test_engine_audio_path_is_the_last_element_after_a_double_dash(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    args = tt._build_args()
    assert args[-2:] == ["--", r"C:\fake\interview.wav"]
    assert args.count("--") == 1


@pytest.mark.parametrize("hostile", ["--speaker-embeddings", "--speakers=1", "-h", "--", "-"])
def test_engine_free_text_values_cannot_become_flags(main_window, monkeypatch, hostile):
    """Every user-controlled value is either after `--` or glued to its
    option with `=` -- never a standalone element that argparse could read
    as an option."""
    tt = main_window.task_tab
    tt.audio_path = hostile
    tt.output_dir_edit.setText(hostile)
    _set_glossary(tt, monkeypatch, hostile)

    args = tt._build_args()

    assert args[-2:] == ["--", hostile]
    # Absolute (same folder: the engine inherits this process's cwd), so it
    # can never be exactly "--" (CPython 3.12.0 argparse turns
    # `--output-dir=--` into []) nor start with "-".
    assert f"--output-dir={os.path.abspath(hostile)}" in args
    assert f"--prompt={hostile}" in args
    before_separator = args[2:-2]
    assert hostile not in before_separator, before_separator
    assert "--output-dir" not in args and "--prompt" not in args


def test_engine_output_dir_is_passed_absolute(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    assert r"--output-dir=C:\fake\out" in tt._build_args()
    tt.output_dir_edit.setText("relative out")
    assert f"--output-dir={os.path.abspath('relative out')}" in tt._build_args()
