# coding: utf-8
"""User-controlled text at the remaining display sites loses its bidi
controls at display time (2026-11-24, follow-up to test_summary_errors_bidi).

File names, output folders, engine output lines (which quote paths) and
voice-profile names are user-chosen, so they can carry the nine Unicode
explicit directional formatting characters (embeddings, overrides, isolates;
the "Trojan Source" set transcript_export.strip_bidi_controls() removes) and
make a file name display as something else (RLO: "report<RLO>txt.exe" shows
as "reportexe.txt"). Pinned here:
- TaskTab "Exported {filename}" status line + the "✓ Exported ... to {path}"
  Log line (DOCX, PDF, redacted);
- the "▶ Batch: {filename}" Log line;
- every engine output line shown in the Log panel, and "✓ Done. Saved to";
- the Settings voice-profile list entry "{name}  ·  saved {date}".
Only the displayed value changes; files on disk keep their real names and
the stored profile name is untouched. LRM/RLM stay (see
test_strip_bidi_controls_preserves_directional_marks_lrm_rlm).
"""
import os

import pytest

import speaker_profiles
import task_tab
import transcript_export

LRE, RLE, PDF_C, LRO, RLO = "\u202a", "\u202b", "\u202c", "\u202d", "\u202e"
LRI, RLI, FSI, PDI = "\u2066", "\u2067", "\u2068", "\u2069"
ALL_BIDI_CONTROLS = (LRE, RLE, PDF_C, LRO, RLO, LRI, RLI, FSI, PDI)
LRM, RLM = "\u200e", "\u200f"

SPOOF = f"report{RLO}txt.exe"
CLEAN = "reporttxt.exe"


def _clean(text):
    return not any(ch in text for ch in ALL_BIDI_CONTROLS)


class _NullSignal:
    def connect(self, _slot):
        pass


class _FakeTranscribeWorker:
    def __init__(self, args, parent=None, offline=False):
        self.line_received = _NullSignal()
        self.finished_with_code = _NullSignal()
        self.finished = _NullSignal()

    def start(self):
        pass

    def isRunning(self):
        return False

    def stop(self):
        pass

    def wait(self, *a):
        return True


# --------------------------------------------------------------- exports

@pytest.mark.parametrize("kind", ["docx", "pdf"])
def test_export_status_and_log_lines_show_a_clean_name(main_window, monkeypatch, tmp_path, kind):
    tt = main_window.task_tab
    target = str(tmp_path / f"{SPOOF}.{kind}")
    written = []
    monkeypatch.setattr(tt, "_expected_json_path", lambda: str(tmp_path / "r_result.json"))
    monkeypatch.setattr(tt, f"_expected_{kind}_path", lambda: target)
    monkeypatch.setattr(transcript_export, "load_result_json", lambda p: [{"text": "hi"}])
    monkeypatch.setattr(transcript_export, f"export_{kind}", lambda results, path: written.append(path))

    getattr(tt, f"_export_{kind}")()

    assert written == [target]  # the real path is used for the file itself
    assert tt.status_label.text() == f"Exported {CLEAN}.{kind}"
    last = tt._log_lines[-1]
    assert _clean(last) and last.endswith(f"{CLEAN}.{kind}"), last


def test_redacted_export_status_and_log_lines_show_a_clean_name(main_window, tmp_path):
    tt = main_window.task_tab
    path = str(tmp_path / f"{SPOOF}_redacted.txt")
    tt._on_redaction_finished_ok(path)
    assert tt.status_label.text() == f"Exported {CLEAN}_redacted.txt"
    last = tt._log_lines[-1]
    assert _clean(last) and last.endswith(f"{CLEAN}_redacted.txt"), last


# ----------------------------------------------------------------- batch line

def test_batch_log_line_shows_a_clean_file_name(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab, "TranscribeWorker", _FakeTranscribeWorker)
    monkeypatch.setattr(tt, "_build_args", lambda *a, **k: ["x"], raising=False)
    audio = tmp_path / f"{SPOOF}.wav"
    audio.write_bytes(b"")
    tt.audio_path = str(audio)
    tt._batch_active = True
    tt._batch_queue = []

    tt._start_transcription_worker()

    batch = [line for line in tt._log_lines if line.startswith("▶ Batch: ")]
    assert batch == [f"▶ Batch: {CLEAN}.wav — last file in this batch"], tt._log_lines
    tt._worker = None


# ------------------------------------------------------------- engine output

@pytest.mark.parametrize("control", ALL_BIDI_CONTROLS)
def test_engine_output_lines_are_stripped(main_window, control):
    tt = main_window.task_tab
    tt._handle_line(f"Saving C:\\out\\a{control}b.srt\n")
    assert tt._log_lines[-1] == "Saving C:\\out\\ab.srt"


def test_engine_output_keeps_rtl_text_and_marks(main_window):
    tt = main_window.task_tab
    line = f"Speaker: \u0645\u0631\u062d\u0628\u0627 {LRM}x{RLM}"
    tt._handle_line(line)
    assert tt._log_lines[-1] == line


def test_progress_lines_still_bypass_the_log(main_window):
    tt = main_window.task_tab
    before = list(tt._log_lines)
    tt._handle_line(f"[PROGRESS] transcribe{RLO}|50")
    assert tt._log_lines == before


def test_done_line_shows_a_clean_folder(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    folder = str(tmp_path / f"out{RLO}dir")
    monkeypatch.setattr(tt, "_expected_output_paths", lambda *a, **k: (
        folder, os.path.join(folder, "a.txt"), os.path.join(folder, "a.srt")))
    monkeypatch.setattr(task_tab, "parse_srt_transcript", lambda path: [])
    tt._start_time = None
    tt._on_finished(0)
    done = [line for line in tt._log_lines if line.startswith("✓ Done. Saved to ")]
    assert done and _clean(done[-1]) and done[-1].endswith("outdir"), tt._log_lines


# -------------------------------------------------------------- voice profiles

def test_voice_profile_list_shows_a_clean_name(main_window, monkeypatch):
    st = main_window.settings_tab
    info = speaker_profiles.ProfileInfo(
        id="p1", name=f"Ann{RLO}eiv", embedding=[0.0], created="2026-11-24T10:00:00", updated="")
    monkeypatch.setattr(speaker_profiles, "list_profiles", lambda: [info])
    st._reload_profiles_list()
    assert st.profiles_list.count() == 1
    item = st.profiles_list.item(0)
    assert item.text() == "Anneiv  ·  saved 2026-11-24"
    assert item.data(task_tab.Qt.ItemDataRole.UserRole) == "p1"
    assert info.name == f"Ann{RLO}eiv"  # stored name untouched
