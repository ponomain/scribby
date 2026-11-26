# coding: utf-8
"""Whether this PC can download the gated speaker-identification model -- the
state behind the GUI's «Set up speaker identification» dialog (release step 7;
design: the first-run token flow spec, user decisions of 2026-11-24).

Root module, Qt-free and torch-free, importable from both venvs like
`hf_token.py` (which stays the ONLY place that READS the token).

What is local and what is not:

- `local_state()` and `pipeline_cached()` never touch the network. They may
  run on the UI thread (every revalidation, every Start).
- `check_remote()` makes exactly ONE request, `HfApi.auth_check` for the
  pyannote repo, with the token passed explicitly (never `None`, which would
  make huggingface_hub look up an implicit token). Call it only from a worker
  thread (`gui_pyside/workers.py` `HfAccessCheckWorker`). huggingface_hub
  1.30.0's shared httpx session has NO timeout (`Timeout(timeout=None)`,
  checked 2026-11-24), so the request runs on a daemon thread and
  `check_remote()` gives up after `CHECK_TIMEOUT_SECONDS`.
- `save_token()` (user decision D2: the in-app paste field) writes the token
  with huggingface_hub's own public `login(token=...)`, the function
  `hf auth login` wraps. It writes `constants.HF_TOKEN_PATH` (the file
  `hf_token.py` reads) and huggingface_hub's own list of saved tokens
  `constants.HF_STORED_TOKENS_PATH`, exactly like `hf auth login`; Scribby
  keeps no copy anywhere else. `login()` validates the token itself with one
  `whoami` request, so a save costs a second request after the auth check.
  On Windows both files then get a protected DACL (current user + SYSTEM);
  huggingface_hub's own chmod is a no-op there.

Exceptions are mapped by CLASS and HTTP status only; their text (it can
quote a URL) and the token are never logged, returned or shown. Results are
`AccessResult` value objects, which never hold a token.
"""
from __future__ import annotations

import enum
import hashlib
import logging
import os
import threading
from dataclasses import dataclass
from typing import Mapping, Optional

import hf_token

logger = logging.getLogger(__name__)

# The engine keeps its own copies (transcribe_with_speakers.py imports torch,
# the GUI cannot import it); tests/test_hf_access_constants.py asserts they
# are equal. Do not change the revision here alone: it is the pinned commit.
DIARIZATION_REPO_ID = "pyannote/speaker-diarization-community-1"
DIARIZATION_PIPELINE_REVISION = "3533c8cf8e369892e6b79ff1bf80f7b0286a54ee"

# The three pages the dialog's link buttons open. Constants: never built from
# user data, never carry a token or a query string.
SIGNUP_URL = "https://huggingface.co/join"
MODEL_URL = "https://huggingface.co/" + DIARIZATION_REPO_ID
TOKENS_URL = "https://huggingface.co/settings/tokens"

# Overall cap on one access check (the HTTP session itself has none).
CHECK_TIMEOUT_SECONDS = 15.0


class AccessState(enum.Enum):
    NOT_NEEDED = "not_needed"          # Exact = 1 or Offline mode: no token involved
    NO_TOKEN = "no_token"              # nothing found locally
    TOKEN_UNCHECKED = "token_unchecked"  # found locally, not checked with Hugging Face
    CHECKING = "checking"
    INVALID_TOKEN = "invalid_token"    # any HTTP 401: the token itself was refused
    NEEDS_ACCEPT = "needs_accept"      # 403 GatedRepoError: conditions not accepted
    FORBIDDEN = "forbidden"            # any other 403: e.g. a fine-grained token
                                       # not allowed to read gated repos (or a proxy)
    UNREACHABLE = "unreachable"        # no connection, timeout, offline flag
    OTHER_HTTP = "other_http"          # any other HTTP error (429, 5xx, 404)
    VERIFIED = "verified"              # auth_check succeeded


# States in which Hugging Face accepted the token itself (it may still lack
# access to the gated repo). Only then may a pasted token be saved.
TOKEN_ACCEPTED_STATES = frozenset({AccessState.VERIFIED, AccessState.NEEDS_ACCEPT})


@dataclass(frozen=True)
class AccessResult:
    """Never holds a token, a server message or an exception text."""
    state: AccessState
    source: Optional[str] = None       # hf_token.SOURCE_ENV / SOURCE_FILE / None
    http_status: Optional[int] = None
    saved: bool = False                # D2: the pasted token was written
    save_failed: bool = False          # D2: accepted, but writing it failed


def local_state(offline: bool, single_speaker: bool,
                environ: Optional[Mapping[str, str]] = None,
                token_path: Optional[str] = None) -> AccessResult:
    """Local only: NOT_NEEDED, NO_TOKEN or TOKEN_UNCHECKED. A token found
    here is "found", never "valid". `environ`/`token_path` exist for tests."""
    if offline or single_speaker:
        return AccessResult(AccessState.NOT_NEEDED)
    token, source = hf_token.resolve_hf_token(environ, token_path)
    if not token:
        return AccessResult(AccessState.NO_TOKEN)
    return AccessResult(AccessState.TOKEN_UNCHECKED, source=source)


def pipeline_cached() -> bool:
    """The pinned pipeline's config.yaml is in the local HF cache (a local
    lookup that honours HF_HOME; the same test the engine's
    offline_preflight_or_explain() makes). Never raises."""
    try:
        from huggingface_hub import try_to_load_from_cache
        found = try_to_load_from_cache(DIARIZATION_REPO_ID, "config.yaml",
                                       revision=DIARIZATION_PIPELINE_REVISION)
    except Exception as e:  # noqa: BLE001 -- a lookup must never break Start
        logger.warning("Could not look up the speaker model in the cache: %s", e.__class__.__name__)
        return False
    return isinstance(found, str)


def token_fingerprint(token: Optional[str]) -> Optional[str]:
    """SHA-256 of the token, for the in-memory "verified this session" key
    only. Never stored, logged or shown."""
    if not token:
        return None
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def plausible_token(value) -> Optional[str]:
    """The cleaned value if it could be a token (hf_token's own rule), else
    None -- for the paste field, before anything is sent anywhere."""
    return hf_token._clean(value)


def classify_exception(exc: BaseException) -> tuple[AccessState, Optional[int]]:
    """(state, http_status) from the exception's class and status code only."""
    try:
        from huggingface_hub import errors as hf_errors
    except Exception:  # noqa: BLE001
        return AccessState.UNREACHABLE, None
    if isinstance(exc, hf_errors.OfflineModeIsEnabled):
        return AccessState.UNREACHABLE, None
    if isinstance(exc, hf_errors.HfHubHTTPError):
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
        status = status if isinstance(status, int) else None
        # The status decides before the class: on the gated repo, no token or
        # a fake one comes back as a 401 GatedRepoError (measured 2026-11-26,
        # huggingface_hub 1.30.0), and GatedRepoError subclasses
        # RepositoryNotFoundError -- so any 401 means the token was refused.
        if status == 401:
            return AccessState.INVALID_TOKEN, status
        if isinstance(exc, hf_errors.GatedRepoError):
            return AccessState.NEEDS_ACCEPT, status
        # A 403 without the GatedRepo error code: the token was accepted but
        # not allowed (a fine-grained token without the gated-repos
        # permission), or something in between (a proxy) refused it.
        if status == 403:
            return AccessState.FORBIDDEN, status
        return AccessState.OTHER_HTTP, status
    # httpx transport errors (connect/read/timeout), OSError, anything else:
    # Scribby couldn't find out, which is what UNREACHABLE says.
    return AccessState.UNREACHABLE, None


def _auth_check(token: str) -> None:
    """The one request. A seam: tests replace it, no test reaches the network."""
    from huggingface_hub import HfApi
    HfApi().auth_check(DIARIZATION_REPO_ID, token=token)


def check_remote(token: str, timeout: float = CHECK_TIMEOUT_SECONDS) -> AccessResult:
    """One auth_check with `token` (explicit). Blocks up to `timeout` s: call
    it from a worker thread only. Never raises."""
    if not token:
        return AccessResult(AccessState.NO_TOKEN)
    if hf_token._hub_offline_mode():
        # HF_HUB_OFFLINE in this process: huggingface_hub would refuse anyway.
        return AccessResult(AccessState.UNREACHABLE)
    box = {}

    def call():
        try:
            _auth_check(token)
            box["state"] = (AccessState.VERIFIED, None)
        except BaseException as e:  # noqa: BLE001 -- mapped, then dropped
            box["state"] = classify_exception(e)

    # Daemon: if the request hangs past the cap, the thread is abandoned (it
    # holds nothing but the request) and never blocks the process exit.
    t = threading.Thread(target=call, name="hf-auth-check", daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive() or "state" not in box:
        logger.warning("Hugging Face access check: no answer within %s s.", timeout)
        return AccessResult(AccessState.UNREACHABLE)
    state, status = box["state"]
    if state is not AccessState.VERIFIED:
        logger.info("Hugging Face access check: %s (HTTP %s).", state.value, status)
    return AccessResult(state, http_status=status)


# ------------------------------------------------------------------ D2: saving

def token_file_exists(token_path: Optional[str] = None) -> bool:
    """A token file is already at the location hf_token reads (local)."""
    path = hf_token.token_file_path() if token_path is None else token_path
    return bool(path) and os.path.isfile(path)


def _hub_login(token: str) -> None:
    """huggingface_hub's own supported writer (what `hf auth login` wraps).
    A seam: tests replace it, no test writes the real token file."""
    import huggingface_hub
    hub_logger = logging.getLogger("huggingface_hub")
    old_level = hub_logger.level
    # login() logs the token's NAME and the file paths at INFO; keep them out
    # of any log a user might share.
    hub_logger.setLevel(logging.WARNING)
    try:
        huggingface_hub.login(token=token, add_to_git_credential=False)
    finally:
        hub_logger.setLevel(old_level)


def _written_token_files() -> list[str]:
    try:
        import huggingface_hub.constants as hf_constants
    except Exception:  # noqa: BLE001
        return []
    paths = [getattr(hf_constants, "HF_TOKEN_PATH", None), getattr(hf_constants, "HF_STORED_TOKENS_PATH", None)]
    return [p for p in paths if p]


def _file_stamp(path: str):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


def _restrict_written_files(before: dict) -> None:
    """Restrict each token file login() created or rewrote (its stat stamp
    differs from `before`); a file it did not touch is left alone."""
    for path in _written_token_files():
        if not os.path.isfile(path) or _file_stamp(path) == before.get(path):
            continue
        if not restrict_to_current_user(path):
            logger.warning("Could not restrict access to a Hugging Face token file.")


def _read_bytes(path: str) -> Optional[bytes]:
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


class _Unknown:
    """Snapshot marker: the path existed but was not a readable regular file
    (unreadable, a directory, a link). undo_token_save() never touches it."""
    __slots__ = ()

    def __repr__(self):
        return "<unknown>"


UNKNOWN = _Unknown()


class TokenFilesSnapshot(dict):
    """path -> old bytes (None: absent; UNKNOWN: leave alone). Holds the
    PREVIOUS token's bytes: its repr/str never shows them (pytest assertion
    output, a debugger, a log line)."""

    def __repr__(self):
        return f"<TokenFilesSnapshot {len(self)} path(s)>"

    __str__ = __repr__


def _is_regular_file(path: str) -> Optional[bool]:
    """True: a regular file (no link/junction/reparse point followed);
    False: something else is there; None: nothing is there."""
    import stat
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError:
        return False
    if getattr(st, "st_reparse_tag", 0):
        return False
    return stat.S_ISREG(st.st_mode)


def snapshot_token_files() -> TokenFilesSnapshot:
    """The bytes of each file save_token() may write, for undo_token_save().
    In memory only; local, no network. A path that exists but is not a
    readable regular file is recorded as UNKNOWN (security re-review
    2026-11-25: recording it as "absent" would make the undo DELETE it)."""
    snap = TokenFilesSnapshot()
    for p in _written_token_files():
        kind = _is_regular_file(p)
        if kind is None:
            snap[p] = None
            continue
        old = _read_bytes(p) if kind else None
        snap[p] = UNKNOWN if old is None else old
    return snap


def undo_token_save(snapshot: Mapping, token: Optional[str] = None) -> bool:
    """Put each token file back as `snapshot` recorded it: a file the save
    created is removed, one it rewrote gets its old bytes back (restricted
    to the current user). For a save the user cancelled while login() was
    already writing (login() itself can't be interrupted). Never raises;
    logs the exception CLASS only. True if every file is back as recorded.

    Security re-review 2026-11-25: a path recorded UNKNOWN, or that is now
    not a regular file (link, junction, directory), is never removed or
    written through. With `token`, a file is undone only if it still holds
    that token, so a newer write by another process (`hf auth login`) in
    the meantime is kept."""
    complete = True
    for path, old in snapshot.items():
        try:
            if old is UNKNOWN:
                continue
            kind = _is_regular_file(path)
            if kind is None:
                continue               # gone (login() never deletes): not ours to recreate
            if not kind:
                logger.warning("Did not undo a cancelled Hugging Face token save: not a regular file.")
                complete = False
                continue
            current = _read_bytes(path)
            if current == old:
                continue
            if token is not None and (current is None or token.encode("utf-8") not in current):
                continue               # not the save's write: leave it
            if old is None:
                os.remove(path)
                continue
            with open(path, "wb") as f:
                f.write(old)
            if not restrict_to_current_user(path):
                logger.warning("Could not restrict access to a Hugging Face token file.")
        except OSError as e:
            logger.warning("Could not undo a cancelled Hugging Face token save: %s", e.__class__.__name__)
            complete = False
    if not complete:
        logger.warning("A cancelled Hugging Face token save was not fully undone; "
                       "a token file written by it may remain (restricted to this user).")
    return complete


def save_token(token: str, timeout: float = CHECK_TIMEOUT_SECONDS) -> bool:
    """Write `token` through huggingface_hub.login(), then restrict the two
    files it wrote to the current user (Windows). True if it was written.
    Never raises; logs the exception CLASS only.

    Security review 2026-11-25:
    - login() makes its own `whoami` request on the same timeout-less HTTP
      session as the auth check, so it runs on a daemon thread and this
      gives up after `timeout` s (returns False) instead of leaving the
      worker -- and the dialog's «Checking…» -- hanging. If such an
      abandoned login() completes later it may still write the files; the
      thread restricts them itself, so a late write is never left with the
      inherited ACL.
    - The files are restricted even when login() raised: it writes the
      stored-tokens file before the token file, so a failure in between
      could otherwise leave a token on disk unrestricted."""
    # `token is None` would pass the equality below (None == None) and make
    # login() start its interactive browser sign-in: refuse it explicitly.
    if not isinstance(token, str) or plausible_token(token) != token:
        return False
    box = {}
    before = {p: _file_stamp(p) for p in _written_token_files()}

    def call():
        try:
            _hub_login(token)
            box["ok"] = True
        except BaseException as e:  # noqa: BLE001 -- e.g. whoami rate-limited, disk error
            box["error"] = e.__class__.__name__
        finally:
            _restrict_written_files(before)

    t = threading.Thread(target=call, name="hf-save-token", daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        logger.warning("Could not save the Hugging Face token: no answer within %s s.", timeout)
        return False
    if "error" in box:
        logger.warning("Could not save the Hugging Face token: %s", box["error"])
        return False
    return bool(box.get("ok"))


def restrict_to_current_user(path: str) -> bool:
    """Windows: replace the file's DACL with a protected one granting full
    access to the current user and SYSTEM only (no inherited entries, no
    Administrators/Users group entry). Elsewhere: owner-only mode bits.
    Best effort, never raises. An administrator can still take ownership,
    and the file was briefly readable with its inherited (user-profile) ACL
    between login()'s write and this call."""
    try:
        if os.name != "nt":
            os.chmod(path, 0o600)
            return True
        return _set_owner_only_dacl(path)
    except Exception as e:  # noqa: BLE001
        logger.warning("Restricting a token file failed: %s", e.__class__.__name__)
        return False


def _current_user_sid() -> Optional[str]:
    import ctypes
    from ctypes import wintypes

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi32.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                             wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    TOKEN_QUERY = 0x0008
    TOKEN_USER_CLASS = 1
    handle = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), TOKEN_QUERY, ctypes.byref(handle)):
        return None
    try:
        needed = wintypes.DWORD(0)
        advapi32.GetTokenInformation(handle, TOKEN_USER_CLASS, None, 0, ctypes.byref(needed))
        buf = ctypes.create_string_buffer(needed.value)
        if not advapi32.GetTokenInformation(handle, TOKEN_USER_CLASS, buf, needed, ctypes.byref(needed)):
            return None
        # TOKEN_USER starts with SID_AND_ATTRIBUTES, whose first field is the PSID.
        psid = ctypes.cast(buf, ctypes.POINTER(ctypes.c_void_p))[0]
        text = wintypes.LPWSTR()
        if not advapi32.ConvertSidToStringSidW(psid, ctypes.byref(text)):
            return None
        try:
            return text.value
        finally:
            kernel32.LocalFree(text)
    finally:
        kernel32.CloseHandle(handle)


def _set_owner_only_dacl(path: str) -> bool:
    import ctypes
    from ctypes import wintypes

    sid = _current_user_sid()
    if not sid or not sid.startswith("S-1-"):
        return False
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    advapi32.SetFileSecurityW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p]
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]

    SDDL_REVISION_1 = 1
    DACL_SECURITY_INFORMATION = 0x00000004
    PROTECTED_DACL_SECURITY_INFORMATION = 0x80000000
    # D:P = protected DACL (inheritance off); FA = full access; SY = SYSTEM.
    sddl = f"D:P(A;;FA;;;{sid})(A;;FA;;;SY)"
    descriptor = ctypes.c_void_p()
    if not advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, SDDL_REVISION_1, ctypes.byref(descriptor), None):
        return False
    try:
        return bool(advapi32.SetFileSecurityW(
            path, DACL_SECURITY_INFORMATION | PROTECTED_DACL_SECURITY_INFORMATION, descriptor))
    finally:
        kernel32.LocalFree(descriptor)
