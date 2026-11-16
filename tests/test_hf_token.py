"""hf_token: where Scribby finds the Hugging Face token (2026-11-07, user
decision: the HF_TOKEN env var + the standard HF token file for v0.1.0).

No network anywhere: huggingface_hub.get_token is replaced whenever the
request-time variant is exercised, and socket.connect is tripwired."""
import builtins
import socket

import pytest

import hf_token

# Captured at import, before the conftest fixture swaps it for a stand-in.
_REAL_TOKEN_FILE_PATH = hf_token.token_file_path
ENV = {"HF_TOKEN": "hf_env_token"}


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def tripwire(*a, **k):
        raise AssertionError("hf_token must not open a network connection")

    monkeypatch.setattr(socket.socket, "connect", tripwire)


def _file(tmp_path, content, name="token"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------- precedence

def test_env_var_wins_over_the_file(tmp_path):
    path = _file(tmp_path, "hf_file_token")
    assert hf_token.resolve_hf_token(ENV, path) == ("hf_env_token", hf_token.SOURCE_ENV)


def test_file_is_used_when_the_env_var_is_unset(tmp_path):
    path = _file(tmp_path, "hf_file_token\n")
    assert hf_token.resolve_hf_token({}, path) == ("hf_file_token", hf_token.SOURCE_FILE)


@pytest.mark.parametrize("blank", ["", "   ", "\r\n", "\t"])
def test_a_blank_env_var_falls_through_to_the_file(tmp_path, blank):
    """Same as huggingface_hub: an empty HF_TOKEN counts as unset."""
    path = _file(tmp_path, "hf_file_token")
    assert hf_token.resolve_hf_token({"HF_TOKEN": blank}, path) == ("hf_file_token", hf_token.SOURCE_FILE)


def test_neither_source_means_none(tmp_path):
    assert hf_token.resolve_hf_token({}, str(tmp_path / "missing")) == (None, None)
    assert hf_token.hf_token_available({}, str(tmp_path / "missing")) is False


# ---------------------------------------------------------------- the file itself

def test_missing_file(tmp_path):
    assert hf_token.get_hf_token({}, str(tmp_path / "nope" / "token")) is None


@pytest.mark.parametrize("content", ["", "\n", "   \r\n  "])
def test_empty_or_whitespace_only_file_is_no_token(tmp_path, content):
    assert hf_token.get_hf_token({}, _file(tmp_path, content)) is None


@pytest.mark.parametrize("content,expected", [
    ("  hf_abc  ", "hf_abc"),
    ("hf_abc\r\n", "hf_abc"),
    ("\nhf_abc\n\n", "hf_abc"),
    ("hf_a\r\nbc", "hf_abc"),  # huggingface_hub's _clean_token() drops CR/LF anywhere
])
def test_whitespace_is_stripped_from_both_sources(tmp_path, content, expected):
    assert hf_token.get_hf_token({}, _file(tmp_path, content)) == expected
    assert hf_token.get_hf_token({"HF_TOKEN": content}, None) == expected


def test_a_directory_in_place_of_the_file_is_no_token_and_no_crash(tmp_path):
    folder = tmp_path / "token"
    folder.mkdir()
    assert hf_token.get_hf_token({}, str(folder)) is None


def test_an_unreadable_file_is_no_token_and_no_crash(tmp_path, monkeypatch, caplog):
    path = _file(tmp_path, "hf_secret_value")
    real_open = builtins.open

    def denied(file, *a, **k):
        if str(file) == path:
            raise PermissionError(13, "Access is denied")
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", denied)
    assert hf_token.get_hf_token({}, path) is None
    assert "hf_secret_value" not in caplog.text


def test_undecodable_file_is_no_token(tmp_path):
    path = tmp_path / "token"
    path.write_bytes(b"\xff\xfe\x00bad")
    assert hf_token.get_hf_token({}, str(path)) is None


def test_an_oversized_file_is_not_read_as_a_token(tmp_path):
    path = _file(tmp_path, "x" * (hf_token._MAX_TOKEN_FILE_BYTES + 1))
    assert hf_token.get_hf_token({}, path) is None


# ---------------------------------------------------------------- token cleaning / plausibility (2026-11-10 hardening)

class _SpyFile:
    """Wraps a real binary file object and records every read() size."""

    def __init__(self, f, sizes):
        self._f, self._sizes = f, sizes

    def read(self, size=-1):
        self._sizes.append(size)
        return self._f.read(size)

    def __getattr__(self, name):
        return getattr(self._f, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._f.close()


def _spy_reads(monkeypatch, path):
    sizes = []
    real_open = builtins.open

    def spying_open(file, *a, **k):
        f = real_open(file, *a, **k)
        return _SpyFile(f, sizes) if str(file) == path else f

    monkeypatch.setattr(builtins, "open", spying_open)
    return sizes


def test_the_token_file_read_is_bounded(tmp_path, monkeypatch):
    """A1: no unbounded read(), whatever size the file has by then."""
    path = _file(tmp_path, "x" * (1024 * 1024))
    sizes = _spy_reads(monkeypatch, path)
    assert hf_token.get_hf_token({}, path) is None
    assert sizes and all(isinstance(s, int) and 0 <= s <= hf_token._MAX_TOKEN_FILE_BYTES + 1 for s in sizes), sizes


def test_a_file_that_grows_after_a_size_check_is_still_capped(tmp_path, monkeypatch):
    """A1: the cap must not rest on a getsize() taken before the read."""
    path = _file(tmp_path, "hf_" + "a" * (hf_token._MAX_TOKEN_FILE_BYTES * 2))
    monkeypatch.setattr(hf_token.os.path, "getsize", lambda p: 10)  # "it was small a moment ago"
    sizes = _spy_reads(monkeypatch, path)
    assert hf_token.get_hf_token({}, path) is None
    assert all(isinstance(s, int) and 0 <= s <= hf_token._MAX_TOKEN_FILE_BYTES + 1 for s in sizes), sizes


def test_exactly_the_cap_with_a_real_token_is_read(tmp_path):
    padding = hf_token._MAX_TOKEN_FILE_BYTES - len("hf_abc")
    path = _file(tmp_path, "hf_abc" + " " * padding)
    assert hf_token.get_hf_token({}, path) == "hf_abc"


def test_a_non_regular_file_is_never_read(tmp_path, monkeypatch):
    """A1: a device/pipe named by HF_TOKEN_PATH could block the read."""
    import os
    import stat as stat_module

    path = _file(tmp_path, "hf_abc")
    sizes = _spy_reads(monkeypatch, path)
    real_fstat = os.fstat

    def char_device(fd):
        st = real_fstat(fd)
        return os.stat_result((stat_module.S_IFCHR | 0o666,) + tuple(st)[1:])

    monkeypatch.setattr(hf_token.os, "fstat", char_device)
    assert hf_token.get_hf_token({}, path) is None
    assert sizes == []


@pytest.mark.parametrize("content", [
    "hf_abc\nthis is some other file\n",        # a wrong file: internal whitespace
    "hf_abc def",
    "hf_" + "a" * 600,                           # far longer than any token
    "hf_\x01\x02abc",                            # control characters
    "hf_абв",                                    # non-ASCII
    "# HF token\nhf_abc",                        # a comment line
])
def test_implausible_file_content_is_no_token(tmp_path, content, caplog):
    """A2: only a plausible token is ever sent as a Bearer header -- not up
    to 64 KB of whatever file HF_TOKEN_PATH names. Never logged."""
    assert hf_token.get_hf_token({}, _file(tmp_path, content)) is None
    assert content.strip() not in caplog.text


def test_a_utf8_bom_from_notepad_is_tolerated(tmp_path):
    path = tmp_path / "token"
    path.write_bytes(b"\xef\xbb\xbfhf_abc\r\n")
    assert hf_token.get_hf_token({}, str(path)) == "hf_abc"


def test_binary_junk_is_no_token(tmp_path):
    path = tmp_path / "token"
    path.write_bytes(bytes(range(256)) * 4)
    assert hf_token.get_hf_token({}, str(path)) is None


@pytest.mark.parametrize("length,ok", [(1, True), (512, True), (513, False)])
def test_length_limit(tmp_path, length, ok):
    value = "a" * length
    assert (hf_token.get_hf_token({}, _file(tmp_path, value)) == value) is ok


def test_oauth_style_tokens_without_hf_prefix_are_accepted(tmp_path):
    """No hf_ prefix requirement (OAuth tokens may not carry one, [VERIFY])."""
    value = "hf_oauth_" + "Ab9-_.~+/=" * 4
    assert hf_token.get_hf_token({}, _file(tmp_path, value)) == value
    assert hf_token.get_hf_token({}, _file(tmp_path, "eyJhbGciOi.payload.sig", "t2")) == "eyJhbGciOi.payload.sig"


def test_an_implausible_env_value_falls_through_to_the_file(tmp_path):
    path = _file(tmp_path, "hf_file_token")
    assert hf_token.resolve_hf_token({"HF_TOKEN": "not a token at all"}, path) == (
        "hf_file_token", hf_token.SOURCE_FILE)
    assert hf_token.resolve_hf_token({"HF_TOKEN": "not a token at all"}, str(tmp_path / "missing")) == (None, None)


def test_an_implausible_refreshed_value_is_not_sent(monkeypatch, tmp_path):
    import huggingface_hub

    monkeypatch.delenv("HF_TOKEN", raising=False)
    path = _file(tmp_path, "hf_from_file")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: path)
    monkeypatch.setattr(huggingface_hub, "get_token", lambda: "two words\n" * 100)
    assert hf_token.get_hf_token_for_request() == "hf_from_file"


def test_default_path_is_huggingface_hubs_own():
    """The real lookup (not the conftest stand-in) is huggingface_hub's
    HF_TOKEN_PATH, which already honours HF_HOME/HF_TOKEN_PATH."""
    import huggingface_hub.constants as hf_constants

    assert _REAL_TOKEN_FILE_PATH() == hf_constants.HF_TOKEN_PATH


# ---------------------------------------------------------------- request-time variant

def test_request_token_from_env_never_asks_huggingface_hub(monkeypatch):
    import huggingface_hub

    monkeypatch.setenv("HF_TOKEN", " hf_env ")
    monkeypatch.setattr(huggingface_hub, "get_token", lambda: pytest.fail("must not be called"))
    assert hf_token.get_hf_token_for_request() == "hf_env"


def test_request_token_from_file_uses_huggingface_hubs_refreshed_value(monkeypatch, tmp_path):
    import huggingface_hub

    monkeypatch.delenv("HF_TOKEN", raising=False)
    path = _file(tmp_path, "hf_old")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: path)
    monkeypatch.setattr(huggingface_hub, "get_token", lambda: "hf_refreshed\n")
    assert hf_token.get_hf_token_for_request() == "hf_refreshed"


@pytest.mark.parametrize("behaviour", ["raises", "none"])
def test_request_token_falls_back_to_the_file_content(monkeypatch, tmp_path, behaviour):
    import huggingface_hub

    monkeypatch.delenv("HF_TOKEN", raising=False)
    path = _file(tmp_path, "hf_from_file")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: path)

    def fake():
        if behaviour == "raises":
            raise OSError("boom")
        return None

    monkeypatch.setattr(huggingface_hub, "get_token", fake)
    assert hf_token.get_hf_token_for_request() == "hf_from_file"


def test_request_token_without_any_source_is_none(monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert hf_token.get_hf_token_for_request() is None


# ---------------------------------------------------------------- consumers

def test_security_check_reads_the_token_file(monkeypatch, tmp_path):
    import security_check as sc

    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert sc.check_hf_token_scope(offline=True) == {"status": "not_set"}
    path = _file(tmp_path, "hf_from_file")
    monkeypatch.setattr(hf_token, "token_file_path", lambda: path)
    assert sc.check_hf_token_scope(offline=True) == {"status": "skipped_offline"}


def test_security_check_missing_token_finding_names_both_ways(monkeypatch):
    import security_check as sc

    assert "hf auth login" in sc.HF_TOKEN_SETUP_HINT and "HF_TOKEN user environment" in sc.HF_TOKEN_SETUP_HINT
    assert "setx" not in sc.HF_TOKEN_SETUP_HINT and "setx" not in sc.HF_TOKEN_REPLACE_HINT
    assert "hf auth login" in sc.HF_TOKEN_REPLACE_HINT and "HF_TOKEN" in sc.HF_TOKEN_REPLACE_HINT
