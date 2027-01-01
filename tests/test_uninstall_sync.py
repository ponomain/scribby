"""The uninstall script's tables stay in sync with the code that creates the
things it removes: the release file list (uninstall-manifest.txt), the
Hugging Face model repos, the known %APPDATA%\\Scribby names, and the Hugging
Face cache location (same answer as huggingface_hub for every variable mix).

Git operations that write run only in a throwaway repository under tmp_path,
never in the project folder.
"""
import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from uninstall_harness import PROJECT_ROOT, call_ps, fake_install, make_sandbox, run_uninstall, sandbox_env

import make_uninstall_manifest as mum

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows PowerShell script")

# New files that belong in the release but are not staged yet. Explicit paths
# only. Each entry must be removed (and the manifest regenerated without
# --pending) as soon as it is staged; test_pending_entries_are_really_untracked
# enforces that, test_no_pending_entries_before_release requires () at release.
PENDING_NEW_FILES: tuple[str, ...] = ()

GIT = shutil.which("git")
needs_git = pytest.mark.skipif(GIT is None, reason="git is not installed")
needs_checkout = pytest.mark.skipif(GIT is None or not (PROJECT_ROOT / ".git").exists(),
                                    reason="needs git and a git checkout")


def read_manifest():
    text = (PROJECT_ROOT / mum.MANIFEST_NAME).read_text(encoding="utf-8")
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def ps_table(name):
    text = (PROJECT_ROOT / "uninstall.ps1").read_text(encoding="ascii")
    m = re.search(rf"^# BEGIN {name}\r?\n(.*?)^# END {name}\r?$", text, re.S | re.M)
    assert m, f"no table {name}"
    return set(re.findall(r"'([^']*)'", m.group(1)))


def _git(repo, *args):
    return subprocess.run([GIT, "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "core.hooksPath=", *args], check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "a.txt").write_text("a")
    (repo / ".gitignore").write_text("*.log\n")
    _git(repo, "add", "a.txt", ".gitignore")
    _git(repo, "commit", "-q", "-m", "a")
    return repo


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------

@needs_checkout
def test_manifest_matches_git():
    assert read_manifest() == sorted(set(mum.list_release_files(PROJECT_ROOT)) | set(PENDING_NEW_FILES))


def test_manifest_is_sorted_with_header_and_lf():
    raw = (PROJECT_ROOT / mum.MANIFEST_NAME).read_bytes()
    assert raw.startswith((mum.HEADER + "\n").encode())
    entries = read_manifest()
    assert entries == sorted(set(entries)) and all("\\" not in e for e in entries)


@needs_git
def test_untracked_file_never_enters_manifest(repo):
    (repo / "transcript.txt").write_text("private words")
    (repo / "b.txt").write_text("b")
    _git(repo, "add", "b.txt")
    assert mum.list_release_files(repo) == [".gitignore", "a.txt", "b.txt"]
    assert mum.main(["--repo", str(repo)]) == 0
    text = (repo / mum.MANIFEST_NAME).read_text(encoding="utf-8")
    assert "transcript.txt" not in text
    assert text.splitlines() == [mum.HEADER, ".gitignore", "a.txt", "b.txt"]


@needs_git
@pytest.mark.parametrize("bad", ["*.txt", "sub/", "sub", "x.log", "missing.txt", "../out.txt", "C:/x.txt"])
def test_pending_option_rejects_globs_dirs_and_ignored(repo, bad):
    (repo / "sub").mkdir()
    (repo / "sub" / "f.txt").write_text("f")
    (repo / "x.log").write_text("log")
    assert mum.main(["--repo", str(repo), "--pending", bad]) == 2
    assert not (repo / mum.MANIFEST_NAME).exists()


@needs_git
def test_pending_option_accepts_an_explicit_new_file(repo):
    (repo / "new.ps1").write_text("x")
    assert mum.main(["--repo", str(repo), "--pending", "new.ps1"]) == 0
    assert "new.ps1" in (repo / mum.MANIFEST_NAME).read_text(encoding="utf-8").splitlines()


@needs_checkout
def test_pending_entries_are_really_untracked():
    tracked = set(mum.list_release_files(PROJECT_ROOT))
    assert [p for p in PENDING_NEW_FILES if p in tracked] == [], \
        "staged now: drop it from PENDING_NEW_FILES and regenerate the manifest"


@pytest.mark.release
def test_no_pending_entries_before_release():
    assert PENDING_NEW_FILES == ()


def test_manifest_contains_itself_and_the_script():
    assert {"uninstall.ps1", "uninstall-manifest.txt", "setup.ps1"} <= set(read_manifest())


def test_manifest_never_names_private_files():
    from test_release_portability import _PRIVATE_DOC_RE

    local_only = re.compile(r"(^|/)venv|\.lnk$|\.wav$|\.log$|(^|/)hf_token(\.txt)?$")
    assert [e for e in read_manifest() if _PRIVATE_DOC_RE.search(e) or local_only.search(e)] == []


# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------

def _ast_constant(path, name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} not found in {path.name}")


def test_model_table_covers_every_scribby_repo():
    import onnx_recognizer
    import summarize
    models = _ast_constant(PROJECT_ROOT / "gui_pyside" / "params.py", "MODELS")
    overrides = _ast_constant(PROJECT_ROOT / "gui_pyside" / "params.py", "WHISPER_REPO_OVERRIDES")
    want = {overrides.get(m, f"Systran/faster-whisper-{m}") for m in models}
    want |= {_ast_constant(PROJECT_ROOT / "transcribe_with_speakers.py", "DIARIZATION_REPO_ID")}
    want |= {_ast_constant(PROJECT_ROOT / "hf_access.py", "DIARIZATION_REPO_ID")}
    want |= {s.repo_id for s in summarize.MODEL_CATALOG.values()}
    want |= {s.repo_id for s in onnx_recognizer.ONNX_MODELS.values()}
    want |= {"Qwen/Qwen2.5-3B-Instruct-GGUF", "pyannote/speaker-diarization-3.1", "pyannote/segmentation-3.0"}
    table = ps_table("MODEL REPOS")
    assert want <= table
    assert all(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", r) for r in table)


def test_model_table_matches_the_script_variable(tmp_path):
    sb = make_sandbox(tmp_path)
    assert set(call_ps(sb, "$ScribbyModelRepos")) == ps_table("MODEL REPOS")


KNOWN_APPDATA = {
    "settings.json", ".settings-*.tmp", "verified_model_hashes.json", "verified_summary_models.json",
    "glossaries\\*.json", "glossaries\\.*-*.json.tmp",
    "pii_patterns\\*.json", "pii_patterns\\.*-*.json.tmp",
    "speaker_profiles\\*.json", "speaker_profiles\\.*-*.json.tmp",
    "speaker_profiles\\.profiles.lock", "summary_templates\\*.md",
    "glossaries", "pii_patterns", "speaker_profiles", "summary_templates",
}


def test_known_appdata_table_has_every_written_pattern(tmp_path):
    assert ps_table("KNOWN APPDATA") == KNOWN_APPDATA
    sb = make_sandbox(tmp_path)
    got = call_ps(sb, "@{f = $KnownAppDataFiles; d = $KnownAppDataDirs}")
    assert set(got["f"]) | set(got["d"]) == KNOWN_APPDATA
    assert set(got["d"]) == {"glossaries", "pii_patterns", "speaker_profiles", "summary_templates"}


def test_live_and_setup_patterns_match_the_app(tmp_path):
    live = (PROJECT_ROOT / "gui_pyside" / "live_capture.py").read_text(encoding="utf-8")
    assert 'LIVE_CHUNK_DIR_PREFIX = "scribby_live_chunks_"' in live
    assert '_CHUNK_FILE_NAME_RE = re.compile(r"chunk_[0-9]+\\.wav")' in live
    assert "scribby-setup-" in (PROJECT_ROOT / "setup.ps1").read_text(encoding="utf-8")
    sb = make_sandbox(tmp_path)
    got = call_ps(sb, "@($LiveChunkDirPrefix, $LiveChunkFilePattern, $SetupLogPattern)")
    assert got == ["scribby_live_chunks_", "^chunk_[0-9]+\\.wav$", "scribby-setup-*.log"]


# --------------------------------------------------------------------------
# Hugging Face cache location
# --------------------------------------------------------------------------

_HF_CASES = {
    "default": {},
    "hf_hub_cache": {"HF_HUB_CACHE": "{t}\\hc"},
    "legacy": {"HUGGINGFACE_HUB_CACHE": "{t}\\legacy"},
    "both": {"HF_HUB_CACHE": "{t}\\hc", "HUGGINGFACE_HUB_CACHE": "{t}\\legacy"},
    "hf_home": {"HF_HOME": "{t}\\home"},
    "hf_home_trailing_sep": {"HF_HOME": "{t}\\home\\"},
    "hf_home_forward_slashes": {"HF_HOME": "{t}/home"},
    "percent": {"HF_HOME": "%SCRIBBY_T%\\home", "SCRIBBY_T": "{t}"},
    "dollar": {"HF_HOME": "$SCRIBBY_T\\home", "SCRIBBY_T": "{t}"},
    "brace": {"HF_HOME": "${SCRIBBY_T}\\home", "SCRIBBY_T": "{t}"},
    "tilde": {"HF_HOME": "~\\hfhome"},
    "tilde_legacy": {"HUGGINGFACE_HUB_CACHE": "~/x/hub"},
    "xdg": {"XDG_CACHE_HOME": "{t}\\xdg"},
    "xdg_and_hf_home": {"XDG_CACHE_HOME": "{t}\\xdg", "HF_HOME": "{t}\\home"},
    "unknown_percent": {"HF_HUB_CACHE": "{t}\\%NOPE_SCRIBBY%\\hub"},
    "unknown_dollar": {"HF_HUB_CACHE": "{t}\\$NOPE_SCRIBBY\\hub"},
    "single_quotes": {"HF_HUB_CACHE": "{t}\\'$SCRIBBY_T'\\hub", "SCRIBBY_T": "x"},
    "double_percent": {"HF_HUB_CACHE": "{t}\\a%%b\\hub"},
    "no_userprofile": {"USERPROFILE": None, "HF_HOME": None, "HOMEDRIVE": "C:", "HOMEPATH": "{t}\\hp"},
}


def _case_env(sb, case):
    t = str(sb.base / "hfcase")
    env = {"HF_HOME": None}
    env.update({k: (v.replace("{t}", t) if isinstance(v, str) else v) for k, v in case.items()})
    return env


@pytest.mark.slow
@pytest.mark.parametrize("name", sorted(_HF_CASES))
def test_hub_path_parity_with_huggingface_hub(name, tmp_path):
    sb = make_sandbox(tmp_path)
    overrides = _case_env(sb, _HF_CASES[name])
    py_env = sandbox_env(sb)
    for k, v in overrides.items():
        if v is None:
            py_env.pop(k, None)
        else:
            py_env[k] = v
    py = subprocess.run([sys.executable, "-I", "-c",
                         "import huggingface_hub.constants as c; print(c.HF_HUB_CACHE)"],
                        env=py_env, capture_output=True, text=True, check=True).stdout.strip()
    assert os.path.isabs(py), py
    ps = call_ps(sb, "Get-HubCachePath", env=overrides)
    assert os.path.normcase(ps) == os.path.normcase(os.path.normpath(py))


@pytest.mark.parametrize("variable, value", [
    *[("HF_HUB_CACHE", v) for v in ("", "relative\\hub", "~nope", "C:relative", "\\rooted-no-drive")],
    ("HF_HOME", ""), ("HF_HOME", "relative"),
])
def test_empty_or_relative_hub_location_is_ignored(variable, value, tmp_path):  # Review Focus 2
    sb = make_sandbox(tmp_path)
    assert call_ps(sb, "Get-HubCachePath", env={variable: value}) is None


def test_test_mode_hub_parameter_wins(tmp_path):
    sb = make_sandbox(tmp_path)
    got = call_ps(sb, f"$HubCache = '{sb.hub}'; Get-HubCachePath", env={"HF_HUB_CACHE": str(sb.base / "other")})
    assert got == str(sb.hub)


# --------------------------------------------------------------------------
# Reading the manifest
# --------------------------------------------------------------------------

def test_manifest_reader(tmp_path):
    sb = make_sandbox(tmp_path)
    (sb.root / "uninstall-manifest.txt").write_text(
        "# header\n\nsetup.ps1\r\ngui_pyside/main.py\n  \n", encoding="utf-8")
    assert call_ps(sb, f"Read-UninstallManifest '{sb.root}'") == ["setup.ps1", "gui_pyside\\main.py"]


@pytest.mark.slow
@pytest.mark.parametrize("line", ["..\\x", "a/../../x", "C:\\Windows\\x", "\\x", "/x", "a:b", "a*b", "x/.."])
def test_manifest_with_parent_reference_is_refused(tmp_path, line):
    sb = make_sandbox(tmp_path)
    fake_install(sb)
    manifest = sb.root / "uninstall-manifest.txt"
    manifest.write_text(manifest.read_text(encoding="ascii") + line + "\n", encoding="ascii")
    result = run_uninstall(sb)
    assert result.returncode == 3 and "Refusing to uninstall:" in result.stdout, result.stdout + result.stderr
