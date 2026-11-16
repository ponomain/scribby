# coding: utf-8
"""Ported from gui_pyside/logic_check_task.py -- the speakers control
(Auto/Exact/Range) and engine-argument assembly (_speaker_args()/
_build_args()/_expected_output_paths()) sections. These need a live TaskTab
instance (real QWidget signal/slot wiring for the segmented control +
stepper), but never show a window -- offscreen via qapp/no_live_workers."""
import os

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
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    tt.speakers_control.set_state("exact", 5)

    args = tt._build_args()

    assert args[:2] == [PYTHON_EXE, SCRIPT_PATH]
    # C1 follow-up: audio path last after `--`, free text as --opt=value
    # (see test_argv_injection.py).
    assert args[-2:] == ["--", r"C:\fake\interview.wav"]
    assert r"--output-dir=C:\fake\out" in args
    assert "--model" in args
    assert "--device" in args
    assert "--speakers" in args and "5" in args


def test_build_args_sends_selected_non_default_language_code(main_window):
    """feature-roadmap.md C4(b) -- selecting one of the ~97 languages the
    old 3-entry combo couldn't represent (here: French) must flow through
    to the real --language flag exactly as the engine expects, driven
    through the real widget (findData/setCurrentIndex), not a monkeypatch
    of collect()."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    st = tt.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("fr"))

    args = tt._build_args()

    idx = args.index("--language")
    assert args[idx + 1] == "fr"


def test_build_args_sends_selected_japanese_language_code(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    st = tt.settings_tab
    st.lang_combo.setCurrentIndex(st.lang_combo.findData("ja"))

    args = tt._build_args()

    idx = args.index("--language")
    assert args[idx + 1] == "ja"


def test_build_args_sends_no_prompt_flag_by_default(main_window):
    """No terminology preset by default (store.DEFAULT_SETTINGS prompt_preset
    "none" since 2026-11-12)."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"

    args = tt._build_args()

    assert not any(a == "--prompt" or a.startswith("--prompt=") for a in args)


def test_build_args_sends_prompt_flag_with_resolved_glossary_text(main_window):
    """A selected preset (here the seeded "android") -- _build_args() must
    resolve that id to its actual text via glossaries.get_glossary_text() and
    send it through the engine's existing free-text --prompt flag, not the
    old --prompt-preset <id> flag."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab._reload_preset_combo(select_key="android")

    args = tt._build_args()

    assert "--prompt-preset" not in args
    assert f"--prompt={glossaries.get_glossary_text('android')}" in args
    assert "Kotlin" in glossaries.get_glossary_text("android")


def test_build_args_sends_non_latin_glossary_text_unmodified(main_window):
    """feature-roadmap.md C4(c) -- a Chinese-language terminology preset,
    created through the real glossaries.py CRUD API, must flow into
    --prompt exactly as stored, same as the existing android/java presets
    (no ASCII-only assumption anywhere in this path)."""
    tt = main_window.task_tab
    st = tt.settings_tab
    tt.audio_path = r"C:\fake\interview.wav"
    zh_text = "普通话技术术语：区块链、人工智能、云计算、微服务。"
    info = glossaries.create_glossary("中文术语", zh_text)
    st._reload_preset_combo(select_key=info.id)

    args = tt._build_args()

    assert f"--prompt={zh_text}" in args


def test_build_args_omits_prompt_flag_when_glossary_preset_is_none(main_window, monkeypatch):
    """Monkeypatches settings_tab.collect() directly (rather than driving
    preset_combo's widget state) so this test doesn't depend on Task 6's
    dynamic-combo rework -- it's only exercising _build_args()'s own
    resolve-then-conditionally-append logic, given an arbitrary sc dict."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    original_collect = tt.settings_tab.collect
    monkeypatch.setattr(tt.settings_tab, "collect", lambda: {**original_collect(), "prompt_preset": "none"})

    args = tt._build_args()

    assert not any(a == "--prompt" or a.startswith("--prompt=") for a in args)
    assert "--prompt-preset" not in args


def test_build_args_omits_output_dir_flag_when_empty(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText("")
    args = tt._build_args()
    assert not any(a.startswith("--output-dir") for a in args)


def test_build_args_adds_no_vad_flag_when_vad_disabled(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab.vad_switch.setChecked(False)
    args = tt._build_args()
    assert "--no-vad" in args


def test_build_args_omits_no_vad_flag_when_vad_enabled(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab.vad_switch.setChecked(True)
    args = tt._build_args()
    assert "--no-vad" not in args


def test_build_args_adds_task_translate_flag_when_translate_enabled(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab.translate_switch.setChecked(True)
    args = tt._build_args()
    assert "--task" in args
    assert args[args.index("--task") + 1] == "translate"


def test_build_args_omits_task_flag_when_translate_disabled(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab.translate_switch.setChecked(False)
    args = tt._build_args()
    assert "--task" not in args


def test_build_args_adds_speaker_embeddings_flag_when_enabled(main_window):
    """feature-roadmap.md B2 / speaker-identity-plan.md Section 1 -- opt-in
    only, mirrors the translate flag's on/off test pair above."""
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab.speaker_id_switch.setChecked(True)
    args = tt._build_args()
    assert "--speaker-embeddings" in args


def test_build_args_omits_speaker_embeddings_flag_when_disabled(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.settings_tab.speaker_id_switch.setChecked(False)
    args = tt._build_args()
    assert "--speaker-embeddings" not in args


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


def test_expected_output_paths_unsuffixed_when_translate_disabled(main_window):
    tt = main_window.task_tab
    tt.audio_path = r"C:\fake\interview.wav"
    tt.output_dir_edit.setText(r"C:\fake\out")
    tt.settings_tab.translate_switch.setChecked(False)

    folder, txt_path, srt_path = tt._expected_output_paths()

    assert folder == os.path.join(r"C:\fake\out", "interview")
    assert txt_path.endswith("interview_transcript_speakers.txt")
