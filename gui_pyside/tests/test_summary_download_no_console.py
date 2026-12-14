# coding: utf-8
"""T16 finding #13 (2026-12-08): "Summarize" in the installed app failed
while downloading the summary model.

The installed GUI runs under pythonw.exe, so sys.stdout/sys.stderr are None.
hf_hub_download's tqdm bar wrote to sys.stderr -> "'NoneType' object has no
attribute 'write'", and the broad except in summarize.download_model turned
that into "Check your internet connection" advice.

Checks (no network: hf_hub_download is replaced by a fake that draws a
huggingface_hub tqdm bar, the way the real download does):
- download_model works with sys.stdout/sys.stderr = None;
- main._ensure_std_streams() replaces None streams and leaves real ones;
- network failures keep the "check your internet connection" message,
  anything else gets the "unexpected error" one.
"""
import socket
import sys

import httpx
import huggingface_hub
import pytest
from huggingface_hub import errors as hf_errors
from huggingface_hub import utils as hf_utils

import summarize


@pytest.fixture
def spec(monkeypatch):
    monkeypatch.setattr(summarize, "_is_fully_cached", lambda s: False)
    monkeypatch.setattr(summarize, "_verify_parts", lambda s, paths: None)
    # disable_progress_bars() is process-wide; put it back for later tests.
    was_disabled = hf_utils.are_progress_bars_disabled()
    yield summarize.MODEL_CATALOG[summarize.DEFAULT_MODEL_KEY]
    if not was_disabled:
        hf_utils.enable_progress_bars()


def _fake_download_with_progress_bar(*args, **kwargs):
    with hf_utils.tqdm(total=10, desc=kwargs.get("filename", "x")) as bar:
        bar.update(10)
    return "C:/fake/" + kwargs["filename"]


def test_download_works_without_console_streams(monkeypatch, spec):
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", _fake_download_with_progress_bar)
    hf_utils.enable_progress_bars()
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setattr(sys, "stdout", None)
    path = summarize.download_model(spec)
    assert path.name == spec.filenames[0]


def test_ensure_std_streams_replaces_only_missing_streams(monkeypatch):
    import main

    real_out = sys.stdout
    monkeypatch.setattr(sys, "stderr", None)
    main._ensure_std_streams()
    try:
        assert sys.stderr is not None
        sys.stderr.write("discarded\n")
        assert sys.stdout is real_out
    finally:
        sys.stderr.close()


def _raised(exc, monkeypatch, spec):
    def failing(*args, **kwargs):
        raise exc

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", failing)
    with pytest.raises(summarize.SummarizationError) as excinfo:
        summarize.download_model(spec)
    return excinfo.value


def _http_error(status):
    request = httpx.Request("GET", "https://huggingface.co/x")
    response = httpx.Response(status, request=request)
    return hf_errors.HfHubHTTPError(f"{status} error", response=response)


NETWORK_ERRORS = [
    httpx.ConnectError("simulated: connection refused"),
    httpx.ReadTimeout("simulated: read timed out"),
    hf_errors.LocalEntryNotFoundError("simulated: cannot locate the file on the Hub"),
    ConnectionResetError("simulated: reset by peer"),
    TimeoutError("simulated: timed out"),
    socket.gaierror(11001, "simulated: getaddrinfo failed"),
]


@pytest.mark.parametrize("exc", NETWORK_ERRORS + ["http503", "http429"], ids=lambda e: type(e).__name__ if not isinstance(e, str) else e)
def test_network_failures_keep_the_internet_advice(monkeypatch, spec, exc):
    if exc == "http503":
        exc = _http_error(503)
    elif exc == "http429":
        exc = _http_error(429)
    e = _raised(exc, monkeypatch, spec)
    assert e.code == "model_download_failed"
    assert "Check your internet connection" in str(e)
    assert spec.repo_id in str(e)


@pytest.mark.parametrize("exc", [
    AttributeError("'NoneType' object has no attribute 'write'"),
    PermissionError(13, "simulated: access denied"),
    ValueError("simulated"),
    "http404",
], ids=lambda e: type(e).__name__ if not isinstance(e, str) else e)
def test_other_failures_get_the_unexpected_error_message(monkeypatch, spec, exc):
    if exc == "http404":
        exc = _http_error(404)
    e = _raised(exc, monkeypatch, spec)
    assert e.code == "model_download_unexpected"
    assert "internet connection" not in str(e)
    # The exception type is shown, so a bug report says what went wrong.
    assert type(exc).__name__ in str(e)
    assert e.params["model"] == spec.label and e.params["repo"] == spec.repo_id


def test_unexpected_failure_is_logged_with_its_type(monkeypatch, spec, caplog):
    with caplog.at_level("WARNING", logger=summarize.logger.name):
        _raised(AttributeError("boom"), monkeypatch, spec)
    assert "AttributeError" in caplog.text
