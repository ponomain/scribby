# coding: utf-8
"""First-run model downloads in the engine (installer plan task 3, spec 6.7).

Online, before a model that is not in the local Hugging Face cache is loaded,
the engine prints machine-readable lines for the GUI:

    [DOWNLOAD]start|speech|<MB>     [DOWNLOAD]done|speech
    [DOWNLOAD]failed|speech|network (network failure: message, exit 1, no traceback)
    [DOWNLOAD]failed|speech         (any other error: propagates as before)

and the same with `speaker` for the diarization pipeline. Nothing is printed
when the model is cached or in Offline mode (the offline path is unchanged).
The cache lookup (`_file_in_cache`) is patched here; nothing touches the
network or the real cache.
"""
import io

import httpx
import huggingface_hub.constants
import pytest
from huggingface_hub.errors import HfHubHTTPError, LocalEntryNotFoundError

from conftest import run_main
from fixtures.audio import write_silence_wav

DIARIZATION_REPO = "pyannote/speaker-diarization-community-1"


@pytest.fixture
def online(monkeypatch):
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", False)


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setattr(huggingface_hub.constants, "HF_HUB_OFFLINE", True)


def _batch_argv(tmp_path, *extra):
    wav = write_silence_wav(tmp_path / "clip.wav")
    return ["transcribe_with_speakers.py", *extra, "--output-dir", str(tmp_path / "out"), str(wav)]


def _cache(engine, monkeypatch, cached):
    """cached: True/False for every repo, or a set of repo ids that are cached."""
    if isinstance(cached, bool):
        monkeypatch.setattr(engine, "_file_in_cache", lambda *a: cached)
    else:
        monkeypatch.setattr(engine, "_file_in_cache", lambda repo_id, filename, revision: repo_id in cached)


def _connect_error():
    return httpx.ConnectError("[Errno 11001] getaddrinfo failed")


def _wrapped_connect_error():
    err = LocalEntryNotFoundError("An error happened while trying to locate the file on the Hub")
    err.__cause__ = _connect_error()
    return err


def _http_error(status):
    url = "https://huggingface.co/x"
    return HfHubHTTPError(str(status), response=httpx.Response(status, request=httpx.Request("GET", url)))


# ---------------------------------------------------------------- speech model

def test_start_and_done_printed_only_when_not_cached(engine, monkeypatch, tmp_path, patch_engine, online,
                                                     capsys):
    patch_engine(segments=[])
    _cache(engine, monkeypatch, False)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    out = capsys.readouterr().out
    assert code is None, out
    assert "[DOWNLOAD]start|speech|3174" in out and "[DOWNLOAD]done|speech" in out  # large-v3: 3.1 GB
    assert out.index("[DOWNLOAD]start|speech") < out.index("[DOWNLOAD]done|speech")
    assert "|speaker" not in out, "a single-speaker run never loads the speaker model"


def test_download_lines_bracket_the_model_construction(engine, monkeypatch, tmp_path, patch_engine, online,
                                                       capsys):
    patch_engine(segments=[])
    _cache(engine, monkeypatch, False)
    seen = []
    real = engine.WhisperModel

    def spy(*a, **k):
        seen.append(capsys.readouterr().out)
        return real(*a, **k)

    monkeypatch.setattr(engine, "WhisperModel", spy)
    run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    after = capsys.readouterr().out
    assert "[DOWNLOAD]start|speech" in seen[0] and "[DOWNLOAD]done" not in seen[0]
    assert "[DOWNLOAD]done|speech" in after


def test_hash_check_still_runs_after_a_download(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], diarization_pairs=[])
    _cache(engine, monkeypatch, False)
    checks = []
    monkeypatch.setattr(engine, "verify_download_hash_or_explain",
                        lambda repo_id, *a, **k: checks.append((repo_id, capsys.readouterr().out)))
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))
    assert code is None
    assert [repo for repo, _ in checks] == ["Systran/faster-whisper-large-v3", DIARIZATION_REPO]
    assert "[DOWNLOAD]done|speech" in checks[0][1]
    assert "[DOWNLOAD]done|speaker" in checks[1][1]


def test_unpinned_base_model_gets_its_size(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[])
    lookups = []
    monkeypatch.setattr(engine, "_file_in_cache", lambda *a: lookups.append(a) or False)
    run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1", "--model", "base"))
    out = capsys.readouterr().out
    assert "[DOWNLOAD]start|speech|154" in out  # 0.15 GB
    assert lookups == [("Systran/faster-whisper-base", "model.bin", None)]


def test_no_download_lines_when_cached(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], diarization_pairs=[])
    _cache(engine, monkeypatch, True)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))
    out = capsys.readouterr().out
    assert code is None, out
    assert "[DOWNLOAD]" not in out


def test_no_download_lines_in_offline_mode(engine, monkeypatch, tmp_path, patch_engine, offline, capsys):
    patch_engine(segments=[])
    _cache(engine, monkeypatch, False)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    out = capsys.readouterr().out
    assert code == 1
    assert "[DOWNLOAD]" not in out and "Offline mode is on" in out


def test_network_failure_prints_failed_and_exits_1(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], whisper_construct_raises=_connect_error())
    _cache(engine, monkeypatch, False)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    out = capsys.readouterr().out
    assert code == 1
    assert "[DOWNLOAD]failed|speech|network" in out and "Traceback" not in out
    assert "[DOWNLOAD]done" not in out
    assert engine.network_failure_message("the 'large-v3' speech-recognition model") in out


def test_wrapped_network_failure_also_counts(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], whisper_construct_raises=_wrapped_connect_error())
    _cache(engine, monkeypatch, False)
    assert run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1", "--model", "base")) == 1
    assert "[DOWNLOAD]failed|speech|network" in capsys.readouterr().out


def test_non_network_error_still_propagates(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], whisper_construct_raises=RuntimeError("CUDA failed with error out of memory"))
    _cache(engine, monkeypatch, False)
    with pytest.raises(RuntimeError, match="CUDA"):
        run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    out = capsys.readouterr().out
    assert "[DOWNLOAD]failed|speech" in out and "[DOWNLOAD]failed|speech|network" not in out


def test_live_session_prints_download_lines(engine, monkeypatch, patch_engine, online, capsys):
    patch_engine(segments=[])
    _cache(engine, monkeypatch, False)
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--live-session", "--model", "small",
        "--device", "cpu", "--compute-type", "int8",
    ])
    out = capsys.readouterr().out
    assert code is None, out
    assert "[DOWNLOAD]start|speech|512" in out and "[DOWNLOAD]done|speech" in out
    assert out.index("[DOWNLOAD]done|speech") < out.index("Live session ready.")


def test_live_session_network_failure_exits_cleanly(engine, monkeypatch, patch_engine, online, capsys):
    patch_engine(segments=[], whisper_construct_raises=_connect_error())
    _cache(engine, monkeypatch, False)
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    code = run_main(engine, monkeypatch, [
        "transcribe_with_speakers.py", "--live-session", "--model", "small",
        "--device", "cpu", "--compute-type", "int8",
    ])
    out = capsys.readouterr().out
    assert code == 1 and "[DOWNLOAD]failed|speech|network" in out
    assert "Live session ready." not in out


# ---------------------------------------------------------------- speaker model

def test_speaker_model_lines(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], diarization_pairs=[])
    lookups = []
    monkeypatch.setattr(engine, "_file_in_cache",
                        lambda repo_id, filename, revision: lookups.append((repo_id, filename, revision))
                        or repo_id != DIARIZATION_REPO)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))
    out = capsys.readouterr().out
    assert code is None, out
    assert "[DOWNLOAD]start|speaker|102" in out and "[DOWNLOAD]done|speaker" in out  # 0.1 GB
    assert out.index("[DOWNLOAD]start|speaker") < out.index("[DOWNLOAD]done|speaker")
    assert "|speech" not in out
    assert (DIARIZATION_REPO, "config.yaml", engine.DIARIZATION_PIPELINE_REVISION) in lookups


def test_speaker_network_failure_has_marker(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], pipeline_from_pretrained_raises=_wrapped_connect_error())
    _cache(engine, monkeypatch, {"Systran/faster-whisper-large-v3"})
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path))
    out = capsys.readouterr().out
    assert code == 1 and "[DOWNLOAD]failed|speaker|network" in out and "Traceback" not in out
    assert engine.network_failure_message("the speaker-identification model") in out


def test_speaker_non_network_failure_has_no_marker(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], pipeline_from_pretrained_raises=RuntimeError("bad checkpoint"))
    _cache(engine, monkeypatch, {"Systran/faster-whisper-large-v3"})
    with pytest.raises(RuntimeError, match="bad checkpoint"):
        run_main(engine, monkeypatch, _batch_argv(tmp_path))
    out = capsys.readouterr().out
    assert "[DOWNLOAD]failed|speaker" in out and "|network" not in out


def test_speaker_gated_401_is_not_a_network_failure(engine, monkeypatch, tmp_path, patch_engine, online, capsys):
    patch_engine(segments=[], pipeline_from_pretrained_raises=_http_error(401))
    _cache(engine, monkeypatch, {"Systran/faster-whisper-large-v3"})
    with pytest.raises(HfHubHTTPError):
        run_main(engine, monkeypatch, _batch_argv(tmp_path))
    out = capsys.readouterr().out
    assert "[DOWNLOAD]failed|speaker" in out and "|network" not in out
    assert "HF_TOKEN" in out, "the old token/connection hint still prints"


def test_offline_mode_error_is_not_network_failure(engine, monkeypatch, tmp_path, patch_engine, offline, capsys):
    # Pre-flight passes (cached), the load still misses: the old offline message.
    patch_engine(segments=[], whisper_construct_raises=_wrapped_connect_error())
    _cache(engine, monkeypatch, True)
    code = run_main(engine, monkeypatch, _batch_argv(tmp_path, "--speakers", "1"))
    out = capsys.readouterr().out
    assert code == 1
    assert "Offline mode is on" in out and "[DOWNLOAD]" not in out
    assert "check the internet connection" not in out


# ---------------------------------------------------------------- the predicate

@pytest.mark.parametrize("status", [401, 403, 404])
def test_gated_401_is_not_a_network_failure(engine, status):
    err = _http_error(status)
    assert engine._is_network_failure(err) is False
    wrapper = LocalEntryNotFoundError("wrapped")
    wrapper.__cause__ = err
    assert engine._is_network_failure(wrapper) is False


@pytest.mark.parametrize("status", [408, 429, 500, 503])
def test_server_side_status_wrapped_counts_as_network(engine, status):
    wrapper = LocalEntryNotFoundError("wrapped")
    wrapper.__cause__ = _http_error(status)
    assert engine._is_network_failure(wrapper) is True


@pytest.mark.parametrize("make", [
    _connect_error,
    _wrapped_connect_error,
    lambda: httpx.ConnectTimeout("timed out"),
    lambda: httpx.ProxyError("proxy refused"),
    lambda: httpx.ReadError("connection reset"),
])
def test_network_errors_are_detected(engine, make):
    assert engine._is_network_failure(make()) is True


def test_context_chain_is_followed(engine):
    try:
        try:
            raise _connect_error()
        except httpx.ConnectError:
            raise RuntimeError("outer")
    except RuntimeError as outer:
        assert engine._is_network_failure(outer) is True


@pytest.mark.parametrize("err", [
    RuntimeError("CUDA"),
    OSError("Consistency check failed"),
    ConnectionRefusedError("raw builtin, never seen without httpx around it"),
    TimeoutError("filelock-like"),
    _http_error(500),  # unwrapped HTTP status: not a transport failure
])
def test_other_errors_are_not_network_failures(engine, err):
    assert engine._is_network_failure(err) is False


def test_only_httpx_transport_errors_match(engine):
    class TransportError(Exception):  # same name, other module
        pass

    assert engine._is_network_failure(TransportError("x")) is False
    assert issubclass(httpx.ConnectError, httpx.TransportError)  # what the name match relies on


def test_cyclic_chain_terminates(engine):
    a, b = RuntimeError("a"), RuntimeError("b")
    a.__cause__, b.__cause__ = b, a
    assert engine._is_network_failure(a) is False


def test_emit_download_format(engine, capsys):
    engine.emit_download("start", "speech", 3174)
    engine.emit_download("start", "speaker")
    engine.emit_download("failed", "speaker", "network")
    engine.emit_download("done", "speech")
    assert capsys.readouterr().out.splitlines() == [
        "[DOWNLOAD]start|speech|3174", "[DOWNLOAD]start|speaker",
        "[DOWNLOAD]failed|speaker|network", "[DOWNLOAD]done|speech",
    ]


def test_network_failure_message_names_the_model(engine):
    text = engine.network_failure_message("the speaker-identification model")
    assert "the speaker-identification model" in text
    assert "check the internet connection and run again" in text
    assert "resume" not in text.lower() and "%" not in text
