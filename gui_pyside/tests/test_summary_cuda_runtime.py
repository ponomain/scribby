# coding: utf-8
"""summarize.ensure_llama_runtime(): the CUDA 13 cuBLAS preflight that runs
before the summary model is downloaded or llama_cpp is imported.

Facts it is built on (checked 2026-11-12 on the dev machine, see the
function's docstring): the llama-cpp-python v0.3.35-cu132 wheel's
ggml-cuda.dll imports cublas64_13.dll (which imports cublasLt64_13.dll), and
ggml.dll imports ggml-cuda.dll directly, so without those two DLLs llama.dll
does not load at all -- no CPU fallback. llama_cpp loads with winmode=0, so
os.add_dll_directory() does not help; preloading the DLLs by full path does.

No real DLL is loaded here: the two Windows seams (_preload_dll,
_can_load_dll) are patched, and the lib dir is a tmp_path stand-in."""
import pytest

import summarize


@pytest.fixture
def runtime(monkeypatch, tmp_path):
    """A fake llama_cpp lib dir with ggml-cuda.dll, a fake site-packages
    around it, no CUDA_PATH, and recording stand-ins for the DLL seams."""
    site = tmp_path / "site-packages"
    lib = site / "llama_cpp" / "lib"
    lib.mkdir(parents=True)
    (lib / "ggml-cuda.dll").write_bytes(b"")
    monkeypatch.setattr(summarize, "_llama_runtime_ready", False)
    monkeypatch.setattr(summarize, "_llama_lib_dir", lambda: lib)
    monkeypatch.setattr(summarize.sys, "platform", "win32")
    for key in list(summarize.os.environ):
        if key.upper().startswith("CUDA_PATH"):
            monkeypatch.delenv(key)

    state = {"preloaded": [], "loadable_by_name": set(), "lib": lib, "site": site, "tmp": tmp_path}

    def fake_preload(path):
        state["preloaded"].append(str(path))

    monkeypatch.setattr(summarize, "_preload_dll", fake_preload)
    monkeypatch.setattr(summarize, "_can_load_dll", lambda name: name in state["loadable_by_name"])
    return state


def _make_dll_dir(path):
    path.mkdir(parents=True, exist_ok=True)
    for name in summarize.LLAMA_CUDA_DLLS:
        (path / name).write_bytes(b"")
    return path


def test_dll_list_matches_the_wheels_import_table():
    assert summarize.LLAMA_CUDA_DLLS == ("cublasLt64_13.dll", "cublas64_13.dll")


def test_missing_cublas_raises_clear_error_before_any_download(runtime, monkeypatch, tmp_path):
    monkeypatch.setattr(summarize, "download_model",
                        lambda *a, **k: pytest.fail("must not download a model the runtime can't load"))
    with pytest.raises(summarize.SummarizationError) as exc:
        summarize.summarize_transcript(
            [{"time": "0", "speaker_idx": 0, "text": "hello"}], "vikhr1_5b", tmp_path / "out.md")
    msg = str(exc.value)
    assert "cublas64_13.dll" in msg and "cublasLt64_13.dll" in msg
    assert "Transcription doesn't need them and still works" in msg
    assert not summarize._llama_runtime_ready


def test_missing_cublas_message_puts_the_venv_wheels_first(runtime):
    """The pip wheels are part of requirements-gui.txt, so the primary fix is
    re-running setup.ps1 (or the exact pip command); the CUDA Toolkit is only
    the alternative and must come after both."""
    with pytest.raises(summarize.SummarizationError) as exc:
        summarize.ensure_llama_runtime()
    msg = str(exc.value)
    pip_cmd = ("venv_gui\\Scripts\\python.exe -m pip install "
               "nvidia-cublas==13.2.2.2 nvidia-cuda-nvrtc==13.2.86")
    assert "setup.ps1" in msg
    assert pip_cmd in msg
    assert "CUDA Toolkit 13" in msg
    assert msg.index("setup.ps1") < msg.index("CUDA Toolkit 13")
    assert msg.index(pip_cmd) < msg.index("CUDA Toolkit 13")
    assert "restart Scribby" in msg


def test_wheel_pins_in_the_message_match_requirements_gui():
    """One source of truth for the advice: the pins quoted to the user must be
    the ones requirements-gui.txt installs. Skipped until that file carries
    the nvidia-cublas line."""
    req = summarize.Path(summarize.__file__).resolve().parent / "requirements-gui.txt"
    if not req.is_file():
        pytest.skip("requirements-gui.txt not present")
    pins = {line.split("#")[0].strip().lower()
            for line in req.read_text(encoding="utf-8").splitlines()}
    if not any(p.startswith("nvidia-cublas==") for p in pins):
        pytest.skip("requirements-gui.txt does not pin nvidia-cublas yet")
    for pin in summarize.LLAMA_CUDA_WHEEL_PINS:
        assert pin.lower() in pins, pin


def test_venv_wheel_dir_wins_over_cuda_path(runtime, monkeypatch):
    wheel_dir = _make_dll_dir(runtime["site"] / "nvidia" / "cu13" / "bin" / "x86_64")
    toolkit = runtime["tmp"] / "CUDA" / "v13.3"
    _make_dll_dir(toolkit / "bin" / "x64")
    _make_dll_dir(toolkit / "bin")
    monkeypatch.setenv("CUDA_PATH", str(toolkit))
    summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == [str(wheel_dir / "cublasLt64_13.dll"), str(wheel_dir / "cublas64_13.dll")]


def test_already_loadable_by_name_is_accepted_without_preloading(runtime):
    runtime["loadable_by_name"].update(summarize.LLAMA_CUDA_DLLS)
    summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == []
    assert summarize._llama_runtime_ready


def test_pip_wheel_dir_is_preloaded_by_full_path_lt_first(runtime):
    wheel_dir = _make_dll_dir(runtime["site"] / "nvidia" / "cu13" / "bin" / "x86_64")
    runtime["loadable_by_name"].update(summarize.LLAMA_CUDA_DLLS)  # the venv copy still wins
    summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == [str(wheel_dir / "cublasLt64_13.dll"), str(wheel_dir / "cublas64_13.dll")]


def test_cuda_path_bin_x64_is_used_when_not_on_path(runtime, monkeypatch):
    toolkit = runtime["tmp"] / "CUDA" / "v13.3"
    x64 = _make_dll_dir(toolkit / "bin" / "x64")
    monkeypatch.setenv("CUDA_PATH", str(toolkit))
    summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == [str(x64 / "cublasLt64_13.dll"), str(x64 / "cublas64_13.dll")]
    assert summarize._llama_runtime_ready


def test_a_dir_with_only_one_of_the_dlls_is_skipped(runtime, monkeypatch):
    toolkit = runtime["tmp"] / "CUDA"
    (toolkit / "bin" / "x64").mkdir(parents=True)
    (toolkit / "bin" / "x64" / "cublas64_13.dll").write_bytes(b"")
    monkeypatch.setenv("CUDA_PATH", str(toolkit))
    with pytest.raises(summarize.SummarizationError):
        summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == []


def test_preload_failure_falls_through_to_next_candidate(runtime, monkeypatch):
    _make_dll_dir(runtime["site"] / "nvidia" / "cu13" / "bin" / "x86_64")
    toolkit = runtime["tmp"] / "CUDA"
    x64 = _make_dll_dir(toolkit / "bin" / "x64")
    monkeypatch.setenv("CUDA_PATH", str(toolkit))
    loaded = []

    def flaky(path):
        if "nvidia" in str(path):
            raise OSError("[WinError 193] not a valid Win32 application")
        loaded.append(str(path))

    monkeypatch.setattr(summarize, "_preload_dll", flaky)
    summarize.ensure_llama_runtime()
    assert loaded == [str(x64 / "cublasLt64_13.dll"), str(x64 / "cublas64_13.dll")]


def test_cpu_only_build_needs_no_cuda(runtime):
    (runtime["lib"] / "ggml-cuda.dll").unlink()
    summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == []
    assert summarize._llama_runtime_ready


def test_non_windows_is_a_no_op(runtime, monkeypatch):
    monkeypatch.setattr(summarize.sys, "platform", "linux")
    summarize.ensure_llama_runtime()
    assert runtime["preloaded"] == []


def test_success_is_cached_for_the_process(runtime):
    runtime["loadable_by_name"].update(summarize.LLAMA_CUDA_DLLS)
    summarize.ensure_llama_runtime()
    runtime["loadable_by_name"].clear()
    summarize.ensure_llama_runtime()  # no second probe, no raise


def test_load_model_turns_an_import_failure_into_summarization_error(runtime, monkeypatch, tmp_path):
    """Any other reason llama.dll won't load (e.g. a missing VC++ runtime)
    must reach the user as a SummarizationError, not the generic
    "Unexpected error" net in SummarizeWorker."""
    import builtins

    runtime["loadable_by_name"].update(summarize.LLAMA_CUDA_DLLS)
    real_import = builtins.__import__

    def failing_import(name, *a, **k):
        if name == "llama_cpp":
            raise RuntimeError("Failed to load shared library 'llama.dll'")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", failing_import)
    with pytest.raises(summarize.SummarizationError, match="llama.dll"):
        summarize.load_model(tmp_path / "model.gguf")
