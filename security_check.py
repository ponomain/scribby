"""
Environment security and currency check.

Runs as a separate process; the result is JSON with a list of "findings"
on stdout. Each finding is tagged:
    fix_type: "auto"   — there's a command that fixes the problem
    fix_type: "manual" — needs an action from the user themselves (get a
                          token, accept the terms on the model page, etc.)

Scans two venvs: venv312 (the engine — torch/faster-whisper/pyannote/CUDA
stack) gets the full check list below; venv_gui (the PySide6 GUI) only gets
a pip-audit vulnerability scan and an outdated-packages check — it has no
CUDA/HF dependency, so the rest of the checks (malicious-version list, IOC
paths, HF token, CUDA runtime/driver, gated models, ...) don't apply to it.
Findings that come from a per-venv pip-audit scan carry a "venv": "venv312"
or "venv": "venv_gui" tag; the top-level "venv_gui" key holds that venv's
outdated-packages info in the same shape as the top-level outdated_* keys
(which stay venv312's, unchanged, for backward compatibility).

Makes network requests (pip-audit/osv.dev, PyPI, Hugging Face API, and NVD for
the FFmpeg bundled in PyAV -- that one sends only the FFmpeg version string, see
build_ffmpeg_cve_findings()) — can take tens of seconds. Every network check is
failure-tolerant: offline, it degrades to "info" findings saying the check
didn't run, never to a false all-clear.

Offline mode (`--offline`, or environment variable SCRIBBY_OFFLINE=1/true/yes/on;
the GUI's Security tab passes the flag when its offline switch is on): ONE switch
for the whole run, not per host. In offline mode NO outbound request is made at
all -- every network check is skipped up front (never attempted-and-failed), each
skipped check yields one "info" finding "skipped: offline mode" that says the
check did not run and is not a clean result, and the JSON result carries
`"offline": true`. Only local checks run (installed-package list, known-
compromised versions, pinned-version drift, engines, driver, disk/cache). pip-audit
has no offline mode of its own (its OSV service is the network), so its call is
skipped outright; `pip list` gets `--disable-pip-version-check` because pip
otherwise contacts PyPI on its own (weekly) to check for a newer pip.

Manual run (from the project folder):
    venv312\\Scripts\\python.exe security_check.py ["output_folder"] [--offline]

To (re)generate the pinned-package version baseline used by
check_pinned_versions() (see PINNED_BASELINE_PATH) — do this by hand, only
once the environment is confirmed working, never as a reflex after
`pip install`:
    venv312\\Scripts\\python.exe security_check.py --update-pinned-baseline
"""

import json
import logging
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from packaging.version import InvalidVersion, Version

import hf_token

# No handler is configured on purpose: security_check.py's stdout must stay
# a single JSON line (the GUI parses it directly, see main()). Python's
# built-in "lastResort" handler sends WARNING+ records to stderr without any
# setup, which is exactly where OSV network-failure notices belong.
logger = logging.getLogger(__name__)

# Both venvs sit next to this file under fixed folder names (venv312,
# venv_gui), so every path below is derived from this file's own location --
# the same way gui_pyside/main.py and workers.py derive BASE_DIR -- rather than
# hardcoding one machine's checkout path.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.path.join(PROJECT_ROOT, "venv312", "Scripts", "python.exe")

# GUI venv (PySide6 + PySide6-Fluent-Widgets, see gui-migration-followups-plan.md
# item 2). pip-audit itself is NOT installed in venv_gui — installing it there
# just to scan it would be a dependency change to that venv, and this project's
# convention (see the plan doc, item 1) is that dependency changes get a
# separate, explicit confirmation rather than being added silently as a side
# effect. Instead, venv312's own pip-audit is pointed at venv_gui's
# site-packages via `--path` (see run_pip_audit()/_build_pip_audit_findings()
# below) — same vulnerability data, zero new packages installed anywhere.
VENV_GUI_PYTHON = os.path.join(PROJECT_ROOT, "venv_gui", "Scripts", "python.exe")
VENV_GUI_SITE_PACKAGES = os.path.join(PROJECT_ROOT, "venv_gui", "Lib", "site-packages")

# Date on which the facts in _CURRENCY_NOTE below were checked (issue
# trackers, model cards) — re-verify and bump the date on the next revision.
CHECKED_ON = "2026-08-12"

# Packages and versions with confirmed compromise (not just a vulnerability —
# actual malicious code in a published package).
KNOWN_MALICIOUS_VERSIONS = {
    "lightning": {"2.6.2", "2.6.3"},  # supply-chain attack, April 2026
}
SAFE_VERSION_OVERRIDE = {
    "lightning": "2.6.1",
}
KNOWN_IOC_PATHS = [
    os.path.join(PROJECT_ROOT, "venv312", "Lib", "site-packages", "lightning", "_runtime"),
]

# pip-audit's JSON output does not carry OSV's "severity"/CVSS field at all
# (verified 2026-08-27: nothing in the installed pip_audit package parses or
# exposes it) — pip-audit findings were previously all stamped "warning"
# regardless of real-world impact. Severity is now computed for real by
# fetch_osv_vuln_severity()/classify_pip_audit_severity() below, which query
# api.osv.dev directly and bucket the CVSS vector it returns.
#
# This set stays as a manual-escalation *fallback* underneath that
# classifier — not the primary mechanism anymore. It only wins when OSV
# can't be reached at all, or when a specific advisory publishes no
# severity/CVSS field for a given ID (both silently fall back to "warning"
# otherwise, per the honesty rule: never invent a score OSV didn't give us).
CRITICAL_VULN_IDS = {
    # PYSEC-2026-3624 / CVE-2026-58659 — lightning RCE via checkpoint
    # _instantiator hyperparameter (arbitrary module import+exec on
    # load_from_checkpoint). No fix on PyPI as of CHECKED_ON (2026-09-20 note:
    # 2.6.6 has since shipped the fix -- verified in the installed source --
    # yet pip-audit still flags 2.6.6, most likely because OSV's alias record
    # GHSA-qqmf-gpg7-g8gw lists "fixed 2022.6.15"; kept visible on purpose,
    # see SECURITY-TRUST-BOUNDARY.md §2's 2026-09-20 update). CVSS4 vector
    # confirms high impact (VC:H/VI:H/VA:H, PR:N) per osv.dev, checked
    # 2026-08-27 — and the general classifier below now buckets that vector
    # as "critical" on its own too, so this entry is a safety net rather
    # than the only path to catching it.
    "PYSEC-2026-3624", "CVE-2026-58659",
}

# Packages that OSV does NOT list as affected by a given advisory, but that
# were locally verified (source-diffed inside this project's venv) to ship
# the exact same vulnerable code as a package OSV *does* track — i.e. a
# blind spot in pip-audit's per-PyPI-name matching, not a hypothesis.
#
# pytorch-lightning: OSV advisory PYSEC-2026-3624 lists only the "lightning"
# PyPI package as affected. But `lightning` depends on the separately
# published `pytorch-lightning` package, and the vulnerable
# `_load_state`/`_instantiator` function in core/saving.py is byte-identical
# between lightning 2.6.1's bundled lightning.pytorch and the standalone
# pytorch-lightning 2.6.5 installed alongside it in this venv (diffed
# 2026-08-27). pip-audit gives zero signal about pytorch-lightning as a
# result — this entry closes that gap manually.
KNOWN_UNTRACKED_SIBLING_VULNS = {
    "pytorch-lightning": {
        "max_affected_version": "2.6.5",
        "vuln_ids": "PYSEC-2026-3624 / CVE-2026-58659",
    },
}

# Packages whose versions in this project were chosen deliberately (compatibility
# with a specific GPU architecture/CUDA) — auto-updating them is risky, the GUI
# should warn about this separately before running the command.
#
# "llama_cpp_python" (venv_gui, added for LLM-based summarization,
# summarize.py) is pinned for the same reason as the venv312 CUDA packages
# above: the plain PyPI wheel is CPU-only, and the CUDA wheel actually
# installed (see pinned-packages.lock.json / CLAUDE.md) comes from a
# specific GitHub Releases build (github.com/abetlen/llama-cpp-python, tag
# v0.3.35-cu132) verified by hand to run real GPU inference on this
# machine's Blackwell (sm_120) GPU via CUDA's PTX forward-compatibility
# (that build embeds no native sm_120 cubin, only a "90-virtual" PTX target
# the driver JIT-compiles for sm_120 on first use -- see summarize.py's
# module docstring). Spelled with an underscore, not a hyphen, because
# that's the literal name `pip list --format=json` reports for this
# specific wheel's dist-info metadata (verified 2026-09-05) -- unlike most
# packages here, PyPI-canonical hyphenation was NOT applied to it, and
# _normalize_pkg_name() below only lowercases/strips, it does not unify
# hyphens and underscores. A plain `pip install --upgrade llama-cpp-python`
# would silently replace this with the CPU-only PyPI build.
#
# "av" is pinned for a DIFFERENT reason than the rest (see PIN_REASONS below):
# not GPU/CUDA, but because the PyAV wheel bundles its own FFmpeg build, so a
# plain `pip install -U av` silently swaps the C-level decoder library that
# opens every untrusted audio/video file (SECURITY-TRUST-BOUNDARY.md §12; the
# installed 18.1.0 bundles FFmpeg 8.1.2, which has open NVD CVEs and no
# patched PyAV wheel exists yet). Upgrade it deliberately, once a wheel with a
# patched FFmpeg exists, then regenerate the baseline -- never by accident.
#
# "nvidia-cublas"/"nvidia-cuda-nvrtc" (venv_gui, 2026-11-12): NVIDIA's CUDA 13
# cuBLAS wheel and its dependency. They supply cublas64_13.dll/
# cublasLt64_13.dll, which the llama_cpp_python CUDA build cannot load without
# (summarize.ensure_llama_runtime preloads them); pinned to the CUDA 13.2 line
# that build was made for. A bulk upgrade would pull the newest 13.x, which may
# need a newer NVIDIA driver than the user has.
FRAGILE_PACKAGES = {
    "torch", "torchaudio", "ctranslate2", "pyannote-audio", "pyannote.audio",
    "lightning", "nvidia-cublas-cu12", "nvidia-cudnn-cu12", "nvidia-cuda-runtime-cu12",
    "llama_cpp_python", "av", "nvidia-cublas", "nvidia-cuda-nvrtc",
}

# Why a FRAGILE_PACKAGES entry is pinned, when the reason is not the default
# GPU/CUDA-compatibility one the messages below assume. Only used to keep the
# drift/vulnerability wording truthful (an "av" drift finding must not claim
# a GPU break). Entries without an override use the GPU/CUDA wording.
PIN_REASONS = {
    "av": (
        "its wheel bundles a specific FFmpeg build, which changes with the wheel "
        "(FFmpeg decodes every audio/video file you transcribe); upgrade it "
        "deliberately once a wheel with a patched FFmpeg exists"
    ),
    "nvidia-cublas": (
        "it supplies the CUDA 13 cuBLAS libraries that local summaries (the "
        "llama.cpp CUDA build) need, pinned to the CUDA 13.2 line that build was "
        "made for; a newer release may need a newer NVIDIA driver. Upgrade it "
        "only together with llama_cpp_python, then re-test a summary"
    ),
    "nvidia-cuda-nvrtc": (
        "it is a dependency of nvidia-cublas, which supplies the CUDA 13 cuBLAS "
        "libraries that local summaries need; kept on the same CUDA 13.2 line. "
        "Upgrade it only together with nvidia-cublas, then re-test a summary"
    ),
}

# torch/torchaudio's CUDA build ("+cu130") is not published on the default
# PyPI index — it lives on download.pytorch.org's own index (see CLAUDE.md /
# the whisper-cuda-troubleshooting skill, item 1). A plain `pip install
# torch==X.Y.Z+cu130` here would either fail outright or, worse, silently
# resolve to a CPU-only build — the exact same reasoning the existing
# torch_cpu_only finding below is built on. These two therefore never get an
# "auto" fix_command in check_pinned_versions() below, only a manual one
# pointing at pytorch.org.
TORCH_MANUAL_REINSTALL_ONLY = {"torch", "torchaudio"}

# Snapshot of FRAGILE_PACKAGES' installed versions at the last time someone
# confirmed the environment actually worked — see generate_pinned_baseline()/
# check_pinned_versions() below and HANDOFF.md backlog item 1. Lives in the
# project directory (this project is not a git repo — see CLAUDE.md/HANDOFF.md
# — so "committed baseline" isn't applicable; this is just a plain file next
# to security_check.py that the developer maintains and regenerates by hand).
PINNED_BASELINE_PATH = os.path.join(PROJECT_ROOT, "pinned-packages.lock.json")

CLOUD_SYNC_MARKERS = ["onedrive", "dropbox", "google drive", "googledrive", "icloud", "yandex.disk"]

# ctranslate2 (the faster-whisper engine) doesn't support CUDA 13 natively —
# separate CUDA12 packages are needed alongside torch on CUDA 13 (see the
# whisper-cuda-troubleshooting skill, items 2-3). nvidia-cudnn-cu12 must be < 10 —
# version 10+ conflicts with the cuDNN that torch itself pulls in under CUDA 13.
REQUIRED_CUDA_RUNTIME_PACKAGES = ["nvidia-cublas-cu12", "nvidia-cuda-runtime-cu12"]
CUDNN_PACKAGE = "nvidia-cudnn-cu12"
CUDNN_MAX_VERSION = "10"

# Checked 2026-08-12 on docs.nvidia.com: minimum for CUDA 13.0 on Windows.
MIN_DRIVER_FOR_CUDA13 = "580.65.06"

# Gated models that the current diarization pipeline depends on —
# without accepted terms of use, the download fails with GatedRepoError
# in the middle of transcription (see the skill, item 5), not ahead of time.
# Only repos the engine actually loads: pyannote/segmentation-3.0 was
# removed 2026-11-05 -- the pinned community-1 pipeline loads its own
# segmentation/ subfolder and never touches segmentation-3.0
# (SECURITY-TRUST-BOUNDARY.md §2), so probing it sent HF_TOKEN for nothing
# and could show a false "No access" card.
GATED_MODELS = [
    "pyannote/speaker-diarization-community-1",
]

# Threshold for the "cache has grown large, consider cleaning it up" finding
# (see check_hf_cache()/build_findings() item 11). Deliberately well above
# this tool's own normal footprint -- large-v3 (~3.1 GB) plus the diarization
# pipeline (~0.04 GB) is ~3.2 GB for a single-model setup, and even every
# faster-whisper size at once (tiny+base+small+medium+large-v3, the realistic
# ceiling of what this tool alone would ever put in the cache) is well under
# 10 GB (confirmed against this project's own dev-machine cache, 2026-08-30:
# tiny+small+medium+large-v3 together came to 5.2 GB). 15 GB leaves headroom
# above that ceiling so this only fires on genuine bloat -- old superseded
# versions, or unrelated repos from other local-AI tools sharing the same
# machine-wide Hugging Face cache -- not on this tool's own normal use.
LARGE_HF_CACHE_THRESHOLD_GB = 15


# ---- Hugging Face token (hf_token.py: env var first, then the token file) --
# User-visible fix hints; both ways work. A user env var is only
# seen by processes started afterwards, so that way needs a Scribby restart;
# the token file is re-read on every run.
HF_TOKEN_SETUP_HINT = (
    "Create a token with the Read role at huggingface.co/settings/tokens, then either run "
    "`hf auth login` and paste it (it saves the token to the Hugging Face token file; the hf "
    "tool is in Scribby's venv312\\Scripts folder), or add it as an HF_TOKEN user environment "
    "variable in Windows Settings (Edit environment variables for your account) and restart "
    "Scribby. Do not paste the token into a command line."
)
HF_TOKEN_REPLACE_HINT = "`hf auth login`, or edit the HF_TOKEN user environment variable in Windows Settings if you use it"

# ---- Offline mode ---------------------------------------------------------
OFFLINE_FLAG = "--offline"
OFFLINE_ENV = "SCRIBBY_OFFLINE"
_TRUTHY_ENV_VALUES = {"1", "true", "yes", "on"}


def offline_requested(argv=None):
    """True if the run must make no outbound request: the `--offline` flag on the
    command line, or SCRIBBY_OFFLINE set to 1/true/yes/on (case-insensitive,
    surrounding whitespace ignored). Anything else -- unset, empty, "0", "off",
    junk -- means online, the historical default."""
    if OFFLINE_FLAG in (sys.argv[1:] if argv is None else argv):
        return True
    return (os.environ.get(OFFLINE_ENV) or "").strip().lower() in _TRUTHY_ENV_VALUES


def _offline_skipped_finding(fid, title, what, venv=None):
    """The single info finding a network check yields in offline mode. Worded so
    it can't be read as a clean result: the check did not run at all."""
    finding = {
        "id": fid,
        "severity": "info",
        "title": title,
        "explanation": (
            f"Skipped: offline mode. {what} This is not the same as a clean result -- "
            f"the check did not run."
        ),
        "fix_type": "manual", "fix_command": None, "fix_label": None,
        "manual_action": (
            "Turn offline mode off (the switch in the Security tab, or unset "
            f"{OFFLINE_ENV} / drop {OFFLINE_FLAG}) and re-run the security check while online."
        ),
        "manual_url": None, "risky": False,
    }
    if venv:
        finding["venv"] = venv
    return finding


def _run(cmd, timeout):
    try:
        return subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except Exception as e:
        return {"__error__": str(e)}


def _normalize_pkg_name(name):
    """Package names get compared against the hardcoded lookup tables
    (KNOWN_MALICIOUS_VERSIONS, FRAGILE_PACKAGES, ...) below, which are all
    written in plain lowercase with no surrounding whitespace. `.lower()`
    alone isn't enough: a name with stray whitespace in pip/pip-audit's JSON
    (corrupted metadata, or a package deliberately publishing a padded name
    to dodge a naive string-equality scanner like this one) would silently
    never match, e.g. "Lightning " vs "lightning" -- same package, missed
    finding. `.strip()` first closes that gap without changing behavior for
    the well-formed case."""
    return (name or "").strip().lower()


def get_installed_versions(venv_python=VENV_PYTHON, offline=False):
    """Returns (installed, error): `installed` maps a normalized package name
    (see _normalize_pkg_name) to its installed version string; `error` is
    None on success or a message describing why the list couldn't be read.

    Distinguishing failure from "genuinely nothing installed" matters here:
    KNOWN_MALICIOUS_VERSIONS and KNOWN_UNTRACKED_SIBLING_VULNS in
    build_findings() below can only ever *find* a problem via a positive
    dict lookup against this result. The old version of this function
    swallowed every failure (timeout, pip crash, malformed JSON) into a bare
    `{}` -- indistinguishable, to those callers, from "checked, nothing
    installed". That means a real compromised package (e.g. a malicious
    `lightning` version) already on disk would silently produce zero
    findings if `pip list` merely timed out or hiccupped on that run -- a
    false sense of security, not just a missing feature. Callers must
    surface `error` to the user rather than treating `{}` as clean.

    `venv_python` defaults to VENV_PYTHON (venv312) but check_pinned_versions()/
    generate_pinned_baseline() below also call this with VENV_GUI_PYTHON,
    same per-venv pattern already used by run_pip_outdated().

    `offline=True` adds --disable-pip-version-check: `pip list` is an
    index-group command and, unless told otherwise, contacts PyPI on its own
    (at most weekly) to look for a newer pip -- an outbound request the
    offline mode must not make. The listing itself is purely local.
    """
    cmd = [venv_python, "-m", "pip", "list", "--format", "json"]
    if offline:
        cmd.append("--disable-pip-version-check")
    proc = _run(cmd, 60)
    if isinstance(proc, dict):
        return {}, proc["__error__"]
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        return {}, stderr or f"pip list exited with code {proc.returncode}"
    try:
        return {_normalize_pkg_name(p["name"]): p["version"] for p in json.loads(proc.stdout or "[]")}, None
    except Exception as e:
        return {}, str(e)


def _parse_cvss_vector(vector):
    """Parses a CVSS v3.x/v4.0 vector string (e.g.
    "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H") into a {metric: value}
    dict, plus "_version" for the leading "3.1"/"4.0" segment.

    OSV's severity[].score field for type CVSS_V3/CVSS_V4 is the vector
    string itself, not a numeric score (confirmed against the live API,
    2026-08-27: GET api.osv.dev/v1/vulns/PYSEC-2026-3624 returns
    {"type": "CVSS_V4", "score": "CVSS:4.0/AV:L/AC:L/.../VC:H/VI:H/VA:H/..."}).
    Returns {} for anything that doesn't look like a CVSS vector.
    """
    if not vector or not vector.startswith("CVSS:"):
        return {}
    segments = vector.split("/")
    metrics = {"_version": segments[0][len("CVSS:"):]}
    for segment in segments[1:]:
        if ":" in segment:
            key, value = segment.split(":", 1)
            metrics[key] = value
    return metrics


def _bucket_cvss_vector(metrics):
    """Buckets a parsed CVSS vector into "critical"/"high"/"medium"/"low".

    Deliberately NOT a real CVSS base-score calculator (that needs the
    official weight tables, which aren't available in venv312 and aren't
    worth vendoring for a 4-tier bucket). Reads only the handful of fields
    that actually decide the bucket:
      - impact triad: C/I/A for CVSS v3.x, or the "Vulnerable System" triad
        VC/VI/VA for CVSS v4.0
      - PR (privileges required) and AV (attack vector) as the exploitability
        gate

    Returns None if the vector has none of the impact fields recognized
    (i.e. we can't judge it at all) — callers must treat None as "no data",
    never as "low".
    """
    impact_keys = ("VC", "VI", "VA") if metrics.get("_version", "").startswith("4") else ("C", "I", "A")
    impacts = [metrics.get(k) for k in impact_keys]
    if not any(impacts):
        return None

    n_high = sum(1 for v in impacts if v == "H")
    n_low = sum(1 for v in impacts if v == "L")
    av = metrics.get("AV")
    pr = metrics.get("PR")

    # Full impact (confidentiality+integrity+availability all fully
    # compromised) with no privileges required is the textbook
    # unauthenticated-RCE shape — critical regardless of attack vector: a
    # local-only trigger (e.g. loading a malicious checkpoint file) is still
    # critical once it fires.
    if n_high == len(impact_keys) and pr == "N":
        return "critical"

    # Reachable over the network/an adjacent network with no privileges and
    # at least one dimension fully compromised, or two-plus dimensions fully
    # compromised regardless of reachability: high.
    if n_high >= 1 and pr == "N" and av in ("N", "A"):
        return "high"
    if n_high >= 2:
        return "high"

    if n_high >= 1 or n_low >= 2:
        return "medium"

    return "low"


# Maps the 4-tier CVSS bucket above onto the severities gui_transcribe.py
# actually knows how to render (SEVERITY_ICON / border / bg all only
# branch on "critical" vs "warning" vs anything-else — see gui_transcribe.py).
# "critical"/"high" both mean "surface this in red, don't let it hide among
# routine warnings"; "medium"/"low" fold into the existing "warning" tier
# rather than inventing a GUI level nothing renders differently.
_CVSS_BUCKET_TO_GUI_SEVERITY = {
    "critical": "critical",
    "high": "critical",
    "medium": "warning",
    "low": "warning",
}

_BUCKET_RANK = {"critical": 3, "high": 2, "medium": 1, "low": 0}


def fetch_osv_vuln_severity(vuln_id, timeout=8):
    """Looks up one vulnerability ID directly against the public OSV API
    (no key required) and returns its worst CVSS bucket ("critical"/"high"/
    "medium"/"low"), or None if OSV has no severity for this ID, the ID
    isn't found, the response is malformed, or the request fails/times out.

    Never raises — a single unreachable/slow OSV lookup must not abort the
    whole security scan. Failures are logged (to stderr via the logging
    module, see the module-level `logger`) so they're visible without
    corrupting the JSON this script prints to stdout.
    """
    try:
        req = urllib.request.Request(f"https://api.osv.dev/v1/vulns/{vuln_id}")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        logger.warning("OSV severity lookup failed for %s: %s", vuln_id, e)
        return None

    buckets = []
    for entry in data.get("severity") or []:
        bucket = _bucket_cvss_vector(_parse_cvss_vector(entry.get("score", "")))
        if bucket:
            buckets.append(bucket)
    if not buckets:
        return None
    return max(buckets, key=lambda b: _BUCKET_RANK[b])


def classify_pip_audit_severity(vuln_ids, osv_cache):
    """Returns the GUI severity ("critical"/"warning") for one pip-audit
    finding, given the set of vulnerability IDs/aliases pip-audit reported
    for it.

    `osv_cache` is a plain dict the caller owns for the duration of one
    build_findings() run — not persisted to disk (the GUI already does
    24h disk-level caching of the whole security-check result, see
    CLAUDE.md "Known limitations"; duplicating that here would be redundant).
    It exists only to avoid re-querying OSV for the same ID twice inside a
    single run, e.g. when the same advisory shows up via both its native ID
    and a CVE alias for the same package.
    """
    best = None
    for vuln_id in vuln_ids:
        if not vuln_id:
            continue
        if vuln_id not in osv_cache:
            osv_cache[vuln_id] = fetch_osv_vuln_severity(vuln_id)
        bucket = osv_cache[vuln_id]
        if bucket and (best is None or _BUCKET_RANK[bucket] > _BUCKET_RANK[best]):
            best = bucket

    severity = _CVSS_BUCKET_TO_GUI_SEVERITY[best] if best is not None else "warning"

    # Manual-escalation fallback (see CRITICAL_VULN_IDS above): forces
    # "critical" even if OSV had nothing usable for this ID right now
    # (network failure, or no severity field published). Never downgrades —
    # only raises "warning" to "critical", it can't undo a "critical" the
    # classifier already reached on real data.
    if vuln_ids & CRITICAL_VULN_IDS:
        severity = "critical"

    return severity


def run_pip_audit(scan_args):
    # The default service (PyPI JSON API) queries each package with a
    # separate HTTPS request and, on this project's ~120 packages (the
    # torch/CUDA stack), regularly takes even more than a few minutes —
    # heavy JSON responses for packages with many releases. osv.dev returns
    # the same set of findings in seconds.
    #
    # `scan_args` picks the scan target: ["--local"] audits VENV_PYTHON's own
    # environment (venv312); ["--path", VENV_GUI_SITE_PACKAGES] audits
    # venv_gui's installed packages instead, still run under VENV_PYTHON
    # (the only venv with pip-audit installed) — pip-audit rejects combining
    # --path with --local, so the two modes are mutually exclusive.
    proc = _run([VENV_PYTHON, "-m", "pip_audit", *scan_args, "-s", "osv", "--format", "json"], 120)
    if isinstance(proc, dict):
        return {"error": proc["__error__"]}

    stdout = (proc.stdout or "").strip()
    if not stdout:
        # pip-audit's own exit-1 path (vulnerabilities found) always prints
        # the JSON report to stdout *before* exiting non-zero (see
        # pip_audit/_cli.py: audit() calls _output_io()/formatter.format()
        # first, sys.exit(1) after) — so empty stdout is never that path.
        # It only happens when pip-audit itself failed before producing a
        # report: no network for the OSV lookup (VulnServiceConnectionError,
        # verified 2026-08-28 by reading _cli.py's _fatal() calls — logs to
        # stderr, sys.exit(1), zero stdout), a --path target pip-audit
        # rejects, or an unexpected crash. The old code fed empty stdout to
        # `json.loads(proc.stdout or "{}")`, which silently produced
        # {"vulnerable_packages": []} — indistinguishable from "scanned
        # everything, found nothing". That's a false sense of security:
        # surface the failure instead of hiding it as a clean scan.
        stderr = (proc.stderr or "").strip()
        return {"error": stderr or f"pip-audit produced no output (exit code {proc.returncode})"}

    try:
        data = json.loads(stdout)
        deps = data.get("dependencies", []) if isinstance(data, dict) else data
        return {"vulnerable_packages": [d for d in deps if d.get("vulns")]}
    except Exception as e:
        return {"error": str(e)}


def run_pip_outdated(venv_python):
    """Returns (outdated, error): `outdated` is the `pip list --outdated`
    JSON list, or None if it couldn't be obtained; `error` is None on
    success or a message describing the failure.

    The old code returned a bare `[]` on any failure (timeout, pip crash,
    malformed JSON) — indistinguishable from "checked, everything is
    up to date". Two real consequences of that: the GUI's outdated-packages
    count would silently read 0 instead of "unknown", and
    _build_pip_audit_findings() below uses this data as `latest_available`
    to decide whether an OSV advisory's claimed fix version actually exists
    on PyPI — on a silent `[]`, that check falls back to comparing against
    the *currently installed* (vulnerable) version, which can wrongly
    conclude "the fix doesn't exist on PyPI" for a real, existing fix,
    downgrading an auto-fixable critical vulnerability to a manual "wait for
    a fix" finding. Returning None instead of [] lets callers say "we
    couldn't check" instead of asserting a false negative.
    """
    proc = _run([venv_python, "-m", "pip", "list", "--outdated", "--format", "json"], 60)
    if isinstance(proc, dict):
        return None, proc["__error__"]
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        return None, stderr or f"pip list --outdated exited with code {proc.returncode}"
    try:
        return json.loads(proc.stdout or "[]"), None
    except Exception as e:
        return None, str(e)


def check_nvidia_driver():
    """On a multi-GPU machine, `--format=csv,noheader` prints one CSV line
    PER GPU (all sharing the same driver version, which is a hard OS-level
    constraint — Windows/Linux only ever load one NVIDIA driver system-wide).
    The old code did `.split(",", 1)` on the *entire* (still multi-line)
    stdout blob, which only split the first comma of the first line: the
    driver version came out right (still the first line), but "gpu_name"
    ended up as a garbled mix of the first GPU's name concatenated with every
    subsequent line's driver_version+name, e.g. "RTX 5070 Ti\\n580.65.06, RTX
    3060". The MIN_DRIVER_FOR_CUDA13 comparison this feeds only ever used
    parts[0] (the driver version), so that check itself was never wrong on a
    multi-GPU box — only the cosmetic gpu_name field was corrupted. Fixed by
    splitting into lines first and reading only the first one."""
    proc = _run(
        ["nvidia-smi", "--query-gpu=driver_version,name", "--format=csv,noheader"], 15
    )
    if isinstance(proc, dict) or proc.returncode != 0 or not proc.stdout.strip():
        return {}
    lines = [line for line in proc.stdout.strip().splitlines() if line.strip()]
    if not lines:
        return {}
    parts = [x.strip() for x in lines[0].split(",", 1)]
    if len(parts) != 2:
        return {}
    result = {"driver_version": parts[0], "gpu_name": parts[1]}
    if len(lines) > 1:
        result["gpu_count"] = len(lines)
    return result


def check_hf_token_scope(offline=False):
    # Offline mode: the token's *presence* is a local fact and is still
    # reported ("not_set"); validating it is the network call, so a token that
    # is set yields {"status": "skipped_offline"} without any request.
    # .strip(): a trailing newline/space from a copy-paste (e.g. `setx
    # HF_TOKEN "..."` from a clipboard or file that had a line ending) makes
    # urllib's http.client reject the header outright — "Invalid header
    # value" (verified 2026-08-28) — on *every* run, misreading as "token
    # revoked/expired" when the token itself is fine. Stripping lets a
    # merely-whitespace-padded token validate normally instead of always
    # failing; an all-whitespace token still correctly falls through to
    # "not_set" below. hf_token.get_hf_token() applies the same stripping to
    # both sources it reads: the HF_TOKEN env var first, then the token file
    # `hf auth login` writes (HF_HOME/HF_TOKEN_PATH respected).
    if not hf_token.hf_token_available():
        return {"status": "not_set"}
    if offline:
        return {"status": "skipped_offline"}
    token = hf_token.get_hf_token_for_request()
    try:
        req = urllib.request.Request(
            "https://huggingface.co/api/whoami-v2",
            headers={"Authorization": f"Bearer {token}"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        access_token = data.get("auth", {}).get("accessToken", {}) or {}
        role = access_token.get("role", "unknown")
        result = {"status": "ok", "role": role}
        if role == "fineGrained":
            # "fineGrained" is not itself a scope — the API's `role` field
            # only says the token uses fine-grained permissions, not what
            # they are. A fine-grained token scoped to e.g. only
            # repo.content.read is read-only (as narrow as, or narrower
            # than, the classic "read" role) and should NOT be flagged.
            # Verified against a real token 2026-08-27: role "fineGrained"
            # with permissions == ["repo.content.read"] is read-only, but
            # the old code (role not in ("read", None)) flagged it anyway —
            # confirmed false positive.
            fine = access_token.get("fineGrained", {}) or {}
            permissions = list(fine.get("global", []) or [])
            for scope in fine.get("scoped", []) or []:
                permissions.extend(scope.get("permissions", []) or [])
            result["fine_grained_permissions"] = permissions
            result["broader_than_read"] = any("write" in p.lower() for p in permissions)
        return result
    except Exception as e:
        return {"status": "error", "error": str(e)}


def check_runtime_engines():
    """torch and ctranslate2 load CUDA independently of each other — torch can
    see the GPU while ctranslate2 fails (or vice versa). The longest debugging
    saga in this project was exactly about this (see the skill, items 1-2)."""
    result = {}
    try:
        import torch
        result["torch_version"] = torch.__version__
        result["torch_cuda_build"] = "+cu" in torch.__version__
        # A "+cuXXX" build tag alone is not proof CUDA works — for new GPU
        # architectures torch.cuda.is_available() itself can report True
        # while actual kernels fail (see whisper-cuda-troubleshooting skill).
        # Run a tiny real matmul on the GPU, not just a flag check.
        try:
            if torch.cuda.is_available():
                result["torch_cuda_available"] = True
                a = torch.randn(64, 64, device="cuda")
                b = torch.randn(64, 64, device="cuda")
                (a @ b).sum().item()
                result["torch_cuda_matmul_ok"] = True
            else:
                result["torch_cuda_available"] = False
        except Exception as e:
            result["torch_cuda_matmul_error"] = str(e)
    except Exception as e:
        result["torch_error"] = str(e)

    try:
        import ctranslate2
        result["ctranslate2_version"] = getattr(ctranslate2, "__version__", "unknown")
        try:
            result["ctranslate2_cuda_devices"] = ctranslate2.get_cuda_device_count()
        except Exception as e:
            result["ctranslate2_cuda_error"] = str(e)
    except Exception as e:
        result["ctranslate2_error"] = str(e)

    try:
        import av
        result["av_version"] = getattr(av, "__version__", "unknown")
        # The FFmpeg build bundled inside the PyAV wheel (not a separate pip
        # package, so pip-audit/OSV can't see it) -- input to
        # check_ffmpeg_cves() below.
        result["ffmpeg_version"] = getattr(av, "ffmpeg_version_info", None)
    except Exception as e:
        result["av_error"] = str(e)

    return result


# ---- Known CVEs for the FFmpeg bundled in PyAV (NVD, by CPE) -------------
#
# OSV/pip-audit are blind to the FFmpeg inside the `av` wheel (its OSV record
# is empty), yet FFmpeg's C-level demuxers/decoders run on every untrusted
# audio/video file (SECURITY-TRUST-BOUNDARY.md §1, §12). NVD is the public
# source that does list them, queryable by CPE without an API key.
#
# Network footprint (see SYSTEM-BOUNDARY.md §8): exactly one HTTPS GET per
# security-check run, to services.nvd.nist.gov, carrying ONLY the FFmpeg
# version string as a CPE name -- no file names, paths, transcripts, tokens,
# or package inventory. Same on-demand/24h-cached, failure-tolerant contract as
# the OSV/PyPI/HF calls in this module: a timeout/offline/HTTP error/garbled
# body yields one "info" finding saying the check did not run (never a
# clean-looking result, never an exception), and the rest of the scan is
# unaffected. Unauthenticated NVD allows ~5 requests / 30 s; one request per
# run stays far below that.
NVD_CVE_API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
NVD_TIMEOUT_SECONDS = 10
_NVD_MAX_RESPONSE_BYTES = 8 * 1024 * 1024  # a 25-CVE answer is ~100 KB; cap a hostile/garbled one
_FFMPEG_TOP_CVES_SHOWN = 5
_FFMPEG_VERSION_RE = re.compile(r"^\d+(?:\.\d+){1,3}$")


def _ffmpeg_cpe_version(raw):
    """Normalizes av.ffmpeg_version_info to a plain dotted version ("8.1.2"),
    or None if it isn't one (a git/dev build like "N-12345-gabcdef", an empty
    string, a non-string). Anything unrecognized is NOT sent to NVD: a wrong
    guess would produce a confidently wrong CVE list, and the value goes into
    a request URL."""
    if not isinstance(raw, str):
        return None
    v = raw.strip()
    if v[:1] in ("n", "N", "v", "V"):
        v = v[1:]
    return v if _FFMPEG_VERSION_RE.match(v) else None


def _nvd_best_cvss(cve):
    """Highest base score across every CVSS entry NVD publishes for one CVE
    (v4.0/v3.1/v3.0/v2), or None. Deliberately "highest published", not "the
    primary one": NVD often carries only a CNA-supplied secondary score for a
    fresh CVE, and this is a triage ordering, not a verdict."""
    best = None
    metrics = cve.get("metrics") or {}
    for key in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        for entry in metrics.get(key) or []:
            score = (entry.get("cvssData") or {}).get("baseScore")
            if isinstance(score, (int, float)) and (best is None or score > best):
                best = float(score)
    return best


def fetch_ffmpeg_cves_from_nvd(cpe_version, timeout=NVD_TIMEOUT_SECONDS):
    """Asks NVD which CVEs it matches to FFmpeg `cpe_version` (e.g. "8.1.2").

    Returns (result, error). `result` is None on failure, otherwise
    {"total": int, "cves": [{"id", "score", "published"}...] (worst score
    first), "as_of": NVD's own response timestamp or None}. `error` is a
    short message when `result` is None. Never raises -- see the module note
    above for the network contract.

    NVD's CPE match is a *candidate* list, not proof of exposure: it can
    include entries written against FFmpeg git-master (date-style version
    bounds) or CVEs still "awaiting analysis", and it says nothing about
    whether the vulnerable component is reachable from this app. The finding
    built from it says so.
    """
    cpe = f"cpe:2.3:a:ffmpeg:ffmpeg:{cpe_version}:*:*:*:*:*:*:*"
    url = f"{NVD_CVE_API_URL}?{urllib.parse.urlencode({'cpeName': cpe}, safe=':*')}"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(_NVD_MAX_RESPONSE_BYTES)
        data = json.loads(body.decode("utf-8"))
        vulns = data["vulnerabilities"]
        cves = []
        for item in vulns:
            cve = item["cve"]
            cves.append({
                "id": str(cve["id"]),
                "score": _nvd_best_cvss(cve),
                "published": str(cve.get("published", ""))[:10],
            })
        total = data.get("totalResults", len(cves))
        if not isinstance(total, int):
            total = len(cves)
        as_of = data.get("timestamp")
    except Exception as e:  # offline, timeout, HTTP 403/429/5xx, malformed JSON/shape
        logger.warning("NVD FFmpeg CVE lookup failed for %s: %s", cpe_version, e)
        return None, f"{type(e).__name__}: {e}"
    cves.sort(key=lambda c: (c["score"] is None, -(c["score"] or 0.0), c["id"]))
    return {"total": max(total, len(cves)), "cves": cves, "as_of": as_of if isinstance(as_of, str) else None}, None


def build_ffmpeg_cve_findings(engines, offline=False):
    """GUI findings for the FFmpeg-CVE check; `engines` is check_runtime_engines()'s
    result. Returns [] when there is nothing to say: `av` isn't importable
    (the av_missing finding already covers that) or NVD lists no CVE.
    With `offline=True` no NVD request is made: a recognized version yields one
    info finding "skipped: offline mode" instead (never [], which would read as
    "no CVEs").

    Severity is "info" on purpose, not "warning": the list is unverified
    candidate matches (see fetch_ffmpeg_cves_from_nvd), there is no fix this
    project can apply (only a PyAV wheel with a patched FFmpeg does), and the
    user accepted this risk for untrusted video on 2026-09-20
    (SECURITY-TRUST-BOUNDARY.md §12) -- a permanent amber card would only
    train people to ignore the panel. It still shows in the findings list,
    with the worst CVEs named, so it can't be missed.
    """
    if engines.get("av_error") or "ffmpeg_version" not in engines:
        return []
    av_version = engines.get("av_version", "unknown")
    raw_version = engines.get("ffmpeg_version")
    cpe_version = _ffmpeg_cpe_version(raw_version)

    def _finding(fid, title, explanation, manual_action):
        return {
            "id": fid,
            "severity": "info",
            "title": title,
            "explanation": explanation,
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": manual_action,
            "manual_url": "https://pypi.org/project/av/#history",
            "risky": False,
        }

    if cpe_version is None:
        return [_finding(
            "ffmpeg_cve_check_skipped",
            "FFmpeg CVE lookup skipped — bundled FFmpeg version not recognized",
            f"av {av_version} reports its bundled FFmpeg as {raw_version!r}, which isn't a plain "
            f"release version, so it was not sent to NVD (a guessed version would give a "
            f"confidently wrong list). The FFmpeg inside the av wheel is not covered by "
            f"pip-audit/OSV.",
            "Check the bundled FFmpeg's CVEs manually against the release it was built from.",
        )]

    if offline:
        return [_offline_skipped_finding(
            "ffmpeg_cve_check_skipped_offline",
            "FFmpeg CVE lookup skipped — offline mode",
            f"The NVD lookup for FFmpeg {cpe_version} (bundled in av {av_version}) was not made. "
            f"pip-audit/OSV can't see the FFmpeg inside the av wheel either, so its known CVEs "
            f"were NOT checked.",
        )]

    result, error = fetch_ffmpeg_cves_from_nvd(cpe_version)
    if result is None:
        return [_finding(
            "ffmpeg_cve_check_failed",
            "FFmpeg CVE lookup didn't run",
            f"Could not query NVD for FFmpeg {cpe_version} (bundled in av {av_version}): {error}. "
            f"This is not the same as \"no known CVEs\" — pip-audit/OSV can't see the FFmpeg "
            f"inside the av wheel either. Only the version string \"{cpe_version}\" is ever sent, "
            f"and only by this check.",
            "Check your internet connection and re-run the security check.",
        )]
    if not result["cves"]:
        return []

    top = result["cves"][:_FFMPEG_TOP_CVES_SHOWN]
    top_text = "; ".join(
        f"{c['id']} (CVSS {c['score']:g})" if c["score"] is not None else f"{c['id']} (no CVSS yet)"
        for c in top
    )
    more = result["total"] - len(top)
    as_of = f" as of {result['as_of'][:10]}" if result.get("as_of") else ""
    return [_finding(
        "ffmpeg_cves",
        f"FFmpeg {cpe_version} (bundled in av {av_version}) — {result['total']} CVE(s) listed by NVD",
        f"NVD's CPE data{as_of} lists {result['total']} CVE(s) for FFmpeg {cpe_version}, the decoder "
        f"library inside the av wheel that opens every audio/video file you transcribe. "
        f"Highest scores: {top_text}" + (f"; and {more} more." if more > 0 else ".") + " "
        f"[VERIFY] These are candidate matches by NVD's CPE data — not confirmed reachable or "
        f"exploitable in this build (some may target FFmpeg git-master or hardware decoders this app "
        f"never uses). pip-audit/OSV cannot see them. Practical exposure: a crafted file from an "
        f"untrusted source; the app already restricts decoding to real audio/video container formats "
        f"and to local files only (no network protocols), but no fix exists from this project's side. "
        f"av is pinned (FRAGILE_PACKAGES) so this doesn't change by accident.",
        "Avoid transcribing video/audio from untrusted sources. When PyAV ships a wheel bundling a "
        "patched FFmpeg, upgrade av deliberately, then regenerate the pinned baseline.",
    )]


def check_gated_model_access(repo):
    """True/False — whether access exists; None — couldn't check (no token/network)."""
    token = hf_token.get_hf_token_for_request()  # see check_hf_token_scope() for why
    if not token:
        return None
    req = urllib.request.Request(
        f"https://huggingface.co/api/models/{repo}",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10):
            return True
    except urllib.error.HTTPError as e:
        return False if e.code in (401, 403) else None
    except Exception:
        return None


def check_long_paths_enabled():
    """True/False, or None if it couldn't be read (not Windows / no registry key)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            value, _ = winreg.QueryValueEx(key, "LongPathsEnabled")
            return bool(value)
    except Exception:
        return None


def check_hf_cache():
    """Size of the Hugging Face model cache, a per-repo size breakdown, and
    free space on its disk.

    Prefers `huggingface_hub.scan_cache_dir()` (the same source of truth
    `huggingface-cli scan-cache`/`delete-cache` use) over a raw directory
    walk: it's the only way to get a per-repo breakdown (repo_id, size,
    last-accessed) rather than just one aggregate byte count, which is what
    actually lets the "large_hf_cache" finding below name specific repos
    worth cleaning up instead of just reporting a number with nothing to
    act on. Confirmed empirically against this project's own cache
    (huggingface_hub 1.27.0, 2026-08-30): ~0.23s cold, ~5ms on a repeat call
    within the same process -- negligible next to every other network-bound
    check this module already runs.

    Falls back to the old os.walk-based total (no per-repo breakdown) if
    scan_cache_dir() raises for anything -- corrupted cache index, an
    unreadable file, or huggingface_hub itself failing to import. Same
    fail-open spirit as _is_repo_cached in transcribe_with_speakers.py: an
    inability to get the detailed answer still reports SOME size number
    rather than silently reporting nothing at all.
    """
    hf_home = os.environ.get("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface")
    hub_dir = os.path.join(hf_home, "hub")

    total_size = None
    repos = []
    try:
        import huggingface_hub
        cache_info = huggingface_hub.scan_cache_dir()
        total_size = cache_info.size_on_disk
        repos = sorted(
            (
                {
                    "repo_id": repo.repo_id,
                    "size_gb": round(repo.size_on_disk / (1024 ** 3), 2),
                    "last_accessed": repo.last_accessed,
                }
                for repo in cache_info.repos
            ),
            key=lambda r: -r["size_gb"],
        )
    except Exception as e:
        logger.warning("scan_cache_dir() failed, falling back to a raw directory walk: %s", e)

    if total_size is None:
        total_size = 0
        if os.path.isdir(hub_dir):
            for root, _dirs, files in os.walk(hub_dir):
                for f in files:
                    try:
                        total_size += os.path.getsize(os.path.join(root, f))
                    except OSError:
                        pass

    free_gb = None
    disk_probe = hf_home if os.path.isdir(hf_home) else os.path.expanduser("~")
    try:
        free_gb = round(shutil.disk_usage(disk_probe).free / (1024 ** 3), 1)
    except Exception:
        pass
    return {
        "cache_gb": round(total_size / (1024 ** 3), 1),
        "free_gb": free_gb,
        "cache_dir": hub_dir,
        "repos": repos,  # [] on scan_cache_dir() failure -- see fallback above
    }


def _load_pinned_baseline():
    """Returns (baseline, error). `baseline` is None (not an error) if
    PINNED_BASELINE_PATH doesn't exist yet -- a fresh checkout that hasn't
    run `security_check.py --update-pinned-baseline` yet, see
    check_pinned_versions() below for why that's not itself a violation.
    `error` is a message if the file exists but couldn't be parsed
    (corrupted/hand-edited-wrong)."""
    if not os.path.isfile(PINNED_BASELINE_PATH):
        return None, None
    try:
        with open(PINNED_BASELINE_PATH, encoding="utf-8") as f:
            return json.load(f), None
    except Exception as e:
        return None, str(e)


def generate_pinned_baseline(offline=False):
    """(Re)writes PINNED_BASELINE_PATH from whichever FRAGILE_PACKAGES are
    currently installed in venv312 and venv_gui -- i.e. captures "what's
    installed right now" as the new known-good snapshot that
    check_pinned_versions() will compare future runs against.

    Deliberately NOT run automatically on first use (a first-seen/self-
    learning baseline was considered and rejected -- see HANDOFF.md backlog
    item 1's design discussion: capturing a snapshot right after an
    already-happened accidental regression would silently bake the broken
    state in as "expected", and there'd be no natural moment to prompt a
    re-baseline after a real deliberate upgrade). This is invoked by hand
    only, via `security_check.py --update-pinned-baseline` (see main()) --
    ideally right after confirming the environment actually works (a real
    transcription run succeeded), not right after `pip install`.

    Returns (baseline_dict, error) -- error is a message if either venv's
    package list or the write itself failed; nothing is written in that case.
    """
    installed_312, error_312 = get_installed_versions(VENV_PYTHON, offline=offline)
    if error_312:
        return None, f"Could not list venv312 packages: {error_312}"
    installed_gui, error_gui = get_installed_versions(VENV_GUI_PYTHON, offline=offline)
    if error_gui:
        return None, f"Could not list venv_gui packages: {error_gui}"

    # Generic over both venvs: venv_gui's pins (llama_cpp_python, and since
    # 2026-11-12 nvidia-cublas/nvidia-cuda-nvrtc) come from the same
    # FRAGILE_PACKAGES, no changes needed here or in check_pinned_versions().
    baseline = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Known-good snapshot of FRAGILE_PACKAGES' installed versions, written by "
            "hand via `security_check.py --update-pinned-baseline`. Regenerate only "
            "after confirming the environment actually works -- never automatically, "
            "and never right after a `pip install` you haven't verified yet. Drift from "
            "this snapshot is reported by check_pinned_versions() in security_check.py. "
            "Most entries are pinned for GPU/CUDA compatibility; `av` is pinned because "
            "its bundled FFmpeg changes with the wheel -- upgrade deliberately once a "
            "patched wheel exists (see PIN_REASONS in security_check.py)."
        ),
        "venvs": {
            "venv312": {name: installed_312[name] for name in sorted(FRAGILE_PACKAGES) if name in installed_312},
            "venv_gui": {name: installed_gui[name] for name in sorted(FRAGILE_PACKAGES) if name in installed_gui},
        },
    }
    try:
        with open(PINNED_BASELINE_PATH, "w", encoding="utf-8") as f:
            json.dump(baseline, f, indent=2, sort_keys=True, ensure_ascii=False)
            f.write("\n")
    except Exception as e:
        return None, f"Could not write {PINNED_BASELINE_PATH}: {e}"
    return baseline, None


def check_pinned_versions(installed, installed_error, venv_label):
    """Compares currently installed versions of this project's deliberately-
    pinned, hardware/compatibility-sensitive packages (FRAGILE_PACKAGES)
    against the snapshot in PINNED_BASELINE_PATH -- catches an accidental
    version rollback (or unplanned upgrade) of e.g. torch/ctranslate2/
    nvidia-cudnn-cu12 that silently breaks GPU acceleration or reintroduces
    an already-solved bug (see CLAUDE.md and the whisper-cuda-troubleshooting
    skill for why each of these is pinned in the first place).

    Fails open at every stage, per HANDOFF.md backlog item 1's own framing:
    a missing baseline, a corrupt baseline, or a failed `pip list` each
    produce at most one "info"-severity finding explaining why the check
    didn't run -- "nothing to compare against" is never itself reported as
    a violation, and this never raises or blocks a run.

    `installed`/`installed_error` are the caller's own get_installed_versions()
    result -- passed in rather than fetched here so build_findings() (venv312)
    can reuse the call it already makes at the top of the function instead of
    running `pip list` twice.
    """
    baseline, baseline_error = _load_pinned_baseline()
    if baseline_error:
        return [{
            "id": f"pinned_baseline_unreadable:{venv_label}",
            "severity": "info",
            "title": f"Could not read the pinned-package baseline ({venv_label})",
            "explanation": (
                f"{PINNED_BASELINE_PATH} exists but couldn't be parsed: {baseline_error}. "
                f"Version-rollback detection for {venv_label} did not run this time."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": f"Fix or regenerate it: {VENV_PYTHON} security_check.py --update-pinned-baseline",
            "manual_url": None, "risky": False,
            "venv": venv_label,
        }]
    if baseline is None:
        return [{
            "id": f"pinned_baseline_missing:{venv_label}",
            "severity": "info",
            "title": "No pinned-package baseline yet — version-rollback detection is not active",
            "explanation": (
                "This check compares the installed versions of packages pinned for GPU/CUDA "
                "compatibility (FRAGILE_PACKAGES in security_check.py) against a saved "
                "snapshot, to catch an accidental rollback. No snapshot has been generated yet "
                "— this is not itself a problem, just nothing to compare against so far."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": f"Generate it once the current setup is known-good: {VENV_PYTHON} security_check.py --update-pinned-baseline",
            "manual_url": None, "risky": False,
            "venv": venv_label,
        }]

    if "venvs" not in baseline:
        return [{
            "id": f"pinned_baseline_unreadable:{venv_label}",
            "severity": "info",
            "title": f"Pinned-package baseline has no \"venvs\" key ({venv_label})",
            "explanation": (
                f"{PINNED_BASELINE_PATH} is valid JSON but is missing the top-level "
                f"\"venvs\" key the rest of this check expects -- likely a hand-edit gone "
                f"wrong, or an older/newer, incompatible schema. Version-rollback detection "
                f"for {venv_label} did not run this time."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": f"Fix or regenerate it: {VENV_PYTHON} security_check.py --update-pinned-baseline",
            "manual_url": None, "risky": False,
            "venv": venv_label,
        }]

    pinned = (baseline.get("venvs") or {}).get(venv_label) or {}
    if not pinned:
        return []  # nothing pinned for this venv (venv_gui today) -- nothing to check

    if installed_error:
        return [{
            "id": f"pinned_check_failed:{venv_label}",
            "severity": "info",
            "title": f"Could not check pinned-package versions ({venv_label})",
            "explanation": f"pip list failed: {installed_error}.",
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": f"Check that `pip list --format json` runs cleanly for {venv_label}, then re-run the security check.",
            "manual_url": None, "risky": False,
            "venv": venv_label,
        }]

    fix_python = VENV_PYTHON if venv_label == "venv312" else VENV_GUI_PYTHON
    findings = []
    for name, expected in sorted(pinned.items()):
        actual = installed.get(name)
        if actual == expected:
            continue

        reason = PIN_REASONS.get(name)
        if actual is None:
            title = f"{name} is pinned to {expected} in the baseline but is no longer installed ({venv_label})"
            explanation = (
                f"{name} was recorded as {expected} in the last known-good snapshot "
                f"({PINNED_BASELINE_PATH}), but pip no longer reports it as installed at all "
                f"in {venv_label}. "
                + (f"This package is pinned deliberately: {reason}."
                   if reason else
                   "This package is pinned deliberately for GPU/CUDA "
                   "compatibility: this project's GPU stack was verified working only "
                   "at the versions recorded in the snapshot.")
            )
        else:
            title = f"{name} version drifted from the pinned baseline ({venv_label}): {expected} -> {actual}"
            explanation = (
                f"{name} is pinned to {expected} in the last known-good snapshot "
                f"({PINNED_BASELINE_PATH}), but {actual} is installed now in {venv_label}. "
                + (f"This version was chosen deliberately: {reason}. "
                   if reason else
                   "This version was chosen deliberately for GPU/CUDA compatibility on this "
                   "machine — an unexpected version (higher or lower) can silently break GPU "
                   "acceleration or reintroduce an already-solved compatibility bug. ")
                + f"If this was a deliberate, verified "
                f"upgrade, regenerate the baseline instead of reverting: "
                f"{VENV_PYTHON} security_check.py --update-pinned-baseline"
            )

        if name in TORCH_MANUAL_REINSTALL_ONLY:
            findings.append({
                "id": f"pinned_drift:{venv_label}:{name}",
                "severity": "critical",
                "title": title,
                "explanation": explanation + (
                    " torch/torchaudio's CUDA build isn't on the default PyPI index, so a plain "
                    "`pip install` here could silently install the wrong (CPU-only or "
                    "mismatched-CUDA) build instead of fixing it — same reasoning as the "
                    "torch_cpu_only finding above. This needs a manual, deliberate reinstall."
                ),
                "fix_type": "manual", "fix_command": None, "fix_label": None,
                "manual_action": f"Reinstall {name} {expected} from the correct CUDA index.",
                "manual_url": "https://pytorch.org/get-started/locally/",
                "risky": True,
                "venv": venv_label,
            })
        else:
            findings.append({
                "id": f"pinned_drift:{venv_label}:{name}",
                "severity": "critical",
                "title": title,
                "explanation": explanation,
                "fix_type": "auto",
                "fix_command": [fix_python, "-m", "pip", "install", f"{name}=={expected}", "--force-reinstall"],
                "fix_label": f"Reinstall {name} to the baseline version {expected}",
                "manual_action": None, "manual_url": None,
                "risky": True,
                "venv": venv_label,
            })

    return findings


def _parse_version(v):
    try:
        return Version(v)
    except (InvalidVersion, TypeError):
        return None


def _path_scan_target(scan_args):
    """The site-packages directory a `["--path", <dir>]` pip-audit invocation
    targets, or None for a `["--local"]` scan (its own running environment,
    which always exists by construction). Used to sanity-check the target
    before trusting an empty pip-audit result as "scanned, found nothing"."""
    if len(scan_args) == 2 and scan_args[0] == "--path":
        return scan_args[1]
    return None


def _build_pip_audit_findings(scan_args, fix_venv_python, venv_label, outdated, offline=False):
    """Runs pip-audit for one venv and returns its GUI finding dicts.

    `offline=True`: pip-audit is NOT run (it has no offline mode -- its OSV
    service is the network call, and it would also feed api.osv.dev severity
    lookups); one info "skipped: offline mode" finding is returned instead.

    Shared by build_findings() (venv312, via `scan_args=["--local"]`) and
    main() (venv_gui, via `scan_args=["--path", VENV_GUI_SITE_PACKAGES]`) —
    see run_pip_audit() for why the scan target varies but the running
    interpreter (VENV_PYTHON) doesn't.

    Each finding is tagged `"venv": venv_label` and its `"id"` is prefixed
    with the label, since the same package name (or none at all, for the
    pip_audit_failed sentinel) can otherwise collide between the two venvs'
    finding lists once they're merged into one array.
    """
    findings = []

    if offline:
        return [_offline_skipped_finding(
            f"pip_audit_skipped_offline:{venv_label}",
            f"Vulnerability check skipped — offline mode ({venv_label})",
            f"pip-audit sends the installed package names and versions of {venv_label} to osv.dev, "
            f"so it was not run: known vulnerabilities in installed packages were NOT checked. "
            f"The local checks (known-compromised versions, pinned-version drift) still ran.",
            venv=venv_label,
        )]

    # A `--path` scan of a venv that hasn't been created yet (fresh checkout
    # before `python -m venv venv_gui` + install) or whose site-packages is
    # still empty (venv created, dependencies not installed yet) makes
    # pip-audit exit 0 with an empty dependency list — verified against the
    # real binary 2026-08-28 (`pip_audit --path <missing-or-empty-dir> -s osv
    # --format json` prints `{"dependencies": [], "fixes": []}` and exits 0).
    # That's indistinguishable, from the JSON alone, from "scanned N
    # packages, 0 vulnerable" — reporting it as a clean scan would be a false
    # sense of security. Catch it here, before ever calling pip-audit.
    path_target = _path_scan_target(scan_args)
    if path_target is not None:
        try:
            venv_ready = os.path.isdir(path_target) and bool(os.listdir(path_target))
        except OSError:
            venv_ready = False
        if not venv_ready:
            findings.append({
                "id": f"venv_not_ready:{venv_label}",
                "severity": "info",
                "title": f"{venv_label} not found or empty — vulnerability scan skipped",
                "explanation": (
                    f"{path_target} doesn't exist yet or has no installed packages. "
                    f"The vulnerability scan for {venv_label} did not run — this is "
                    f"not the same thing as a clean scan."
                ),
                "fix_type": "manual",
                "fix_command": None, "fix_label": None,
                "manual_action": f"Create {venv_label} and install its dependencies, then re-run the security check.",
                "manual_url": None, "risky": False,
                "venv": venv_label,
            })
            return findings

    # The version actually available on PyPI for each package — from
    # `pip list --outdated`. Needed so we don't trust the "fix_versions"
    # from an OSV advisory literally: they sometimes list versions that
    # were never published on PyPI (see the fix_actually_published check below).
    latest_available = {
        _normalize_pkg_name(p["name"]): p.get("latest_version")
        for p in (outdated or []) if isinstance(p, dict) and p.get("name")
    }

    audit = run_pip_audit(scan_args)
    if audit.get("error"):
        findings.append({
            "id": f"pip_audit_failed:{venv_label}",
            "severity": "info",
            "title": f"Vulnerability check didn't run ({venv_label})",
            "explanation": audit["error"],
            "fix_type": "manual",
            "fix_command": None, "fix_label": None,
            "manual_action": "Check that the pip-audit package is installed and there's an internet connection.",
            "manual_url": None, "risky": False,
            "venv": venv_label,
        })
        return findings

    osv_cache = {}
    for pkg in audit.get("vulnerable_packages", []):
        name = pkg.get("name", "")
        version = pkg.get("version", "")
        vulns = pkg.get("vulns", [])
        ids = ", ".join(v.get("id", "") for v in vulns)
        risky = _normalize_pkg_name(name) in FRAGILE_PACKAGES

        vuln_id_set = {v.get("id", "") for v in vulns} | {
            a for v in vulns for a in v.get("aliases", [])
        }
        severity = classify_pip_audit_severity(vuln_id_set, osv_cache)

        claimed_fix_versions = sorted(
            {fv for v in vulns for fv in v.get("fix_versions", [])},
            key=lambda fv: _parse_version(fv) or Version("0"),
        )

        # The real ceiling of what can be installed right now: if the
        # package isn't in the outdated list, pip considers the installed
        # version current, meaning there's nothing newer on PyPI.
        real_latest = latest_available.get(_normalize_pkg_name(name), version)
        real_latest_v = _parse_version(real_latest)
        publishable = [
            fv for fv in claimed_fix_versions
            if (pv := _parse_version(fv)) is not None
            and real_latest_v is not None and pv <= real_latest_v
        ]
        target = max(publishable, key=_parse_version) if publishable else None

        if target:
            findings.append({
                "id": f"vuln:{venv_label}:{name}",
                "severity": severity,
                "title": f"{name} {version} — known vulnerability ({ids})",
                "explanation": (
                    f"The installed version {name} {version} has a documented "
                    f"vulnerability. Updating to {target} fixes it."
                    + ((f"\nWARNING: this project's version of {name} is pinned deliberately: "
                        f"{PIN_REASONS[_normalize_pkg_name(name)]}."
                        if _normalize_pkg_name(name) in PIN_REASONS else
                        f"\nWARNING: this project's version of {name} was chosen deliberately "
                        f"for a specific GPU/CUDA configuration — updating may break "
                        f"GPU functionality.") if risky else "")
                ),
                "fix_type": "auto",
                "fix_command": [fix_venv_python, "-m", "pip", "install", f"{name}>={target}"],
                "fix_label": f"Update {name} to {target}",
                "manual_action": None, "manual_url": None,
                "risky": risky,
                "venv": venv_label,
            })
        elif claimed_fix_versions:
            # The advisory names a fix version, but it doesn't exist on
            # PyPI (the actual latest published one is real_latest).
            # An "auto" button with that version would be pointless:
            # pip install wouldn't find anything.
            claimed = claimed_fix_versions[-1]
            findings.append({
                "id": f"vuln:{venv_label}:{name}",
                "severity": severity,
                "title": f"{name} {version} — known vulnerability ({ids}), fix not published",
                "explanation": (
                    f"The vulnerability is confirmed. The advisory claims a fix version {claimed}, "
                    f"but that version doesn't exist on PyPI (the latest published is "
                    f"{real_latest}). The patch most likely exists only in the repository and "
                    f"hasn't been released yet."
                ),
                "fix_type": "manual",
                "fix_command": None, "fix_label": None,
                "manual_action": f"Periodically check whether a fix version for {name} has been released.",
                "manual_url": f"https://pypi.org/project/{name}/#history",
                "risky": False,
                "venv": venv_label,
            })
        else:
            findings.append({
                "id": f"vuln:{venv_label}:{name}",
                "severity": severity,
                "title": f"{name} {version} — known vulnerability ({ids}), no fix yet",
                "explanation": (
                    f"The vulnerability is confirmed, but a patch hasn't been released yet. "
                    f"Keep an eye on package updates."
                ),
                "fix_type": "manual",
                "fix_command": None, "fix_label": None,
                "manual_action": f"Periodically check whether a fix version for {name} has been released.",
                "manual_url": f"https://pypi.org/project/{name}/#history",
                "risky": False,
                "venv": venv_label,
            })

    return findings


def build_findings(output_dir, outdated=None, offline=False):
    findings = []
    installed, installed_error = get_installed_versions(offline=offline)
    if installed_error:
        findings.append({
            "id": "installed_versions_unavailable",
            "severity": "warning",
            "title": "Could not list installed packages (pip list failed)",
            "explanation": (
                f"pip list failed: {installed_error}. The known-compromised-version "
                f"and untracked-sibling-vulnerability checks below rely on a positive "
                f"match against the installed package list and could not run as a "
                f"result — this is not the same as those checks finding nothing. "
                f"Findings elsewhere that also depend on this list (e.g. the CUDA12 "
                f"runtime check) may be unreliable until this is resolved."
            ),
            "fix_type": "manual",
            "fix_command": None, "fix_label": None,
            "manual_action": "Check that `pip list --format json` runs cleanly in venv312, then re-run the security check.",
            "manual_url": None, "risky": False,
        })

    # 1. Known compromised versions — highest priority
    for name, bad_versions in KNOWN_MALICIOUS_VERSIONS.items():
        v = installed.get(name)
        if v in bad_versions:
            safe = SAFE_VERSION_OVERRIDE.get(name)
            findings.append({
                "id": f"malicious:{name}",
                "severity": "critical",
                "title": f"{name} {v} — confirmed compromised version",
                "explanation": (
                    f"Version {v} of package {name} contains malicious code that got in "
                    f"through a compromised publisher account on PyPI. The code may have "
                    f"run automatically on import and stolen local tokens/keys "
                    f"from this machine."
                ),
                "fix_type": "auto" if safe else "manual",
                "fix_command": [VENV_PYTHON, "-m", "pip", "install", f"{name}=={safe}"] if safe else None,
                "fix_label": f"Reinstall {name} to the safe version {safe}" if safe else None,
                "manual_action": None if safe else f"Remove {name} manually: no auto-update command is known.",
                "manual_url": None,
                "risky": False,
            })

    # 1b. Pinned package version drift (rollback/unplanned-upgrade detection
    # against the known-good snapshot) — see check_pinned_versions() and
    # HANDOFF.md backlog item 1.
    findings.extend(check_pinned_versions(installed, installed_error, "venv312"))

    # 2. Indicators of compromise on disk — manual action only
    for path in KNOWN_IOC_PATHS:
        if os.path.exists(path):
            findings.append({
                "id": f"ioc:{path}",
                "severity": "critical",
                "title": "Found a sign of compromise on disk",
                "explanation": (
                    f"Found the folder {path} — an indicator that an infected version "
                    f"of the package was once installed and ran on this machine. "
                    f"This can't be safely auto-fixed."
                ),
                "fix_type": "manual",
                "fix_command": None,
                "fix_label": None,
                "manual_action": (
                    "Rotate HF_TOKEN and any other passwords/keys that may have been "
                    "on this machine, then rebuild the venv from scratch."
                ),
                "manual_url": "https://huggingface.co/settings/tokens",
                "risky": False,
            })

    # 3. Vulnerabilities from pip-audit (venv312 — the CUDA/torch engine env)
    findings.extend(_build_pip_audit_findings(["--local"], VENV_PYTHON, "venv312", outdated, offline=offline))

    # 3b. Vulnerable sibling package pip-audit/OSV can't see (see
    # KNOWN_UNTRACKED_SIBLING_VULNS above for how this was confirmed)
    for name, info in KNOWN_UNTRACKED_SIBLING_VULNS.items():
        v = installed.get(name)
        if v is None:
            continue
        vv = _parse_version(v)
        ceiling = _parse_version(info["max_affected_version"])
        if vv is not None and ceiling is not None and vv <= ceiling:
            findings.append({
                "id": f"untracked_sibling_vuln:{name}",
                "severity": "critical",
                "title": f"{name} {v} — same unpatched vulnerability as lightning ({info['vuln_ids']}), not reported by pip-audit",
                "explanation": (
                    f"pip-audit/OSV do not flag {name} because the advisory {info['vuln_ids']} "
                    f"only lists the \"lightning\" PyPI package as affected. But {name} {v} is a "
                    f"direct dependency of lightning in this venv, and its "
                    f"_load_state/_instantiator code in core/saving.py was manually confirmed "
                    f"to be byte-identical to lightning's vulnerable code. No fix is published "
                    f"for this either — treat it as equally affected."
                ),
                "fix_type": "manual",
                "fix_command": None, "fix_label": None,
                "manual_action": f"No auto-fix: no patched version of {name} exists yet. Track it alongside lightning.",
                "manual_url": f"https://pypi.org/project/{name}/#history",
                "risky": False,
            })

    # 4. HF token
    hf = check_hf_token_scope(offline=offline)
    if hf.get("status") == "skipped_offline":
        # One finding covers both HF network checks: token validation and (which
        # needs a validated token) the gated-model access check in step 9.
        findings.append(_offline_skipped_finding(
            "hf_check_skipped_offline",
            "Hugging Face token and gated-model checks skipped — offline mode",
            "A Hugging Face token is set, but validating it (its role/permissions) and checking access to the "
            "gated diarization models need the Hugging Face API, so neither was done. A revoked "
            "token or missing model-terms acceptance would NOT be detected by this run.",
        ))
    elif hf.get("status") == "not_set":
        findings.append({
            "id": "hf_token_missing",
            "severity": "info",
            "title": "No Hugging Face token found",
            "explanation": (
                "Without a token, gated diarization models won't download. Scribby looks for "
                "the HF_TOKEN environment variable first, then for the token file that "
                "`hf auth login` saves."
            ),
            "fix_type": "manual",
            "fix_command": None, "fix_label": None,
            "manual_action": HF_TOKEN_SETUP_HINT,
            "manual_url": "https://huggingface.co/settings/tokens",
            "risky": False,
        })
    elif hf.get("status") == "error":
        findings.append({
            "id": "hf_token_invalid",
            "severity": "warning",
            "title": "Hugging Face token is set, but validation failed",
            "explanation": (
                f"The request to the Hugging Face API failed: {hf.get('error')}. "
                f"The token may be expired/revoked, or there's no network."
            ),
            "fix_type": "manual",
            "fix_command": None, "fix_label": None,
            "manual_action": (
                "Check your internet connection; if the token was revoked, create a new one and "
                "replace the old one (" + HF_TOKEN_REPLACE_HINT + ")."
            ),
            "manual_url": "https://huggingface.co/settings/tokens",
            "risky": False,
        })
    elif hf.get("status") == "ok" and hf.get("role") == "fineGrained" and hf.get("broader_than_read"):
        perms = ", ".join(hf.get("fine_grained_permissions", [])) or "unknown"
        findings.append({
            "id": "hf_token_scope",
            "severity": "warning",
            "title": "Hugging Face token (fine-grained) includes write permissions — broader than needed",
            "explanation": (
                f"This token's granted permissions include: {perms}. Read-only access is "
                f"enough for downloading models. A broader token is unnecessary risk if it leaks."
            ),
            "fix_type": "manual",
            "fix_command": None, "fix_label": None,
            "manual_action": "Create a new fine-grained token with only \"Read access to contents of all repos\" (or the classic Read role) and replace the current one with it (" + HF_TOKEN_REPLACE_HINT + ").",
            "manual_url": "https://huggingface.co/settings/tokens",
            "risky": False,
        })
    elif hf.get("status") == "ok" and hf.get("role") not in ("read", "fineGrained", None):
        findings.append({
            "id": "hf_token_scope",
            "severity": "warning",
            "title": f"Hugging Face token has the role \"{hf.get('role')}\" — broader than needed",
            "explanation": (
                "Read-only access is enough for downloading models. A broader "
                "token is unnecessary risk if it leaks."
            ),
            "fix_type": "manual",
            "fix_command": None, "fix_label": None,
            "manual_action": "Create a new token with the Read role and replace the current one with it (" + HF_TOKEN_REPLACE_HINT + ").",
            "manual_url": "https://huggingface.co/settings/tokens",
            "risky": False,
        })

    # 5. Result folder — cloud sync
    if output_dir:
        lowered = output_dir.lower()
        for marker in CLOUD_SYNC_MARKERS:
            if marker in lowered:
                findings.append({
                    "id": "cloud_sync",
                    "severity": "warning",
                    "title": "Result folder is a synced cloud folder",
                    "explanation": (
                        f"The path looks like a {marker} folder — transcripts may automatically "
                        f"sync to the cloud. If the recordings are sensitive, save locally instead."
                    ),
                    "fix_type": "manual",
                    "fix_command": None, "fix_label": None,
                    "manual_action": "Choose a different save folder (the \"Browse\" button next to \"Save to\").",
                    "manual_url": None,
                    "risky": False,
                })
                break

    # 6. CUDA12 runtime for ctranslate2 — a mandatory workaround until
    # ctranslate2 has native CUDA 13 support (see the constants above)
    missing_runtime = [p for p in REQUIRED_CUDA_RUNTIME_PACKAGES if p not in installed]
    cudnn_version = installed.get(CUDNN_PACKAGE)
    if missing_runtime or cudnn_version is None:
        all_missing = missing_runtime + ([CUDNN_PACKAGE] if cudnn_version is None else [])
        findings.append({
            "id": "cuda_runtime_missing",
            "severity": "critical",
            "title": "Missing CUDA12 runtime for ctranslate2: " + ", ".join(all_missing),
            "explanation": (
                "ctranslate2 (the faster-whisper engine) officially doesn't support CUDA 13 "
                "(open issue OpenNMT/CTranslate2#1933) and requires separate CUDA12 packages "
                "alongside torch on CUDA 13. Without them, GPU transcription fails with "
                "\"cublas64_12.dll is not found or cannot be loaded\"."
            ),
            "fix_type": "auto",
            "fix_command": [VENV_PYTHON, "-m", "pip", "install",
                             "nvidia-cublas-cu12", "nvidia-cuda-runtime-cu12", "nvidia-cudnn-cu12>=9,<10"],
            "fix_label": "Install missing CUDA12 packages",
            "manual_action": None, "manual_url": None,
            "risky": True,
        })
    elif _parse_version(cudnn_version) is not None and _parse_version(cudnn_version) >= Version(CUDNN_MAX_VERSION):
        findings.append({
            "id": "cudnn_version_conflict",
            "severity": "critical",
            "title": f"nvidia-cudnn-cu12 {cudnn_version} — this version breaks ctranslate2",
            "explanation": (
                "ctranslate2 in this project runs through the CUDA12 runtime, which requires "
                "nvidia-cudnn-cu12 version < 10 (see the skill, item 3). Version 10+ conflicts with "
                "the cuDNN that torch pulls in under CUDA 13 — CUDNN_STATUS_SUBLIBRARY_VERSION_MISMATCH."
            ),
            "fix_type": "auto",
            "fix_command": [VENV_PYTHON, "-m", "pip", "install", "nvidia-cudnn-cu12>=9,<10", "--force-reinstall"],
            "fix_label": "Roll back nvidia-cudnn-cu12 to a compatible version (<10)",
            "manual_action": None, "manual_url": None,
            "risky": True,
        })

    # 7. Actual functionality of the transcription engines
    engines = check_runtime_engines()
    if engines.get("torch_error"):
        findings.append({
            "id": "torch_missing",
            "severity": "critical",
            "title": "torch fails to import",
            "explanation": engines["torch_error"],
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": "Reinstall torch — the version pinned in this project is 2.13.0+cu130 (see pinned-packages.lock.json).",
            "manual_url": "https://pytorch.org/get-started/locally/", "risky": True,
        })
    elif not engines.get("torch_cuda_build"):
        findings.append({
            "id": "torch_cpu_only",
            "severity": "warning",
            "title": f"torch {engines.get('torch_version')} — build without CUDA (CPU-only)",
            "explanation": (
                "The installed torch has no \"+cuXXX\" suffix — it's a CPU build. "
                "GPU acceleration won't work, even if the graphics card is fine."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": "Reinstall torch with the CUDA index (see pytorch.org/get-started/locally).",
            "manual_url": "https://pytorch.org/get-started/locally/", "risky": True,
        })
    elif engines.get("torch_cuda_matmul_error") or engines.get("torch_cuda_available") is False:
        findings.append({
            "id": "torch_cuda_not_working",
            "severity": "critical",
            "title": f"torch {engines.get('torch_version')} has a CUDA build, but GPU acceleration doesn't actually work",
            "explanation": (
                "The package has a \"+cuXXX\" build tag, but a real check (torch.cuda.is_available() "
                "and a small matmul on the GPU) failed: "
                + (engines.get("torch_cuda_matmul_error") or "torch.cuda.is_available() returned False.")
                + " A CUDA-tagged build alone is not proof it works — this can happen with a driver "
                "too old for this torch/CUDA version, or a GPU architecture torch doesn't support yet."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": (
                "Check the NVIDIA driver version finding above (a driver too old for this torch/CUDA "
                "build is the usual cause); otherwise reinstall torch from the CUDA index at pytorch.org."
            ),
            "manual_url": None, "risky": True,
        })

    if engines.get("ctranslate2_error"):
        findings.append({
            "id": "ctranslate2_missing",
            "severity": "critical",
            "title": "ctranslate2 fails to import",
            "explanation": engines["ctranslate2_error"],
            "fix_type": "auto",
            "fix_command": [VENV_PYTHON, "-m", "pip", "install", "ctranslate2"],
            "fix_label": "Reinstall ctranslate2",
            "manual_action": None, "manual_url": None, "risky": True,
        })
    elif engines.get("ctranslate2_cuda_error") or engines.get("ctranslate2_cuda_devices") == 0:
        findings.append({
            "id": "ctranslate2_no_cuda",
            "severity": "critical",
            "title": "ctranslate2 doesn't see a CUDA device",
            "explanation": (
                "torch may see the GPU fine at the same time — ctranslate2 loads CUDA "
                "through its own, independent mechanism. "
                + (engines.get("ctranslate2_cuda_error") or "get_cuda_device_count() returned 0.")
                + " See the CUDA12 runtime finding above — that's the most common cause."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": (
                "ctranslate2 needs the CUDA 12 runtime from separate pip packages (it does not use "
                "torch's CUDA) — reinstall nvidia-cublas-cu12/nvidia-cuda-runtime-cu12 in venv312."
            ),
            "manual_url": None, "risky": True,
        })

    if engines.get("av_error"):
        findings.append({
            "id": "av_missing",
            "severity": "warning",
            "title": "The av library fails to import",
            "explanation": (
                "av is used as a workaround for torchcodec to decode audio before "
                "diarization (see the skill, item 4). Without it, compressed formats (.m4a/AAC) and video files (.mp4/.mkv/...) won't open."
            ),
            "fix_type": "auto",
            "fix_command": [VENV_PYTHON, "-m", "pip", "install", "av"],
            "fix_label": "Install av",
            "manual_action": None, "manual_url": None, "risky": False,
        })

    # 7b. Known CVEs of the FFmpeg bundled in av (NVD, one version-only
    # request; skipped entirely if av didn't import) -- see
    # build_ffmpeg_cve_findings() for the network contract.
    findings.extend(build_ffmpeg_cve_findings(engines, offline=offline))

    # 8. Minimum NVIDIA driver version for CUDA 13
    driver = check_nvidia_driver()
    driver_v = _parse_version(driver.get("driver_version")) if driver.get("driver_version") else None
    if driver_v is not None and driver_v < Version(MIN_DRIVER_FOR_CUDA13):
        findings.append({
            "id": "driver_too_old",
            "severity": "critical",
            "title": f"NVIDIA driver {driver['driver_version']} is too old for CUDA 13",
            "explanation": (
                f"torch in this project is built for CUDA 13 (+cu130) — it needs a driver "
                f">= {MIN_DRIVER_FOR_CUDA13}. The current {driver['driver_version']} — GPU computation "
                f"most likely won't start."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": "Update the NVIDIA driver via GeForce Experience/the NVIDIA website.",
            "manual_url": "https://www.nvidia.com/Download/index.aspx", "risky": False,
        })

    # 9. Access to gated diarization models — catches GatedRepoError ahead of
    # time, not in the middle of transcription (see the skill, item 5)
    if hf.get("status") == "ok":
        for repo in GATED_MODELS:
            if check_gated_model_access(repo) is False:
                findings.append({
                    "id": f"gated:{repo}",
                    "severity": "critical",
                    "title": f"No access to the model {repo}",
                    "explanation": (
                        "The model is gated by terms of use — they need to be accepted on the "
                        "model page by the same account that owns your Hugging Face token."
                    ),
                    "fix_type": "manual", "fix_command": None, "fix_label": None,
                    "manual_action": "Accept the terms of use on the model page.",
                    "manual_url": f"https://huggingface.co/{repo}", "risky": False,
                })

    # 10. Windows long paths — the HF cache uses deeply nested names
    if check_long_paths_enabled() is False:
        findings.append({
            "id": "long_paths_disabled",
            "severity": "info",
            "title": "Windows long path support is disabled",
            "explanation": (
                "The Hugging Face model cache uses deeply nested paths — without "
                "LongPathsEnabled, downloading large models can fail with access errors "
                "on paths longer than 260 characters."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": (
                "Enable it via the registry: HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem"
                "\\LongPathsEnabled = 1 (requires administrator rights)."
            ),
            "manual_url": None, "risky": False,
        })

    # 11. Disk space and model cache size
    cache = check_hf_cache()
    if cache["free_gb"] is not None and cache["free_gb"] < 5:
        findings.append({
            "id": "low_disk_space",
            "severity": "warning",
            "title": f"Low disk space for the model cache: {cache['free_gb']} GB",
            "explanation": (
                "The large-v3 model is ~3 GB, diarization adds a few hundred MB more. "
                "If space runs out, the download may stop halfway through."
            ),
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": "Free up disk space where the Hugging Face cache lives, or move the cache (the HF_HOME variable).",
            "manual_url": None, "risky": False,
        })
    if cache["cache_gb"] > LARGE_HF_CACHE_THRESHOLD_GB:
        top_repos = cache["repos"][:3]
        if top_repos:
            def _fmt_repo(r):
                size = f"{r['size_gb']} GB"
                if r.get("last_accessed"):
                    last_used = datetime.fromtimestamp(r["last_accessed"]).strftime("%Y-%m-%d")
                    return f"{r['repo_id']} ({size}, last used {last_used})"
                return f"{r['repo_id']} ({size})"
            explanation = (
                f"Largest cached models: {'; '.join(_fmt_repo(r) for r in top_repos)}. "
                "Old, no-longer-used model versions among these may be safe to remove -- "
                "check which ones are still needed before deleting."
            )
            title = (
                f"The Hugging Face cache has grown to {cache['cache_gb']} GB "
                f"across {len(cache['repos'])} cached repo(s)"
            )
        else:
            # scan_cache_dir() failed (see check_hf_cache()'s fallback) -- only
            # the aggregate total survived, no repo-level detail to point at.
            explanation = "Old, no-longer-used model versions may have accumulated in the cache."
            title = f"The Hugging Face cache has grown to {cache['cache_gb']} GB"
        findings.append({
            "id": "large_hf_cache",
            "severity": "info",
            "title": title,
            "explanation": explanation,
            "fix_type": "manual", "fix_command": None, "fix_label": None,
            "manual_action": "Review the list above, then clean up what's no longer needed: huggingface-cli delete-cache.",
            "manual_url": None, "risky": False,
        })

    # 12. Facts that go stale quickly — a reminder to refresh manually,
    # not an automatic check (see CLAUDE.md: "this area changes faster than
    # a model's training cycle")
    findings.append({
        "id": "currency_reminder",
        "severity": "info",
        "title": f"Checked as of {CHECKED_ON} — worth refreshing manually",
        "explanation": (
            "As of this date: ctranslate2 (latest PyPI version) officially doesn't "
            "support CUDA 13, issue OpenNMT/CTranslate2#1933 is open — the CUDA12 runtime "
            "workaround in this project is still needed. "
            "speaker-diarization-community-1 remains the recommended pyannote pipeline "
            "(nothing newer has shipped). For faster-whisper there's large-v3-turbo — roughly "
            "4-6x faster than large-v3 at a ~1-2% accuracy loss: worth trying if "
            "speed matters more than maximum quality on rare languages/conditions."
        ),
        "fix_type": "manual", "fix_command": None, "fix_label": None,
        "manual_action": "Check issue #1933 and the model cards before the next major dependency update.",
        "manual_url": "https://github.com/OpenNMT/CTranslate2/issues/1933", "risky": False,
    })

    return findings


def build_outdated_fix(venv_python, outdated):
    """Builds a command to bulk-update non-fragile packages.

    Packages from FRAGILE_PACKAGES (version pinned to a specific GPU/CUDA)
    are excluded from the bulk update — they need to be updated one at a
    time, deliberately, via the GUI's risk warning. One list serves both
    venvs: in venv_gui it holds back llama_cpp_python and the CUDA 13 cuBLAS
    wheels (nvidia-cublas, nvidia-cuda-nvrtc).
    """
    if not isinstance(outdated, list):
        return None, []
    safe_names, fragile_names = [], []
    for p in outdated:
        name = p.get("name", "") if isinstance(p, dict) else ""
        if not name:
            continue
        (fragile_names if _normalize_pkg_name(name) in FRAGILE_PACKAGES else safe_names).append(name)
    fix_command = [venv_python, "-m", "pip", "install", "--upgrade"] + safe_names if safe_names else None
    return fix_command, fragile_names


def _build_outdated_section(venv_python, outdated):
    fix_command, fragile = build_outdated_fix(venv_python, outdated)
    return {
        # `outdated is None` (the check failed) intentionally reports the same
        # 0/[] shape as "checked, found nothing" here — see
        # _outdated_check_failed_finding() below for the visible finding that
        # actually distinguishes the two for the user. This section is pure
        # display data for the GUI's outdated-packages panel, not a security
        # verdict, so it degrades to "nothing to show" rather than crashing.
        "outdated_count": len(outdated) if isinstance(outdated, list) else 0,
        "outdated_sample": outdated[:8] if isinstance(outdated, list) else [],
        "outdated_fix_command": fix_command,
        "outdated_fragile": fragile,
    }


def _outdated_check_failed_finding(venv_label, error):
    """A `pip list --outdated` failure (see run_pip_outdated()) must be
    visible, not silently folded into "0 outdated" — it also means
    _build_pip_audit_findings()'s "is the claimed fix version actually
    published on PyPI" check for this venv falls back to comparing against
    the currently-installed (vulnerable) version, which can understate an
    existing fix as "not published yet" and hide the auto-fix button."""
    return {
        "id": f"outdated_check_failed:{venv_label}",
        "severity": "info",
        "title": f"Could not check for outdated packages ({venv_label})",
        "explanation": (
            f"pip list --outdated failed: {error}. The outdated-packages count for "
            f"{venv_label} is unknown, not zero, and any vulnerability finding above "
            f"that depends on it (whether an advisory's fix version is actually "
            f"published yet) may understate what's fixable until this is resolved."
        ),
        "fix_type": "manual",
        "fix_command": None, "fix_label": None,
        "manual_action": f"Check that `pip list --outdated --format json` runs cleanly for {venv_label}, then re-run the security check.",
        "manual_url": None, "risky": False,
        "venv": venv_label,
    }


def _outdated_skipped_offline_finding(venv_label):
    return _offline_skipped_finding(
        f"outdated_check_skipped_offline:{venv_label}",
        f"Outdated-packages check skipped — offline mode ({venv_label})",
        f"`pip list --outdated` queries the package index (PyPI), so it was not run: the "
        f"outdated-packages count for {venv_label} is unknown, not zero.",
        venv=venv_label,
    )


def parse_args(argv=None):
    """The whole command line, checked BEFORE anything runs. Unknown flags
    (a mistyped `--ofline`, `--OFFLINE`) exit with code 2 and a message on
    stderr instead of being taken as the output folder -- that used to start
    a full ONLINE run when the user asked for an offline one. `--help`/`-h`
    print usage and exit 0. allow_abbrev=False: `--off` must not silently
    mean `--offline` either. The GUI passes exactly
    `security_check.py [--offline] -- <output_dir>`
    (workers.build_security_check_args): the folder is the raw "Save to" text,
    and after `--` argparse never reads it as an option (C1, 2026-11-10: a
    Save-to of `--update-pinned-baseline` used to rewrite the pin baseline).
    A folder name starting with "-" needs the same `--` on a hand-typed
    command line."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="security_check.py", allow_abbrev=False,
        description="Scribby's security and environment check. Prints one JSON result to stdout.")
    parser.add_argument(
        "output_dir", nargs="?", default="",
        help="the transcription output folder to check (cloud-sync warning); optional")
    parser.add_argument(
        OFFLINE_FLAG, dest="offline", action="store_true",
        help=f"make no outbound network request at all (same as {OFFLINE_ENV}=1); "
             "network checks are skipped, so this is not a full check")
    parser.add_argument(
        "--update-pinned-baseline", dest="update_pinned_baseline", action="store_true",
        help="rewrite the pinned-package baseline file from the installed venvs, then exit")
    return parser.parse_args(sys.argv[1:] if argv is None else argv)


def main():
    args = parse_args()
    # sys.stdout.encoding on this Windows machine defaults to the console's
    # active code page (cp1251), not UTF-8 -- but every print() below does
    # json.dumps(..., ensure_ascii=False), which emits raw non-ASCII
    # characters (e.g. an em-dash in a finding's title). Under cp1251 those
    # get mis-encoded to an invalid byte before gui_pyside/workers.py's
    # subprocess.run(..., encoding="utf-8", errors="replace") reads this
    # process's stdout, degrading to a replacement character in the GUI.
    # reconfigure() (stdlib, Python 3.7+) forces stdout to actually encode
    # as UTF-8 regardless of the console's code page.
    sys.stdout.reconfigure(encoding="utf-8")

    offline = offline_requested([OFFLINE_FLAG] if args.offline else [])

    if args.update_pinned_baseline:
        baseline, error = generate_pinned_baseline(offline=offline)
        if error:
            print(f"Failed to update the pinned-package baseline: {error}", file=sys.stderr)
            sys.exit(1)
        counts = ", ".join(f"{venv}: {len(pkgs)} package(s)" for venv, pkgs in baseline["venvs"].items())
        print(f"Wrote {PINNED_BASELINE_PATH} ({counts})")
        return

    # The only positional argument is the output folder (parse_args()).
    output_dir = args.output_dir

    if offline:
        # No `pip list --outdated` (it queries the package index). None + no
        # error is the "not checked" shape; the visible "skipped: offline mode"
        # findings below are what tell the user, per venv, that it didn't run.
        outdated = outdated_gui = None
        outdated_error = outdated_gui_error = None
    else:
        outdated, outdated_error = run_pip_outdated(VENV_PYTHON)
        outdated_gui, outdated_gui_error = run_pip_outdated(VENV_GUI_PYTHON)

    findings = build_findings(output_dir, outdated, offline=offline)
    if offline:
        findings.append(_outdated_skipped_offline_finding("venv312"))
    elif outdated_error:
        findings.append(_outdated_check_failed_finding("venv312", outdated_error))
    # venv_gui has no CUDA/HF dependency, so only the pip-audit vulnerability
    # scan applies to it — the other build_findings() checks (malicious-version
    # list, IOC paths, HF token, CUDA runtime/driver, gated models, etc.) are
    # all venv312/CUDA-specific by design and deliberately NOT run a second
    # time here (see gui-migration-followups-plan.md item 2).
    findings.extend(_build_pip_audit_findings(
        ["--path", VENV_GUI_SITE_PACKAGES], VENV_GUI_PYTHON, "venv_gui", outdated_gui, offline=offline))
    if offline:
        findings.append(_outdated_skipped_offline_finding("venv_gui"))
    elif outdated_gui_error:
        findings.append(_outdated_check_failed_finding("venv_gui", outdated_gui_error))

    # Pinned-package drift for venv_gui — currently always a no-op (0 pinned
    # packages, see generate_pinned_baseline()'s comment), but wired the same
    # way as venv312 so the mechanism generalizes without code changes if
    # venv_gui ever gains a real hardware/compatibility pin.
    installed_gui, installed_gui_error = get_installed_versions(VENV_GUI_PYTHON, offline=offline)
    findings.extend(check_pinned_versions(installed_gui, installed_gui_error, "venv_gui"))

    result = {
        # True when this run made no outbound request at all (see the module
        # docstring). The GUI reads it to avoid showing "All clear" for a run
        # whose network checks were all skipped; absent in results cached by
        # older builds, which the GUI treats as False.
        "offline": offline,
        "findings": findings,
        **_build_outdated_section(VENV_PYTHON, outdated),
        "venv_gui": _build_outdated_section(VENV_GUI_PYTHON, outdated_gui),
        "nvidia_driver": check_nvidia_driver(),
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
