# coding: utf-8
"""Where Scribby finds the user's Hugging Face token -- one source of truth for
the engine (transcribe_with_speakers.py) and the GUI's warning banner
(gui_pyside/task_tab.py), which run in two different venvs.

Two sources, in this order (the same precedence huggingface_hub's own
get_token() uses for them):

1. the HF_TOKEN environment variable (a user variable added in Windows Settings);
2. the standard token file written by `hf auth login`
   (huggingface_hub.constants.HF_TOKEN_PATH: %HF_TOKEN_PATH% if set, else
   %HF_HOME%\\token, else ~\\.cache\\huggingface\\token).

Deliberately NOT huggingface_hub.get_token() itself: in huggingface_hub
1.30.0 (both venvs, checked 2026-11-07) it also tries an OIDC token exchange
(HF_OIDC_RESOURCE) and refreshes OAuth tokens near expiry -- both network
calls -- and it raises on an unreadable token file (only FileNotFoundError is
caught). This is read on every GUI revalidation and before every engine run,
so it must stay local, cheap and never raise. Whitespace/newlines are stripped
the same way huggingface_hub's _clean_token() does (a pasted token with a
trailing newline made every API request fail with "Invalid header value").

Only a PLAUSIBLE token is ever returned (2026-11-10 hardening): after that
cleaning, the value must be printable
ASCII with no whitespace and at most _MAX_TOKEN_CHARS long; anything else
counts as "no token". Without this, pointing HF_TOKEN_PATH at a wrong file
sent up to 64 KB of it to huggingface.co as the Bearer header. No `hf_`
prefix is required (OAuth tokens may lack one [VERIFY]). The file read itself
is bounded and refuses anything but a regular file (A1).

The token value is never logged or printed by this module.
"""
from __future__ import annotations

import logging
import os
import re
import stat
from typing import Mapping, Optional

logger = logging.getLogger(__name__)

ENV_VAR = "HF_TOKEN"
SOURCE_ENV = "env"
SOURCE_FILE = "file"

# A real token is ~40 characters; anything far larger is not a token file.
_MAX_TOKEN_FILE_BYTES = 64 * 1024
# Generous upper bound for one token (classic hf_ tokens are ~37 chars; an
# OAuth access token is longer but nowhere near this) [VERIFY the OAuth
# length against a real `hf auth login` browser token].
_MAX_TOKEN_CHARS = 512
# Printable ASCII without the space: what an HTTP header token can be.
_PLAUSIBLE_TOKEN_RE = re.compile(r"[\x21-\x7e]{1,%d}" % _MAX_TOKEN_CHARS)


def _clean(value) -> Optional[str]:
    """huggingface_hub's own cleaning (CR/LF dropped anywhere, outer
    whitespace stripped -- kept identical so this module and its get_token()
    agree on a file's value), then the plausibility gate; None otherwise."""
    if not isinstance(value, str):
        return None
    cleaned = value.replace("\r", "").replace("\n", "").strip()
    return cleaned if _PLAUSIBLE_TOKEN_RE.fullmatch(cleaned) else None


def token_file_path() -> Optional[str]:
    """huggingface_hub's token-file location (respects HF_HOME/HF_TOKEN_PATH
    as they were when huggingface_hub was imported), or None if
    huggingface_hub isn't importable here."""
    try:
        import huggingface_hub.constants as hf_constants
    except Exception:  # noqa: BLE001 -- never let a lookup break a run
        return None
    return getattr(hf_constants, "HF_TOKEN_PATH", None)


def _read_token_file(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    try:
        # Bounded read of an already-open regular file (A1): no separate
        # size check that the file could outgrow before the read, and no
        # read at all from a device/pipe that could block.
        with open(path, "rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                logger.warning("Ignoring the Hugging Face token file: it is not a regular file.")
                return None
            raw = f.read(_MAX_TOKEN_FILE_BYTES + 1)
        if len(raw) > _MAX_TOKEN_FILE_BYTES:
            logger.warning("Ignoring the Hugging Face token file: it is too large to be a token.")
            return None
        # utf-8-sig: a token file saved with Notepad's BOM still works.
        token = _clean(raw.decode("utf-8-sig"))
        if token is None and raw.strip():
            logger.warning("Ignoring the Hugging Face token file: its content doesn't look like a token.")
        return token
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError, ValueError) as e:
        # Unreadable (permissions, a directory, bad encoding): treat as "no
        # token" -- the caller then says so -- rather than crash the run.
        logger.warning("Could not read the Hugging Face token file: %s", e.__class__.__name__)
        return None


def resolve_hf_token(environ: Optional[Mapping[str, str]] = None,
                     token_path: Optional[str] = None) -> tuple[Optional[str], Optional[str]]:
    """(token, source) -- source is SOURCE_ENV, SOURCE_FILE or None. A blank
    HF_TOKEN counts as unset and falls through to the file, like
    huggingface_hub does. `environ`/`token_path` exist for tests."""
    env = os.environ if environ is None else environ
    token = _clean(env.get(ENV_VAR))
    if token:
        return token, SOURCE_ENV
    token = _read_token_file(token_file_path() if token_path is None else token_path)
    if token:
        return token, SOURCE_FILE
    return None, None


def get_hf_token(environ: Optional[Mapping[str, str]] = None,
                 token_path: Optional[str] = None) -> Optional[str]:
    """The token or None -- see resolve_hf_token()."""
    return resolve_hf_token(environ, token_path)[0]


def hf_token_available(environ: Optional[Mapping[str, str]] = None,
                       token_path: Optional[str] = None) -> bool:
    return get_hf_token(environ, token_path) is not None


def _hub_offline_mode() -> bool:
    """huggingface_hub's own offline flag (HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE,
    read when it was imported), so this agrees with what its HTTP layer
    refuses. False if huggingface_hub isn't importable."""
    try:
        import huggingface_hub.constants as hf_constants
    except Exception:  # noqa: BLE001
        return False
    return bool(getattr(hf_constants, "HF_HUB_OFFLINE", False))


def get_hf_token_for_request() -> Optional[str]:
    """The token to SEND with a Hugging Face request (engine downloads and
    integrity checks). Same precedence as get_hf_token(),
    but a token that comes from the file goes through huggingface_hub's own
    get_token() first: a browser-based `hf auth login` stores an OAuth token
    that expires, and get_token() refreshes it (a network call -- fine here,
    the caller is about to make one anyway). If that fails for any reason
    the plain file content is used. Never for presence checks (GUI banner):
    use hf_token_available() there, it stays local.

    Offline mode (HF_HUB_OFFLINE, see _hub_offline_mode): no refresh is
    attempted at all, the local value is returned as is -- the caller makes
    no request, and the refresh itself would be one."""
    token, source = resolve_hf_token()
    if source != SOURCE_FILE or _hub_offline_mode():
        return token
    try:
        from huggingface_hub import get_token
        refreshed = _clean(get_token())
    except Exception as e:  # noqa: BLE001 -- fall back to the file content
        logger.warning("huggingface_hub could not resolve the token file: %s", e.__class__.__name__)
        refreshed = None
    return refreshed or token
