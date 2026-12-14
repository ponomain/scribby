# gui_pyside/tests/test_live_capture.py
import numpy as np

from live_capture import LIVE_SAMPLE_RATE, LIVE_WINDOW_SECONDS, LIVE_WINDOW_STRIDE_SECONDS, WindowSlicer


def _silence(seconds):
    return np.zeros(int(seconds * LIVE_SAMPLE_RATE), dtype=np.int16)


def test_window_slicer_emits_no_window_before_the_full_window_duration_is_buffered():
    slicer = WindowSlicer()
    windows = slicer.push(_silence(2.0))
    assert windows == []


def test_window_slicer_emits_the_first_window_of_the_most_recent_audio_once_full():
    slicer = WindowSlicer()
    ramp = np.arange(int(LIVE_WINDOW_SECONDS * LIVE_SAMPLE_RATE), dtype=np.int16)
    windows = slicer.push(ramp)
    assert len(windows) == 1
    index, samples = windows[0]
    assert index == 0
    assert np.array_equal(samples, ramp)


def test_window_slicer_steady_state_stride_is_2_5_seconds_apart():
    """Window 0 -> 1 is shorter than the stride (accepted startup transient,
    see WindowSlicer); from window 1 on the gap is exactly the stride."""
    slicer = WindowSlicer()
    block = np.zeros(int(0.1 * LIVE_SAMPLE_RATE), dtype=np.int16)  # 0.1s blocks, like a real capture callback
    all_windows, emitted_at = [], []
    for n in range(1, 151):  # 15s of audio in 0.1s blocks
        for window in slicer.push(block):
            all_windows.append(window)
            emitted_at.append(n * len(block))
    assert len(all_windows) >= 4
    assert all(len(w) == int(LIVE_WINDOW_SECONDS * LIVE_SAMPLE_RATE) for _, w in all_windows)
    assert [i for i, _ in all_windows] == list(range(len(all_windows)))
    gaps = np.diff(emitted_at)
    assert all(g == int(LIVE_WINDOW_STRIDE_SECONDS * LIVE_SAMPLE_RATE) for g in gaps[1:])


import wave as wave_module

from live_capture import SessionRecorder, write_wav_chunk


def test_session_recorder_writes_a_valid_incrementally_growing_wav(tmp_path):
    path = tmp_path / "session.wav"
    recorder = SessionRecorder(path)
    recorder.write(np.zeros(1600, dtype=np.int16))  # 0.1s of silence
    recorder.write(np.ones(1600, dtype=np.int16) * 100)
    recorder.close()

    with wave_module.open(str(path), "rb") as wav_file:
        assert wav_file.getnchannels() == 1
        assert wav_file.getframerate() == LIVE_SAMPLE_RATE
        assert wav_file.getnframes() == 3200


def test_write_wav_chunk_produces_a_readable_single_window_file(tmp_path):
    path = tmp_path / "chunk_0.wav"
    samples = np.arange(1000, dtype=np.int16)
    write_wav_chunk(path, samples)

    with wave_module.open(str(path), "rb") as wav_file:
        assert wav_file.getnframes() == 1000
        frames = wav_file.readframes(1000)
        assert np.frombuffer(frames, dtype=np.int16).tolist() == samples.tolist()
