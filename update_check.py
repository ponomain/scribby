# coding: utf-8
"""Is there a newer Scribby release? -- the logic behind the Settings button
«Check for updates» and the weekly background check at start-up (design
approved 2026-12-12). Notify only: nothing is downloaded or run.

Root module, Qt-free, standard library only, importable from both venvs like
`hf_access.py`. Call `check_latest()` only from a worker thread
(`gui_pyside/workers.py` `UpdateCheckWorker`): it can block for several
seconds (`TIMEOUT_SECONDS` per socket operation; from the TLS handshake on,
the request stops at `TOTAL_DEADLINE_SECONDS` after the start -- see
`_fetch()` for the DNS/connect part outside that deadline).

What leaves the machine: one HTTPS request (a same-host redirect, at most
`_SameHostRedirectHandler.max_redirections`, adds one each), made only by
`_fetch()` (the single network seam; tests replace it), through the system
proxy if one is set (urllib's default):

    GET https://api.github.com/repos/ponomain/scribby/releases/latest
    Accept: application/vnd.github+json
    User-Agent: Scribby-update-check

No token, no cookie, no version number and nothing about the machine (GitHub
requires a User-Agent; this one is a fixed string). A redirect is followed
only to the same https host; the body is capped at `MAX_RESPONSE_BYTES`.

Why only `tag_name`: everything else in the reply (release notes, asset and
page URLs) is text a compromised or spoofed reply controls. Scribby shows
none of it and opens only the fixed `RELEASES_PAGE_URL`; the tag itself must
be exactly `vX.Y.Z` (the form `scribby_version.py` documents for tags) and is
reduced to three integers before anything is shown or stored.

Why not huggingface_hub (which makes every other request Scribby sends): it
is a Hugging Face client, the GUI venv does not need it for this, and its
shared HTTP session has no timeout. `urllib.request` with an explicit timeout
and a size cap is enough for one small JSON document.

Nothing here raises to the caller, and only the `Outcome` name is logged --
never the reply, an exception text (it can quote a URL) or a version.
"""
from __future__ import annotations

import enum
import json
import logging
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Mapping, Optional

import scribby_version

logger = logging.getLogger(__name__)

RELEASES_API_URL = "https://api.github.com/repos/ponomain/scribby/releases/latest"
# The only page the app opens for an update: a constant, never taken from the reply.
RELEASES_PAGE_URL = "https://github.com/ponomain/scribby/releases/latest"
USER_AGENT = "Scribby-update-check"
ACCEPT = "application/vnd.github+json"
TIMEOUT_SECONDS = 10        # per socket operation (connect, each read), at most
TOTAL_DEADLINE_SECONDS = 15  # from start; binds from the TLS handshake on (see _fetch); over it = FAILED
_READ_CHUNK_BYTES = 65_536
MAX_RESPONSE_BYTES = 1_048_576  # a real reply is a few KB; larger = failure
CHECK_INTERVAL = timedelta(days=7)   # after any answer (newer / current / no releases)
RETRY_INTERVAL = timedelta(days=1)   # after a failed check

# ASCII digits only, at most 9 per part (an unbounded run would make int()
# raise on a hostile multi-KB "tag"); no spaces, no suffixes, no newline.
_VERSION_RE = re.compile(r"([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})")


class Outcome(enum.Enum):
    NEWER = "newer"              # a published release is newer than this build
    CURRENT = "current"          # latest release is this version or older
    NO_RELEASES = "no_releases"  # HTTP 404: nothing published yet
    FAILED = "failed"            # no network, other status, unexpected reply


@dataclass(frozen=True)
class CheckResult:
    outcome: Outcome
    latest: Optional[str] = None  # canonical "X.Y.Z", only when outcome is NEWER


def parse_version(text: str) -> Optional[tuple[int, int, int]]:
    """`"X.Y.Z"` -> `(X, Y, Z)`; anything else (prefix, suffix, spaces) -> None."""
    if not isinstance(text, str):
        return None
    match = _VERSION_RE.fullmatch(text)
    if match is None:
        return None
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def parse_tag(tag: object) -> Optional[tuple[int, int, int]]:
    """A release tag: exactly `"vX.Y.Z"`, else None."""
    if not isinstance(tag, str) or not tag.startswith("v"):
        return None
    return parse_version(tag[1:])


def _format(version: tuple[int, int, int]) -> str:
    return "%d.%d.%d" % version


def _origin(url: str) -> tuple[str, Optional[str], Optional[int]]:
    parts = urllib.parse.urlsplit(url)
    return parts.scheme.lower(), parts.hostname, parts.port


class _SameHostRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to the same https host (GitHub answers a
    renamed repository with a redirect to /repositories/<id>/...); anything
    else is refused with an OSError, never followed. At most
    `max_redirections` hops (urllib's default is 10), more = HTTPError."""

    max_redirections = 2

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old_origin = _origin(req.full_url)
        if old_origin[0] != "https" or _origin(newurl) != old_origin:
            raise urllib.error.URLError("redirect to another host refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _socket_timeout(deadline: float) -> float:
    """The timeout for the next socket operation: `TIMEOUT_SECONDS`, or less
    when `deadline` (`time.monotonic()`) is nearer; past it = TimeoutError."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("update check took too long")
    return min(TIMEOUT_SECONDS, left)


class _DeadlineSSLSocket(ssl.SSLSocket):
    """The TLS socket `_fetch` uses (via `SSLContext.sslsocket_class`, set on
    a per-request subclass that carries `deadline`). Before the handshake and
    before every encrypted read and write, the socket timeout is re-armed to
    the time left until `deadline`, so a server that trickles its handshake,
    status line, headers, chunk sizes or body cannot hold the worker past it:
    a socket timeout alone restarts with every byte that arrives. (`read` is
    what `recv`/`recv_into` call; `sendall` calls `send`.)"""

    deadline = 0.0

    def do_handshake(self, block=False):
        self.settimeout(_socket_timeout(self.deadline))
        return super().do_handshake(block)

    def read(self, len=1024, buffer=None):  # noqa: A002 -- SSLSocket's signature
        self.settimeout(_socket_timeout(self.deadline))
        return super().read(len, buffer)

    def send(self, data, flags=0):
        self.settimeout(_socket_timeout(self.deadline))
        return super().send(data, flags)


def _tls_context(deadline: float) -> ssl.SSLContext:
    """What urllib's own HTTPSHandler uses (certificate and host name checked,
    ALPN http/1.1), plus the deadline socket."""
    context = ssl.create_default_context()
    context.set_alpn_protocols(["http/1.1"])
    context.sslsocket_class = type(
        "_DeadlineSSLSocketForRequest", (_DeadlineSSLSocket,), {"deadline": deadline})
    return context


def _read_capped(response, deadline: float) -> bytes:
    """Reads the body in chunks: at most `MAX_RESPONSE_BYTES + 1` bytes, and
    only until `deadline` (`time.monotonic()`). `read1()`, not `read()`:
    `HTTPResponse.read(n)` loops over socket reads until it has n bytes, so a
    trickling server would never let this loop reach its deadline check (the
    socket in `_fetch` enforces the deadline too; this check is the second
    line and covers any response object)."""
    chunks = []
    remaining = MAX_RESPONSE_BYTES + 1
    while remaining > 0:
        if time.monotonic() > deadline:
            raise TimeoutError("update check reply took too long")
        chunk = response.read1(min(_READ_CHUNK_BYTES, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    if time.monotonic() > deadline:
        raise TimeoutError("update check reply took too long")
    return b"".join(chunks)


def _fetch(url: str) -> tuple[int, bytes]:
    """The one network call: GET `url` with the fixed headers. Returns
    `(status, body)` with at most `MAX_RESPONSE_BYTES + 1` bytes read (so the
    caller can tell an oversized reply), `(code, b"")` for an HTTP error
    status. Connection problems raise OSError (also for a refused redirect
    and for a request not finished within `TOTAL_DEADLINE_SECONDS`); a
    malformed reply can raise `http.client.HTTPException` (`IncompleteRead`,
    `LineTooLong`) instead. `check_latest()` catches every `Exception`.

    The deadline covers everything from the TLS handshake on, redirects
    included (`_DeadlineSSLSocket`). Not covered: the DNS lookup (the OS
    resolver has no timeout here), the TCP connect (`TIMEOUT_SECONDS` per
    address tried) and, with a system proxy, the proxy's reply to CONNECT
    (`TIMEOUT_SECONDS` per read); once those are over, whatever is left of
    the deadline applies."""
    deadline = time.monotonic() + TOTAL_DEADLINE_SECONDS
    request = urllib.request.Request(
        url, method="GET", headers={"Accept": ACCEPT, "User-Agent": USER_AGENT})
    opener = urllib.request.build_opener(
        _SameHostRedirectHandler(),
        urllib.request.HTTPSHandler(context=_tls_context(deadline)))
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, _read_capped(response, deadline)
    except urllib.error.HTTPError as error:
        error.close()
        return error.code, b""


def _evaluate(status: int, body: bytes, current: str) -> CheckResult:
    if status == 404:
        return CheckResult(Outcome.NO_RELEASES)
    if status != 200 or len(body) > MAX_RESPONSE_BYTES:
        return CheckResult(Outcome.FAILED)
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return CheckResult(Outcome.FAILED)
    latest = parse_tag(data.get("tag_name")) if isinstance(data, dict) else None
    mine = parse_version(current)
    if latest is None or mine is None:
        return CheckResult(Outcome.FAILED)
    if latest > mine:
        return CheckResult(Outcome.NEWER, _format(latest))
    return CheckResult(Outcome.CURRENT)


def check_latest(current: str = scribby_version.__version__) -> CheckResult:
    """Ask GitHub for the latest published release. Never raises."""
    try:
        status, body = _fetch(RELEASES_API_URL)
        result = _evaluate(status, body, current)
    except Exception:  # noqa: BLE001 -- any failure is just FAILED; text not logged
        result = CheckResult(Outcome.FAILED)
    logger.info("update check: %s", result.outcome.name)
    return result


def _as_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def is_due(next_check: str, now: datetime) -> bool:
    """True when the stored next-check moment has passed, cannot be read, or
    lies more than `CHECK_INTERVAL` ahead (the clock was moved back, or the
    file was edited): a bad value must never silence the check for good. A
    date without a time zone is taken as UTC."""
    if not isinstance(next_check, str) or not next_check:
        return True
    try:
        when = _as_utc(datetime.fromisoformat(next_check))
    except (ValueError, OverflowError):
        return True
    now = _as_utc(now)
    return when <= now or when > now + CHECK_INTERVAL


def next_check_after(outcome: Outcome, now: datetime) -> str:
    """The next due moment, ISO 8601 in UTC (`...+00:00`)."""
    delay = RETRY_INTERVAL if outcome is Outcome.FAILED else CHECK_INTERVAL
    return (_as_utc(now) + delay).isoformat(timespec="seconds")


def auto_check_wanted(settings: Mapping, now: datetime) -> bool:
    """The start-up check runs only when switched on (a real `True`, not a
    truthy string), not in Offline mode, and due."""
    return (settings.get("update_check_auto") is True
            and not settings.get("offline_mode", False)
            and is_due(settings.get("update_next_check", ""), now))


def newer_seen(latest_seen: str, current: str = scribby_version.__version__) -> Optional[str]:
    """The stored newer version to show again after a restart (no request),
    or None when the stored value is not a plain `X.Y.Z` or not newer than
    this build (e.g. after the user updated)."""
    seen = parse_version(latest_seen)
    mine = parse_version(current)
    if seen is None or mine is None or seen <= mine:
        return None
    return _format(seen)
