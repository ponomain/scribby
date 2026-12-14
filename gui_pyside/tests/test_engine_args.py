# coding: utf-8
"""Ported from gui_pyside/logic_check_task.py -- the speakers control
(Auto/Exact/Range) and engine-argument assembly (_speaker_args()/
_build_args()/_expected_output_paths()) sections. These need a live TaskTab
instance (real QWidget signal/slot wiring for the segmented control +
stepper), but never show a window -- offscreen via qapp/no_live_workers."""
import os

import pytest

import glossaries
from workers import PYTHON_EXE, SCRIPT_PATH


# ---------------------------------------------------------------- speakers control

def test_speakers_auto_is_default_mode(main_window):
    tt = main_window.task_tab
    sp = tt.speakers_control
    assert sp.mode() == "auto"
    assert tt._speaker_args() == []
    assert sp.stepper.value_lbl.text() == "Auto"
    assert not sp.stepper.dec_btn.isEnabled()
    assert not sp.stepper.inc_btn.isEnabled()


def test_speakers_exact_mode_clamps_and_builds_args(main_window):
    tt = main_window.task_tab
    sp = tt.speakers_control
    sp.segment.setCurrent("exact", emit=True)
    assert sp.mode() == "exact"

    sp.stepper.set_value(1)
    assert not sp.stepper.dec_btn.isEnabled(), "stepper must clamp at SPEAKERS_MIN=1"

    sp.stepper.set_value(5)
    assert tt._speaker_args() == ["--speakers", "5"]

    sp.stepper.set_value(999)
    assert sp.stepper.value() == 12, "stepper must clamp at SPEAKERS_MAX=12"


def test_speakers_range_mode_derives_two_speaker_window(main_window):
    tt = main_window.task_tab
    sp = tt.speakers_control
    sp.stepper.set_value(4)
    sp.segment.setCurrent("range", emit=True)
    assert sp.mode() == "range"
    assert sp.stepper.value_lbl.text() == "4\u20136"
    assert tt._speaker_args() == ["--min-speakers", "4", "--max-speakers", "6"]


def test_speakers_set_state_round_trip_preserves_int_across_auto(main_window):
    tt = main_window.task_tab
    sp = tt.speakers_control
    sp.set_state("exact", 3)
    assert sp.mode() == "exact" and sp.value() == 3
    sp.set_state("auto", 3)
    assert sp.mode() == "auto" and sp.value() == 3, "Auto must not reset the underlying int"


def test_speakers_set_state_clamps_out_of_range_value(main_window):
    tt = main_window.task_tab
    sp = tt.speakers_control
    sp.set_state("exact", 999)
    assert sp.value() == 12
    sp.set_state("exact", -5)
    assert sp.value() == 1


# ---------------------------------------------------------------- _build_args

def test_build_args_includes_expected_flags(main_window):
    # The "--" + audio tail and --output-dir= are covered in test_argv_injection.py.
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.speakers_control.set_state("exact", 5)

    args = tt._build_args()

    assert args[:2] == [PYTHON_EXE, SCRIPT_PATH]
    assert "--model" in args
    assert "--device" in args
    assert args[args.index("--speakers") + 1] == "5"


@pytest.mark.parametrize("code", ["fr", "ja"])
def test_build_args_sends_the_selected_language_code(main_window, code):
    """Languages the old 3-entry combo could not hold, driven through the real widget."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    st = tt.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData(code))

    args = tt._build_args()

    assert args[args.index("--language") + 1] == code


def test_build_args_sends_no_prompt_flag_by_default(main_window):
    """No terminology preset by default (store.DEFAULT_SETTINGS prompt_preset
    "none" since 2026-11-12)."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"

    args = tt._build_args()

    assert not any(a == "--prompt" or a.startswith("--prompt=") for a in args)
    assert "--prompt-preset" not in args


@pytest.mark.parametrize("name,text", [
    ("Backend", "Spring Boot, Kafka, Kubernetes."),
    ("中文术语", "普通话技术术语：区块链、人工智能、云计算、微服务。"),  # no ASCII-only assumption
])
def test_build_args_sends_prompt_flag_with_resolved_glossary_text(main_window, name, text):
    """The preset id is resolved to its stored text and sent as --prompt=, not as the id."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    info = glossaries.create_glossary(name, text)
    tt.settings_tab._reload_preset_combo(select_key=info.id)

    args = tt._build_args()

    assert "--prompt-preset" not in args
    assert f"--prompt={text}" in args


def test_build_args_omits_output_dir_flag_when_empty(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText("")
    args = tt._build_args()
    assert not any(a.startswith("--output-dir") for a in args)


@pytest.mark.parametrize("switch,checked,flag,present", [
    ("vad_switch", False, "--no-vad", True),
    ("vad_switch", True, "--no-vad", False),
    ("translate_switch", True, "--task", True),
    ("translate_switch", False, "--task", False),
    # Voice profiles are opt-in only.
    ("speaker_id_switch", True, "--speaker-embeddings", True),
    ("speaker_id_switch", False, "--speaker-embeddings", False),
])
def test_build_args_follows_each_switch(main_window, switch, checked, flag, present):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    getattr(tt.settings_tab, switch).setChecked(checked)
    args = tt._build_args()
    assert (flag in args) is present
    if flag == "--task" and present:
        assert args[args.index("--task") + 1] == "translate"


# ---------------------------------------------------------------- _expected_output_paths

def test_expected_output_paths_with_explicit_output_dir(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")

    folder, txt_path, srt_path = tt._expected_output_paths()

    assert folder == os.path.join(r"C:\fake\out", "interview")
    assert txt_path.endswith("interview_transcript_speakers.txt")
    assert srt_path.endswith("interview_transcript_speakers.srt")


def test_expected_output_paths_defaults_next_to_source_file(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText("")

    folder, txt_path, srt_path = tt._expected_output_paths()

    assert folder == r"C:\fake"
    assert srt_path == r"C:\fake\interview_transcript_speakers.srt"


def test_expected_output_paths_none_when_no_audio_selected(main_window):
    tt = main_window.task_tab
    tt.audio_path = None
    assert tt._expected_output_paths() == (None, None, None)


def test_expected_output_paths_gets_en_suffix_when_translate_enabled(main_window):
    """Must mirror transcribe_with_speakers.py's own "_en" naming decision
    (applied to base_name before the --output-dir subfolder is derived from
    it too) -- otherwise "Open transcript" would look for the untranslated
    file's name after a --task translate run and find nothing."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    tt.settings_tab.translate_switch.setChecked(True)

    folder, txt_path, srt_path = tt._expected_output_paths()

    assert folder == os.path.join(r"C:\fake\out", "interview_en")
    assert txt_path.endswith("interview_en_transcript_speakers.txt")
    assert srt_path.endswith("interview_en_transcript_speakers.srt")
