# coding: utf-8
"""The last hard-coded user-visible strings (2026-11-23) go through Qt's
translation lookup and follow a language switch:

- Task tab chips: "no VAD", "beam {size}", "Translate → EN" (TaskTab);
- the drop zone's audio subtitle: "mono"/"stereo"/"{count}ch" and
  "{khz} kHz · {channels} · {duration}" (DropZone), kHz decimal per locale;
- the error messages of glossaries.py, pii_patterns.py and speaker_profiles.py
  (contexts Glossaries / PIIPatterns / SpeakerProfiles), shown in dialogs;
- workers.py: the system-scan "Failed to run"/"empty output" errors (rendered
  by SettingsTab), SummarizeWorker's last-resort message, RedactionWorker's
  start failure.

A tagging QTranslator returns "<Context> source" for every lookup, so each
check proves both that the text is looked up and under which context,
independent of what the .ts files contain. English stays the source text:
with no translator installed the text is exactly the old literal."""
import os
import subprocess
import sys
import wave
import xml.etree.ElementTree as ET

import pytest
from PySide6.QtCore import QTranslator

import glossaries
import i18n
import pii_patterns
import speaker_profiles
import workers


class _TaggingTranslator(QTranslator):
    """Every lookup comes back as "<context> source"."""

    def translate(self, context, source, disambiguation=None, n=-1):
        return f"<{context}> {source}"

    def isEmpty(self):
        return False


@pytest.fixture
def tagging(qapp):
    translator = _TaggingTranslator()
    qapp.installTranslator(translator)
    yield
    qapp.removeTranslator(translator)


@pytest.fixture
def switchable(qapp):
    """Install the tagging translator later, mid-test (a language switch)."""
    translator = _TaggingTranslator()
    installed = []

    def install():
        qapp.installTranslator(translator)
        installed.append(translator)

    yield install
    for t in installed:
        qapp.removeTranslator(t)


# ---------------------------------------------------------------- Task tab chips

def _chip_texts(tt):
    texts = []
    for i in range(tt.chips_flow.count()):
        item = tt.chips_flow.itemAt(i)
        widget = item.widget() if hasattr(item, "widget") else item
        texts.append(widget.text())
    return texts


def test_chips_are_translated_and_follow_a_language_switch(main_window, switchable):
    tt = main_window.task_tab
    st = main_window.settings_tab
    st.vad_switch.setChecked(False)
    st.translate_switch.setChecked(True)
    tt._update_chips()
    beam = st.collect()["beam_size"]

    chips = _chip_texts(tt)
    assert "no VAD" in chips
    assert f"beam {beam}" in chips
    assert "Translate → EN" in chips

    switchable()
    tt.retranslate_ui()

    chips = _chip_texts(tt)
    assert "<TaskTab> no VAD" in chips
    assert f"<TaskTab> beam {beam}" in chips
    assert "<TaskTab> Translate → EN" in chips
    # Kept verbatim (I18N-GLOSSARY.md): device, model and precision names.
    sc = st.collect()
    assert ("GPU (cuda)" if sc["device"] == "cuda" else "CPU") in chips
    assert sc["model"] in chips and sc["compute_type"] in chips


# ---------------------------------------------------------------- drop zone subtitle

def _write_wav(path, channels, rate, seconds):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * channels * rate * seconds)


def test_dropzone_audio_subtitle_is_unchanged_in_english(main_window, tmp_path):
    dz = main_window.task_tab.dropzone
    stereo, mono, six = tmp_path / "a.wav", tmp_path / "b.wav", tmp_path / "c.wav"
    _write_wav(stereo, 2, 48000, 2)
    _write_wav(mono, 1, 16000, 1)
    _write_wav(six, 6, 8000, 1)
    dz.set_file(str(stereo))
    assert dz.sub_lbl.text() == "48 kHz · stereo · 00:00:02"
    dz.set_file(str(mono))
    assert dz.sub_lbl.text() == "16 kHz · mono · 00:00:01"
    dz.set_file(str(six))
    assert dz.sub_lbl.text() == "8 kHz · 6ch · 00:00:01"


def test_dropzone_audio_subtitle_follows_a_language_switch(main_window, switchable, tmp_path):
    tt = main_window.task_tab
    dz = tt.dropzone
    path = tmp_path / "meeting.wav"
    _write_wav(path, 2, 48000, 2)
    dz.set_file(str(path))
    os.remove(path)  # the switch must re-render from the probed data, not re-open the file

    switchable()
    tt.retranslate_ui()

    assert dz.sub_lbl.text() == "<DropZone> 48 kHz · <DropZone> stereo · 00:00:02"


def test_dropzone_fractional_khz_uses_the_locale_decimal_separator(main_window, monkeypatch, tmp_path):
    dz = main_window.task_tab.dropzone
    path = tmp_path / "cd.wav"
    _write_wav(path, 1, 44100, 1)
    dz.set_file(str(path))
    assert dz.sub_lbl.text().startswith("44.1 kHz")
    monkeypatch.setattr(i18n, "_current_locale", "ru")
    dz.retranslate_ui()
    assert dz.sub_lbl.text().startswith("44,1 kHz")


def test_dropzone_subtitle_for_an_unprobed_file_is_the_path(main_window, tmp_path):
    dz = main_window.task_tab.dropzone
    path = tmp_path / "talk.mp3"
    path.write_bytes(b"not really audio")
    dz.set_file(str(path))
    assert dz.sub_lbl.text() == str(path)


# ---------------------------------------------------------------- storage modules' errors

@pytest.fixture
def storage_dirs(monkeypatch, tmp_path):
    monkeypatch.setattr(glossaries, "GLOSSARIES_DIR", str(tmp_path / "glossaries"))
    monkeypatch.setattr(pii_patterns, "PII_PATTERNS_DIR", str(tmp_path / "pii_patterns"))
    monkeypatch.setattr(speaker_profiles, "SPEAKER_PROFILES_DIR", str(tmp_path / "speaker_profiles"))


def test_glossary_errors_are_translated(storage_dirs, tagging):
    with pytest.raises(glossaries.GlossaryError) as e:
        glossaries.create_glossary("", "")
    assert str(e.value) == "<Glossaries> Name and terms can't be empty."
    info = glossaries.create_glossary("Medical", "terms")
    with pytest.raises(glossaries.GlossaryError) as e:
        glossaries.create_glossary("medical", "other terms")
    assert str(e.value) == '<Glossaries> A preset named "medical" already exists.'
    with pytest.raises(glossaries.GlossaryError) as e:
        glossaries.update_glossary("gone", "Name", "terms")
    assert str(e.value) == '<Glossaries> Preset "gone" no longer exists.'
    assert info.name == "Medical"


def test_pii_pattern_errors_are_translated(storage_dirs, tagging):
    with pytest.raises(pii_patterns.PIIPatternError) as e:
        pii_patterns.create_pattern("", "")
    assert str(e.value) == "<PIIPatterns> Label and pattern can't be empty."
    with pytest.raises(pii_patterns.PIIPatternError) as e:
        pii_patterns.create_pattern("Case", "(")
    assert str(e.value).startswith("<PIIPatterns> Not a valid regular expression: ")
    with pytest.raises(pii_patterns.PIIPatternError) as e:
        pii_patterns.create_pattern("Slow", "(a+)+$")
    assert str(e.value).startswith("<PIIPatterns> This pattern contains a repeated group")
    pii_patterns.create_pattern("Case", r"CASE-\d+")
    with pytest.raises(pii_patterns.PIIPatternError) as e:
        pii_patterns.create_pattern("case", r"X\d+")
    assert str(e.value) == '<PIIPatterns> A pattern labeled "case" already exists.'
    with pytest.raises(pii_patterns.PIIPatternError) as e:
        pii_patterns.update_pattern("gone", "Label", r"\d+")
    assert str(e.value) == '<PIIPatterns> Pattern "gone" no longer exists.'


def test_speaker_profile_errors_are_translated(storage_dirs, tagging):
    with pytest.raises(speaker_profiles.SpeakerProfileError) as e:
        speaker_profiles.create_or_update_profile("  ", [0.1, 0.2])
    assert str(e.value) == "<SpeakerProfiles> Name can't be empty."
    with pytest.raises(speaker_profiles.SpeakerProfileError) as e:
        speaker_profiles.rename_profile("gone", "Anna")
    assert str(e.value) == '<SpeakerProfiles> Profile "gone" no longer exists.'
    anna = speaker_profiles.create_or_update_profile("Anna", [0.1, 0.2])
    boris = speaker_profiles.create_or_update_profile("Boris", [0.3, 0.4])
    with pytest.raises(speaker_profiles.SpeakerProfileError) as e:
        speaker_profiles.rename_profile(boris.id, "anna")
    assert str(e.value) == '<SpeakerProfiles> A profile named "anna" already exists.'
    assert anna.name == "Anna"


def test_speaker_profile_lock_timeout_is_translated(storage_dirs, tagging):
    lock_path = os.path.join(speaker_profiles.SPEAKER_PROFILES_DIR, ".profiles.lock")
    os.makedirs(speaker_profiles.SPEAKER_PROFILES_DIR, exist_ok=True)
    holder = speaker_profiles._ProfilesLock(lock_path)
    holder.acquire()
    try:
        with pytest.raises(speaker_profiles.SpeakerProfileError) as e:
            speaker_profiles._ProfilesLock(lock_path).acquire(timeout=0.1)
        assert str(e.value).startswith("<SpeakerProfiles> Timed out waiting for another Scribby window")
    finally:
        holder.release()


def test_storage_errors_stay_english_without_a_translator(storage_dirs):
    with pytest.raises(glossaries.GlossaryError, match=r"^Name and terms can't be empty\.$"):
        glossaries.create_glossary("", "x")
    with pytest.raises(pii_patterns.PIIPatternError, match=r"^Label and pattern can't be empty\.$"):
        pii_patterns.create_pattern("x", "")
    with pytest.raises(speaker_profiles.SpeakerProfileError, match=r"^Name can't be empty\.$"):
        speaker_profiles.rename_profile("x", "")


# ---------------------------------------------------------------- workers.py

def test_system_scan_errors_carry_a_kind_and_keep_the_english_text(qapp):
    failed = workers._run_json_script([os.path.join("no", "such", "python.exe")], timeout=10)
    assert failed["error_kind"] == "failed_to_run"
    assert failed["error"] == f"Failed to run: {failed['error_detail']}"
    empty = workers._run_json_script([sys.executable, "-c", "pass"], timeout=60)
    assert empty == {"error": "empty output", "error_kind": "empty_output"}


def test_system_scan_errors_are_rendered_in_the_ui_language(main_window, switchable):
    st = main_window.settings_tab
    gpu_value = st.sys_rows["gpu"][1]

    st._render_system({"error": "Failed to run: boom", "error_kind": "failed_to_run", "error_detail": "boom"})
    assert gpu_value.text() == "Error: Failed to run: boom"
    st._render_system({"error": "empty output", "error_kind": "empty_output"})
    assert gpu_value.text() == "Error: empty output"

    st.system = {"error": "Failed to run: boom", "error_kind": "failed_to_run", "error_detail": "boom"}
    switchable()
    st.retranslate_ui()
    assert gpu_value.text() == "<SettingsTab> Error: <SettingsTab> Failed to run: boom"

    # The scan script's own error text is engine output: shown as is.
    st._render_system({"error": "Traceback: something"})
    assert gpu_value.text() == "<SettingsTab> Error: Traceback: something"


def test_summarize_worker_last_resort_message_is_translated(qapp, tagging, monkeypatch):
    import summarize

    def raiser(*a, **k):
        raise ValueError("kaboom")

    monkeypatch.setattr(summarize, "summarize_transcript", raiser)
    worker = workers.SummarizeWorker([{"speaker": "Speaker 1", "text": "hi"}], "vikhr1_5b", "unused.txt", system=None)
    results = []
    worker.finished_error.connect(results.append)
    worker.run()
    assert results == ["<SummarizeWorker> Unexpected error during summarization: kaboom"]


def test_redaction_worker_start_failure_is_translated(qapp, tagging, monkeypatch):
    def refuse(*a, **k):
        raise OSError("no such file")

    monkeypatch.setattr(workers, "_spawn_child", refuse)
    worker = workers.RedactionWorker([], [], "unused.redacted.txt")
    results = []
    worker.finished_error.connect(results.append)
    worker.run()
    assert results == ["<RedactionWorker> Failed to start redaction: no such file"]


# ---------------------------------------------------------------- extraction

NEW_MESSAGES = {
    ("TaskTab", "no VAD"), ("TaskTab", "beam {size}"), ("TaskTab", "Translate → EN"),
    ("DropZone", "mono"), ("DropZone", "stereo"), ("DropZone", "{count}ch"),
    ("DropZone", "{khz} kHz · {channels} · {duration}"),
    ("Glossaries", "Name and terms can't be empty."),
    ("Glossaries", 'A preset named "{name}" already exists.'),
    ("Glossaries", 'Preset "{preset_id}" no longer exists.'),
    ("PIIPatterns", "Label and pattern can't be empty."),
    ("PIIPatterns", "Not a valid regular expression: {error}"),
    ("PIIPatterns", 'A pattern labeled "{label}" already exists.'),
    ("PIIPatterns", 'Pattern "{pattern_id}" no longer exists.'),
    ("SpeakerProfiles", "Name can't be empty."),
    ("SpeakerProfiles", 'Profile "{profile_id}" no longer exists.'),
    ("SpeakerProfiles", 'A profile named "{name}" already exists.'),
    ("SettingsTab", "Failed to run: {error}"), ("SettingsTab", "empty output"),
    ("SummarizeWorker", "Unexpected error during summarization: {error}"),
    ("RedactionWorker", "Failed to start redaction: {error}"),
    ("RedactionWorker", "exit code {code}"),
}


def test_lupdate_extracts_every_new_message(tmp_path):
    """Guards the lupdate file list (test_i18n.SOURCE_FILES): a module left
    out of it would make these messages silently untranslatable."""
    from test_i18n import _LUPDATE, GUI_PYSIDE_DIR, SOURCE_FILES
    if not os.path.isfile(_LUPDATE):
        pytest.skip("lupdate binary not found")
    ts = str(tmp_path / "probe.ts")
    result = subprocess.run([_LUPDATE] + SOURCE_FILES + ["-ts", ts, "-source-language", "en"],
                            cwd=GUI_PYSIDE_DIR, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    found = {(c.find("name").text, m.find("source").text)
             for c in ET.parse(ts).getroot().findall("context") for m in c.findall("message")}
    assert NEW_MESSAGES <= found, sorted(NEW_MESSAGES - found)
    sources = {src for _ctx, src in found}
    assert any(s.startswith("Timed out waiting for another Scribby window") for s in sources)
    assert any(s.startswith("This pattern contains a repeated group") for s in sources)
