"""Standalone script (NOT collected by pytest) run as a real subprocess so
test_resilience.py can send it a hard, ungraceful termination mid-run —
something you cannot simulate by raising an exception in-process.

Usage:
    python kill_harness.py <audio_path> <output_dir> <n_segments> <delay_s>

Wires fakes into the real transcribe_with_speakers module (same technique as
conftest.py's patch_engine, just without pytest available in a bare
subprocess) so no GPU/network/real model is touched, then runs main() on
--device cpu. Each fake segment's `.text` access sleeps `delay_s` seconds,
which stalls precisely inside main()'s output-writing loop (step 3) — the
loop we want to catch mid-flight.
"""
import os
import sys
import time

TESTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, TESTS_DIR)

import transcribe_with_speakers as engine  # noqa: E402
from conftest import FakeSegment, FakeInfo  # noqa: E402


def main():
    audio_path, output_dir, n_segments, delay = sys.argv[1:5]
    n_segments = int(n_segments)
    delay = float(delay)

    os.environ.setdefault("HF_TOKEN", "hf_dummy_token_for_tests")

    def make_segment(i):
        def slow_text():
            time.sleep(delay)
            return f"segment number {i}"
        return FakeSegment(start=float(i), end=float(i + 1), text=slow_text)

    segments = [make_segment(i) for i in range(n_segments)]

    class FakeWhisperModel:
        def __init__(self, *a, **kw):
            pass

        def transcribe(self, audio_path, **kw):
            return iter(segments), FakeInfo(duration=float(n_segments))

    class FakePipeline:
        @classmethod
        def from_pretrained(cls, model_name, token=None, revision=None):
            return cls()

        def to(self, device):
            return self

        def __call__(self, audio_input, hook=None, **kwargs):
            class Result:
                speaker_diarization = []
            return Result()

    import numpy as np

    engine.WhisperModel = FakeWhisperModel
    engine.Pipeline = FakePipeline
    engine.decode_audio = lambda path, sampling_rate=16000: np.zeros(16000, dtype="float32")
    # Never hash the real cached weights / query the Hub from this harness.
    engine.verify_download_hash_or_explain = lambda *a, **kw: None
    # Nor read the machine's real HF cache: every model counts as cached, so
    # no [DOWNLOAD] lines depend on what this machine has downloaded.
    engine._file_in_cache = lambda *a: True

    sys.argv = [
        "transcribe_with_speakers.py", audio_path,
        "--output-dir", output_dir, "--device", "cpu",
    ]
    print("HARNESS_STARTING", flush=True)
    engine.main()
    print("HARNESS_DONE", flush=True)


if __name__ == "__main__":
    main()
