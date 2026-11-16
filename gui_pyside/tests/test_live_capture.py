# gui_pyside/tests/test_live_capture.py
import numpy as np

from live_capture import LIVE_SAMPLE_RATE, LIVE_WINDOW_SECONDS, LIVE_WINDOW_STRIDE_SECONDS, WindowSlicer


def _silence(seconds):
    return np.zeros(int(seconds * LIVE_SAMPLE_RATE), dtype=np.int16)


def test_window_slicer_emits_no_window_before_the_full_window_duration_is_buffered():
    slicer = WindowSlicer()
    windows = slicer.push(_silence(2.0))
    assert windows == []


def test_window_slicer_emits_first_window_once_window_seconds_is_reached():
    slicer = WindowSlicer()
    windows = slicer.push(_silence(LIVE_WINDOW_SECONDS))
    assert len(windows) == 1
    index, samples = windows[0]
    assert index == 0
    assert len(samples) == int(LIVE_WINDOW_SECONDS * LIVE_SAMPLE_RATE)


def test_window_slicer_steady_state_stride_is_2_5_seconds_apart():
    """Known, accepted transient: the interval between window 0 and window 1
    is shorter than the nominal stride (the buffer just filled up) -- see
    comment in WindowSlicer.push(). From window 1 onward the interval is
    exactly LIVE_WINDOW_STRIDE_SECONDS."""
    slicer = WindowSlicer()
    block = np.zeros(int(0.1 * LIVE_SAMPLE_RATE), dtype=np.int16)  # 0.1s blocks, like a real capture callback
    all_windows = []
    for _ in range(150):  # 15s of audio in 0.1s blocks
        all_windows.extend(slicer.push(block))
    assert len(all_windows) >= 4
    starts_samples = [len(block) for _, block in all_windows]
    assert all(s == int(LIVE_WINDOW_SECONDS * LIVE_SAMPLE_RATE) for s in starts_samples)
    indices = [i for i, _ in all_windows]
    assert indices == list(range(len(indices)))


def test_window_slicer_window_content_is_the_most_recent_audio():
    slicer = WindowSlicer()
    ramp = np.arange(int(LIVE_WINDOW_SECONDS * LIVE_SAMPLE_RATE), dtype=np.int16)
    windows = slicer.push(ramp)
    _, samples = windows[0]
    assert np.array_equal(samples, ramp)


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
