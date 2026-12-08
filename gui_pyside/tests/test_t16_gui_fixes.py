# coding: utf-8
"""T16 package 2: small GUI fixes found on the clean-VM run.

- #8  a user's Stop is reported as "Stopped.", not as an error;
- #9  the "isn't downloaded yet" banner is re-checked after a download/run,
      and params.model_cached checks the real cache layout;
- #17 an empty microphone error gets a reason (soundcard's mix-format assert
      gets its own message and a hint);
- #7  Elapsed ticks without engine output; a non-fatal hint after a long
      silence (the process is never stopped);
- #10 the engine child gets HF_HUB_DISABLE_SYMLINKS_WARNING=1;
- #15 file dialogs open in the last used folder, else Documents.
"""
import os

import pytest

import dialog_dirs
import params
import settings_tab as settings_tab_module
import store
import task_tab
import workers


# ---------------------------------------------------------------- #8 Stop

class _StoppedWorker:
    def __init__(self, stopped):
        self._stopped = stopped

    def stop_requested(self):
        return self._stopped

    def isFinished(self):
        return True


def test_transcribe_worker_reports_stop_requested(qapp):
    worker = workers.TranscribeWorker(["x"])
    assert worker.stop_requested() is False
    worker.stop()
    assert worker.stop_requested() is True


def test_user_stop_is_reported_as_stopped_not_as_an_error(main_window):
    tt = main_window.task_tab
    tt.audio_path = "C:/audio/clip.wav"
    tt._worker = _StoppedWorker(True)
    tt._start_time = None

    tt._on_finished(1)

    assert tt.status_label.text() == "Stopped."
    assert "error" not in tt.status_label.text()
    assert any("Stopped by you" in line for line in _log_lines(tt))


def test_crash_without_stop_is_still_an_error(main_window):
    tt = main_window.task_tab
    tt.audio_path = "C:/audio/clip.wav"
    tt._worker = _StoppedWorker(False)
    tt._start_time = None

    tt._on_finished(1)

    assert "Stopped with an error (code 1)" in tt.status_label.text()


def _log_lines(tt):
    return [entry[0] if isinstance(entry, tuple) else str(entry) for entry in tt._log_lines]


# ---------------------------------------------------------------- #9 model cache + banner

def _fake_whisper_cache(root, model, with_bin=True):
    snap = root / f"models--Systran--faster-whisper-{model}" / "snapshots" / "abc123"
    snap.mkdir(parents=True)
    if with_bin:
        (snap / "model.bin").write_bytes(b"x")


@pytest.fixture
def hub_cache(tmp_path, monkeypatch):
    import huggingface_hub.constants as constants

    cache = tmp_path / "hub"
    cache.mkdir()
    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(cache))
    return cache


def test_model_cached_needs_the_exact_repo_with_a_model_bin(hub_cache):
    _fake_whisper_cache(hub_cache, "base.en")
    _fake_whisper_cache(hub_cache, "small", with_bin=False)
    (hub_cache / "models--someone--base-thing").mkdir()
    assert params.model_cached("base") is False      # no substring match
    assert params.model_cached("small") is False     # no model.bin yet
    _fake_whisper_cache(hub_cache, "base")
    assert params.model_cached("base") is True


def test_model_cached_is_false_without_a_cache_folder(tmp_path, monkeypatch):
    import huggingface_hub.constants as constants

    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(tmp_path / "missing"))
    assert params.model_cached("base") is False


def test_download_done_and_run_end_recheck_the_banner(main_window, monkeypatch):
    tt = main_window.task_tab
    cached = {"value": False}
    monkeypatch.setattr(task_tab.params, "model_cached", lambda model: cached["value"])
    tt._revalidate()
    assert any("isn't downloaded" in w for w in tt.hw_warnings)

    cached["value"] = True
    tt._on_download_event("done", "speech", 100)
    assert not any("isn't downloaded" in w for w in tt.hw_warnings)

    cached["value"] = False
    tt._revalidate()
    cached["value"] = True
    tt.audio_path = "C:/audio/clip.wav"
    tt._worker = _StoppedWorker(False)
    tt._start_time = None
    tt._on_finished(1)
    assert not any("isn't downloaded" in w for w in tt.hw_warnings)


# ---------------------------------------------------------------- #17 microphone error

def _assertion_from(filename):
    namespace = {}
    exec(compile("def boom():\n    assert False\n", filename, "exec"), namespace)
    try:
        namespace["boom"]()
    except AssertionError as e:
        return e
    raise RuntimeError("unreachable")


def test_soundcard_mix_format_assert_is_unsupported_format():
    error = _assertion_from(os.path.join("site-packages", "soundcard", "mediafoundation.py"))
    assert workers.classify_capture_error(error) == (workers.CAPTURE_UNSUPPORTED_FORMAT, "", "AssertionError")


def test_other_errors_keep_their_text_and_type():
    assert workers.classify_capture_error(RuntimeError("device unplugged")) == (
        workers.CAPTURE_OTHER, "device unplugged", "RuntimeError")
    error = _assertion_from("somewhere_else.py")
    assert workers.classify_capture_error(error) == (workers.CAPTURE_OTHER, "", "AssertionError")


def _show_capture_error(main_window, monkeypatch, *args):
    tt = main_window.task_tab
    shown = []
    monkeypatch.setattr(task_tab.QMessageBox, "warning", lambda *a, **k: shown.append(a[2]))
    monkeypatch.setattr(tt, "_on_stop_live_clicked", lambda: None)
    tt._live_capture_worker = None
    tt._on_live_capture_error(*args)
    return tt, shown[0]


def test_empty_microphone_error_says_windows_gave_no_reason(main_window, monkeypatch):
    tt, text = _show_capture_error(main_window, monkeypatch, workers.CAPTURE_OTHER, "", "AssertionError")
    assert "Windows didn't give a reason" in text
    assert "Try another microphone" in text
    assert "failed: \n" not in text and not tt.status_label.text().endswith(": ")


def test_unsupported_microphone_format_gets_its_own_message_and_hint(main_window, monkeypatch):
    tt, text = _show_capture_error(
        main_window, monkeypatch, workers.CAPTURE_UNSUPPORTED_FORMAT, "", "AssertionError")
    assert "can't read audio in this microphone's format" in text
    assert "Try another microphone" in text
    assert "can't read audio in this microphone's format" in tt.status_label.text()


# ---------------------------------------------------------------- #7 elapsed ticker + silence hint

class _FakeClock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


def test_elapsed_ticks_without_engine_output_and_hints_after_silence(main_window, monkeypatch):
    tt = main_window.task_tab
    clock = _FakeClock(1000.0)
    monkeypatch.setattr(task_tab.time, "time", clock)
    tt._worker = _StoppedWorker(False)
    tt._start_time = 1000.0
    tt._last_engine_output = 1000.0
    tt.status_label.setText("Starting")

    clock.now = 1065.0
    tt._on_elapsed_tick()
    assert "1:05" in tt.timing_label.text()
    assert tt.status_label.text() == "Starting"

    clock.now = 1000.0 + task_tab.ENGINE_SILENCE_HINT_SECONDS + 5
    tt._on_elapsed_tick()
    assert "No news from the speech engine" in tt.status_label.text()
    assert tt._worker is not None  # never stopped

    tt._handle_line("Loading speech recognition model (CPU)...\n")
    assert tt.status_label.text() == "Starting"
    assert tt._last_engine_output == clock.now
    tt._worker = None  # MainWindow.closeEvent (teardown) would ask a fake if it runs


def test_elapsed_ticker_does_nothing_when_no_run(main_window):
    tt = main_window.task_tab
    tt._worker = None
    tt._start_time = None
    before = tt.timing_label.text()
    tt._on_elapsed_tick()
    assert tt.timing_label.text() == before
    assert not tt._elapsed_timer.isActive()


# ---------------------------------------------------------------- #10 child env

def test_engine_child_env_silences_the_symlink_warning(monkeypatch):
    monkeypatch.delenv("HF_HUB_DISABLE_SYMLINKS_WARNING", raising=False)
    assert workers.venv312_child_env()["HF_HUB_DISABLE_SYMLINKS_WARNING"] == "1"
    monkeypatch.setenv("HF_HUB_DISABLE_SYMLINKS_WARNING", "0")
    assert workers.venv312_child_env()["HF_HUB_DISABLE_SYMLINKS_WARNING"] == "0"


# ---------------------------------------------------------------- #15 dialog start folder

@pytest.fixture
def real_settings(tmp_path, monkeypatch):
    settings_dir = tmp_path / "Scribby"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_dir / "settings.json"))
    return settings_dir


def test_start_dir_defaults_to_documents_then_remembers(qapp, real_settings, tmp_path, monkeypatch):
    documents = tmp_path / "Documents"
    documents.mkdir()
    monkeypatch.setattr(dialog_dirs.QStandardPaths, "writableLocation", lambda location: str(documents))
    assert store.DEFAULT_SETTINGS["last_open_dir"] == ""
    assert dialog_dirs.start_dir() == str(documents)

    media = tmp_path / "media"
    media.mkdir()
    (media / "a.wav").write_bytes(b"x")
    dialog_dirs.remember(str(media / "a.wav"))
    assert dialog_dirs.start_dir() == os.path.normpath(str(media))

    dialog_dirs.remember(str(tmp_path))  # a folder is remembered as itself
    assert dialog_dirs.start_dir() == os.path.normpath(str(tmp_path))

    os.remove(media / "a.wav")
    os.rmdir(media)  # never a folder that no longer exists
    dialog_dirs.remember(str(media / "gone.wav"))
    assert dialog_dirs.start_dir() == str(documents)


def _capture_dialog(monkeypatch, module, name, result):
    seen = []

    def fake(*args, **kwargs):
        seen.append(args)
        return result

    monkeypatch.setattr(module.QFileDialog, name, fake)
    return seen


def test_task_tab_dialogs_start_in_the_remembered_folder(main_window, monkeypatch, tmp_path):
    tt = main_window.task_tab
    monkeypatch.setattr(task_tab.dialog_dirs, "start_dir", lambda: str(tmp_path))
    remembered = []
    monkeypatch.setattr(task_tab.dialog_dirs, "remember", remembered.append)

    seen = _capture_dialog(monkeypatch, task_tab, "getOpenFileNames", ([], ""))
    tt._browse_audio()
    assert seen[0][2] == str(tmp_path)

    seen = _capture_dialog(monkeypatch, task_tab, "getExistingDirectory", str(tmp_path / "out"))
    tt._browse_output_dir()
    assert seen[0][2] == str(tmp_path)
    assert remembered == [str(tmp_path / "out")]


def test_add_template_dialog_starts_in_the_remembered_folder(main_window, monkeypatch, tmp_path):
    st = main_window.settings_tab
    monkeypatch.setattr(settings_tab_module.dialog_dirs, "start_dir", lambda: str(tmp_path))
    seen = _capture_dialog(monkeypatch, settings_tab_module, "getOpenFileName", ("", ""))
    st._on_add_template_clicked()
    assert seen[0][2] == str(tmp_path)
