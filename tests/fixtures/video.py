"""Synthetic video-container generators for tests (feature-roadmap.md C5).

Same rule as audio.py: everything is generated in-process, no binary
fixtures are committed. There is no system ffmpeg on the dev machine, so
muxing goes through PyAV (`av`, already installed as faster-whisper's
decoder -- no new dependency), which bundles its own FFmpeg libraries.
The clips are tiny (a second of a 160x120 flat-colour video) -- these are
structural tests of container handling, not codec-quality tests.
"""
import av
import av.codec
from av.stream import Disposition
import numpy as np
import pytest

AUDIO_RATE = 48000

# (label, extension, video codec candidates in preference order, audio
# codec). h264 falls back to mpeg4 when libx264 isn't compiled into the
# installed PyAV wheel's FFmpeg; the fallback still exercises the same
# container (mp4/mov/mkv) demuxer path, which is what these tests are about.
CONTAINER_CASES = [
    ("mp4-h264-aac", ".mp4", ("libx264", "mpeg4"), "aac"),
    ("mov-h264-aac", ".mov", ("libx264", "mpeg4"), "aac"),
    ("mkv-h264-aac", ".mkv", ("libx264", "mpeg4"), "aac"),
    ("webm-vp9-opus", ".webm", ("libvpx-vp9",), "libopus"),
    ("avi-mpeg4-mp3", ".avi", ("mpeg4",), "libmp3lame"),
]


def first_available_encoder(*names):
    """First of `names` that this PyAV build can encode with, else None."""
    for name in names:
        try:
            av.codec.Codec(name, "w")
            return name
        except Exception:
            continue
    return None


def require_encoder(*names):
    """Like first_available_encoder(), but SKIPS the calling test when none
    of `names` can be encoded (an environment gap in this PyAV build, not an
    engine bug) instead of returning None -- write_video_file(None, ...)
    would silently build a different file (audio-only) and let a test
    assert on the wrong thing."""
    found = first_available_encoder(*names)
    if found is None:
        pytest.skip(f"no encoder among {names} in this PyAV build")
    return found


def _tone(freq, duration_s, amplitude=0.5):
    t = np.arange(int(AUDIO_RATE * duration_s)) / AUDIO_RATE
    return (np.sin(2 * np.pi * freq * t) * amplitude * 32767).astype(np.int16)


def _encode_audio_track(container, stream, samples):
    """Feeds mono int16 `samples` through `stream`'s encoder in 1024-sample
    frames (a size every codec used here accepts)."""
    for start in range(0, len(samples), 1024):
        chunk = samples[start:start + 1024]
        frame = av.AudioFrame.from_ndarray(chunk.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate = AUDIO_RATE
        frame.pts = start
        for packet in stream.encode(frame):
            container.mux(packet)
    for packet in stream.encode():
        container.mux(packet)


def write_video_file(path, vcodec, acodec, audio_freqs=(440.0,), duration_s=1.0, default_audio_track=None, fmt=None):
    """Muxes a small synthetic video into `path` (container chosen by its
    extension). `audio_freqs` is one pure-tone frequency (Hz) per audio
    track, in stream order -- pass an empty tuple for a video with NO audio
    track, or two frequencies for a multi-track file whose tracks can be
    told apart afterwards by their dominant frequency. `vcodec=None` writes
    an audio-only container (no video stream). `default_audio_track` (index
    into `audio_freqs`) sets the "default" disposition flag on that track
    only -- used to prove the flag does not influence which track is
    decoded. `fmt` forces the muxer (e.g. "mp4" for an ``.m4v`` name, whose
    default muxer would be raw MPEG-4 video, not a container)."""
    container = av.open(str(path), "w", format=fmt)
    try:
        video_stream = None
        if vcodec is not None:
            video_stream = container.add_stream(vcodec, rate=10)
            video_stream.width, video_stream.height = 160, 120
            video_stream.pix_fmt = "yuv420p"
        audio_streams = []
        for _ in audio_freqs:
            stream = container.add_stream(acodec, rate=AUDIO_RATE)
            stream.layout = "mono"
            audio_streams.append(stream)
        if default_audio_track is not None:
            for i, stream in enumerate(audio_streams):
                stream.disposition = Disposition.default if i == default_audio_track else Disposition(0)

        if video_stream is not None:
            for i in range(int(duration_s * 10)):
                arr = np.full((120, 160, 3), (i * 25) % 255, dtype=np.uint8)
                frame = av.VideoFrame.from_ndarray(arr, format="rgb24")
                for packet in video_stream.encode(frame):
                    container.mux(packet)
            for packet in video_stream.encode():
                container.mux(packet)

        for stream, freq in zip(audio_streams, audio_freqs):
            _encode_audio_track(container, stream, _tone(freq, duration_s))
    finally:
        container.close()
    return path


def dominant_frequency(waveform, sample_rate=16000):
    """Frequency (Hz) of the strongest FFT bin of a mono waveform -- used to
    tell which audio track of a multi-track file decode_audio picked."""
    spectrum = np.abs(np.fft.rfft(waveform))
    return float(np.argmax(spectrum) * sample_rate / len(waveform))
