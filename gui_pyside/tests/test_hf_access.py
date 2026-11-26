# coding: utf-8
"""hf_access (state, the one auth_check, D2 token saving) and
workers.HfAccessCheckWorker -- the first-run token flow's non-UI half.

No test makes a real request or writes the real token file: conftest's
_hf_access_never_networks replaces hf_access._auth_check/_hub_login, and an
autouse guard here fails any test that opens a socket. Exceptions are real
huggingface_hub/httpx classes built around a fake response, so the mapping
is checked against the installed library's own hierarchy."""
import logging
import os
import socket
import subprocess

import httpx
import pytest
from huggingface_hub import errors as hf_errors

import hf_access
import hf_token
from hf_access import AccessResult, AccessState
from workers import HfAccessCheckWorker

CANARY = "hf_CanaryTokenMustNeverLeak0123456789"
# The real seams, captured before conftest's per-test stubs replace them.
_REAL_AUTH_CHECK = hf_access._auth_check
_REAL_HUB_LOGIN = hf_access._hub_login
_REAL_PIPELINE_CACHED = hf_access.pipeline_cached
_REAL_TOKEN_FILE_PATH = hf_token.token_file_path
URL = "https://huggingface.co/api/models/" + hf_access.DIARIZATION_REPO_ID + "/auth-check"


@pytest.fixture(autouse=True)
def _no_sockets(monkeypatch):
    opened = []

    def refuse(*a, **k):
        opened.append(a)
        raise OSError("socket opened in a test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    yield
    assert opened == [], "a test opened a network connection"


def _response(status):
    return httpx.Response(status, request=httpx.Request("GET", URL))


def _http(cls, status):
    return cls(f"{status} Client Error for {URL}", response=_response(status))


# ------------------------------------------------------------------ local_state (spec test 3)

@pytest.mark.parametrize("offline,single,environ,file_token,expected,source", [
    (True, False, {"HF_TOKEN": "hf_abcdefgh"}, None, AccessState.NOT_NEEDED, None),
    (False, True, {}, None, AccessState.NOT_NEEDED, None),
    (True, True, {}, None, AccessState.NOT_NEEDED, None),
    (False, False, {}, None, AccessState.NO_TOKEN, None),
    (False, False, {"HF_TOKEN": "   "}, None, AccessState.NO_TOKEN, None),
    (False, False, {"HF_TOKEN": "has space in it"}, None, AccessState.NO_TOKEN, None),
    (False, False, {"HF_TOKEN": "hf_abcdefgh"}, None, AccessState.TOKEN_UNCHECKED, "env"),
    (False, False, {}, "hf_fromfile123\n", AccessState.TOKEN_UNCHECKED, "file"),
    (False, False, {"HF_TOKEN": "hf_env12345"}, "hf_fromfile123", AccessState.TOKEN_UNCHECKED, "env"),
])
def test_local_state_table(tmp_path, offline, single, environ, file_token, expected, source):
    path = tmp_path / "token"
    if file_token is not None:
        path.write_text(file_token, encoding="utf-8")
    r = hf_access.local_state(offline, single, environ=environ, token_path=str(path))
    assert (r.state, r.source, r.http_status) == (expected, source, None)


def test_local_state_never_touches_the_network(monkeypatch, _hf_access_never_networks):
    monkeypatch.setattr(hf_token, "get_hf_token_for_request", lambda: pytest.fail("network-capable call"))
    hf_access.local_state(False, False)
    assert _hf_access_never_networks["auth_check"] == 0


# ------------------------------------------------------------------ check_remote mapping (spec test 4)

def _raising(exc):
    def fake(token):
        raise exc
    return fake


@pytest.mark.parametrize("exc,state,status", [
    (_http(hf_errors.GatedRepoError, 403), AccessState.NEEDS_ACCEPT, 403),
    (_http(hf_errors.HfHubHTTPError, 401), AccessState.INVALID_TOKEN, 401),
    # Live 2026-11-26 (huggingface_hub 1.30.0): no token or a fake token on
    # the gated repo is a 401 GatedRepoError -- the token itself was refused.
    (_http(hf_errors.GatedRepoError, 401), AccessState.INVALID_TOKEN, 401),
    (_http(hf_errors.RepositoryNotFoundError, 401), AccessState.INVALID_TOKEN, 401),
    (_http(hf_errors.RepositoryNotFoundError, 404), AccessState.OTHER_HTTP, 404),
    (_http(hf_errors.HfHubHTTPError, 429), AccessState.OTHER_HTTP, 429),
    (_http(hf_errors.HfHubHTTPError, 500), AccessState.OTHER_HTTP, 500),
    # Live: a fine-grained token without the gated-repos permission is a
    # plain 403 (no X-Error-Code); a filtering proxy could send one too.
    (_http(hf_errors.HfHubHTTPError, 403), AccessState.FORBIDDEN, 403),
    (_http(hf_errors.RepositoryNotFoundError, 403), AccessState.FORBIDDEN, 403),
    (httpx.ConnectError("no route"), AccessState.UNREACHABLE, None),
    (httpx.ReadTimeout("slow"), AccessState.UNREACHABLE, None),
    (ConnectionError("down"), AccessState.UNREACHABLE, None),
    (TimeoutError("slow"), AccessState.UNREACHABLE, None),
    (hf_errors.OfflineModeIsEnabled("offline"), AccessState.UNREACHABLE, None),
    (ValueError("anything else"), AccessState.UNREACHABLE, None),
])
def test_check_remote_maps_exceptions(monkeypatch, exc, state, status):
    monkeypatch.setattr(hf_access, "_auth_check", _raising(exc))
    r = hf_access.check_remote(CANARY)
    assert (r.state, r.http_status) == (state, status)
    assert r.source is None and not r.saved


def test_check_remote_success_passes_the_token_explicitly(monkeypatch):
    seen = []
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: seen.append(token))
    assert hf_access.check_remote(CANARY).state is AccessState.VERIFIED
    assert seen == [CANARY]


def test_auth_check_seam_calls_hfapi_with_the_explicit_token(monkeypatch):
    import huggingface_hub
    calls = []

    class FakeApi:
        def auth_check(self, repo_id, token=None, **k):
            calls.append((repo_id, token))

    monkeypatch.setattr(huggingface_hub, "HfApi", FakeApi)
    _REAL_AUTH_CHECK(CANARY)
    assert calls == [(hf_access.DIARIZATION_REPO_ID, CANARY)]


def test_check_remote_without_token_or_offline_sends_nothing(monkeypatch, _hf_access_never_networks):
    assert hf_access.check_remote("").state is AccessState.NO_TOKEN
    monkeypatch.setattr(hf_token, "_hub_offline_mode", lambda: True)
    assert hf_access.check_remote(CANARY).state is AccessState.UNREACHABLE
    assert _hf_access_never_networks["auth_check"] == 0


def test_check_remote_gives_up_after_the_cap(monkeypatch):
    import threading
    release = threading.Event()
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: release.wait(5))
    try:
        assert hf_access.check_remote(CANARY, timeout=0.05).state is AccessState.UNREACHABLE
    finally:
        release.set()


def test_results_and_logs_never_carry_the_token(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    for exc in (_http(hf_errors.HfHubHTTPError, 401), _http(hf_errors.GatedRepoError, 403),
                httpx.ConnectError(f"bad {CANARY}")):
        monkeypatch.setattr(hf_access, "_auth_check", _raising(exc))
        r = hf_access.check_remote(CANARY)
        assert CANARY[4:12] not in repr(r)
    assert CANARY[4:12] not in caplog.text


# ------------------------------------------------------------------ worker (spec test 5)

def _run_worker(**kw):
    worker = HfAccessCheckWorker(**kw)
    got = []
    worker.result_ready.connect(got.append)
    worker.run()  # synchronously, in this thread
    return worker, got


def test_worker_resolves_and_passes_the_token_explicitly(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    monkeypatch.setenv("HF_TOKEN", CANARY)
    seen = []
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: seen.append(token))
    worker, got = _run_worker(offline=False)
    assert seen == [CANARY], "never None, never an implicit lookup"
    assert len(got) == 1 and got[0] == AccessResult(AccessState.VERIFIED, source="env")
    assert worker.checked_fingerprint == hf_access.token_fingerprint(CANARY)
    for i in range(0, len(CANARY) - 8):
        piece = CANARY[i:i + 8]
        assert piece not in caplog.text and piece not in repr(got[0]) and piece not in repr(worker)


def test_worker_offline_sends_nothing(monkeypatch, _hf_access_never_networks):
    monkeypatch.setattr(hf_token, "get_hf_token_for_request", lambda: pytest.fail("no lookup offline"))
    _w, got = _run_worker(offline=True)
    assert got[0].state is AccessState.UNREACHABLE
    assert _hf_access_never_networks["auth_check"] == 0


def test_worker_without_any_token(monkeypatch, _hf_access_never_networks):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    _w, got = _run_worker(offline=False)
    assert got[0].state is AccessState.NO_TOKEN
    assert _hf_access_never_networks["auth_check"] == 0


def test_worker_saves_a_pasted_token_only_after_hugging_face_accepted_it(monkeypatch):
    saved = []
    monkeypatch.setattr(hf_access, "save_token", lambda token: saved.append(token) or True)
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: None)
    _w, got = _run_worker(offline=False, token=CANARY, save=True)
    assert saved == [CANARY] and got[0].saved and not got[0].save_failed

    saved.clear()
    monkeypatch.setattr(hf_access, "_auth_check", _raising(_http(hf_errors.GatedRepoError, 403)))
    _w, got = _run_worker(offline=False, token=CANARY, save=True)
    assert saved == [CANARY] and got[0].state is AccessState.NEEDS_ACCEPT, "a valid token without access is saved"

    for exc in (_http(hf_errors.HfHubHTTPError, 401), _http(hf_errors.GatedRepoError, 401),
                _http(hf_errors.HfHubHTTPError, 403), httpx.ConnectError("x"),
                _http(hf_errors.HfHubHTTPError, 500)):
        saved.clear()
        monkeypatch.setattr(hf_access, "_auth_check", _raising(exc))
        _w, got = _run_worker(offline=False, token=CANARY, save=True)
        assert saved == [] and not got[0].saved


def test_worker_save_failure_is_reported(monkeypatch):
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: None)
    monkeypatch.setattr(hf_access, "save_token", lambda token: False)
    _w, got = _run_worker(offline=False, token=CANARY, save=True)
    assert got[0].save_failed and not got[0].saved


def test_cancelled_worker_neither_saves_nor_emits(monkeypatch):
    saved = []
    monkeypatch.setattr(hf_access, "save_token", lambda token: saved.append(token) or True)
    worker = HfAccessCheckWorker(offline=False, token=CANARY, save=True)
    got = []
    worker.result_ready.connect(got.append)

    def check_then_cancel(token):
        worker.stop()

    monkeypatch.setattr(hf_access, "_auth_check", check_then_cancel)
    worker.run()
    assert saved == [] and got == []


@pytest.mark.parametrize("undo_ok", [True, False])
def test_cancel_during_save_reports_only_a_failed_rollback(monkeypatch, undo_ok):
    worker = HfAccessCheckWorker(offline=False, token=CANARY, save=True)
    got, failed, undone = [], [], []
    worker.result_ready.connect(got.append)
    worker.save_rollback_failed.connect(lambda *a: failed.append(a))
    monkeypatch.setattr(hf_access, "_auth_check", lambda token: None)
    monkeypatch.setattr(hf_access, "snapshot_token_files", lambda: hf_access.TokenFilesSnapshot())

    def save_then_cancel(token):   # the dialog closes while login() writes
        worker.stop()
        return True

    monkeypatch.setattr(hf_access, "save_token", save_then_cancel)
    monkeypatch.setattr(hf_access, "undo_token_save", lambda snap, token=None: undone.append(token) or undo_ok)
    worker.run()
    assert undone == [CANARY] and got == []
    assert failed == ([] if undo_ok else [()]), "no payload: never a token or path"


def test_worker_drops_the_token_reference():
    worker = HfAccessCheckWorker(offline=True, token=CANARY, save=True)
    worker.run()
    assert worker._token is None
    assert CANARY not in repr(worker)


# ------------------------------------------------------------------ D2: save_token

def test_save_token_uses_huggingface_hub_login_and_restricts_the_files(monkeypatch, tmp_path):
    written = [tmp_path / "token", tmp_path / "stored_tokens"]
    logins, restricted = [], []

    def fake_login(token):
        logins.append(token)
        for p in written:
            p.write_text(token, encoding="utf-8")

    monkeypatch.setattr(hf_access, "_hub_login", fake_login)
    monkeypatch.setattr(hf_access, "_written_token_files", lambda: [str(p) for p in written])
    monkeypatch.setattr(hf_access, "restrict_to_current_user", lambda p: restricted.append(p) or True)
    assert hf_access.save_token(CANARY) is True
    assert logins == [CANARY]
    assert restricted == [str(p) for p in written]


def test_save_token_refuses_an_implausible_value(monkeypatch, _hf_access_never_networks, tmp_path):
    _tmp_token_files(monkeypatch, tmp_path)
    # Bidi controls, non-ASCII look-alikes and control characters as well
    # (security review 2026-11-25): never sent, never written.
    for bad in ("", "has space", "x" * 600, "tab\tinside", "hf_abc‮def", "hf_​abcdef",
                "hf_ａbcdef", "hf_ab\x00cd", "hf_ab\x7fcd", None, 123):
        assert hf_access.save_token(bad) is False
    assert _hf_access_never_networks["login"] == 0


def test_save_token_failure_logs_only_the_class(monkeypatch, caplog, tmp_path):
    caplog.set_level(logging.DEBUG)
    _tmp_token_files(monkeypatch, tmp_path)   # never stat the real token files

    def failing(token):
        raise ValueError(f"server said no for {token}")

    monkeypatch.setattr(hf_access, "_hub_login", failing)
    assert hf_access.save_token(CANARY) is False
    assert "ValueError" in caplog.text and CANARY not in caplog.text


def _tmp_token_files(monkeypatch, tmp_path):
    files = [tmp_path / "token", tmp_path / "stored_tokens"]
    monkeypatch.setattr(hf_access, "_written_token_files", lambda: [str(p) for p in files])
    restricted = []
    monkeypatch.setattr(hf_access, "restrict_to_current_user", lambda p: restricted.append(p) or True)
    return files, restricted


def test_save_token_restricts_a_file_written_before_login_failed(monkeypatch, tmp_path):
    """Security review 2026-11-25: login() writes the stored-tokens file
    before the token file; a failure in between must not leave that token
    on disk with the inherited ACL."""
    (token_file, stored), restricted = _tmp_token_files(monkeypatch, tmp_path)

    def half_login(token):
        stored.write_text(token, encoding="utf-8")
        raise OSError("disk full")

    monkeypatch.setattr(hf_access, "_hub_login", half_login)
    assert hf_access.save_token(CANARY) is False
    assert restricted == [str(stored)]


def test_save_token_leaves_an_untouched_existing_file_alone(monkeypatch, tmp_path):
    (token_file, stored), restricted = _tmp_token_files(monkeypatch, tmp_path)
    stored.write_text("someone else's list", encoding="utf-8")

    def login(token):
        token_file.write_text(token, encoding="utf-8")

    monkeypatch.setattr(hf_access, "_hub_login", login)
    assert hf_access.save_token(CANARY) is True
    assert restricted == [str(token_file)]


def test_save_token_gives_up_after_the_cap_and_a_late_write_is_still_restricted(monkeypatch, tmp_path, caplog):
    """login()'s own whoami request has no HTTP timeout: save_token must
    return (False) within its cap, and if the abandoned login() writes the
    file later, that file is restricted all the same."""
    import threading
    import time
    caplog.set_level(logging.DEBUG)
    (token_file, _stored), restricted = _tmp_token_files(monkeypatch, tmp_path)
    release, done = threading.Event(), threading.Event()

    def slow_login(token):
        try:
            release.wait(10)
            token_file.write_text(token, encoding="utf-8")
        finally:
            done.set()

    monkeypatch.setattr(hf_access, "_hub_login", slow_login)
    t0 = time.monotonic()
    assert hf_access.save_token(CANARY, timeout=0.2) is False
    assert time.monotonic() - t0 < 5
    assert CANARY not in caplog.text
    release.set()
    assert done.wait(5)
    for _ in range(50):          # the restriction runs right after login() returns
        if restricted:
            break
        time.sleep(0.05)
    assert restricted == [str(token_file)]


def test_undo_token_save_removes_created_restores_rewritten_and_skips_untouched(monkeypatch, tmp_path):
    """BUG-3 fix: a save cancelled while login() was writing is undone."""
    (token_file, stored), restricted = _tmp_token_files(monkeypatch, tmp_path)
    stored.write_text("previous list", encoding="utf-8")
    before = hf_access.snapshot_token_files()
    token_file.write_text(CANARY, encoding="utf-8")          # created by the save
    stored.write_text("previous list + " + CANARY, encoding="utf-8")   # rewritten by it
    hf_access.undo_token_save(before)
    assert not token_file.exists()
    assert stored.read_text(encoding="utf-8") == "previous list"
    assert restricted == [str(stored)]
    restricted.clear()
    hf_access.undo_token_save(hf_access.snapshot_token_files())   # nothing changed: no-op
    assert restricted == [] and not token_file.exists()


def test_undo_token_save_never_raises_and_logs_only_the_class(monkeypatch, tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    (token_file, _stored), _restricted = _tmp_token_files(monkeypatch, tmp_path)
    token_file.write_text(CANARY, encoding="utf-8")

    def refuse(path):
        raise PermissionError(f"locked {path}")

    monkeypatch.setattr(hf_access.os, "remove", refuse)
    hf_access.undo_token_save({str(token_file): None})
    assert "PermissionError" in caplog.text and str(token_file) not in caplog.text


def test_token_snapshot_never_shows_the_previous_token(monkeypatch, tmp_path):
    """Security re-review 2026-11-25: the snapshot holds the OLD token's
    bytes; its repr/str (pytest assertion output, a log line) must not."""
    (token_file, _stored), _r = _tmp_token_files(monkeypatch, tmp_path)
    token_file.write_text(CANARY, encoding="utf-8")
    snap = hf_access.snapshot_token_files()
    assert snap[str(token_file)] == CANARY.encode("utf-8")
    assert CANARY not in repr(snap) and CANARY not in str(snap) and CANARY not in f"{snap!r} {[snap]}"


def test_undo_never_deletes_a_file_that_was_there_but_unreadable(monkeypatch, tmp_path):
    """An existing file the snapshot couldn't read must not be recorded as
    "absent": the undo would then delete the user's own token file."""
    (token_file, _stored), _r = _tmp_token_files(monkeypatch, tmp_path)
    token_file.write_text("hf_previousTokenOfTheUser000000", encoding="utf-8")
    real_read = hf_access._read_bytes
    monkeypatch.setattr(hf_access, "_read_bytes", lambda p: None)      # e.g. a sharing violation
    snap = hf_access.snapshot_token_files()
    monkeypatch.setattr(hf_access, "_read_bytes", real_read)
    assert snap[str(token_file)] is hf_access.UNKNOWN
    token_file.write_text(CANARY, encoding="utf-8")                     # the cancelled save
    hf_access.undo_token_save(snap, CANARY)
    assert token_file.exists()


def test_undo_keeps_a_newer_write_by_another_process(monkeypatch, tmp_path):
    """With the saved token given, a file that no longer holds it (another
    `hf auth login` wrote it meanwhile) is left alone; one that does is undone."""
    (token_file, stored), restricted = _tmp_token_files(monkeypatch, tmp_path)
    stored.write_text("previous list", encoding="utf-8")
    snap = hf_access.snapshot_token_files()
    token_file.write_text("hf_writtenByAnotherProcess0000000", encoding="utf-8")
    stored.write_text("previous list + " + CANARY, encoding="utf-8")
    assert hf_access.undo_token_save(snap, CANARY) is True
    assert token_file.read_text(encoding="utf-8") == "hf_writtenByAnotherProcess0000000"
    assert stored.read_text(encoding="utf-8") == "previous list"
    assert restricted == [str(stored)]


def test_undo_does_not_follow_a_directory_or_junction_at_the_token_path(monkeypatch, tmp_path, caplog):
    """A token path that is (or became) a directory/junction is never
    removed or written through; the undo reports it as incomplete."""
    caplog.set_level(logging.DEBUG)
    (token_file, stored), _r = _tmp_token_files(monkeypatch, tmp_path)
    target = tmp_path / "elsewhere"
    target.mkdir()
    (target / "keep.txt").write_text("other data", encoding="utf-8")
    snap = hf_access.snapshot_token_files()                  # both absent
    made_junction = False
    if os.name == "nt":
        made_junction = subprocess.run(["cmd", "/c", "mklink", "/J", str(token_file), str(target)],
                                       capture_output=True).returncode == 0
    if not made_junction:
        token_file.mkdir()
    stored.write_text(CANARY, encoding="utf-8")
    assert hf_access.undo_token_save(snap, CANARY) is False
    assert (target / "keep.txt").read_text(encoding="utf-8") == "other data"
    assert os.path.lexists(str(token_file))
    assert not stored.exists()                               # the regular file is still undone
    assert str(token_file) not in caplog.text and CANARY not in caplog.text
    if made_junction:
        os.rmdir(str(token_file))                            # removes the junction only


def test_undo_does_not_write_through_a_file_symlink(monkeypatch, tmp_path):
    (token_file, _stored), _r = _tmp_token_files(monkeypatch, tmp_path)
    token_file.write_text("hf_previousTokenOfTheUser000000", encoding="utf-8")
    snap = hf_access.snapshot_token_files()
    token_file.unlink()
    victim = tmp_path / "victim.txt"
    victim.write_text(CANARY, encoding="utf-8")
    try:
        os.symlink(str(victim), str(token_file))
    except (OSError, NotImplementedError):
        pytest.skip("no symlink privilege on this account")
    assert hf_access.undo_token_save(snap, CANARY) is False
    assert victim.read_text(encoding="utf-8") == CANARY


def test_hub_login_is_the_public_login_without_git_credentials(monkeypatch):
    import huggingface_hub
    calls = []
    monkeypatch.setattr(huggingface_hub, "login", lambda **k: calls.append(k))
    _REAL_HUB_LOGIN(CANARY)
    assert calls == [{"token": CANARY, "add_to_git_credential": False}]


def test_written_files_are_the_ones_hf_token_reads():
    import huggingface_hub.constants as c
    assert hf_access._written_token_files() == [c.HF_TOKEN_PATH, c.HF_STORED_TOKENS_PATH]
    # The reader (hf_token.py, unpatched) looks at the same HF_TOKEN_PATH.
    assert _REAL_TOKEN_FILE_PATH() == c.HF_TOKEN_PATH


@pytest.mark.skipif(os.name != "nt", reason="Windows ACL")
def test_restrict_to_current_user_sets_a_protected_two_entry_dacl(tmp_path):
    target = tmp_path / "token"
    target.write_text("dummy", encoding="utf-8")
    assert hf_access.restrict_to_current_user(str(target)) is True
    out = subprocess.run(["icacls", str(target)], capture_output=True, text=True, errors="replace").stdout
    entries = [ln for ln in out.splitlines() if ":(" in ln]
    assert len(entries) == 2, out          # the user and SYSTEM only
    assert "(I)" not in out, out           # nothing inherited
    assert target.read_text(encoding="utf-8") == "dummy"


def test_token_file_exists_is_local(tmp_path):
    assert hf_access.token_file_exists(str(tmp_path / "none")) is False
    (tmp_path / "t").write_text("x", encoding="utf-8")
    assert hf_access.token_file_exists(str(tmp_path / "t")) is True


def test_pipeline_cached_is_a_cache_lookup(monkeypatch):
    import huggingface_hub
    calls = []

    def fake_lookup(repo, filename, revision=None, **k):
        calls.append((repo, filename, revision))
        return "C:/cache/config.yaml"

    monkeypatch.setattr(huggingface_hub, "try_to_load_from_cache", fake_lookup)
    assert _REAL_PIPELINE_CACHED() is True
    assert calls == [(hf_access.DIARIZATION_REPO_ID, "config.yaml", hf_access.DIARIZATION_PIPELINE_REVISION)]
    monkeypatch.setattr(huggingface_hub, "try_to_load_from_cache", lambda *a, **k: object())
    assert _REAL_PIPELINE_CACHED() is False
