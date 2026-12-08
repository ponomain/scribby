"""T16 #10: the "Loading speech recognition model (...)" line names the
device the run actually uses, the ctranslate2 DLL fix (nvidia cuBLAS/cuDNN
bin dirs on PATH) is only applied for --device cuda -- a CPU run needs none
of those DLLs (checked 2026-12-08: a CPU tiny transcription without the fix
loads no cublas/cudnn/cudart module) -- and its [dll-fix] lines no longer go
to stdout (the GUI log)."""
import pytest

from conftest import FakeSegment, run_main
from test_adversarial_input_gaps import write_tone_wav


@pytest.mark.parametrize("device, label, fix_calls", [("cpu", "CPU", 0), ("cuda", "GPU", 1)])
def test_loading_line_names_the_device_and_dll_fix_is_cuda_only(
        engine, monkeypatch, patch_engine, tmp_path, capsys, device, label, fix_calls):
    calls = []
    monkeypatch.setattr(engine, "_enable_ctranslate2_dll_fix", lambda: calls.append(1))
    wav = tmp_path / "a.wav"
    write_tone_wav(wav, duration_s=0.3)
    patch_engine(segments=[FakeSegment(0.0, 1.0, "a")])
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", str(wav), "--output-dir", str(tmp_path / "out"),
        "--device", device, "--compute-type", "int8", "--speakers", "1"])
    out = capsys.readouterr().out
    assert code in (None, 0)
    assert f"Loading speech recognition model ({label})..." in out
    assert "(GPU)" not in out or label == "GPU"
    assert len(calls) == fix_calls


def test_dll_fix_lines_are_not_printed(engine, capsys, monkeypatch):
    monkeypatch.setattr(engine.os, "add_dll_directory", lambda path: type("H", (), {"close": lambda self: None})())
    path_before = engine.os.environ.get("PATH", "")
    try:
        engine._enable_ctranslate2_dll_fix()
    finally:
        engine._disable_ctranslate2_dll_fix()
    assert "[dll-fix]" not in capsys.readouterr().out
    assert engine.os.environ.get("PATH", "") == path_before
