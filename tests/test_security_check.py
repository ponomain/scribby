"""Tests for the OSV-backed severity classifier in security_check.py.

security_check.py's run_pip_audit()/build_findings() previously stamped
every pip-audit finding as a flat "warning" severity — pip_audit itself
never parses OSV's severity/CVSS field (confirmed by reading the installed
package, 2026-08-27), so a critical RCE and a minor CVE looked identical in
the GUI. fetch_osv_vuln_severity()/classify_pip_audit_severity() close that
gap by querying api.osv.dev directly and bucketing the CVSS vector it
returns.

These tests mock urllib.request.urlopen — no real network call — following
the project's existing convention (see conftest.py's FakeWhisperModel/
FakePipeline) of faking the I/O boundary rather than the logic under test.
"""
import json
import sys
import urllib.error

import pytest

import security_check as sc


class _FakeHTTPResponse:
    """Stands in for the context-manager urllib.request.urlopen() returns."""

    def __init__(self, payload):
        self._body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self):
        return self._body


def _mock_osv_response(monkeypatch, payload):
    """Makes fetch_osv_vuln_severity() see `payload` as the OSV API's JSON
    body, without touching the network."""
    def fake_urlopen(req, timeout=None):
        return _FakeHTTPResponse(payload)

    monkeypatch.setattr(sc.urllib.request, "urlopen", fake_urlopen)


def _mock_osv_failure(monkeypatch, exc):
    def fake_urlopen(req, timeout=None):
        raise exc

    monkeypatch.setattr(sc.urllib.request, "urlopen", fake_urlopen)


# --------------------------------------------------------------------------
# (a) a finding with high CVSS impact -> critical severity
# --------------------------------------------------------------------------

def test_full_impact_no_privileges_vector_buckets_critical(monkeypatch):
    """Real shape returned by OSV for PYSEC-2026-3624 (verified against the
    live API 2026-08-27): CVSS_V4 vector with VC:H/VI:H/VA:H and PR:N —
    full impact, no privileges required."""
    _mock_osv_response(monkeypatch, {
        "severity": [{
            "type": "CVSS_V4",
            "score": "CVSS:4.0/AV:L/AC:L/AT:N/PR:N/UI:A/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N",
        }],
    })
    assert sc.fetch_osv_vuln_severity("SOME-ID") == "critical"


def test_high_severity_finding_maps_to_gui_critical(monkeypatch):
    """classify_pip_audit_severity() is what build_findings() actually calls
    per pip-audit finding — verify the full path from a fetched bucket down
    to the GUI-level severity string gui_transcribe.py knows how to render."""
    _mock_osv_response(monkeypatch, {
        "severity": [{
            "type": "CVSS_V3",
            "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        }],
    })
    cache = {}
    severity = sc.classify_pip_audit_severity({"SOME-CVE-ID"}, cache)
    assert severity == "critical"
    assert cache["SOME-CVE-ID"] == "critical"  # cached, not re-fetched


def test_low_impact_vector_does_not_get_escalated(monkeypatch):
    """A vector with no meaningful impact must NOT be inflated to critical —
    only real high-severity data should escalate above the "warning" default."""
    _mock_osv_response(monkeypatch, {
        "severity": [{
            "type": "CVSS_V3",
            "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:L",
        }],
    })
    cache = {}
    severity = sc.classify_pip_audit_severity({"SOME-LOW-ID"}, cache)
    assert severity == "warning"


# --------------------------------------------------------------------------
# (b) a finding with no severity field in the OSV response -> honest
#     fallback to "warning", never an invented score
# --------------------------------------------------------------------------

def test_missing_severity_field_falls_back_to_warning(monkeypatch):
    _mock_osv_response(monkeypatch, {
        "id": "SOME-ID", "details": "no severity published for this advisory",
        # no "severity" key at all — common on OSV, per the task's own note
    })
    assert sc.fetch_osv_vuln_severity("SOME-ID") is None

    cache = {}
    severity = sc.classify_pip_audit_severity({"SOME-ID"}, cache)
    assert severity == "warning"


def test_empty_severity_list_falls_back_to_warning(monkeypatch):
    _mock_osv_response(monkeypatch, {"id": "SOME-ID", "severity": []})
    assert sc.fetch_osv_vuln_severity("SOME-ID") is None


# --------------------------------------------------------------------------
# (c) OSV network failure -> does not crash the scan, falls back to warning
# --------------------------------------------------------------------------

def test_osv_timeout_does_not_raise(monkeypatch):
    _mock_osv_failure(monkeypatch, TimeoutError("timed out"))
    assert sc.fetch_osv_vuln_severity("SOME-ID") is None


def test_osv_http_error_does_not_raise(monkeypatch):
    _mock_osv_failure(
        monkeypatch,
        urllib.error.HTTPError("https://api.osv.dev/v1/vulns/SOME-ID", 404, "Not Found", {}, None),
    )
    assert sc.fetch_osv_vuln_severity("SOME-ID") is None


def test_network_failure_falls_back_to_warning_end_to_end(monkeypatch):
    _mock_osv_failure(monkeypatch, urllib.error.URLError("no network"))
    cache = {}
    severity = sc.classify_pip_audit_severity({"SOME-ID"}, cache)
    assert severity == "warning"
    assert cache["SOME-ID"] is None


# --------------------------------------------------------------------------
# Manual-escalation fallback (CRITICAL_VULN_IDS) still protects a known-bad
# advisory even when OSV itself is unreachable — see security_check.py's
# comment on why this list wasn't deleted once the general classifier works.
# --------------------------------------------------------------------------

def test_manual_escalation_list_wins_when_osv_is_unreachable(monkeypatch):
    _mock_osv_failure(monkeypatch, urllib.error.URLError("no network"))
    cache = {}
    severity = sc.classify_pip_audit_severity({"PYSEC-2026-3624"}, cache)
    assert severity == "critical"


def test_manual_escalation_list_does_not_downgrade_a_real_critical(monkeypatch):
    """The manual list must never fight a "critical" the classifier already
    reached from real OSV data — it can only raise "warning" to "critical"."""
    _mock_osv_response(monkeypatch, {
        "severity": [{
            "type": "CVSS_V4",
            "score": "CVSS:4.0/AV:L/AC:L/AT:N/PR:N/UI:A/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N",
        }],
    })
    cache = {}
    severity = sc.classify_pip_audit_severity({"PYSEC-2026-3624"}, cache)
    assert severity == "critical"


# --------------------------------------------------------------------------
# _bucket_cvss_vector unit coverage — the heuristic itself, isolated from
# any HTTP concerns.
# --------------------------------------------------------------------------

def test_bucket_unrecognized_vector_returns_none():
    assert sc._bucket_cvss_vector({}) is None
    assert sc._bucket_cvss_vector({"_version": "3.1"}) is None


def test_bucket_two_high_impacts_without_easy_access_is_high():
    metrics = sc._parse_cvss_vector("CVSS:3.1/AV:L/AC:H/PR:H/UI:R/S:U/C:H/I:H/A:N")
    assert sc._bucket_cvss_vector(metrics) == "high"


def test_bucket_single_low_impact_is_medium_or_low():
    metrics = sc._parse_cvss_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N")
    assert sc._bucket_cvss_vector(metrics) in ("medium", "low")


# --------------------------------------------------------------------------
# venv_gui as a second pip-audit target (gui-migration-followups-plan.md,
# item 2). security_check.py scans venv312 (--local, its own environment)
# and venv_gui (--path <venv_gui site-packages>) — both runs go through
# VENV_PYTHON, since pip-audit is only installed there (installing it into
# venv_gui too would be a dependency change to that venv, which this
# project's convention reserves for a separate, explicit confirmation).
#
# These tests fake the subprocess boundary (sc._run) rather than actually
# invoking pip-audit, following the same "fake the I/O boundary" convention
# as the OSV tests above.
# --------------------------------------------------------------------------

class _FakeCompletedProcess:
    """Stands in for the subprocess.CompletedProcess sc._run() normally
    returns — run_pip_audit()/run_pip_outdated()/get_installed_versions()
    read `.stdout`, and (since the phase-2 QA pass) `.returncode`/`.stderr`
    too, to catch a non-zero exit even when stdout happens to look valid."""

    def __init__(self, stdout, returncode=0, stderr=""):
        self.stdout = stdout
        self.returncode = returncode
        self.stderr = stderr


def test_venv_gui_constants_are_distinct_from_venv312():
    assert sc.VENV_GUI_PYTHON != sc.VENV_PYTHON
    assert "venv_gui" in sc.VENV_GUI_PYTHON
    assert "venv_gui" in sc.VENV_GUI_SITE_PACKAGES


def test_run_pip_audit_local_scan_runs_under_venv_python(monkeypatch):
    """--local (venv312's own scan) is invoked as [VENV_PYTHON, ...]."""
    captured = {}

    def fake_run(cmd, timeout):
        captured["cmd"] = cmd
        return _FakeCompletedProcess(json.dumps({"dependencies": []}))

    monkeypatch.setattr(sc, "_run", fake_run)
    result = sc.run_pip_audit(["--local"])

    assert captured["cmd"][0] == sc.VENV_PYTHON
    assert "--local" in captured["cmd"]
    assert result == {"vulnerable_packages": []}


def test_run_pip_audit_path_scan_for_venv_gui_still_runs_under_venv_python(monkeypatch):
    """venv_gui has no pip-audit installed, so its scan is also run as
    [VENV_PYTHON, ...] — just pointed at venv_gui's site-packages via
    --path instead of --local."""
    captured = {}

    def fake_run(cmd, timeout):
        captured["cmd"] = cmd
        return _FakeCompletedProcess(json.dumps({"dependencies": []}))

    monkeypatch.setattr(sc, "_run", fake_run)
    sc.run_pip_audit(["--path", sc.VENV_GUI_SITE_PACKAGES])

    assert captured["cmd"][0] == sc.VENV_PYTHON
    assert captured["cmd"][0] != sc.VENV_GUI_PYTHON
    assert "--path" in captured["cmd"]
    assert sc.VENV_GUI_SITE_PACKAGES in captured["cmd"]
    assert "--local" not in captured["cmd"]  # pip-audit rejects combining the two


def test_run_pip_outdated_uses_the_given_venv_python(monkeypatch):
    captured = {}

    def fake_run(cmd, timeout):
        captured["cmd"] = cmd
        return _FakeCompletedProcess("[]")

    monkeypatch.setattr(sc, "_run", fake_run)
    outdated, error = sc.run_pip_outdated(sc.VENV_GUI_PYTHON)

    assert captured["cmd"][0] == sc.VENV_GUI_PYTHON
    assert outdated == []
    assert error is None


def test_build_pip_audit_findings_tags_venv_and_prefixes_id(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {
        "vulnerable_packages": [{"name": "somepkg", "version": "1.0.0", "vulns": []}],
    })
    # A real, non-empty directory so the venv-readiness gate (see the
    # "missing/empty venv" tests below) lets the (mocked) scan through —
    # this test is only about id/venv tagging, not the readiness gate.
    (tmp_path / "somepkg").mkdir()

    findings = sc._build_pip_audit_findings(
        ["--path", str(tmp_path)], "FAKE_PYTHON.exe", "venv_gui", outdated=None)

    assert len(findings) == 1
    assert findings[0]["venv"] == "venv_gui"
    assert findings[0]["id"] == "vuln:venv_gui:somepkg"


def test_build_pip_audit_findings_error_is_tagged_and_scoped_per_venv(monkeypatch):
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {"error": "boom"})

    findings = sc._build_pip_audit_findings(["--local"], sc.VENV_PYTHON, "venv312", outdated=None)

    assert len(findings) == 1
    assert findings[0]["id"] == "pip_audit_failed:venv312"
    assert findings[0]["venv"] == "venv312"


def test_build_pip_audit_findings_uses_caller_supplied_fix_python(monkeypatch, tmp_path):
    """The fix_command for an auto-fixable finding must use the python that
    was passed in (venv_gui's), not a hardcoded venv312 path — otherwise the
    GUI's "Fix" button for a venv_gui finding would silently patch the wrong
    environment."""
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {
        "vulnerable_packages": [{
            "name": "somepkg", "version": "1.0.0",
            # No "id" on the vuln -> classify_pip_audit_severity() skips the
            # (falsy) empty-string id and never calls out to OSV, so this
            # test needs no network mocking.
            "vulns": [{"aliases": [], "fix_versions": ["1.0.1"]}],
        }],
    })
    (tmp_path / "somepkg").mkdir()  # real, non-empty dir -> passes the readiness gate

    outdated = [{"name": "somepkg", "latest_version": "1.0.1"}]
    findings = sc._build_pip_audit_findings(
        ["--path", str(tmp_path)], "FAKE_GUI_PYTHON.exe", "venv_gui", outdated)

    assert findings[0]["venv"] == "venv_gui"
    assert findings[0]["fix_command"][0] == "FAKE_GUI_PYTHON.exe"


def test_build_outdated_fix_uses_given_venv_python():
    fix_command, fragile = sc.build_outdated_fix("FAKE_PYTHON.exe", [{"name": "somepkg"}])
    assert fix_command[0] == "FAKE_PYTHON.exe"
    assert fragile == []


def test_build_outdated_fix_separates_fragile_packages_regardless_of_venv():
    """FRAGILE_PACKAGES is a venv312/CUDA-specific list, but reusing
    build_outdated_fix() for venv_gui is harmless: none of those names are
    ever installed there, so nothing venv_gui-related ends up excluded."""
    fix_command, fragile = sc.build_outdated_fix(
        sc.VENV_GUI_PYTHON, [{"name": "torch"}, {"name": "somepkg"}])
    assert fragile == ["torch"]
    assert "torch" not in fix_command


# --------------------------------------------------------------------------
# Edge-case QA pass (2026-08-28) on the venv_gui addition above: a fresh
# checkout before `venv_gui` is created, or pip-audit itself failing, used
# to be silently reported as "0 vulnerable packages" — indistinguishable
# from a real clean scan. Verified against the actual pip_audit binary
# (`pip_audit --path <missing-or-empty-dir> -s osv --format json` exits 0
# with `{"dependencies": [], "fixes": []}`) and against pip_audit's own
# _cli.py (a real failure like no network for the OSV lookup goes through
# _fatal(): logs to stderr, sys.exit(1), zero stdout — never the "found
# vulnerabilities" exit-1 path, which always prints the JSON report first).
# --------------------------------------------------------------------------

def test_run_pip_audit_empty_stdout_is_reported_as_error_not_clean(monkeypatch):
    """A pip-audit invocation that fails before producing any report (e.g.
    VulnServiceConnectionError from no network) exits non-zero with empty
    stdout and its message on stderr. The old code fed `proc.stdout or "{}"`
    into json.loads, which turned that into a silent "0 vulnerable
    packages" — this must instead surface as a failed check."""
    class _Proc:
        stdout = ""
        stderr = "ERROR:pip_audit._cli:failed to list installed distributions\n"
        returncode = 1

    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: _Proc())
    result = sc.run_pip_audit(["--path", "somewhere"])

    assert "error" in result
    assert "vulnerable_packages" not in result
    assert "failed to list installed distributions" in result["error"]


def test_run_pip_audit_empty_stdout_without_stderr_still_reports_error(monkeypatch):
    """Even with no stderr text at all, an empty-stdout result must still be
    an error, not silently "clean" — falls back to a message naming the exit
    code so it isn't a bare empty error either."""
    class _Proc:
        stdout = ""
        stderr = ""
        returncode = 1

    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: _Proc())
    result = sc.run_pip_audit(["--path", "somewhere"])

    assert "error" in result
    assert "1" in result["error"]


def test_run_pip_audit_genuinely_empty_scan_is_still_clean(monkeypatch):
    """Guards against overcorrecting: a real pip-audit run against a venv
    with zero vulnerable packages DOES print valid JSON (non-empty stdout)
    and must still parse as a clean, successful scan — only truly empty
    stdout is a failure."""
    class _Proc:
        stdout = json.dumps({"dependencies": [], "fixes": []})
        stderr = "No known vulnerabilities found\n"
        returncode = 0

    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: _Proc())
    result = sc.run_pip_audit(["--local"])

    assert result == {"vulnerable_packages": []}


def test_build_pip_audit_findings_missing_venv_gui_dir_reports_not_ready(monkeypatch, tmp_path):
    """venv_gui doesn't exist yet (fresh checkout, before `python -m venv
    venv_gui` + install) -> a clear "not ready" finding, and pip-audit must
    never even be invoked (there's nothing there to scan)."""
    def _boom(scan_args):
        raise AssertionError("run_pip_audit must not be called for a missing venv")

    monkeypatch.setattr(sc, "run_pip_audit", _boom)
    missing_dir = tmp_path / "venv_gui_site_packages_that_does_not_exist"

    findings = sc._build_pip_audit_findings(
        ["--path", str(missing_dir)], "FAKE_GUI_PYTHON.exe", "venv_gui", outdated=None)

    assert len(findings) == 1
    assert findings[0]["id"] == "venv_not_ready:venv_gui"
    assert findings[0]["severity"] == "info"
    assert findings[0]["venv"] == "venv_gui"


def test_build_pip_audit_findings_empty_venv_gui_dir_reports_not_ready(monkeypatch, tmp_path):
    """venv_gui exists but nothing is installed into it yet (venv created,
    `pip install` not run) -> same "not ready" finding as a missing dir."""
    def _boom(scan_args):
        raise AssertionError("run_pip_audit must not be called for an empty venv")

    monkeypatch.setattr(sc, "run_pip_audit", _boom)
    empty_dir = tmp_path / "empty_site_packages"
    empty_dir.mkdir()

    findings = sc._build_pip_audit_findings(
        ["--path", str(empty_dir)], "FAKE_GUI_PYTHON.exe", "venv_gui", outdated=None)

    assert len(findings) == 1
    assert findings[0]["id"] == "venv_not_ready:venv_gui"


def test_build_pip_audit_findings_local_scan_never_gated(monkeypatch):
    """The readiness gate only applies to --path scans (venv_gui) -- --local
    (venv312, the interpreter running pip-audit itself) always "exists" by
    construction and must never be short-circuited by it."""
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {"vulnerable_packages": []})
    findings = sc._build_pip_audit_findings(["--local"], sc.VENV_PYTHON, "venv312", outdated=None)
    assert findings == []


# --------------------------------------------------------------------------
# HF_TOKEN whitespace edge case: a trailing newline/space from a copy-paste
# (e.g. `setx HF_TOKEN "..."` from a clipboard or a file with a line ending)
# makes urllib's http.client reject the Authorization header outright
# ("Invalid header value", verified 2026-08-28) on *every* run -- previously
# misread as "token revoked/expired" when the token itself was fine.
# --------------------------------------------------------------------------

def test_hf_token_with_trailing_whitespace_is_stripped_before_use(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["auth_header"] = req.get_header("Authorization")
        return _FakeHTTPResponse({"auth": {"accessToken": {"role": "read"}}})

    monkeypatch.setattr(sc.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setenv("HF_TOKEN", "hf_realtoken123\n")

    result = sc.check_hf_token_scope()

    assert result == {"status": "ok", "role": "read"}
    assert captured["auth_header"] == "Bearer hf_realtoken123"


def test_hf_token_all_whitespace_is_treated_as_not_set(monkeypatch):
    def fake_urlopen(req, timeout=None):
        raise AssertionError("must not make a network call for a whitespace-only token")

    monkeypatch.setattr(sc.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setenv("HF_TOKEN", "   ")

    assert sc.check_hf_token_scope() == {"status": "not_set"}
    assert sc.check_gated_model_access("some/repo") is None


def test_check_gated_model_access_strips_token_too(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["auth_header"] = req.get_header("Authorization")
        return _FakeHTTPResponse({})

    monkeypatch.setattr(sc.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setenv("HF_TOKEN", "  hf_realtoken123  ")

    assert sc.check_gated_model_access("some/repo") is True
    assert captured["auth_header"] == "Bearer hf_realtoken123"


# ==========================================================================
# Phase-2 adversarial/fuzzing QA pass (2026-08-28) on top of phase 1 above.
# Phase 1 already covered: empty pip-audit stdout, missing/empty venv_gui
# dir, HF_TOKEN whitespace. This phase targets more ways the scan could
# silently look clean/complete when it isn't — the worst failure mode for a
# security-reporting tool, worse than an outright crash.
# ==========================================================================

# --------------------------------------------------------------------------
# get_installed_versions(): a `pip list` failure used to collapse to a bare
# `{}`, indistinguishable to KNOWN_MALICIOUS_VERSIONS/KNOWN_UNTRACKED_SIBLING_
# VULNS from "checked, nothing installed" -- a real compromised package
# already on disk would produce zero findings if this one subprocess call
# merely timed out. Fixed to return (installed, error) so callers can tell
# the difference and surface it instead of going quiet.
# --------------------------------------------------------------------------

def test_get_installed_versions_timeout_reports_error_not_empty_clean(monkeypatch):
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: {"__error__": "Command timed out after 60 seconds"})
    installed, error = sc.get_installed_versions()
    assert installed == {}
    assert error == "Command timed out after 60 seconds"


def test_get_installed_versions_nonzero_exit_reports_error(monkeypatch):
    """Even if pip somehow prints something on stdout, a non-zero exit code
    must not be trusted as a clean/successful listing."""
    proc = _FakeCompletedProcess(json.dumps([]), returncode=1, stderr="pip: internal error\n")
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    installed, error = sc.get_installed_versions()
    assert installed == {}
    assert "pip: internal error" in error


def test_get_installed_versions_malformed_json_reports_error(monkeypatch):
    proc = _FakeCompletedProcess('{"not": "a list", truncated', returncode=0)
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    installed, error = sc.get_installed_versions()
    assert installed == {}
    assert error is not None


def test_get_installed_versions_success_has_no_error_and_is_normalized(monkeypatch):
    proc = _FakeCompletedProcess(json.dumps([{"name": "Lightning", "version": "2.6.2"}]), returncode=0)
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    installed, error = sc.get_installed_versions()
    assert error is None
    assert installed == {"lightning": "2.6.2"}


def test_build_findings_surfaces_pip_list_failure_as_a_finding(monkeypatch, tmp_path):
    """The failure must be a visible finding, not a silently empty
    installed-packages check -- this is the actual regression guard for the
    false-clean scenario described above."""
    monkeypatch.setattr(sc, "get_installed_versions", lambda **_: ({}, "Command timed out after 60 seconds"))
    monkeypatch.setattr(sc, "_build_pip_audit_findings", lambda *a, **k: [])
    monkeypatch.setattr(sc, "check_hf_token_scope", lambda **_: {"status": "not_set"})
    monkeypatch.setattr(sc, "check_runtime_engines", lambda: {})
    monkeypatch.setattr(sc, "check_nvidia_driver", lambda: {})
    monkeypatch.setattr(sc, "check_long_paths_enabled", lambda: None)
    monkeypatch.setattr(sc, "check_hf_cache", lambda: {"cache_gb": 0, "free_gb": 100, "cache_dir": str(tmp_path)})

    findings = sc.build_findings(str(tmp_path), outdated=[])

    ids = [f["id"] for f in findings]
    assert "installed_versions_unavailable" in ids
    failure_finding = next(f for f in findings if f["id"] == "installed_versions_unavailable")
    assert "Command timed out" in failure_finding["explanation"]


# --------------------------------------------------------------------------
# Package-name normalization: KNOWN_MALICIOUS_VERSIONS/FRAGILE_PACKAGES are
# written as plain lowercase, whitespace-free strings. `.lower()` alone
# (the old normalization) doesn't strip stray whitespace -- a name like
# "Lightning " from corrupted (or deliberately padded, evasion-shaped)
# package metadata would silently never match. _normalize_pkg_name() now
# strips first.
# --------------------------------------------------------------------------

def test_normalize_pkg_name_handles_case_and_whitespace_variants():
    assert sc._normalize_pkg_name("lightning") == "lightning"
    assert sc._normalize_pkg_name("Lightning") == "lightning"
    assert sc._normalize_pkg_name("LIGHTNING") == "lightning"
    assert sc._normalize_pkg_name(" lightning ") == "lightning"
    assert sc._normalize_pkg_name("Lightning\n") == "lightning"
    assert sc._normalize_pkg_name("\tlightning") == "lightning"
    assert sc._normalize_pkg_name(None) == ""


def test_get_installed_versions_strips_whitespace_padded_name(monkeypatch):
    """A trailing-space name is exactly the shape a corrupted or deliberately
    evasive package listing could take -- the malicious-version check below
    must still catch it."""
    proc = _FakeCompletedProcess(json.dumps([{"name": " Lightning\t", "version": "2.6.2"}]), returncode=0)
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    installed, error = sc.get_installed_versions()
    assert error is None
    assert installed.get("lightning") == "2.6.2"


def test_build_pip_audit_findings_risky_flag_matches_whitespace_padded_name(monkeypatch, tmp_path):
    """pip-audit's JSON "name" field feeds the FRAGILE_PACKAGES risky check --
    a case/whitespace variant of a tracked fragile package (e.g. " Torch")
    must still be recognized as risky, not silently treated as a normal
    (non-fragile) package. Only the auto-fix ("target found") branch of
    _build_pip_audit_findings actually threads `risky` into the finding --
    the other two branches hardcode risky=False because there's no auto-fix
    command in play to warn about -- so this needs a fix_versions/outdated
    combination that reaches that branch."""
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {
        "vulnerable_packages": [{
            "name": " Torch", "version": "2.12.0",
            "vulns": [{"id": "SOME-ID", "aliases": [], "fix_versions": ["2.13.0"]}],
        }],
    })
    (tmp_path / "torch").mkdir()
    outdated = [{"name": "torch", "latest_version": "2.13.0"}]

    findings = sc._build_pip_audit_findings(
        ["--path", str(tmp_path)], "FAKE_PYTHON.exe", "venv312", outdated)

    assert len(findings) == 1
    assert findings[0]["fix_type"] == "auto"
    assert findings[0]["risky"] is True


# --------------------------------------------------------------------------
# run_pip_outdated(): same false-clean shape as get_installed_versions()
# above -- a failure used to collapse to `[]`, indistinguishable from "fully
# up to date", and also fed _build_pip_audit_findings()'s "is the claimed
# fix version actually published on PyPI" check, which would then compare
# against the currently-installed (vulnerable) version and could wrongly
# report a real, published fix as "not published yet".
# --------------------------------------------------------------------------

def test_run_pip_outdated_timeout_reports_error_not_empty_clean(monkeypatch):
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: {"__error__": "timed out"})
    outdated, error = sc.run_pip_outdated(sc.VENV_PYTHON)
    assert outdated is None
    assert error == "timed out"


def test_run_pip_outdated_nonzero_exit_reports_error(monkeypatch):
    proc = _FakeCompletedProcess("[]", returncode=1, stderr="pip: broken\n")
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    outdated, error = sc.run_pip_outdated(sc.VENV_PYTHON)
    assert outdated is None
    assert "pip: broken" in error


def test_run_pip_outdated_success_returns_list_and_no_error(monkeypatch):
    proc = _FakeCompletedProcess(json.dumps([{"name": "foo", "latest_version": "2.0"}]), returncode=0)
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    outdated, error = sc.run_pip_outdated(sc.VENV_PYTHON)
    assert error is None
    assert outdated == [{"name": "foo", "latest_version": "2.0"}]


def test_build_outdated_section_degrades_gracefully_when_outdated_is_none():
    """outdated=None (the check failed) must not crash the section builder --
    it reports 0/[] here, with _outdated_check_failed_finding() (tested
    below) carrying the actual "we don't know" signal to the user."""
    section = sc._build_outdated_section(sc.VENV_PYTHON, None)
    assert section["outdated_count"] == 0
    assert section["outdated_sample"] == []
    assert section["outdated_fix_command"] is None


def test_outdated_check_failed_finding_is_tagged_and_explains_downstream_impact():
    finding = sc._outdated_check_failed_finding("venv312", "no network")
    assert finding["id"] == "outdated_check_failed:venv312"
    assert finding["venv"] == "venv312"
    assert "no network" in finding["explanation"]


# --------------------------------------------------------------------------
# pip-audit: non-zero exit WITH non-empty (malformed/truncated) stdout.
# Phase 1 fixed the empty-stdout case; this locks in that a truncated JSON
# fragment on stdout is caught by json.loads's own exception (never
# misparsed as a partial-but-valid "zero vulnerabilities" result) and a real
# subprocess timeout is a distinguishable error too, never coerced into a
# clean scan downstream.
# --------------------------------------------------------------------------

def test_run_pip_audit_truncated_json_on_nonzero_exit_is_reported_as_error(monkeypatch):
    class _Proc:
        stdout = '{"dependencies": [{"name": "foo", "version": "1.0", "vulns": [{"id": "PYSEC'
        stderr = ""
        returncode = 1

    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: _Proc())
    result = sc.run_pip_audit(["--local"])

    assert "error" in result
    assert "vulnerable_packages" not in result


def test_run_pip_audit_process_timeout_is_reported_as_error_not_clean(monkeypatch):
    """_run() catches subprocess.TimeoutExpired (raised by subprocess.run's
    own `timeout=` handling) and returns an {"__error__": ...} dict instead
    of a CompletedProcess -- run_pip_audit() must treat that as a failure,
    never coerce it into "0 vulnerable packages"."""
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: {"__error__": "Command timed out after 120 seconds"})
    result = sc.run_pip_audit(["--local"])

    assert "error" in result
    assert "vulnerable_packages" not in result
    assert "timed out" in result["error"]


# --------------------------------------------------------------------------
# check_nvidia_driver(): multi-GPU systems print one CSV line PER GPU.
# The old code ran .split(",", 1) on the whole (still multi-line) stdout
# blob, which garbled gpu_name into a mix of the first GPU's name and every
# subsequent line's driver_version+name. The MIN_DRIVER_FOR_CUDA13 check
# itself only ever read parts[0] (the driver version, correct on the first
# line regardless), so that specific check was never wrong -- only the
# cosmetic gpu_name field was corrupted. Fixed to read only the first line.
# --------------------------------------------------------------------------

def test_check_nvidia_driver_single_gpu_unaffected(monkeypatch):
    proc = _FakeCompletedProcess("580.65.06, NVIDIA GeForce RTX 5070 Ti\n", returncode=0)
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    result = sc.check_nvidia_driver()
    assert result == {"driver_version": "580.65.06", "gpu_name": "NVIDIA GeForce RTX 5070 Ti"}


def test_check_nvidia_driver_multi_gpu_does_not_garble_gpu_name(monkeypatch):
    stdout = "580.65.06, NVIDIA GeForce RTX 5070 Ti\n580.65.06, NVIDIA GeForce RTX 3060\n"
    proc = _FakeCompletedProcess(stdout, returncode=0)
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: proc)
    result = sc.check_nvidia_driver()

    assert result["driver_version"] == "580.65.06"
    assert result["gpu_name"] == "NVIDIA GeForce RTX 5070 Ti"
    assert "\n" not in result["gpu_name"]
    assert "3060" not in result["gpu_name"]
    assert result["gpu_count"] == 2


def test_check_nvidia_driver_multi_gpu_still_catches_old_driver():
    """Regression guard for the one check that actually matters here (the
    MIN_DRIVER_FOR_CUDA13 comparison in build_findings) -- confirm the
    driver_version this function returns for a multi-GPU box is still the
    correct, parseable first-line value."""
    import security_check as sc_module
    old_driver_stdout = "570.00.00, NVIDIA GeForce RTX 5070 Ti\n570.00.00, NVIDIA GeForce RTX 3060\n"

    class _Proc:
        stdout = old_driver_stdout
        returncode = 0

    orig_run = sc_module._run
    sc_module._run = lambda cmd, timeout: _Proc()
    try:
        result = sc_module.check_nvidia_driver()
    finally:
        sc_module._run = orig_run

    driver_v = sc_module._parse_version(result["driver_version"])
    assert driver_v is not None
    assert driver_v < sc_module.Version(sc_module.MIN_DRIVER_FOR_CUDA13)


# --------------------------------------------------------------------------
# Version-comparison: the auto-fix-version-verification logic in
# _build_pip_audit_findings() already goes through packaging.version.Version
# throughout (not naive string comparison) -- this locks that in, guarding
# against a future "simplification" that switches back to string sort/
# compare and reintroduces the exact bug the lightning/PYSEC-2026-3624
# false-fix-version fix was written to close.
# --------------------------------------------------------------------------

def test_claimed_fix_version_picks_correct_target_across_double_digit_minor(monkeypatch, tmp_path):
    """"2.6.9" vs "2.6.10": naive string comparison would rank "2.6.9" as
    greater (lexicographic '9' > '1'), picking the wrong (lower, still
    vulnerable) target. packaging.version.Version must be what decides it."""
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {
        "vulnerable_packages": [{
            "name": "somepkg", "version": "2.6.8",
            "vulns": [{"id": "SOME-ID", "aliases": [], "fix_versions": ["2.6.9", "2.6.10"]}],
        }],
    })
    (tmp_path / "somepkg").mkdir()
    outdated = [{"name": "somepkg", "latest_version": "2.6.10"}]

    findings = sc._build_pip_audit_findings(
        ["--path", str(tmp_path)], "FAKE_PYTHON.exe", "venv312", outdated)

    assert len(findings) == 1
    assert findings[0]["fix_command"][-1] == "somepkg>=2.6.10"



# ==========================================================================
# check_hf_cache() / the "large_hf_cache" finding (2026-08-30 session).
#
# check_hf_cache() prefers huggingface_hub.scan_cache_dir() (exact per-repo
# breakdown: repo_id/size/last-accessed) and falls back to a raw os.walk
# byte count (repos == []) if scan_cache_dir() raises for any reason. Both
# paths must never raise out of check_hf_cache() itself -- a corrupted cache
# index degrading to "just a total number" is fine; an unhandled exception
# taking down the whole security scan over an HF cache-cache-metadata quirk
# is not.
#
# huggingface_hub is genuinely importable in venv312 (verified: 1.27.0), so
# these tests patch huggingface_hub.scan_cache_dir directly (the function
# security_check.py calls via its own `import huggingface_hub` inside
# check_hf_cache()) rather than mocking sys.modules -- same "fake the I/O
# boundary" convention as the rest of this file.
# ==========================================================================

class _FakeRepoInfo:
    def __init__(self, repo_id, size_on_disk, last_accessed):
        self.repo_id = repo_id
        self.size_on_disk = size_on_disk
        self.last_accessed = last_accessed


class _FakeCacheInfo:
    def __init__(self, size_on_disk, repos):
        self.size_on_disk = size_on_disk
        self.repos = repos


_GIB = 1024 ** 3  # check_hf_cache() divides by 1024**3, not 1e9 -- GiB, not decimal GB


def _mock_scan_cache_dir(monkeypatch, cache_info=None, exc=None):
    import huggingface_hub

    def fake_scan_cache_dir():
        if exc is not None:
            raise exc
        return cache_info

    monkeypatch.setattr(huggingface_hub, "scan_cache_dir", fake_scan_cache_dir)


def test_check_hf_cache_uses_scan_cache_dir_and_converts_gib_correctly(monkeypatch):
    """size_on_disk is in raw bytes; check_hf_cache() must divide by 1024**3
    (GiB), not 1e9 (decimal GB) -- confirmed by reading the source
    (round(x / (1024 ** 3), ...)). A wrong divisor would silently understate
    the reported size by ~7% and, worse, could keep a genuinely-over-threshold
    cache from ever tripping the large_hf_cache finding."""
    repos = [
        _FakeRepoInfo("org/small-repo", 2 * _GIB, 1_700_000_000.0),
        _FakeRepoInfo("org/big-repo", 10 * _GIB, 1_800_000_000.0),
        _FakeRepoInfo("org/medium-repo", 5 * _GIB, 1_750_000_000.0),
    ]
    _mock_scan_cache_dir(monkeypatch, cache_info=_FakeCacheInfo(17 * _GIB, repos))

    result = sc.check_hf_cache()

    assert result["cache_gb"] == 17.0
    assert result["repos"][0]["repo_id"] == "org/big-repo"
    assert result["repos"][0]["size_gb"] == 10.0
    assert [r["repo_id"] for r in result["repos"]] == [
        "org/big-repo", "org/medium-repo", "org/small-repo",
    ]  # sorted descending by size


def test_check_hf_cache_repos_sorted_descending_even_when_input_order_differs(monkeypatch):
    repos = [
        _FakeRepoInfo("z-repo", 1 * _GIB, 1.0),
        _FakeRepoInfo("a-repo", 9 * _GIB, 2.0),
        _FakeRepoInfo("m-repo", 4 * _GIB, 3.0),
    ]
    _mock_scan_cache_dir(monkeypatch, cache_info=_FakeCacheInfo(14 * _GIB, repos))

    result = sc.check_hf_cache()
    sizes = [r["size_gb"] for r in result["repos"]]
    assert sizes == sorted(sizes, reverse=True)


def test_check_hf_cache_scan_cache_dir_failure_falls_back_without_raising(monkeypatch, tmp_path):
    """scan_cache_dir() raising (corrupted index, unreadable file, etc.) must
    not propagate -- check_hf_cache() falls back to the os.walk byte count
    with repos == []."""
    _mock_scan_cache_dir(monkeypatch, exc=RuntimeError("corrupted cache index"))
    # Point HF_HOME somewhere real but empty so the os.walk fallback has a
    # deterministic, tiny total instead of scanning the dev machine's actual
    # (possibly large) HF cache.
    monkeypatch.setenv("HF_HOME", str(tmp_path))

    result = sc.check_hf_cache()  # must not raise

    assert result["repos"] == []
    assert result["cache_gb"] == 0.0


def test_check_hf_cache_fallback_walks_real_bytes_on_disk(monkeypatch, tmp_path):
    """The os.walk fallback must still report a real, non-fake total -- not
    just silently zero everything out because scan_cache_dir() failed."""
    _mock_scan_cache_dir(monkeypatch, exc=RuntimeError("boom"))
    monkeypatch.setenv("HF_HOME", str(tmp_path))

    hub_dir = tmp_path / "hub"
    hub_dir.mkdir()
    # A sparse file (seek + single-byte write, no actual data written) large
    # enough that round(size / 1024**3, 1) is non-zero -- os.path.getsize()
    # still reports the full logical size regardless of how little is
    # physically allocated on disk, so this stays fast.
    blob_path = hub_dir / "some_blob"
    target_size = int(0.2 * _GIB)
    with open(blob_path, "wb") as f:
        f.seek(target_size - 1)
        f.write(b"\0")

    result = sc.check_hf_cache()

    assert result["repos"] == []
    assert result["cache_gb"] > 0


def test_check_hf_cache_import_failure_also_falls_back(monkeypatch, tmp_path):
    """huggingface_hub itself failing to import (not installed / broken
    install) is caught by the same except-Exception as a scan_cache_dir()
    runtime failure -- verify by making the import raise via sys.modules
    poisoning, following the fail-open contract documented on check_hf_cache()."""
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "huggingface_hub":
            raise ImportError("simulated: package not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setenv("HF_HOME", str(tmp_path))

    result = sc.check_hf_cache()  # must not raise

    assert result["repos"] == []
    assert result["cache_gb"] == 0.0


# --------------------------------------------------------------------------
# The "large_hf_cache" finding inside build_findings() -- exercised via
# build_findings() directly (not a smaller extracted helper: the finding is
# built inline in build_findings(), see security_check.py item 11) with the
# other checks monkeypatched to inert/empty results, isolating this one
# finding the same way test_build_findings_surfaces_pip_list_failure_as_a_
# finding() above already does.
# --------------------------------------------------------------------------

def _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path):
    monkeypatch.setattr(sc, "get_installed_versions", lambda **_: ({}, None))
    monkeypatch.setattr(sc, "_build_pip_audit_findings", lambda *a, **k: [])
    monkeypatch.setattr(sc, "check_hf_token_scope", lambda **_: {"status": "not_set"})
    monkeypatch.setattr(sc, "check_runtime_engines", lambda: {})
    monkeypatch.setattr(sc, "check_nvidia_driver", lambda: {})
    monkeypatch.setattr(sc, "check_long_paths_enabled", lambda: None)
    monkeypatch.setattr(sc, "check_hf_cache", lambda: cache_result)


def test_large_hf_cache_finding_absent_below_threshold(monkeypatch, tmp_path):
    cache_result = {
        "cache_gb": 14.9, "free_gb": 100.0, "cache_dir": str(tmp_path), "repos": [],
    }
    _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path)

    findings = sc.build_findings(str(tmp_path), outdated=[])

    assert "large_hf_cache" not in [f["id"] for f in findings]


def test_large_hf_cache_finding_absent_exactly_at_threshold(monkeypatch, tmp_path):
    """Locks in the comparison operator actually used in the source:
    `cache["cache_gb"] > LARGE_HF_CACHE_THRESHOLD_GB` is a strict `>`, so a
    cache reporting exactly 15.0 GB must NOT trip the finding."""
    assert sc.LARGE_HF_CACHE_THRESHOLD_GB == 15
    cache_result = {
        "cache_gb": 15.0, "free_gb": 100.0, "cache_dir": str(tmp_path), "repos": [],
    }
    _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path)

    findings = sc.build_findings(str(tmp_path), outdated=[])

    assert "large_hf_cache" not in [f["id"] for f in findings]


def test_large_hf_cache_finding_present_just_above_threshold(monkeypatch, tmp_path):
    cache_result = {
        "cache_gb": 15.01, "free_gb": 100.0, "cache_dir": str(tmp_path), "repos": [],
    }
    _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path)

    findings = sc.build_findings(str(tmp_path), outdated=[])

    assert "large_hf_cache" in [f["id"] for f in findings]


def test_large_hf_cache_finding_names_specific_repos_with_size_and_date(monkeypatch, tmp_path):
    """When a repo breakdown is available (the scan_cache_dir() path), the
    finding's message must name real repo IDs and sizes -- not just a bare
    total with nothing actionable to point at."""
    cache_result = {
        "cache_gb": 20.0, "free_gb": 100.0, "cache_dir": str(tmp_path),
        "repos": [
            {"repo_id": "pyannote/speaker-diarization-3.1", "size_gb": 12.0, "last_accessed": 1_700_000_000},
            {"repo_id": "openai/whisper-large-v2", "size_gb": 6.0, "last_accessed": 1_650_000_000},
            {"repo_id": "org/small-leftover", "size_gb": 2.0, "last_accessed": None},
        ],
    }
    _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path)

    findings = sc.build_findings(str(tmp_path), outdated=[])
    finding = next(f for f in findings if f["id"] == "large_hf_cache")

    assert "pyannote/speaker-diarization-3.1" in finding["explanation"]
    assert "12.0 GB" in finding["explanation"]
    assert "openai/whisper-large-v2" in finding["explanation"]
    assert "6.0 GB" in finding["explanation"]
    # Third repo has no last_accessed -- must still be formatted, not crash
    assert "org/small-leftover" in finding["explanation"]
    assert "20.0 GB" in finding["title"]
    assert "3" in finding["title"]  # repo count


def test_large_hf_cache_finding_only_lists_top_three_repos(monkeypatch, tmp_path):
    cache_result = {
        "cache_gb": 40.0, "free_gb": 100.0, "cache_dir": str(tmp_path),
        "repos": [
            {"repo_id": f"org/repo-{i}", "size_gb": float(10 - i), "last_accessed": 1_700_000_000}
            for i in range(5)
        ],
    }
    _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path)

    findings = sc.build_findings(str(tmp_path), outdated=[])
    finding = next(f for f in findings if f["id"] == "large_hf_cache")

    assert "org/repo-0" in finding["explanation"]
    assert "org/repo-1" in finding["explanation"]
    assert "org/repo-2" in finding["explanation"]
    assert "org/repo-3" not in finding["explanation"]
    assert "org/repo-4" not in finding["explanation"]
    # But the title's repo count must still reflect the true total, not just the top 3
    assert "5" in finding["title"]


def test_large_hf_cache_finding_falls_back_to_generic_message_when_repos_empty(monkeypatch, tmp_path):
    """Above threshold but repos == [] (the os.walk fallback path in
    check_hf_cache() triggered) -- the finding must still surface, with the
    older generic message, not crash trying to format an empty repo list."""
    cache_result = {
        "cache_gb": 25.0, "free_gb": 100.0, "cache_dir": str(tmp_path), "repos": [],
    }
    _isolate_build_findings_except_hf_cache(monkeypatch, cache_result, tmp_path)

    findings = sc.build_findings(str(tmp_path), outdated=[])
    finding = next(f for f in findings if f["id"] == "large_hf_cache")

    assert "25.0 GB" in finding["title"]
    assert "accumulated" in finding["explanation"]  # the generic fallback wording
    assert "repo(s)" not in finding["title"]  # the per-repo-count phrasing must not appear


def test_unparseable_installed_version_does_not_crash_and_stays_manual(monkeypatch, tmp_path):
    """An installed version pip-audit can't parse as PEP 440 (e.g. a local/
    editable install with a non-standard version string) must not crash the
    fix-version check -- it degrades to "no auto-fix offered", never a false
    "fix not published" silently masking a package that IS fixable."""
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {
        "vulnerable_packages": [{
            "name": "somepkg", "version": "not-a-real-version",
            "vulns": [{"id": "SOME-ID", "aliases": [], "fix_versions": ["2.0.0"]}],
        }],
    })
    (tmp_path / "somepkg").mkdir()

    findings = sc._build_pip_audit_findings(
        ["--path", str(tmp_path)], "FAKE_PYTHON.exe", "venv312", outdated=None)

    assert len(findings) == 1
    assert findings[0]["fix_type"] == "manual"


# --------------------------------------------------------------------------
# check_pinned_versions() / _load_pinned_baseline() / generate_pinned_baseline()
#
# Backlog item 1 (HANDOFF.md): catches an accidental version rollback (or
# unplanned upgrade) of a FRAGILE_PACKAGES entry against a hand-generated
# known-good snapshot (PINNED_BASELINE_PATH). All tests here monkeypatch
# sc.PINNED_BASELINE_PATH to a tmp_path file so they never touch the real
# pinned-packages.lock.json this project's tech-lead generated for this
# machine's actual environment.
# --------------------------------------------------------------------------

def _write_baseline(tmp_path, venv312=None, venv_gui=None):
    path = tmp_path / "pinned-packages.lock.json"
    path.write_text(json.dumps({
        "generated_utc": "2026-08-30T00:00:00+00:00",
        "note": "fake baseline for tests",
        "venvs": {"venv312": venv312 or {}, "venv_gui": venv_gui or {}},
    }), encoding="utf-8")
    return path


def test_check_pinned_versions_no_drift_no_finding(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"torch": "2.13.0+cu130", "ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions(
        {"torch": "2.13.0+cu130", "ctranslate2": "4.8.1"}, None, "venv312")

    assert findings == []


def test_check_pinned_versions_upgrade_drift_is_critical_with_exact_fix_command(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"ctranslate2": "4.9.0"}, None, "venv312")

    assert len(findings) == 1
    f = findings[0]
    assert f["severity"] == "critical"
    assert f["id"] == "pinned_drift:venv312:ctranslate2"
    assert "4.8.1" in f["title"] and "4.9.0" in f["title"]
    assert f["fix_type"] == "auto"
    assert f["fix_command"] == [sc.VENV_PYTHON, "-m", "pip", "install", "ctranslate2==4.8.1", "--force-reinstall"]
    assert f["venv"] == "venv312"


def test_check_pinned_versions_downgrade_drift_is_flagged_same_as_upgrade(monkeypatch, tmp_path):
    """Direction doesn't matter -- both an upgrade and a downgrade away from
    the pinned baseline are equally a drift."""
    _write_baseline(tmp_path, venv312={"ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"ctranslate2": "4.7.0"}, None, "venv312")

    assert len(findings) == 1
    assert findings[0]["severity"] == "critical"
    assert findings[0]["fix_command"] == [sc.VENV_PYTHON, "-m", "pip", "install", "ctranslate2==4.8.1", "--force-reinstall"]


def test_check_pinned_versions_torch_drift_is_manual_with_no_pip_install_command(monkeypatch, tmp_path):
    """torch/torchaudio's +cu130 build isn't on the default PyPI index --
    an auto `pip install torch==X` could silently resolve to a CPU-only
    build, so these two must never get an auto fix_command."""
    _write_baseline(tmp_path, venv312={"torch": "2.13.0+cu130"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"torch": "2.12.0+cu128"}, None, "venv312")

    assert len(findings) == 1
    f = findings[0]
    assert f["severity"] == "critical"
    assert f["fix_type"] == "manual"
    assert f["fix_command"] is None
    assert f["manual_url"] == "https://pytorch.org/get-started/locally/"


def test_check_pinned_versions_torchaudio_drift_is_also_manual(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"torchaudio": "2.11.0+cu130"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"torchaudio": "2.12.0+cu130"}, None, "venv312")

    assert len(findings) == 1
    assert findings[0]["fix_type"] == "manual"
    assert findings[0]["fix_command"] is None


def test_check_pinned_versions_missing_installed_package_is_critical(monkeypatch, tmp_path):
    """A pinned package that's no longer installed at all (e.g. uninstalled
    by accident, or a broken reinstall that left it absent) must be flagged
    just as loudly as a version drift -- not silently skipped because
    `installed.get(name)` returns None instead of a mismatched string."""
    _write_baseline(tmp_path, venv312={"ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({}, None, "venv312")

    assert len(findings) == 1
    f = findings[0]
    assert f["severity"] == "critical"
    assert "no longer installed" in f["title"]
    assert f["fix_type"] == "auto"
    assert f["fix_command"] == [sc.VENV_PYTHON, "-m", "pip", "install", "ctranslate2==4.8.1", "--force-reinstall"]


def test_check_pinned_versions_fix_python_matches_the_venv_being_checked(monkeypatch, tmp_path):
    """venv_gui's auto-fix command (were it ever to gain a pinned package)
    must reinstall into venv_gui, not venv312 -- a hardcoded VENV_PYTHON here
    would silently patch the wrong environment's package."""
    _write_baseline(tmp_path, venv_gui={"somepkg": "1.0.0"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"somepkg": "2.0.0"}, None, "venv_gui")

    assert len(findings) == 1
    assert findings[0]["fix_command"][0] == sc.VENV_GUI_PYTHON
    assert findings[0]["fix_command"][0] != sc.VENV_PYTHON


def test_check_pinned_versions_multiple_pinned_packages_only_flags_the_drifted_one(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"torch": "2.13.0+cu130", "ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions(
        {"torch": "2.13.0+cu130", "ctranslate2": "4.9.0"}, None, "venv312")

    assert len(findings) == 1
    assert findings[0]["id"] == "pinned_drift:venv312:ctranslate2"


def test_check_pinned_versions_valid_json_missing_venvs_key_surfaces_info_finding(monkeypatch, tmp_path):
    """A baseline file that parses as valid JSON but is missing/malformed the
    expected "venvs" structure (e.g. a hand-edit gone wrong that isn't
    outright invalid JSON) must be routed through the same "baseline
    unreadable" info-finding path already used for a missing file and
    corrupt JSON -- not silently fall through to "nothing pinned for this
    venv" (zero findings), which gave the user no signal their baseline was
    structurally broken. Fixed by local-ai-app-tech-lead 2026-08-30; this
    test used to pin the old silent-empty behavior (see git history / the
    original QA report)."""
    path = tmp_path / "pinned-packages.lock.json"
    path.write_text(json.dumps({"generated_utc": "x", "note": "y"}), encoding="utf-8")  # no "venvs" key at all
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(path))

    findings = sc.check_pinned_versions({"torch": "1.0.0"}, None, "venv312")

    assert len(findings) == 1
    assert findings[0]["severity"] == "info"
    assert findings[0]["id"] == "pinned_baseline_unreadable:venv312"
    # Fail-open, not a fabricated violation: no "critical" drift finding must
    # ever be synthesized just because the baseline's structure is broken.
    assert all(f["severity"] != "critical" for f in findings)


def test_check_pinned_versions_venv_gui_zero_pinned_is_a_silent_noop(monkeypatch, tmp_path):
    """Matches the real observed state: venv_gui (PySide6 stack, no CUDA
    dependency) has an empty pinned dict in the baseline -- this must not
    error and must not fabricate a finding just because the dict is empty."""
    _write_baseline(tmp_path, venv312={"torch": "2.13.0+cu130"}, venv_gui={})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"somepkg": "9.9.9"}, None, "venv_gui")

    assert findings == []


# --- fail-open paths -------------------------------------------------------

def test_check_pinned_versions_baseline_file_missing_fails_open(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "does-not-exist.json"))

    findings = sc.check_pinned_versions({"torch": "1.0.0"}, None, "venv312")

    assert len(findings) == 1
    assert findings[0]["severity"] == "info"
    assert findings[0]["id"] == "pinned_baseline_missing:venv312"


def test_check_pinned_versions_baseline_corrupted_json_fails_open(monkeypatch, tmp_path):
    path = tmp_path / "pinned-packages.lock.json"
    path.write_text("{not valid json,,,", encoding="utf-8")
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(path))

    findings = sc.check_pinned_versions({"torch": "1.0.0"}, None, "venv312")

    assert len(findings) == 1
    assert findings[0]["severity"] == "info"
    assert findings[0]["id"] == "pinned_baseline_unreadable:venv312"
    # Fail-open, not a fabricated violation: no "critical" drift finding must
    # ever be synthesized just because the baseline couldn't be parsed.
    assert all(f["severity"] != "critical" for f in findings)


def test_check_pinned_versions_pip_list_failure_fails_open(monkeypatch, tmp_path):
    """A failed `pip list` upstream (installed_error set) must produce a
    single info finding, never a fabricated drift/missing-package critical
    finding built on an empty/untrustworthy `installed` dict."""
    _write_baseline(tmp_path, venv312={"torch": "2.13.0+cu130", "ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({}, "pip list timed out", "venv312")

    assert len(findings) == 1
    assert findings[0]["severity"] == "info"
    assert findings[0]["id"] == "pinned_check_failed:venv312"
    assert "pip list timed out" in findings[0]["explanation"]


def test_check_pinned_versions_never_raises_on_any_fail_open_path(monkeypatch, tmp_path):
    """A defense-in-depth smoke test: none of the three fail-open triggers
    (missing file, corrupt JSON, pip-list error) may ever propagate an
    exception out of check_pinned_versions() -- this function runs on every
    security-check invocation and must never be the reason the whole scan
    crashes."""
    # missing file
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "missing.json"))
    sc.check_pinned_versions({}, None, "venv312")

    # corrupt file
    bad = tmp_path / "bad.json"
    bad.write_text("not json at all", encoding="utf-8")
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(bad))
    sc.check_pinned_versions({}, None, "venv312")

    # pip-list failure
    good = _write_baseline(tmp_path, venv312={"torch": "1.0.0"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(good))
    sc.check_pinned_versions({}, "boom", "venv312")


def test_build_findings_pinned_check_failure_does_not_crash_build_findings(monkeypatch, tmp_path):
    """Integration-level guard: build_findings() (venv312) must survive a
    corrupted baseline file without raising or losing the rest of its
    findings."""
    bad = tmp_path / "bad.json"
    bad.write_text("{{{not json", encoding="utf-8")
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(bad))
    monkeypatch.setattr(sc, "get_installed_versions", lambda **_: ({}, None))
    monkeypatch.setattr(sc, "_build_pip_audit_findings", lambda *a, **k: [])
    monkeypatch.setattr(sc, "check_hf_token_scope", lambda **_: {"status": "not_set"})
    monkeypatch.setattr(sc, "check_runtime_engines", lambda: {})
    monkeypatch.setattr(sc, "check_nvidia_driver", lambda: {})
    monkeypatch.setattr(sc, "check_long_paths_enabled", lambda: None)
    monkeypatch.setattr(sc, "check_hf_cache", lambda: {"cache_gb": 0, "free_gb": 100, "cache_dir": str(tmp_path), "repos": []})

    findings = sc.build_findings(str(tmp_path), outdated=[])

    ids = [f["id"] for f in findings]
    assert "pinned_baseline_unreadable:venv312" in ids
    assert "currency_reminder" in ids  # proves the rest of build_findings() still ran to completion


# --------------------------------------------------------------------------
# generate_pinned_baseline()
# --------------------------------------------------------------------------

def test_generate_pinned_baseline_writes_exact_intersection_of_fragile_and_installed(monkeypatch, tmp_path):
    """Only FRAGILE_PACKAGES entries that are ACTUALLY installed get written --
    a fragile package that isn't installed in a given venv must be excluded
    entirely, not written as null/an error placeholder."""
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))
    monkeypatch.setattr(sc, "FRAGILE_PACKAGES", {"torch", "ctranslate2", "lightning"})

    def fake_get_installed(venv_python, **_):
        if venv_python == sc.VENV_PYTHON:
            # "lightning" deliberately NOT installed here -- must be excluded.
            return {"torch": "2.13.0+cu130", "ctranslate2": "4.8.1", "unrelated-pkg": "1.0"}, None
        return {"torch": "1.0.0"}, None  # venv_gui: partial overlap too

    monkeypatch.setattr(sc, "get_installed_versions", fake_get_installed)

    baseline, error = sc.generate_pinned_baseline()

    assert error is None
    assert baseline["venvs"]["venv312"] == {"torch": "2.13.0+cu130", "ctranslate2": "4.8.1"}
    assert "lightning" not in baseline["venvs"]["venv312"]
    assert "unrelated-pkg" not in baseline["venvs"]["venv312"]
    assert baseline["venvs"]["venv_gui"] == {"torch": "1.0.0"}

    # And it was actually written to PINNED_BASELINE_PATH, not just returned.
    on_disk = json.loads((tmp_path / "pinned-packages.lock.json").read_text(encoding="utf-8"))
    assert on_disk["venvs"] == baseline["venvs"]


def test_generate_pinned_baseline_venv_gui_currently_has_zero_pinned_packages(monkeypatch, tmp_path):
    """Matches the real observed state (2026-08-30): venv_gui (PySide6 +
    Fluent-Widgets) has no overlap with FRAGILE_PACKAGES at all."""
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    def fake_get_installed(venv_python, **_):
        if venv_python == sc.VENV_PYTHON:
            return {"torch": "2.13.0+cu130"}, None
        return {"pyside6": "6.9.0", "pyside6-fluent-widgets": "1.8.0"}, None

    monkeypatch.setattr(sc, "get_installed_versions", fake_get_installed)

    baseline, error = sc.generate_pinned_baseline()

    assert error is None
    assert baseline["venvs"]["venv_gui"] == {}


def test_generate_pinned_baseline_venv312_list_failure_writes_nothing(monkeypatch, tmp_path):
    baseline_path = tmp_path / "pinned-packages.lock.json"
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(baseline_path))
    monkeypatch.setattr(sc, "get_installed_versions",
                         lambda venv_python, **_: ({}, "pip list crashed"))

    baseline, error = sc.generate_pinned_baseline()

    assert baseline is None
    assert "pip list crashed" in error
    assert not baseline_path.exists()


def test_generate_pinned_baseline_venv_gui_list_failure_writes_nothing(monkeypatch, tmp_path):
    """venv_gui's own pip-list failure must also abort the write -- a
    partial baseline (venv312 captured, venv_gui silently empty because its
    real list failed) would be indistinguishable from "venv_gui genuinely has
    zero pinned packages", corrupting future drift checks for venv_gui."""
    baseline_path = tmp_path / "pinned-packages.lock.json"
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(baseline_path))

    def fake_get_installed(venv_python, **_):
        if venv_python == sc.VENV_PYTHON:
            return {"torch": "2.13.0+cu130"}, None
        return {}, "venv_gui pip list crashed"

    monkeypatch.setattr(sc, "get_installed_versions", fake_get_installed)

    baseline, error = sc.generate_pinned_baseline()

    assert baseline is None
    assert "venv_gui pip list crashed" in error
    assert not baseline_path.exists()


def test_generate_pinned_baseline_write_failure_is_reported(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "no-such-dir" / "pinned-packages.lock.json"))
    monkeypatch.setattr(sc, "get_installed_versions", lambda venv_python, **_: ({"torch": "2.13.0+cu130"}, None))

    baseline, error = sc.generate_pinned_baseline()

    assert baseline is None
    assert error is not None


# --------------------------------------------------------------------------
# get_installed_versions(venv_python) -- generalized signature
# --------------------------------------------------------------------------

def test_get_installed_versions_uses_the_given_venv_python(monkeypatch):
    """Regression guard for the venv_python parameter actually being threaded
    through to the subprocess call -- a hardcoded VENV_PYTHON here would
    silently make venv_gui's pinned-baseline generation/check query venv312's
    packages instead."""
    captured = {}

    def fake_run(cmd, timeout):
        captured["cmd"] = cmd
        return _FakeCompletedProcess(json.dumps([{"name": "pyside6", "version": "6.9.0"}]))

    monkeypatch.setattr(sc, "_run", fake_run)
    installed, error = sc.get_installed_versions(sc.VENV_GUI_PYTHON)

    assert captured["cmd"][0] == sc.VENV_GUI_PYTHON
    assert error is None
    assert installed == {"pyside6": "6.9.0"}


def test_get_installed_versions_default_still_uses_venv312(monkeypatch):
    """The generalization must not change the default (no-arg) behavior that
    every pre-existing caller in this file relies on."""
    captured = {}

    def fake_run(cmd, timeout):
        captured["cmd"] = cmd
        return _FakeCompletedProcess("[]")

    monkeypatch.setattr(sc, "_run", fake_run)
    sc.get_installed_versions()

    assert captured["cmd"][0] == sc.VENV_PYTHON


def test_get_installed_versions_venv312_and_venv_gui_are_queried_independently(monkeypatch):
    """The actual regression this parameterization exists to prevent: two
    calls with different venv_python values must hit two different
    interpreters, not both accidentally resolve to the same subprocess
    target through a stale module-level default."""
    calls = []

    def fake_run(cmd, timeout):
        calls.append(cmd[0])
        if cmd[0] == sc.VENV_PYTHON:
            return _FakeCompletedProcess(json.dumps([{"name": "torch", "version": "2.13.0+cu130"}]))
        return _FakeCompletedProcess(json.dumps([{"name": "pyside6", "version": "6.9.0"}]))

    monkeypatch.setattr(sc, "_run", fake_run)
    installed_312, _ = sc.get_installed_versions(sc.VENV_PYTHON)
    installed_gui, _ = sc.get_installed_versions(sc.VENV_GUI_PYTHON)

    assert calls == [sc.VENV_PYTHON, sc.VENV_GUI_PYTHON]
    assert installed_312 == {"torch": "2.13.0+cu130"}
    assert installed_gui == {"pyside6": "6.9.0"}
    assert installed_312 != installed_gui


# --------------------------------------------------------------------------
# main() --update-pinned-baseline CLI wiring
# --------------------------------------------------------------------------

def test_main_update_pinned_baseline_flag_calls_generator_and_prints_counts(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["security_check.py", "--update-pinned-baseline"])
    monkeypatch.setattr(sc, "generate_pinned_baseline", lambda **_: (
        {"venvs": {"venv312": {"torch": "2.13.0+cu130"}, "venv_gui": {}}}, None))

    sc.main()

    out = capsys.readouterr().out
    assert "venv312: 1 package(s)" in out
    assert "venv_gui: 0 package(s)" in out


def test_main_update_pinned_baseline_flag_failure_exits_nonzero(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["security_check.py", "--update-pinned-baseline"])
    monkeypatch.setattr(sc, "generate_pinned_baseline", lambda **_: (None, "pip list crashed"))

    with pytest.raises(SystemExit) as exc_info:
        sc.main()

    assert exc_info.value.code == 1
    assert "pip list crashed" in capsys.readouterr().err


# --------------------------------------------------------------------------
# `av` pin (2026-09-20, SECURITY-TRUST-BOUNDARY.md §12, user decision (b)).
#
# av is pinned because its wheel bundles FFmpeg (not for GPU reasons), and it
# reuses the existing FRAGILE_PACKAGES / pinned-packages.lock.json drift
# machinery. These tests pin that it is actually wired in and that the
# messages don't claim a GPU break for it.
# --------------------------------------------------------------------------

def _normalized(names):
    return {sc._normalize_pkg_name(n) for n in names}


def test_av_is_registered_as_fragile_with_a_non_gpu_reason():
    assert "av" in sc.FRAGILE_PACKAGES
    reason = sc.PIN_REASONS["av"]
    assert "FFmpeg" in reason
    assert "GPU" not in reason and "CUDA" not in reason


def test_real_lock_file_pins_av_and_contains_only_registered_packages():
    """Reads the project's real pinned-packages.lock.json (read-only, no
    comparison against what is installed -- that is machine state). Guards
    against `av` being dropped from the registry or the baseline, or a lock
    entry that FRAGILE_PACKAGES doesn't know about (which would make
    generate_pinned_baseline() silently drop it on the next regeneration)."""
    with open(sc.PINNED_BASELINE_PATH, encoding="utf-8") as f:
        lock = json.load(f)

    venv312 = lock["venvs"]["venv312"]
    assert "av" in venv312
    assert venv312["av"].count(".") >= 1, "av must be pinned to an exact version, not a range"
    fragile = _normalized(sc.FRAGILE_PACKAGES)
    for venv, pins in lock["venvs"].items():
        unknown = [n for n in pins if sc._normalize_pkg_name(n) not in fragile]
        assert not unknown, f"{venv} lock entries not in FRAGILE_PACKAGES: {unknown}"
    assert "FFmpeg" in lock["note"], "the lock's note must record why av is pinned"


def test_av_drift_is_a_critical_auto_finding_with_ffmpeg_wording(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"av": "18.1.0"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"av": "19.0.0"}, None, "venv312")

    assert len(findings) == 1
    f = findings[0]
    assert f["id"] == "pinned_drift:venv312:av"
    assert f["severity"] == "critical"
    assert f["fix_type"] == "auto"
    assert f["fix_command"] == [sc.VENV_PYTHON, "-m", "pip", "install", "av==18.1.0", "--force-reinstall"]
    assert f["risky"] is True
    assert "FFmpeg" in f["explanation"]
    assert "GPU" not in f["explanation"], "av is not pinned for GPU reasons"
    assert "--update-pinned-baseline" in f["explanation"]


def test_av_missing_from_installed_is_reported_with_ffmpeg_wording(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"av": "18.1.0"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({}, None, "venv312")

    assert [f["id"] for f in findings] == ["pinned_drift:venv312:av"]
    assert "FFmpeg" in findings[0]["explanation"]
    assert "GPU" not in findings[0]["explanation"]


def test_gpu_pinned_package_wording_is_unchanged_by_the_av_reason(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv312={"ctranslate2": "4.8.1"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions({"ctranslate2": "4.9.0"}, None, "venv312")

    assert "GPU/CUDA compatibility" in findings[0]["explanation"]
    assert "FFmpeg" not in findings[0]["explanation"]


def test_generate_pinned_baseline_includes_av_with_the_real_registry(monkeypatch, tmp_path):
    """Uses the REAL FRAGILE_PACKAGES (not a monkeypatched set): `av` must land
    in the regenerated baseline, and the note must carry the reason."""
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    def fake_get_installed(venv_python, **_):
        if venv_python == sc.VENV_PYTHON:
            return {"av": "18.1.0", "torch": "2.13.0+cu130", "unrelated-pkg": "1.0"}, None
        return {}, None

    monkeypatch.setattr(sc, "get_installed_versions", fake_get_installed)

    baseline, error = sc.generate_pinned_baseline()

    assert error is None
    assert baseline["venvs"]["venv312"] == {"av": "18.1.0", "torch": "2.13.0+cu130"}
    assert "av" in baseline["note"] and "FFmpeg" in baseline["note"]


def test_build_outdated_fix_keeps_av_out_of_the_bulk_update():
    outdated = [{"name": "av"}, {"name": "somepkg"}]

    fix_command, fragile = sc.build_outdated_fix("FAKE_PYTHON.exe", outdated)

    assert fragile == ["av"]
    assert fix_command == ["FAKE_PYTHON.exe", "-m", "pip", "install", "--upgrade", "somepkg"]


# --------------------------------------------------------------------------
# CUDA 13 cuBLAS wheels in venv_gui (2026-11-12): nvidia-cublas supplies the
# cublas64_13/cublasLt64_13 DLLs the llama-cpp-python CUDA build loads
# (summarize.ensure_llama_runtime), nvidia-cuda-nvrtc is its dependency, kept
# on the same CUDA 13.2 line. Neither may be bulk-upgraded.
# --------------------------------------------------------------------------

CUBLAS13_PACKAGES = ("nvidia-cublas", "nvidia-cuda-nvrtc")


@pytest.mark.parametrize("name", CUBLAS13_PACKAGES)
def test_cuda13_cublas_wheels_are_fragile_with_a_summary_reason(name):
    assert name in sc.FRAGILE_PACKAGES
    reason = sc.PIN_REASONS[name]
    assert "summar" in reason and "CUDA 13" in reason


def test_build_outdated_fix_keeps_cuda13_cublas_wheels_out_of_the_bulk_update():
    outdated = [{"name": "nvidia-cublas"}, {"name": "Nvidia-CUDA-NVRTC"}, {"name": "somepkg"}]

    fix_command, fragile = sc.build_outdated_fix("FAKE_PYTHON.exe", outdated)

    assert fragile == ["nvidia-cublas", "Nvidia-CUDA-NVRTC"]
    assert fix_command == ["FAKE_PYTHON.exe", "-m", "pip", "install", "--upgrade", "somepkg"]


def test_cuda13_cublas_drift_in_venv_gui_is_reported_with_the_summary_reason(monkeypatch, tmp_path):
    _write_baseline(tmp_path, venv_gui={"nvidia-cublas": "13.2.2.2", "llama_cpp_python": "0.3.35"})
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    findings = sc.check_pinned_versions(
        {"nvidia-cublas": "13.10.0.20", "llama_cpp_python": "0.3.35"}, None, "venv_gui")

    assert [f["id"] for f in findings] == ["pinned_drift:venv_gui:nvidia-cublas"]
    f = findings[0]
    assert f["fix_command"] == [sc.VENV_GUI_PYTHON, "-m", "pip", "install", "nvidia-cublas==13.2.2.2",
                                "--force-reinstall"]
    assert "summar" in f["explanation"]


def test_generate_pinned_baseline_records_the_cuda13_cublas_wheels_for_venv_gui(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "pinned-packages.lock.json"))

    def fake_get_installed(venv_python, **_):
        if venv_python == sc.VENV_GUI_PYTHON:
            return {"llama_cpp_python": "0.3.35", "nvidia-cublas": "13.2.2.2",
                    "nvidia-cuda-nvrtc": "13.2.86", "PySide6": "6.0"}, None
        return {}, None

    monkeypatch.setattr(sc, "get_installed_versions", fake_get_installed)

    baseline, error = sc.generate_pinned_baseline()

    assert error is None
    assert baseline["venvs"]["venv_gui"] == {
        "llama_cpp_python": "0.3.35", "nvidia-cublas": "13.2.2.2", "nvidia-cuda-nvrtc": "13.2.86"}


def test_pip_audit_finding_for_av_warns_about_ffmpeg_not_gpu(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "run_pip_audit", lambda scan_args: {
        "vulnerable_packages": [{
            "name": "av", "version": "18.1.0",
            "vulns": [{"id": "SOME-ID", "aliases": [], "fix_versions": ["19.0.0"]}],
        }],
    })
    monkeypatch.setattr(sc, "fetch_osv_vuln_severity", lambda *a, **k: None)
    (tmp_path / "av").mkdir()
    outdated = [{"name": "av", "latest_version": "19.0.0"}]

    findings = sc._build_pip_audit_findings(["--path", str(tmp_path)], "FAKE_PYTHON.exe", "venv312", outdated)

    assert len(findings) == 1
    assert findings[0]["risky"] is True
    assert "FFmpeg" in findings[0]["explanation"]
    assert "GPU" not in findings[0]["explanation"]


# --------------------------------------------------------------------------
# FFmpeg CVE lookup via NVD (build_ffmpeg_cve_findings() and friends,
# 2026-09-20). Network contract under test: one version-only request, short
# timeout, never raises, never a clean-looking result on failure. All HTTP is
# mocked -- no live NVD calls in this suite.
# --------------------------------------------------------------------------

class _FakeNvdResponse:
    """Context-manager response whose read() accepts the size cap the real
    code passes (the shared _FakeHTTPResponse.read() takes no argument)."""

    def __init__(self, body):
        self._body = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.read_sizes = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self, size=-1):
        self.read_sizes.append(size)
        return self._body if size < 0 else self._body[:size]


def _nvd_cve(cve_id, scores=(), published="2026-08-01T10:00:00.000"):
    metrics = {}
    for key, score in scores:
        metrics.setdefault(key, []).append({"cvssData": {"baseScore": score}})
    return {"cve": {"id": cve_id, "published": published, "metrics": metrics}}


def _nvd_payload(*cves, total=None, timestamp="2026-09-20T17:21:01.965"):
    return {
        "resultsPerPage": len(cves), "startIndex": 0,
        "totalResults": len(cves) if total is None else total,
        "timestamp": timestamp, "vulnerabilities": list(cves),
    }


class _NvdSpy:
    """Replaces urllib.request.urlopen; records every call so tests can assert
    what (if anything) was sent."""

    def __init__(self, monkeypatch, response=None, exc=None):
        self.calls = []
        self.response = response
        self.exc = exc
        monkeypatch.setattr(sc.urllib.request, "urlopen", self)

    def __call__(self, req, timeout=None):
        self.calls.append({"url": req.full_url, "timeout": timeout, "headers": dict(req.header_items())})
        if self.exc is not None:
            raise self.exc
        return self.response


@pytest.mark.parametrize("raw, expected", [
    ("8.1.2", "8.1.2"), ("8.1", "8.1"), ("7.1.1.2", "7.1.1.2"),
    (" 8.1.2 ", "8.1.2"), ("8.1.2\n", "8.1.2"), ("n8.1.2", "8.1.2"), ("v8.0", "8.0"),
])
def test_ffmpeg_cpe_version_accepts_plain_release_versions(raw, expected):
    assert sc._ffmpeg_cpe_version(raw) == expected


@pytest.mark.parametrize("raw", [
    None, "", "   ", 8, "8", "N-12345-gabcdef0", "8.1.2-full_build", "git-2026-09-01",
    "8.1.2&x=1", "../8.1.2", "8.1.2:*", "8.1.2 ; rm",
])
def test_ffmpeg_cpe_version_rejects_anything_else(raw):
    assert sc._ffmpeg_cpe_version(raw) is None


def test_nvd_request_carries_only_the_cpe_and_uses_a_short_timeout(monkeypatch):
    spy = _NvdSpy(monkeypatch, response=_FakeNvdResponse(_nvd_payload()))

    result, error = sc.fetch_ffmpeg_cves_from_nvd("8.1.2")

    assert error is None and result["cves"] == []
    assert len(spy.calls) == 1
    call = spy.calls[0]
    assert call["url"] == (
        "https://services.nvd.nist.gov/rest/json/cves/2.0"
        "?cpeName=cpe:2.3:a:ffmpeg:ffmpeg:8.1.2:*:*:*:*:*:*:*"
    )
    assert call["timeout"] == sc.NVD_TIMEOUT_SECONDS <= 15
    # No credentials or identifying headers of ours.
    assert not any(h.lower() in ("authorization", "apikey", "cookie") for h in call["headers"])


def test_nvd_response_read_is_size_capped(monkeypatch):
    resp = _FakeNvdResponse(_nvd_payload())
    _NvdSpy(monkeypatch, response=resp)

    sc.fetch_ffmpeg_cves_from_nvd("8.1.2")

    assert resp.read_sizes == [sc._NVD_MAX_RESPONSE_BYTES]


def test_nvd_parses_and_orders_cves_worst_score_first(monkeypatch):
    payload = _nvd_payload(
        _nvd_cve("CVE-2026-0002", [("cvssMetricV31", 5.5)]),
        _nvd_cve("CVE-2026-0003"),  # awaiting analysis: no score
        _nvd_cve("CVE-2026-0001", [("cvssMetricV31", 6.5), ("cvssMetricV40", 8.7), ("cvssMetricV2", 4.0)]),
        _nvd_cve("CVE-2026-0004", [("cvssMetricV31", 5.5)]),
    )
    _NvdSpy(monkeypatch, response=_FakeNvdResponse(payload))

    result, error = sc.fetch_ffmpeg_cves_from_nvd("8.1.2")

    assert error is None
    assert [c["id"] for c in result["cves"]] == ["CVE-2026-0001", "CVE-2026-0002", "CVE-2026-0004", "CVE-2026-0003"]
    assert result["cves"][0]["score"] == 8.7, "highest published score across CVSS versions"
    assert result["cves"][-1]["score"] is None
    assert result["cves"][0]["published"] == "2026-08-01"
    assert result["total"] == 4
    assert result["as_of"] == "2026-09-20T17:21:01.965"


def test_nvd_total_results_larger_than_page_is_reported(monkeypatch):
    _NvdSpy(monkeypatch, response=_FakeNvdResponse(_nvd_payload(_nvd_cve("CVE-2026-1"), total=7)))

    result, _ = sc.fetch_ffmpeg_cves_from_nvd("8.1.2")

    assert result["total"] == 7 and len(result["cves"]) == 1


@pytest.mark.parametrize("exc", [
    urllib.error.URLError("no route to host"),
    urllib.error.HTTPError("https://x", 403, "Forbidden", {}, None),
    urllib.error.HTTPError("https://x", 429, "Too Many Requests", {}, None),
    TimeoutError("timed out"),
    ConnectionResetError("reset"),
    OSError("network is unreachable"),
])
def test_nvd_network_failures_return_an_error_and_never_raise(monkeypatch, exc):
    _NvdSpy(monkeypatch, exc=exc)

    result, error = sc.fetch_ffmpeg_cves_from_nvd("8.1.2")

    assert result is None
    assert error


@pytest.mark.parametrize("body", [
    b"", b"not json", b"[]", b'{"vulnerabilities": null}', b'{"nothing": 1}',
    b'{"vulnerabilities": [{"cve": {}}]}', b'{"vulnerabilities": [{}]}',
    b"\xff\xfe\x00garbage",
])
def test_nvd_malformed_bodies_return_an_error_and_never_raise(monkeypatch, body):
    _NvdSpy(monkeypatch, response=_FakeNvdResponse(body))

    result, error = sc.fetch_ffmpeg_cves_from_nvd("8.1.2")

    assert result is None
    assert error


_FINDING_KEYS = {"id", "severity", "title", "explanation", "fix_type", "fix_command",
                 "fix_label", "manual_action", "manual_url", "risky"}


def _engines(**over):
    base = {"av_version": "18.1.0", "ffmpeg_version": "8.1.2"}
    base.update(over)
    return base


def test_ffmpeg_cve_finding_lists_count_worst_cves_and_verify_tag(monkeypatch):
    cves = [_nvd_cve(f"CVE-2026-{i:04d}", [("cvssMetricV31", 5.0 + i / 10)]) for i in range(1, 9)]
    _NvdSpy(monkeypatch, response=_FakeNvdResponse(_nvd_payload(*cves)))

    findings = sc.build_ffmpeg_cve_findings(_engines())

    assert len(findings) == 1
    f = findings[0]
    assert set(f) == _FINDING_KEYS, "must match the field set every other finding uses"
    assert f["id"] == "ffmpeg_cves"
    assert f["severity"] == "info", "accepted risk with no available fix must not nag as warning/critical"
    assert f["fix_type"] == "manual" and f["fix_command"] is None and f["risky"] is False
    assert "8.1.2" in f["title"] and "18.1.0" in f["title"] and "8 CVE(s)" in f["title"]
    # Worst five named (scores 5.8 .. 5.4), the other three summarized.
    for i in (8, 7, 6, 5, 4):
        assert f"CVE-2026-{i:04d}" in f["explanation"]
    assert "CVE-2026-0003" not in f["explanation"]
    assert "and 3 more" in f["explanation"]
    assert "[VERIFY]" in f["explanation"]
    assert "2026-09-20" in f["explanation"], "NVD's own 'as of' date is shown (CHECKED_ON-style dating)"
    assert "pip-audit" in f["explanation"]


def test_ffmpeg_cve_finding_handles_cves_without_a_score(monkeypatch):
    _NvdSpy(monkeypatch, response=_FakeNvdResponse(_nvd_payload(_nvd_cve("CVE-2026-9"))))

    (f,) = sc.build_ffmpeg_cve_findings(_engines())

    assert "CVE-2026-9 (no CVSS yet)" in f["explanation"]


def test_ffmpeg_no_cves_means_no_finding(monkeypatch):
    _NvdSpy(monkeypatch, response=_FakeNvdResponse(_nvd_payload()))

    assert sc.build_ffmpeg_cve_findings(_engines()) == []


def test_ffmpeg_lookup_failure_is_one_info_finding_not_a_clean_result(monkeypatch):
    _NvdSpy(monkeypatch, exc=urllib.error.URLError("offline"))

    findings = sc.build_ffmpeg_cve_findings(_engines())

    assert [f["id"] for f in findings] == ["ffmpeg_cve_check_failed"]
    f = findings[0]
    assert set(f) == _FINDING_KEYS
    assert f["severity"] == "info"
    assert "offline" in f["explanation"]
    assert "not the same as" in f["explanation"]


@pytest.mark.parametrize("engines", [
    {"av_error": "No module named 'av'"},  # av_missing already reports this
    {},  # engines check produced nothing (e.g. stubbed / failed early)
    {"av_version": "18.1.0"},  # no ffmpeg_version key at all
])
def test_ffmpeg_check_makes_no_request_when_there_is_no_ffmpeg_version(monkeypatch, engines):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))

    assert sc.build_ffmpeg_cve_findings(engines) == []
    assert spy.calls == []


@pytest.mark.parametrize("raw", [None, "", "N-12345-gabcdef0", "8.1.2-full_build"])
def test_ffmpeg_unrecognized_version_is_skipped_without_a_request(monkeypatch, raw):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))

    findings = sc.build_ffmpeg_cve_findings(_engines(ffmpeg_version=raw))

    assert [f["id"] for f in findings] == ["ffmpeg_cve_check_skipped"]
    assert findings[0]["severity"] == "info"
    assert spy.calls == []


def _isolate_build_findings(monkeypatch, tmp_path, engines):
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "does-not-exist.json"))
    monkeypatch.setattr(sc, "get_installed_versions", lambda **_: ({}, None))
    monkeypatch.setattr(sc, "_build_pip_audit_findings", lambda *a, **k: [])
    monkeypatch.setattr(sc, "check_hf_token_scope", lambda **_: {"status": "not_set"})
    monkeypatch.setattr(sc, "check_runtime_engines", lambda: engines)
    monkeypatch.setattr(sc, "check_nvidia_driver", lambda: {})
    monkeypatch.setattr(sc, "check_long_paths_enabled", lambda: None)
    monkeypatch.setattr(sc, "check_hf_cache", lambda: {"cache_gb": 0, "free_gb": 100, "cache_dir": str(tmp_path), "repos": []})


def test_build_findings_includes_the_ffmpeg_finding(monkeypatch, tmp_path):
    _isolate_build_findings(monkeypatch, tmp_path, {"torch_version": "2.13.0+cu130", "torch_cuda_build": True,
                                                   "torch_cuda_available": True, **_engines()})
    spy = _NvdSpy(monkeypatch, response=_FakeNvdResponse(_nvd_payload(_nvd_cve("CVE-2026-1", [("cvssMetricV31", 7.0)]))))

    findings = sc.build_findings(str(tmp_path), outdated=[])

    ids = [f["id"] for f in findings]
    assert "ffmpeg_cves" in ids
    assert "currency_reminder" in ids
    assert len(spy.calls) == 1, "exactly one NVD request per security-check run"


def test_build_findings_survives_an_offline_nvd(monkeypatch, tmp_path):
    _isolate_build_findings(monkeypatch, tmp_path, _engines())
    _NvdSpy(monkeypatch, exc=urllib.error.URLError("offline"))

    findings = sc.build_findings(str(tmp_path), outdated=[])

    ids = [f["id"] for f in findings]
    assert "ffmpeg_cve_check_failed" in ids
    assert "currency_reminder" in ids  # the rest of the scan still ran to completion


def test_check_runtime_engines_reports_the_bundled_ffmpeg_version(monkeypatch):
    """Uses fake torch/ctranslate2/av modules so no GPU or real import is needed."""
    import types

    fake_torch = types.SimpleNamespace(
        __version__="2.13.0+cu130", cuda=types.SimpleNamespace(is_available=lambda: False))
    fake_ct2 = types.SimpleNamespace(__version__="4.8.1", get_cuda_device_count=lambda: 0)
    fake_av = types.SimpleNamespace(__version__="18.1.0", ffmpeg_version_info="8.1.2")
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "ctranslate2", fake_ct2)
    monkeypatch.setitem(sys.modules, "av", fake_av)

    result = sc.check_runtime_engines()

    assert result["av_version"] == "18.1.0"
    assert result["ffmpeg_version"] == "8.1.2"


def test_check_runtime_engines_av_without_ffmpeg_version_info_still_has_the_key(monkeypatch):
    import types

    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        __version__="2.13.0+cu130", cuda=types.SimpleNamespace(is_available=lambda: False)))
    monkeypatch.setitem(sys.modules, "ctranslate2", types.SimpleNamespace(
        __version__="4.8.1", get_cuda_device_count=lambda: 0))
    monkeypatch.setitem(sys.modules, "av", types.SimpleNamespace(__version__="9.0.0"))

    result = sc.check_runtime_engines()

    assert "ffmpeg_version" in result and result["ffmpeg_version"] is None


# --------------------------------------------------------------------------
# Offline mode (2026-09-20): `--offline` / SCRIBBY_OFFLINE=1 -> the whole run
# makes NO outbound request. Contract under test:
#   * every network check is skipped up front (never attempted-and-failed);
#   * each skipped check yields ONE info finding "Skipped: offline mode ...
#     not the same as a clean result" (never silence, never a warning, never
#     a clean-looking empty result);
#   * the JSON result says "offline": true;
#   * local checks still run.
# The tripwire records every network-capable call instead of only raising: most
# of these call sites sit inside `except Exception`, which would swallow an
# AssertionError raised from the fake, so the assertions read the recorded list.
# --------------------------------------------------------------------------

# One skipped-finding id per network check main() builds: 2 pip-audit,
# 2 outdated, 1 NVD; plus the HF one when HF_TOKEN is set.
_OFFLINE_SKIP_IDS = {
    "pip_audit_skipped_offline:venv312",
    "pip_audit_skipped_offline:venv_gui",
    "outdated_check_skipped_offline:venv312",
    "outdated_check_skipped_offline:venv_gui",
    "ffmpeg_cve_check_skipped_offline",
}
_OFFLINE_HF_SKIP_ID = "hf_check_skipped_offline"
_REAL_CHECK_HF_TOKEN_SCOPE = sc.check_hf_token_scope  # captured at import, before any test stubs it


def _is_network_cmd(cmd):
    """A subprocess command that (can) contact the network: pip-audit (OSV),
    `pip list --outdated` (index), or a plain `pip list` that did NOT pass
    --disable-pip-version-check (pip then checks PyPI for a newer pip)."""
    cmd = list(cmd)
    if "pip_audit" in cmd or "--outdated" in cmd:
        return True
    return "pip" in cmd and "list" in cmd and "--disable-pip-version-check" not in cmd


class _NetworkTripwire:
    """Fakes every outbound path security_check.py has -- urlopen, the
    subprocess boundary (pip-audit / pip) and raw sockets -- and records what
    was reached. Local subprocess calls (pip list, nvidia-smi) get canned
    answers; anything unknown fails the test loudly."""

    def __init__(self, monkeypatch, installed=None, nvd_payload=None):
        import socket

        self.cmds = []
        self.urlopen_calls = []
        self.socket_calls = []
        self._installed = installed or []
        self._nvd_payload = nvd_payload if nvd_payload is not None else _nvd_payload()
        monkeypatch.setattr(sc.subprocess, "run", self._subprocess_run)
        monkeypatch.setattr(sc.urllib.request, "urlopen", self._urlopen)

        def _sock(*a, **k):
            self.socket_calls.append(a)
            raise OSError("tripwire: socket use")

        monkeypatch.setattr(socket, "create_connection", _sock)
        monkeypatch.setattr(socket, "getaddrinfo", _sock)

    def _urlopen(self, req, timeout=None):
        self.urlopen_calls.append(req.full_url)
        return _FakeNvdResponse(self._nvd_payload)

    def _subprocess_run(self, cmd, **kwargs):
        cmd = list(cmd)
        self.cmds.append(cmd)
        if "pip_audit" in cmd:
            return _FakeCompletedProcess('{"dependencies": [], "fixes": []}')
        if "pip" in cmd and "list" in cmd:
            return _FakeCompletedProcess("[]" if "--outdated" in cmd else json.dumps(self._installed))
        if cmd[0] == "nvidia-smi":
            return _FakeCompletedProcess("", returncode=1)
        raise AssertionError(f"unexpected subprocess command: {cmd}")

    @property
    def network_cmds(self):
        return [c for c in self.cmds if _is_network_cmd(c)]

    @property
    def outbound_attempts(self):
        return self.urlopen_calls + self.socket_calls + self.network_cmds


def _run_main(monkeypatch, capsys, argv, tmp_path, env=None):
    """Runs security_check.main() with the heavy local probes stubbed and
    returns the parsed JSON result."""
    monkeypatch.delenv(sc.OFFLINE_ENV, raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    for key, value in (env or {}).items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(sys, "argv", ["security_check.py", *argv])
    monkeypatch.setattr(sc, "PINNED_BASELINE_PATH", str(tmp_path / "does-not-exist.json"))
    monkeypatch.setattr(sc, "check_runtime_engines", lambda: {
        "torch_version": "2.13.0+cu130", "torch_cuda_build": True, "torch_cuda_available": True,
        "torch_cuda_matmul_ok": True, "ctranslate2_cuda_devices": 1, **_engines()})
    monkeypatch.setattr(sc, "check_long_paths_enabled", lambda: True)
    monkeypatch.setattr(sc, "check_hf_cache", lambda: {
        "cache_gb": 0, "free_gb": 100, "cache_dir": str(tmp_path), "repos": []})
    sc.main()
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", "Yes", "on", "ON", " 1 ", "\ttrue\n"])
def test_offline_env_truthy_values_enable_offline(monkeypatch, value):
    monkeypatch.setenv(sc.OFFLINE_ENV, value)
    assert sc.offline_requested(argv=[]) is True


@pytest.mark.parametrize("value", ["", "0", "false", "no", "off", "2", "junk", "onn"])
def test_offline_env_other_values_stay_online(monkeypatch, value):
    monkeypatch.setenv(sc.OFFLINE_ENV, value)
    assert sc.offline_requested(argv=[]) is False


def test_offline_unset_env_and_no_flag_means_online(monkeypatch):
    monkeypatch.delenv(sc.OFFLINE_ENV, raising=False)
    assert sc.offline_requested(argv=["C:\\out"]) is False


def test_offline_flag_enables_offline_even_when_env_says_off(monkeypatch):
    monkeypatch.setenv(sc.OFFLINE_ENV, "0")
    assert sc.offline_requested(argv=["C:\\out", "--offline"]) is True


def test_main_offline_flag_makes_zero_outbound_requests_and_skips_every_network_check(monkeypatch, capsys, tmp_path):
    trip = _NetworkTripwire(monkeypatch)

    result = _run_main(monkeypatch, capsys, ["--offline"], tmp_path)

    assert trip.outbound_attempts == [], "offline mode must not reach urlopen, pip-audit, PyPI or any socket"
    assert result["offline"] is True
    by_id = {f["id"]: f for f in result["findings"]}
    assert _OFFLINE_SKIP_IDS <= set(by_id)
    assert _OFFLINE_HF_SKIP_ID not in by_id, "no HF_TOKEN set -> nothing HF-related was skipped"
    skipped = [f for f in result["findings"] if f["id"] in _OFFLINE_SKIP_IDS]
    assert len(skipped) == len(_OFFLINE_SKIP_IDS), "exactly ONE finding per skipped check"
    for f in skipped:
        assert set(f) - {"venv"} == _FINDING_KEYS
        assert f["severity"] == "info", "skipped-by-choice is not a warning and not a failure"
        assert f["explanation"].startswith("Skipped: offline mode")
        assert "not the same as a clean result" in f["explanation"]
    # ...and it never masquerades as an attempted-and-failed check or a clean scan:
    ids = set(by_id)
    assert not {"pip_audit_failed:venv312", "pip_audit_failed:venv_gui", "outdated_check_failed:venv312",
                "outdated_check_failed:venv_gui", "ffmpeg_cve_check_failed", "ffmpeg_cves"} & ids
    assert not any(i.startswith("vuln:") for i in ids)
    # Local checks still ran: the static reminder plus the local pip list.
    assert "currency_reminder" in ids
    assert any("pip" in c and "list" in c for c in trip.cmds)
    # Unknown outdated data is reported as 0; the skip findings are what say it is unknown.
    assert result["outdated_count"] == 0 and result["venv_gui"]["outdated_count"] == 0


def test_main_offline_via_env_var_alone_behaves_the_same(monkeypatch, capsys, tmp_path):
    trip = _NetworkTripwire(monkeypatch)

    result = _run_main(monkeypatch, capsys, [], tmp_path, env={sc.OFFLINE_ENV: "yes"})

    assert trip.outbound_attempts == []
    assert result["offline"] is True
    assert _OFFLINE_SKIP_IDS <= {f["id"] for f in result["findings"]}


def test_main_offline_with_hf_token_skips_validation_and_gated_check_with_one_finding(monkeypatch, capsys, tmp_path):
    trip = _NetworkTripwire(monkeypatch)

    result = _run_main(monkeypatch, capsys, ["--offline"], tmp_path, env={"HF_TOKEN": "hf_fake_token"})

    assert trip.outbound_attempts == []
    ids = [f["id"] for f in result["findings"]]
    assert ids.count(_OFFLINE_HF_SKIP_ID) == 1
    (hf,) = [f for f in result["findings"] if f["id"] == _OFFLINE_HF_SKIP_ID]
    assert hf["severity"] == "info"
    assert "not the same as a clean result" in hf["explanation"]
    assert "hf_fake_token" not in json.dumps(result), "the token must never be echoed into the result"
    assert not {"hf_token_invalid", "hf_token_scope", "hf_token_missing"} & set(ids)
    assert not any(i.startswith("gated:") for i in ids)


def test_main_offline_without_hf_token_still_reports_the_local_fact_that_it_is_missing(monkeypatch, capsys, tmp_path):
    _NetworkTripwire(monkeypatch)

    result = _run_main(monkeypatch, capsys, ["--offline"], tmp_path)

    ids = {f["id"] for f in result["findings"]}
    assert "hf_token_missing" in ids and _OFFLINE_HF_SKIP_ID not in ids


def test_main_offline_still_runs_local_compromise_checks(monkeypatch, capsys, tmp_path):
    trip = _NetworkTripwire(monkeypatch, installed=[{"name": "lightning", "version": "2.6.2"}])

    result = _run_main(monkeypatch, capsys, ["--offline"], tmp_path)

    assert trip.outbound_attempts == []
    finding = next(f for f in result["findings"] if f["id"] == "malicious:lightning")
    assert finding["severity"] == "critical", "offline mode must not silence the local known-compromised-version check"


def test_main_offline_flag_is_not_mistaken_for_the_output_folder(monkeypatch, capsys, tmp_path):
    _NetworkTripwire(monkeypatch)
    onedrive_dir = "C:\\Users\\x\\OneDrive\\transcripts"

    without_dir = _run_main(monkeypatch, capsys, ["--offline"], tmp_path)
    flag_first = _run_main(monkeypatch, capsys, ["--offline", onedrive_dir], tmp_path)
    flag_last = _run_main(monkeypatch, capsys, [onedrive_dir, "--offline"], tmp_path)

    assert "cloud_sync" not in {f["id"] for f in without_dir["findings"]}
    assert "cloud_sync" in {f["id"] for f in flag_first["findings"]}
    assert "cloud_sync" in {f["id"] for f in flag_last["findings"]}


def test_main_online_default_is_unchanged(monkeypatch, capsys, tmp_path):
    """Regression pin for the non-offline path: pip-audit + outdated + NVD do run,
    `pip list` keeps its original command shape, and no skip findings appear."""
    trip = _NetworkTripwire(monkeypatch)

    result = _run_main(monkeypatch, capsys, [], tmp_path)

    assert result["offline"] is False
    assert any("pip_audit" in c for c in trip.cmds)
    assert any("--outdated" in c for c in trip.cmds)
    assert len(trip.urlopen_calls) == 1 and "services.nvd.nist.gov" in trip.urlopen_calls[0]
    installed_cmds = [c for c in trip.cmds if "list" in c and "--outdated" not in c]
    assert installed_cmds and all("--disable-pip-version-check" not in c for c in installed_cmds)
    assert not any("skipped_offline" in f["id"] for f in result["findings"])


def test_main_update_pinned_baseline_honours_offline(monkeypatch, capsys):
    seen = {}

    def fake_generate(offline=False):
        seen["offline"] = offline
        return {"venvs": {"venv312": {}, "venv_gui": {}}}, None

    monkeypatch.delenv(sc.OFFLINE_ENV, raising=False)
    monkeypatch.setattr(sys, "argv", ["security_check.py", "--update-pinned-baseline", "--offline"])
    monkeypatch.setattr(sc, "generate_pinned_baseline", fake_generate)

    sc.main()

    assert seen == {"offline": True}


# ---- per-check unit tests (each network entry point, in isolation) ----------

def test_get_installed_versions_offline_disables_the_pip_self_version_check(monkeypatch):
    seen = []
    monkeypatch.setattr(sc, "_run", lambda cmd, timeout: seen.append(list(cmd)) or _FakeCompletedProcess("[]"))

    sc.get_installed_versions(offline=True)
    sc.get_installed_versions()

    assert "--disable-pip-version-check" in seen[0]
    assert "--disable-pip-version-check" not in seen[1], "the online command must stay exactly as before"


def test_pip_audit_is_not_run_offline_and_yields_one_tagged_info_finding(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("no network call may happen offline")

    monkeypatch.setattr(sc, "run_pip_audit", boom)
    monkeypatch.setattr(sc, "fetch_osv_vuln_severity", boom)

    findings = sc._build_pip_audit_findings(["--local"], sc.VENV_PYTHON, "venv312", None, offline=True)

    assert [f["id"] for f in findings] == ["pip_audit_skipped_offline:venv312"]
    f = findings[0]
    assert set(f) == _FINDING_KEYS | {"venv"} and f["venv"] == "venv312" and f["severity"] == "info"
    assert "NOT checked" in f["explanation"]


def test_pip_audit_offline_skip_wins_even_for_a_missing_venv_gui_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "run_pip_audit", lambda *a, **k: pytest.fail("network call in offline mode"))

    findings = sc._build_pip_audit_findings(
        ["--path", str(tmp_path / "missing")], sc.VENV_GUI_PYTHON, "venv_gui", None, offline=True)

    assert [f["id"] for f in findings] == ["pip_audit_skipped_offline:venv_gui"]


def test_hf_token_check_offline_makes_no_request_when_a_token_is_set(monkeypatch):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))
    monkeypatch.setenv("HF_TOKEN", "hf_fake")

    assert sc.check_hf_token_scope(offline=True) == {"status": "skipped_offline"}
    assert spy.calls == []


def test_hf_token_check_offline_still_reports_a_missing_token(monkeypatch):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))
    monkeypatch.delenv("HF_TOKEN", raising=False)

    assert sc.check_hf_token_scope(offline=True) == {"status": "not_set"}
    assert spy.calls == []


def test_ffmpeg_check_offline_yields_one_info_finding_and_no_request(monkeypatch):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))

    findings = sc.build_ffmpeg_cve_findings(_engines(), offline=True)

    assert [f["id"] for f in findings] == ["ffmpeg_cve_check_skipped_offline"]
    f = findings[0]
    assert set(f) == _FINDING_KEYS and f["severity"] == "info"
    assert "8.1.2" in f["explanation"] and "NOT checked" in f["explanation"]
    assert spy.calls == []


@pytest.mark.parametrize("engines", [{"av_error": "No module named 'av'"}, {}])
def test_ffmpeg_check_offline_still_says_nothing_when_av_itself_is_missing(monkeypatch, engines):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))

    assert sc.build_ffmpeg_cve_findings(engines, offline=True) == []
    assert spy.calls == []


def test_ffmpeg_check_offline_keeps_the_unrecognized_version_finding(monkeypatch):
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))

    findings = sc.build_ffmpeg_cve_findings(_engines(ffmpeg_version="N-12345-gabcdef0"), offline=True)

    assert [f["id"] for f in findings] == ["ffmpeg_cve_check_skipped"]
    assert spy.calls == []


def test_build_findings_offline_makes_no_urlopen_call(monkeypatch, tmp_path):
    """build_findings() on its own (no main()): with a token set and av present, the
    HF, gated-model and NVD calls are all skipped and urlopen is never reached."""
    _isolate_build_findings(monkeypatch, tmp_path, _engines())
    monkeypatch.setattr(sc, "check_hf_token_scope", _REAL_CHECK_HF_TOKEN_SCOPE)  # _isolate_... stubbed it
    monkeypatch.setenv("HF_TOKEN", "hf_fake")
    spy = _NvdSpy(monkeypatch, exc=AssertionError("must not touch the network"))

    findings = sc.build_findings(str(tmp_path), outdated=None, offline=True)

    ids = [f["id"] for f in findings]
    assert spy.calls == []
    assert _OFFLINE_HF_SKIP_ID in ids and "ffmpeg_cve_check_skipped_offline" in ids
    assert "currency_reminder" in ids


# --------------------------------------------------------------------------
# Gated-model access check covers only repos the engine actually loads
# (2026-11-05). pyannote/segmentation-3.0 is never loaded by the pinned
# community-1 pipeline (SECURITY-TRUST-BOUNDARY.md §2), so probing it only
# sent HF_TOKEN to the Hub for nothing and could raise a false critical
# "No access" card for a user who never accepted that repo's terms.
# --------------------------------------------------------------------------

def test_build_findings_probes_gated_access_only_for_the_diarization_pipeline(monkeypatch, tmp_path):
    monkeypatch.setattr(sc, "get_installed_versions", lambda **_: ({}, None))
    monkeypatch.setattr(sc, "_build_pip_audit_findings", lambda *a, **k: [])
    monkeypatch.setattr(sc, "check_hf_token_scope", lambda **_: {"status": "ok", "role": "read"})
    monkeypatch.setattr(sc, "check_runtime_engines", lambda: {})
    monkeypatch.setattr(sc, "check_nvidia_driver", lambda: {})
    monkeypatch.setattr(sc, "check_long_paths_enabled", lambda: None)
    monkeypatch.setattr(sc, "check_hf_cache", lambda: {"cache_gb": 0, "free_gb": 100, "cache_dir": str(tmp_path)})
    probed = []
    monkeypatch.setattr(sc, "check_gated_model_access", lambda repo: probed.append(repo) or False)

    findings = sc.build_findings(str(tmp_path), outdated=[])

    assert probed == ["pyannote/speaker-diarization-community-1"]
    gated_ids = [f["id"] for f in findings if f["id"].startswith("gated:")]
    assert gated_ids == ["gated:pyannote/speaker-diarization-community-1"]
