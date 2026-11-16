# coding: utf-8
"""C1 follow-up (SECURITY-TRUST-BOUNDARY.md section 14 (c), 2026-11-10): the
engine half of the GUI -> engine argv contract.

gui_pyside/task_tab.py's TaskTab._build_args() emits user-controlled text only
as `--output-dir=<text>`, `--prompt=<text>` and, last, `-- <audio path>`
(pinned on the GUI side by gui_pyside/tests/test_argv_injection.py). This file
feeds exactly that shape, with hostile values, through the REAL engine parser:
none of them may turn into a flag.
"""
import sys

import pytest

HOSTILE = ["--speaker-embeddings", "--speakers=1", "--live-session", "-h", "-", "a=b", "--prompt=x", "-- x"]


def _gui_shaped_argv(audio, output_dir, prompt):
    return [
        "transcribe_with_speakers.py",
        f"--output-dir={output_dir}",
        "--model", "large-v3",
        "--language", "ru",
        "--compute-type", "int8_float16",
        "--beam-size", "5",
        f"--prompt={prompt}",
        "--device", "cuda",
        "--", audio,
    ]


@pytest.mark.parametrize("hostile", HOSTILE)
def test_hostile_values_stay_values(engine, monkeypatch, hostile):
    monkeypatch.setattr(sys, "argv", _gui_shaped_argv(hostile, hostile, hostile))

    args = engine.parse_args()

    assert args.audio == hostile
    assert args.output_dir == hostile
    assert args.prompt == hostile
    assert args.speaker_embeddings is False
    assert args.live_session is False
    assert args.speakers is None


def test_a_double_dash_value_never_becomes_a_flag_either(engine, monkeypatch):
    """`--` itself: as the audio path (after the separator) it round-trips.
    As an `=` value, CPython 3.12.0's argparse strips it and yields [] (its
    `_get_values` removes '--' from every non-REMAINDER value). Still no
    flag is set. The GUI never sends --output-dir=-- (it passes an absolute
    folder, see TaskTab._build_args), and an empty-list prompt is falsy, so
    main() falls back to no prompt instead of crashing."""
    monkeypatch.setattr(sys, "argv", _gui_shaped_argv("--", "C:\\out", "--"))

    args = engine.parse_args()

    assert args.audio == "--"
    assert args.prompt in ("--", [])
    assert not args.prompt or args.prompt == "--"
    assert args.speaker_embeddings is False and args.live_session is False


def test_ordinary_values_round_trip(engine, monkeypatch):
    monkeypatch.setattr(sys, "argv", _gui_shaped_argv(
        r"C:\rec\interview 1.wav", r"C:\out dir", "Kotlin, Java, Spring Boot"))

    args = engine.parse_args()

    assert args.audio == r"C:\rec\interview 1.wav"
    assert args.output_dir == r"C:\out dir"
    assert args.prompt == "Kotlin, Java, Spring Boot"
    assert args.model == "large-v3" and args.device == "cuda"
