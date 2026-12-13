"""update_check.py: the Qt-free "is there a newer Scribby release" logic.

No test here touches the network: `_fetch` is replaced per test, and an
autouse fixture makes every urllib open raise.
"""
import ast
import http.client
import io
import json
import socket
import ssl
import sys
import types
import urllib.error
import urllib.request
import warnings
from datetime import datetime, timedelta, timezone
from email.message import Message
from pathlib import Path

import pytest

import scribby_version
import update_check
from update_check import CheckResult, Outcome

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 12, 10, 0, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("network in test")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    # _fetch uses its own opener (for the redirect handler), so guard the
    # opener itself too: every urllib request ends in OpenerDirector.open.
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", refuse)


def _fake_fetch(monkeypatch, response):
    calls = []

    def fake(url):
        calls.append(url)
        if isinstance(response, BaseException) or (
                isinstance(response, type) and issubclass(response, BaseException)):
            raise response
        return response
    monkeypatch.setattr(update_check, "_fetch", fake)
    return calls


def _tag_body(tag):
    return json.dumps({"tag_name": tag, "html_url": "https://evil.example/"}).encode()


# ---------------------------------------------------------------- check_latest

def test_check_newer(monkeypatch):
    calls = _fake_fetch(monkeypatch, (200, _tag_body("v0.2.0")))
    assert update_check.check_latest("0.1.0") == CheckResult(Outcome.NEWER, "0.2.0")
    assert calls == [update_check.RELEASES_API_URL]


@pytest.mark.parametrize("tag", ["v0.1.0", "v0.0.9"])
def test_check_equal_and_older_are_current(monkeypatch, tag):
    _fake_fetch(monkeypatch, (200, _tag_body(tag)))
    result = update_check.check_latest("0.1.0")
    assert result.outcome is Outcome.CURRENT
    assert result.latest is None


def test_check_default_current_is_scribby_version(monkeypatch):
    _fake_fetch(monkeypatch, (200, _tag_body("v" + scribby_version.__version__)))
    assert update_check.check_latest().outcome is Outcome.CURRENT


def test_check_404_is_no_releases(monkeypatch):
    _fake_fetch(monkeypatch, (404, b""))
    assert update_check.check_latest("0.1.0") == CheckResult(Outcome.NO_RELEASES, None)


@pytest.mark.parametrize("response", [
    OSError("no route"),
    TimeoutError("timed out"),
    urllib.error.URLError("refused"),
    ValueError("odd"),
    (403, b""),
    (429, b""),
    (500, b""),
    (200, b"<html>"),
    (200, b"[]"),
    (200, b""),
    (200, b"\xff\xfe"),
    (200, b'{"tag_name": 5}'),
    (200, b'{"name": "v0.2.0"}'),
    (200, _tag_body("0.2.0")),
    (200, _tag_body("v0.2")),
    (200, _tag_body("v0.2.0-rc1")),
    (200, _tag_body(" v0.2.0")),
    (200, _tag_body("v1.2.3\n")),
    (200, _tag_body("v" + "9" * 5000 + ".0.0")),
    (200, b" " * (update_check.MAX_RESPONSE_BYTES - 25) + _tag_body("v0.2.0")),
], ids=lambda r: type(r).__name__ if isinstance(r, BaseException) else f"{r[0]}-{r[1][:24]!r}-{len(r[1])}")
def test_check_failures(monkeypatch, response):
    _fake_fetch(monkeypatch, response)
    assert update_check.check_latest("0.1.0") == CheckResult(Outcome.FAILED, None)


def test_check_oversized_body_fails_even_with_valid_tag(monkeypatch):
    body = _tag_body("v0.2.0")
    body = body + b" " * (update_check.MAX_RESPONSE_BYTES + 1 - len(body))
    assert len(body) == update_check.MAX_RESPONSE_BYTES + 1
    _fake_fetch(monkeypatch, (200, body))
    assert update_check.check_latest("0.1.0").outcome is Outcome.FAILED


def test_check_unparseable_current_version_fails(monkeypatch):
    _fake_fetch(monkeypatch, (200, _tag_body("v0.2.0")))
    assert update_check.check_latest("dev").outcome is Outcome.FAILED


def test_check_logs_only_the_outcome(monkeypatch, caplog):
    _fake_fetch(monkeypatch, (200, _tag_body("v0.2.0")))
    with caplog.at_level("DEBUG", logger="update_check"):
        update_check.check_latest("0.1.0")
    text = caplog.text
    assert "NEWER" in text
    assert "evil.example" not in text and "0.2.0" not in text


# ---------------------------------------------------------------- _fetch

class _FakeResponse(io.BytesIO):
    status = 200


def test_fetch_sends_only_fixed_headers(monkeypatch):
    seen = {}

    def fake_open(self, request, data=None, timeout=None):
        seen["request"] = request
        seen["timeout"] = timeout
        seen["handlers"] = list(self.handlers)
        return _FakeResponse(b'{"tag_name": "v0.2.0"}')
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", fake_open)

    status, body = update_check._fetch(update_check.RELEASES_API_URL)

    assert (status, body) == (200, b'{"tag_name": "v0.2.0"}')
    request = seen["request"]
    assert isinstance(request, urllib.request.Request)
    assert request.full_url == update_check.RELEASES_API_URL
    assert request.get_method() == "GET"
    assert request.get_header("User-agent") == "Scribby-update-check"
    assert request.get_header("Accept") == "application/vnd.github+json"
    assert request.get_header("Authorization") is None
    assert {k.lower() for k, _ in request.header_items()} == {"user-agent", "accept"}
    assert seen["timeout"] == 10
    assert any(isinstance(h, update_check._SameHostRedirectHandler) for h in seen["handlers"])
    assert not any(type(h) is urllib.request.HTTPRedirectHandler for h in seen["handlers"])


def test_fetch_tls_context_keeps_defaults_and_carries_the_deadline(monkeypatch):
    clock = {"now": 500.0}
    monkeypatch.setattr(update_check, "time", types.SimpleNamespace(monotonic=lambda: clock["now"]))
    seen = {}

    def fake_open(self, request, data=None, timeout=None):
        seen["handlers"] = list(self.handlers)
        return _FakeResponse(b"{}")
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", fake_open)

    update_check._fetch(update_check.RELEASES_API_URL)

    https = [h for h in seen["handlers"] if isinstance(h, urllib.request.HTTPSHandler)]
    assert len(https) == 1
    context = https[0]._context
    assert context.verify_mode is ssl.CERT_REQUIRED
    assert context.check_hostname is True
    socket_class = context.sslsocket_class
    assert issubclass(socket_class, update_check._DeadlineSSLSocket)
    assert socket_class.deadline == 500.0 + update_check.TOTAL_DEADLINE_SECONDS


# Everything about a client TLS context that can be read back, except the two
# known, intended differences: `sslsocket_class` (the deadline socket) and
# `post_handshake_auth` (urllib turns it on; irrelevant without a client
# certificate). ALPN cannot be read back; it is pinned via the call below.
def _tls_profile(context):
    return {
        "protocol": context.protocol,
        "verify_mode": context.verify_mode,
        "check_hostname": context.check_hostname,
        "hostname_checks_common_name": context.hostname_checks_common_name,
        "minimum_version": context.minimum_version,
        "maximum_version": context.maximum_version,
        "options": context.options,
        "verify_flags": context.verify_flags,
        "security_level": context.security_level,
        "ciphers": [cipher["name"] for cipher in context.get_ciphers()],
        "cert_store_stats": context.cert_store_stats(),
        "ca_certs": sorted(context.get_ca_certs(binary_form=True)),
        "num_tickets": context.num_tickets,
    }


def _urllib_default_context():
    return urllib.request.HTTPSHandler()._context


def test_tls_context_matches_urllib_default(monkeypatch):
    """U5: the context `_fetch` builds is urllib's default in this interpreter
    (TLS versions, ciphers, security level, CA store, checks, ALPN), so a
    weakened setting or an extra trusted CA cannot slip in unnoticed.
    Offline: building a context opens no socket."""
    alpn_calls = []
    original = ssl.SSLContext.set_alpn_protocols

    def spy(self, protocols):
        alpn_calls.append((self, list(protocols)))
        return original(self, protocols)
    monkeypatch.setattr(ssl.SSLContext, "set_alpn_protocols", spy)

    ours = update_check._tls_context(123.0)
    ours_alpn = [protocols for ctx, protocols in alpn_calls if ctx is ours]
    alpn_calls.clear()
    reference = _urllib_default_context()
    reference_alpn = [protocols for ctx, protocols in alpn_calls if ctx is reference]

    assert _tls_profile(ours) == _tls_profile(reference)
    assert ours.verify_mode is ssl.CERT_REQUIRED and ours.check_hostname is True
    assert ours.minimum_version >= ssl.TLSVersion.TLSv1_2
    assert _tls_profile(ours)["ca_certs"], "no trusted CA loaded"
    assert ours_alpn == reference_alpn == [["http/1.1"]]


def _store_ca_not_loaded_by_default():
    """DER of a Windows ROOT/CA-store certificate that `load_default_certs`
    skips (not trusted for server auth), or None: a real CA the profile must
    notice when it is added."""
    if not hasattr(ssl, "enum_certificates"):
        return None
    loaded = set(_urllib_default_context().get_ca_certs(binary_form=True))
    for store in ("ROOT", "CA"):
        for der, encoding, _trust in ssl.enum_certificates(store):
            if encoding == "x509_asn" and der not in loaded:
                return der
    return None


@pytest.mark.parametrize("mutation", ["minimum_version_tls1", "extra_ca"])
def test_tls_profile_catches_a_weakened_context(mutation):
    """The comparison above is not vacuous: lowering the minimum TLS version
    or trusting one more CA changes the profile, at exactly that key."""
    mutated = update_check._tls_context(123.0)
    if mutation == "minimum_version_tls1":
        with warnings.catch_warnings():  # TLSv1 is deprecated, which is the point
            warnings.simplefilter("ignore", DeprecationWarning)
            mutated.minimum_version = ssl.TLSVersion.TLSv1
        expected_keys = {"minimum_version"}
    else:
        der = _store_ca_not_loaded_by_default()
        if der is None:
            pytest.skip("no extra CA certificate available in the OS store")
        mutated.load_verify_locations(cadata=der)
        # a v1 root without basicConstraints counts in the stats only
        expected_keys = {"cert_store_stats", "ca_certs"}
    reference = _tls_profile(_urllib_default_context())
    changed = {key for key, value in _tls_profile(mutated).items() if reference[key] != value}
    assert changed and changed <= expected_keys


def test_fetch_reads_at_most_limit_plus_one(monkeypatch):
    big = b"x" * (update_check.MAX_RESPONSE_BYTES + 100)
    monkeypatch.setattr(urllib.request.OpenerDirector, "open",
                        lambda self, request, data=None, timeout=None: _FakeResponse(big))
    status, body = update_check._fetch(update_check.RELEASES_API_URL)
    assert status == 200
    assert len(body) == update_check.MAX_RESPONSE_BYTES + 1


class _TrickleRaw(io.RawIOBase):
    """An in-memory socket stream: `head` arrives at once, then the reply
    never ends -- one byte per read, each read "taking" 1 s of the fake
    monotonic clock, well inside the per-read socket timeout, so only an
    overall deadline can stop it."""

    def __init__(self, head, clock):
        self.head = head
        self.clock = clock
        self.reads = 0

    def readable(self):
        return True

    def readinto(self, buffer):
        if self.head:
            n = min(len(buffer), len(self.head))
            buffer[:n] = self.head[:n]
            self.head = self.head[n:]
            return n
        self.reads += 1
        self.clock["now"] += 1.0
        buffer[:1] = b"x"
        return 1


class _StreamSocket:
    """Just enough of a socket for a real `http.client.HTTPResponse`."""

    def __init__(self, raw):
        self.raw = raw

    def makefile(self, mode):
        return io.BufferedReader(self.raw)


_TRICKLE_HEADS = {
    "content-length": b"HTTP/1.1 200 OK\r\nContent-Length: 1000000\r\n\r\n",
    "chunked": b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nf4240\r\n",
}


@pytest.mark.parametrize("framing", sorted(_TRICKLE_HEADS))
def test_fetch_slow_reply_hits_overall_deadline(monkeypatch, framing):
    clock = {"now": 1000.0}
    # Only update_check's view of the clock (not the global time module).
    monkeypatch.setattr(update_check, "time", types.SimpleNamespace(monotonic=lambda: clock["now"]))
    raw = _TrickleRaw(_TRICKLE_HEADS[framing], clock)
    # A real HTTPResponse: its read(n) loops over socket reads until it has
    # n bytes, so a fake whose read() returns one byte would hide that.
    response = http.client.HTTPResponse(_StreamSocket(raw), method="GET")
    response.begin()
    monkeypatch.setattr(urllib.request.OpenerDirector, "open",
                        lambda self, request, data=None, timeout=None: response)

    with pytest.raises(OSError):  # TimeoutError is an OSError
        update_check._fetch(update_check.RELEASES_API_URL)
    assert update_check.TOTAL_DEADLINE_SECONDS <= 20
    assert raw.reads <= update_check.TOTAL_DEADLINE_SECONDS + 1
    # ...and check_latest turns it into FAILED, never raising.
    clock["now"] = 2000.0
    assert update_check.check_latest("0.1.0") == CheckResult(Outcome.FAILED, None)


class _TrickleTLS:
    """Stands in for the TLS object under an SSLSocket: `head` arrives at
    once, then one byte per read, 1 s of fake clock each."""

    def __init__(self, head, clock):
        self.head = head
        self.clock = clock
        self.reads = 0

    def read(self, n, buffer=None):
        if self.head:
            data, self.head = self.head[:n], self.head[n:]
        else:
            self.reads += 1
            self.clock["now"] += 1.0
            data = b"x"
        if buffer is None:
            return data
        buffer[:len(data)] = data
        return len(data)

    def write(self, data):
        self.clock["now"] += 1.0
        return len(data)


def _deadline_socket(deadline, tls):
    """A `_DeadlineSSLSocket` with no OS socket: the TLS layer is `tls`, and
    `settimeout` only records what it was given."""

    class Recorded(update_check._DeadlineSSLSocket):
        timeouts = []

        def settimeout(self, value):
            self.timeouts.append(value)

    Recorded.deadline = deadline
    sock = socket.socket.__new__(Recorded)  # no OS socket behind it
    sock._sslobj = tls
    sock._io_refs = 0
    sock._closed = False
    sock.suppress_ragged_eofs = True
    return sock


@pytest.mark.parametrize("head", [
    b"HTTP/1.1 200 OK\r\nX-Slow: ",                       # trickled header line
    _TRICKLE_HEADS["content-length"],                     # trickled body
    b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n",  # trickled chunk size
], ids=["headers", "body", "chunk-size"])
def test_deadline_socket_bounds_every_read(monkeypatch, head):
    clock = {"now": 1000.0}
    monkeypatch.setattr(update_check, "time", types.SimpleNamespace(monotonic=lambda: clock["now"]))
    tls = _TrickleTLS(head, clock)
    sock = _deadline_socket(1000.0 + update_check.TOTAL_DEADLINE_SECONDS, tls)
    response = http.client.HTTPResponse(sock, method="GET")

    with pytest.raises(TimeoutError):
        response.begin()
        response.read()
    assert tls.reads <= update_check.TOTAL_DEADLINE_SECONDS + 1
    timeouts = type(sock).timeouts
    assert timeouts and all(0 < t <= update_check.TIMEOUT_SECONDS for t in timeouts)
    assert timeouts[-1] <= 1.0  # shrinks with the time left, not a fresh 10 s per read


def test_deadline_socket_arms_send_and_handshake(monkeypatch):
    clock = {"now": 1000.0}
    monkeypatch.setattr(update_check, "time", types.SimpleNamespace(monotonic=lambda: clock["now"]))
    handshakes = []
    monkeypatch.setattr(ssl.SSLSocket, "do_handshake",
                        lambda self, block=False: handshakes.append(block))
    sock = _deadline_socket(1004.0, _TrickleTLS(b"", clock))

    sock.do_handshake()
    sock.sendall(b"GET / HTTP/1.1\r\n\r\n")  # the fake write "takes" 1 s
    assert handshakes == [False]
    assert type(sock).timeouts == [4.0, 4.0]
    clock["now"] = 1004.0
    with pytest.raises(TimeoutError):
        sock.sendall(b"x")
    with pytest.raises(TimeoutError):
        sock.do_handshake()
    assert handshakes == [False]


def test_fetch_fast_chunked_reply_is_read_whole(monkeypatch):
    body = b'{"tag_name": "v0.2.0"}' + b" " * 200_000  # several chunks
    monkeypatch.setattr(urllib.request.OpenerDirector, "open",
                        lambda self, request, data=None, timeout=None: _FakeResponse(body))
    assert update_check._fetch(update_check.RELEASES_API_URL) == (200, body)


def test_redirects_are_limited_to_two():
    assert update_check._SameHostRedirectHandler.max_redirections == 2
    handler = update_check._SameHostRedirectHandler()
    opened = []

    class Parent:
        def open(self, request, timeout=None):
            opened.append(request)
            request.timeout = timeout  # what OpenerDirector.open does
            return request

    handler.parent = Parent()
    request = urllib.request.Request(update_check.RELEASES_API_URL)
    request.timeout = update_check.TIMEOUT_SECONDS  # set by OpenerDirector.open in real use
    for hop in (1, 2):
        headers = Message()
        headers["Location"] = "https://api.github.com/repositories/%d/releases/latest" % hop
        request = handler.http_error_302(request, io.BytesIO(b""), 302, "Found", headers)
    assert len(opened) == 2
    headers = Message()
    headers["Location"] = "https://api.github.com/repositories/3/releases/latest"
    with pytest.raises(urllib.error.HTTPError):
        handler.http_error_302(request, io.BytesIO(b""), 302, "Found", headers)
    assert len(opened) == 2


def test_fetch_http_error_returns_code_and_empty_body(monkeypatch):
    def fake_open(self, request, data=None, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", Message(),
                                     io.BytesIO(b'{"message": "Not Found"}'))
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", fake_open)
    assert update_check._fetch(update_check.RELEASES_API_URL) == (404, b"")


def _redirect(location):
    handler = update_check._SameHostRedirectHandler()
    request = urllib.request.Request(update_check.RELEASES_API_URL)
    headers = Message()
    headers["Location"] = location
    return handler.redirect_request(request, io.BytesIO(b""), 302, "Found", headers, location)


@pytest.mark.parametrize("location", [
    "https://evil.example/x",
    "https://api.github.com.evil.example/x",
    "http://api.github.com/repositories/1/releases/latest",
])
def test_fetch_refuses_cross_host_redirect(location):
    with pytest.raises(OSError):
        _redirect(location)


def test_fetch_allows_same_host_redirect():
    new = _redirect("https://api.github.com/repositories/1/releases/latest")
    assert new is not None
    assert new.full_url == "https://api.github.com/repositories/1/releases/latest"


# ---------------------------------------------------------------- schedule

def test_next_check_after():
    for outcome in (Outcome.NEWER, Outcome.CURRENT, Outcome.NO_RELEASES):
        text = update_check.next_check_after(outcome, NOW)
        when = datetime.fromisoformat(text)
        assert when == NOW + timedelta(days=7)
        assert when.utcoffset() == timedelta(0)
        assert text.endswith("+00:00")
    when = datetime.fromisoformat(update_check.next_check_after(Outcome.FAILED, NOW))
    assert when == NOW + timedelta(days=1)


def test_next_check_after_converts_local_time_to_utc():
    local = NOW.astimezone(timezone(timedelta(hours=3)))
    text = update_check.next_check_after(Outcome.CURRENT, local)
    assert text.endswith("+00:00")
    assert datetime.fromisoformat(text) == NOW + timedelta(days=7)


@pytest.mark.parametrize("next_check", [
    "",
    "garbage",
    "2099-01-01T00:00:00+00:00",
    (NOW - timedelta(minutes=1)).isoformat(),
    (NOW + timedelta(days=8)).isoformat(),
    None,
    5,
])
def test_is_due_true(next_check):
    assert update_check.is_due(next_check, NOW) is True


def test_is_due_false_three_days_ahead():
    assert update_check.is_due((NOW + timedelta(days=3)).isoformat(), NOW) is False


def test_is_due_naive_date_is_utc():
    naive_future = (NOW + timedelta(days=3)).replace(tzinfo=None).isoformat()
    assert update_check.is_due(naive_future, NOW) is False
    naive_past = (NOW - timedelta(hours=1)).replace(tzinfo=None).isoformat()
    assert update_check.is_due(naive_past, NOW) is True


def test_is_due_round_trips_next_check_after():
    stored = update_check.next_check_after(Outcome.CURRENT, NOW)
    assert update_check.is_due(stored, NOW + timedelta(days=6)) is False
    assert update_check.is_due(stored, NOW + timedelta(days=7, seconds=1)) is True


@pytest.mark.parametrize("settings", [
    {"update_check_auto": False, "offline_mode": False, "update_next_check": ""},
    {"update_check_auto": "true", "offline_mode": False, "update_next_check": ""},
    {"update_check_auto": True, "offline_mode": True, "update_next_check": ""},
    {"update_check_auto": True, "offline_mode": True, "update_next_check": "garbage"},
    {"offline_mode": False, "update_next_check": ""},
])
def test_auto_check_wanted_off_or_offline(settings):
    assert update_check.auto_check_wanted(settings, NOW) is False


def test_auto_check_wanted_on_and_due():
    settings = {"update_check_auto": True, "offline_mode": False, "update_next_check": ""}
    assert update_check.auto_check_wanted(settings, NOW) is True
    settings["update_next_check"] = (NOW + timedelta(days=3)).isoformat()
    assert update_check.auto_check_wanted(settings, NOW) is False


# ---------------------------------------------------------------- newer_seen

@pytest.mark.parametrize("seen, expected", [
    ("0.2.0", "0.2.0"),
    ("0.1.0", None),
    ("0.0.9", None),
    ("", None),
    ("9.9.9 <b>x</b>", None),
    ("v0.2.0", None),
    (None, None),
    (5, None),
])
def test_newer_seen(seen, expected):
    assert update_check.newer_seen(seen, "0.1.0") == expected


# ---------------------------------------------------------------- parsing

@pytest.mark.parametrize("text, expected", [
    ("0.1.0", (0, 1, 0)),
    ("10.20.30", (10, 20, 30)),
    ("0.1", None),
    ("0.1.0.0", None),
    (" 0.1.0", None),
    ("0.1.0\n", None),
    ("0.1.0-rc1", None),
    ("v0.1.0", None),
    ("١.0.0", None),   # Arabic-Indic digit: ASCII digits only
    ("", None),
])
def test_parse_version(text, expected):
    assert update_check.parse_version(text) == expected


@pytest.mark.parametrize("tag, expected", [
    ("v0.2.0", (0, 2, 0)),
    ("0.2.0", None),
    ("V0.2.0", None),
    (None, None),
    (5, None),
    (["v0.2.0"], None),
])
def test_parse_tag(tag, expected):
    assert update_check.parse_tag(tag) == expected


# ---------------------------------------------------------------- module shape

def test_module_is_qt_free_and_stdlib_only():
    tree = ast.parse((PROJECT_ROOT / "update_check.py").read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0
            roots.add(node.module.split(".")[0])
    allowed = set(sys.stdlib_module_names) | {"__future__", "scribby_version"}
    assert roots <= allowed, roots - allowed


def test_release_page_link_is_a_fixed_constant():
    assert update_check.RELEASES_PAGE_URL == "https://github.com/ponomain/scribby/releases/latest"
    assert update_check.RELEASES_API_URL == \
        "https://api.github.com/repos/ponomain/scribby/releases/latest"
    assert update_check.TIMEOUT_SECONDS == 10
    assert update_check.MAX_RESPONSE_BYTES == 1_048_576
    assert update_check.CHECK_INTERVAL == timedelta(days=7)
    assert update_check.RETRY_INTERVAL == timedelta(days=1)
