# coding: utf-8
"""C1 (SECURITY-TRUST-BOUNDARY.md section 14 (c), 2026-11-10): user-controlled
text must never be read as an OPTION by a child process's argparse.

- security_check.py: the free-text "Save to" folder used to be a bare
  positional element, so Save-to = `--update-pinned-baseline` rewrote
  pinned-packages.lock.json and `--offline`/`-h`/`-x` changed or broke the
  run. It now goes after `--`.
- transcribe_with_speakers.py: the audio path goes after `--` (last), and the
  free-text values (--output-dir, --prompt) use the `--opt=value` form, which
  argparse never re-reads as a flag.

The security-check half is tested end to end: the real command line goes
through security_check.parse_args() (stdlib-only to import). The engine
imports torch, so its half is split: the shape is pinned here and the real
engine parser is fed that exact shape in tests/test_argv_injection.py
(venv312).
"""
import os
import sys

import pytest

import workers

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import security_check  # noqa: E402  (after the sys.path line above)

HOSTILE = [
    "--update-pinned-baseline",
    "--offline",
    "--offline=1",
    "-h",
    "--help",
    "-x",
    "--",
    "-",
    "-- x",
    "--speaker-embeddings",
    "",
    "C:\\out",
    "C:\\a folder\\with spaces",
]


# ---------------------------------------------------------------- security_check.py

def test_security_check_command_line_shape():
    assert workers.build_security_check_args("C:\\out") == [
        workers.PYTHON_EXE, workers.SECURITY_SCRIPT, "--", "C:\\out"]
    assert workers.build_security_check_args("C:\\out", offline=True) == [
        workers.PYTHON_EXE, workers.SECURITY_SCRIPT, "--offline", "--", "C:\\out"]


@pytest.mark.parametrize("offline", [False, True])
@pytest.mark.parametrize("save_to", HOSTILE)
def test_save_to_text_is_always_the_output_folder_never_a_flag(save_to, offline):
    args = workers.build_security_check_args(save_to, offline=offline)
    assert args[:2] == [workers.PYTHON_EXE, workers.SECURITY_SCRIPT]

    parsed = security_check.parse_args(args[2:])  # would SystemExit on -h/-x before the fix

    assert parsed.output_dir == save_to
    assert parsed.update_pinned_baseline is False
    assert parsed.offline is offline


def test_worker_hands_the_hostile_folder_through_unchanged(monkeypatch):
    captured = {}

    def fake_run_json_script(args, timeout):
        captured["args"] = list(args)
        return {"findings": []}

    monkeypatch.setattr(workers, "_run_json_script", fake_run_json_script)
    worker = workers.SecurityCheckWorker("--update-pinned-baseline", offline=False)
    worker.run()

    parsed = security_check.parse_args(captured["args"][2:])
    assert parsed.output_dir == "--update-pinned-baseline"
    assert parsed.update_pinned_baseline is False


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
