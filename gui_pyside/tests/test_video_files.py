# coding: utf-8
"""feature-roadmap.md C5 (transcription from video files), GUI side.

The engine needs no extraction step (see tests/test_video_input.py), so the
GUI's only job is to ACCEPT video paths: DropZone's extension filter, the
Browse dialog's filters, and the "Unsupported format" message. Everything
else (queueing, _build_args) is format-agnostic and only checked here to
confirm a video path flows through unchanged.
"""
import os

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QFileDialog

import task_tab
import theme as th
from task_tab import (
    AUDIO_EXTENSIONS, MEDIA_EXTENSIONS, SUPPORTED_FORMATS_TEXT, VIDEO_EXTENSIONS, DropZone,
)

VIDEO_NAMES = ["clip.mp4", "clip.mov", "clip.mkv", "clip.webm", "clip.avi", "clip.m4v"]


def _drop_event(paths):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(p) for p in paths])
    ev = QDropEvent(
        QPointF(10, 10), Qt.DropAction.CopyAction, mime,
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
    )
    ev._mime_data_keepalive = mime  # see test_batch_queue._drop_event
    return ev


def test_extension_sets_are_consistent():
    assert VIDEO_EXTENSIONS == {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
    assert MEDIA_EXTENSIONS == AUDIO_EXTENSIONS | VIDEO_EXTENSIONS
    assert not (AUDIO_EXTENSIONS & VIDEO_EXTENSIONS)


def _real_files(tmp_path, *names):
    """Real empty files, as QUrl.toLocalFile() reports them (forward
    slashes): DropZone.dropEvent() only accepts existing regular files."""
    out = []
    for name in names:
        f = tmp_path / name
        f.write_bytes(b"")
        out.append(f.as_posix())
    return out


@pytest.mark.parametrize("name", VIDEO_NAMES)
def test_dropzone_accepts_video_extensions(qapp, tmp_path, name):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)
    (path,) = _real_files(tmp_path, name)

    zone.dropEvent(_drop_event([path]))

    assert received == [[path]]
    assert zone._error_active is False


def test_dropzone_extension_check_is_case_insensitive_for_video(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)
    (path,) = _real_files(tmp_path, "CLIP.MP4")

    zone.dropEvent(_drop_event([path]))

    assert received == [[path]]


def test_dropzone_mixed_audio_video_and_junk_drop(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)
    a, b, c, d = _real_files(tmp_path, "a.wav", "b.mp4", "c.txt", "d.exe")

    zone.dropEvent(_drop_event([a, b, c, d]))

    assert received == [[a, b]]
    assert zone._error_active is True


@pytest.mark.parametrize("name", ["notes.txt", "photo.png", "archive.zip", "movie.wmv", "clip"])
def test_dropzone_still_rejects_unsupported_extensions(qapp, tmp_path, name):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)
    (path,) = _real_files(tmp_path, name)

    zone.dropEvent(_drop_event([path]))

    assert received == []
    assert zone._error_active is True


@pytest.mark.parametrize("name", ["x.mp4", "x.wav", "Trip.MKV"])
def test_dropzone_rejects_a_directory_with_a_media_extension(qapp, tmp_path, name):
    """A folder named like a media file has a valid extension but is not a
    file: it must get the same invalid-drop flash as any other rejected
    drop, not be queued (audit 2026-09-20)."""
    folder = tmp_path / name
    folder.mkdir()
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)

    zone.dropEvent(_drop_event([folder.as_posix()]))

    assert received == []
    assert zone._error_active is True


def test_dropzone_rejects_a_nonexistent_media_path(qapp, tmp_path):
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)

    zone.dropEvent(_drop_event([(tmp_path / "gone.mp4").as_posix()]))

    assert received == []
    assert zone._error_active is True


def test_dropzone_directory_does_not_block_a_real_file_in_the_same_drop(qapp, tmp_path):
    folder = tmp_path / "x.mp4"
    folder.mkdir()
    (good,) = _real_files(tmp_path, "good.mp4")
    zone = DropZone(th.tokens(True))
    received = []
    zone.filesDropped.connect(received.append)

    zone.dropEvent(_drop_event([folder.as_posix(), good]))

    assert received == [[good]]
    assert zone._error_active is True


def test_unsupported_message_is_short_and_formats_move_to_sub_line(qapp):
    """The error's title line is one short sentence (a ~90-char sentence
    with the whole extension list middle-ellipsised its own format list
    away in the single-line ElidingLabel); the accepted formats are shown
    in full, un-elided-at-source, on the sub line instead."""
    zone = DropZone(th.tokens(True))
    zone._show_error()
    zone._error_timer.stop()

    title = zone.title_lbl._full_text
    assert title.startswith("Unsupported format")
    assert "video" in title
    assert len(title) <= 50, "keep the translatable error sentence short -- it must survive de/fr/ru at the 700 px window minimum"
    sub = zone.sub_lbl._full_text
    for ext in sorted(MEDIA_EXTENSIONS):
        assert ext.lstrip(".") in sub, f"{ext} missing from the error's format list"


def test_supported_formats_text_matches_accepted_extensions():
    listed = {f".{tok.strip()}" for tok in SUPPORTED_FORMATS_TEXT.replace("·", ",").split(",")}
    assert listed == MEDIA_EXTENSIONS


def test_error_flash_restores_idle_title_and_sub(qapp):
    zone = DropZone(th.tokens(True))
    idle_title, idle_sub = zone.title_lbl._full_text, zone.sub_lbl._full_text
    zone._show_error()
    zone._error_timer.stop()
    assert zone.sub_lbl._full_text == SUPPORTED_FORMATS_TEXT

    zone._clear_error()

    assert zone._error_active is False
    assert zone.title_lbl._full_text == idle_title
    assert zone.sub_lbl._full_text == idle_sub


def test_error_flash_restores_loaded_file_title_and_sub(qapp, tmp_path):
    """Regression: with a file already loaded, the error text used to stay
    in the title after the flash (only the no-file branch reset it)."""
    clip = tmp_path / "meeting.mp4"
    clip.write_bytes(b"")
    zone = DropZone(th.tokens(True))
    zone.set_file(str(clip))
    file_title, file_sub = zone.title_lbl._full_text, zone.sub_lbl._full_text
    assert file_title == "meeting.mp4"

    zone._show_error()
    zone._error_timer.stop()
    assert zone.title_lbl._full_text.startswith("Unsupported format")
    zone._clear_error()

    assert zone.title_lbl._full_text == file_title
    assert zone.title_lbl.toolTip() == str(clip)
    assert zone.sub_lbl._full_text == file_sub


def test_retranslate_during_error_keeps_error_state(qapp):
    zone = DropZone(th.tokens(True))
    zone._show_error()
    zone._error_timer.stop()
    zone.retranslate_ui()
    assert zone.title_lbl._full_text.startswith("Unsupported format")
    assert zone.sub_lbl._full_text == SUPPORTED_FORMATS_TEXT


def test_dropzone_labels_mention_video(qapp):
    zone = DropZone(th.tokens(True))
    assert "video" in zone.title_lbl._full_text
    assert "mp4" in zone.sub_lbl._full_text


def test_browse_dialog_offers_combined_audio_and_video_filters(main_window, monkeypatch):
    tt = main_window.task_tab
    captured = {}

    def fake_dialog(parent, title, directory, filters):
        captured["title"], captured["filters"] = title, filters
        return [], ""

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", fake_dialog)

    tt._browse_audio()

    groups = captured["filters"].split(";;")
    assert len(groups) == 4
    combined, audio, video, everything = groups
    assert all(f"*{e}" in combined for e in MEDIA_EXTENSIONS)
    assert all(f"*{e}" in audio for e in AUDIO_EXTENSIONS)
    assert not any(f"*{e}" in audio for e in VIDEO_EXTENSIONS)
    assert all(f"*{e}" in video for e in VIDEO_EXTENSIONS)
    assert everything == "All files (*.*)"
    assert "video" in captured["title"].lower()


def test_video_path_reaches_engine_args(main_window, tmp_path):
    """A video chosen via the drop/browse funnel is handed to the engine
    subprocess as the plain input path, same slot an audio file uses."""
    tt = main_window.task_tab
    video = tmp_path / "meeting.mp4"
    video.write_bytes(b"")

    tt._on_files_chosen([str(video)])
    args = tt._build_args()

    assert tt.audio_path == str(video)
    assert str(video) in args
    assert os.path.basename(str(video)) in tt.dropzone.title_lbl._full_text


def test_empty_state_hint_and_missing_file_status_mention_video(main_window):
    tt = main_window.task_tab
    assert "audio or video file" in tt.result_empty_hint.text()

    tt.audio_path = "C:/definitely/not/here.mp4"
    tt._on_run_clicked()
    assert tt.status_label.text() == "Choose an existing audio or video file"
