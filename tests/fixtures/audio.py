"""Synthetic audio generators for tests.

Everything here is generated in-process via numpy/wave — no binary
fixtures are committed to the repo. Keep clips short (a couple of
seconds at most); these are structural tests, not accuracy tests.
"""
import struct
import wave

import numpy as np


def write_tone_wav(path, duration_s=2.0, freq=440.0, sample_rate=16000, amplitude=0.3):
    """A short mono 16-bit PCM sine tone. Deterministic (no randomness)."""
    t = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    samples = (np.sin(2 * np.pi * freq * t) * amplitude * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    return path


def write_silence_wav(path, duration_s=0.3, sample_rate=16000):
    """Extremely short near-silent clip (a few hundred ms)."""
    n = int(sample_rate * duration_s)
    samples = np.zeros(n, dtype=np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    return path


def write_zero_byte_file(path):
    """0-byte file with a .wav extension — the simplest hostile input."""
    with open(path, "wb"):
        pass
    return path


def write_text_as_wav(path):
    """A plain-text file renamed to .wav — not media at all."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("this is not audio, just text pretending to be a .wav\n" * 50)
    return path


def write_multichannel_wav(path, channels=8, duration_s=0.3, sample_rate=16000):
    """A valid, structurally-normal WAV with an unusually high channel
    count. Real interfaces (audio-mixer loopback devices, multi-mic
    field recorders) can plausibly produce more than the usual 1-2
    channels."""
    n = int(sample_rate * duration_s)
    samples = np.zeros((n, channels), dtype=np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(samples.tobytes())
    return path


def write_wav_with_raw_framerate(path, framerate, n_samples=100):
    """Hand-crafts a structurally-valid RIFF/WAVE/fmt/data header with an
    arbitrary (possibly degenerate, e.g. 0) framerate field. The stdlib
    `wave` module trusts this field unconditionally -- it never validates
    it's positive -- so this is used to simulate a malformed-but-parseable
    header a hostile/corrupted file could plausibly contain."""
    data = b"\x00\x00" * n_samples
    with open(path, "wb") as f:
        riff_size = 36 + len(data)
        f.write(b"RIFF")
        f.write(struct.pack("<I", riff_size))
        f.write(b"WAVE")
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))
        f.write(struct.pack("<HHIIHH", 1, 1, framerate, framerate * 2, 2, 16))
        f.write(b"data")
        f.write(struct.pack("<I", len(data)))
        f.write(data)
    return path


def write_polyglot_png_prefixed_wav(path, duration_s=0.3, sample_rate=16000):
    """A PNG signature immediately followed by a complete, otherwise-valid
    RIFF/WAVE file -- a crude polyglot (bytes that could plausibly be probed
    as either format depending on which magic bytes a parser trusts first).
    Used to check that a confusing/dual-format file fails through the same
    explained error path as any other unreadable file, rather than some
    other unhandled exception type."""
    png_signature = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
    n = int(sample_rate * duration_s)
    samples = np.zeros(n, dtype=np.int16)
    with open(path, "wb") as f:
        f.write(png_signature)
        data = samples.tobytes()
        riff_size = 36 + len(data)
        f.write(b"RIFF")
        f.write(struct.pack("<I", riff_size))
        f.write(b"WAVE")
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))
        f.write(struct.pack("<HHIIHH", 1, 1, sample_rate, sample_rate * 2, 2, 16))
        f.write(b"data")
        f.write(struct.pack("<I", len(data)))
        f.write(data)
    return path


def write_truncated_wav(path, sample_rate=16000, declared_duration_s=5.0, actual_duration_s=0.2):
    """A WAV file with a valid-looking RIFF/fmt header that *declares* several
    seconds of audio in its data-chunk size, but whose body was cut short —
    simulates disk-full-mid-recording / a copy interrupted partway through."""
    n_declared = int(sample_rate * declared_duration_s)
    n_actual = int(sample_rate * actual_duration_s)
    declared_data_bytes = n_declared * 2  # 16-bit mono
    actual_samples = np.zeros(n_actual, dtype=np.int16).tobytes()

    with open(path, "wb") as f:
        # RIFF header claims the full (declared) size...
        riff_size = 36 + declared_data_bytes
        f.write(b"RIFF")
        f.write(struct.pack("<I", riff_size))
        f.write(b"WAVE")
        # fmt chunk
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))
        f.write(struct.pack("<HHIIHH", 1, 1, sample_rate, sample_rate * 2, 2, 16))
        # data chunk header claims declared_data_bytes...
        f.write(b"data")
        f.write(struct.pack("<I", declared_data_bytes))
        # ...but the file is physically truncated here, well short of that.
        f.write(actual_samples)
    return path
