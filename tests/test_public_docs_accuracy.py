"""The public README.md and SECURITY.md must describe the app's network use and
model pinning the way the code actually behaves (pre-publication security gate,
2026-11-16; updated 2026-11-22 when the in-app security check was removed).

Claims guarded here:

* the in-app dependency/vulnerability check ("Security & Updates", pip-audit
  via osv.dev, PyPI and NVD lookups, its SCRIBBY_OFFLINE switch) no longer
  exists, so neither doc may describe it, advise running it, or list its
  hosts;
* the Offline mode setting added on 2026-11-22 (a different feature from
  the removed check's old "Offline" switch: it stops ALL runtime network
  use) exists in the code exactly as the README describes it;
* the network table names exactly the hosts the shipped code and setup.ps1
  can reach -- the Python sources only ever talk to huggingface.co (through
  huggingface_hub), and nothing goes online when the GUI starts;
* "downloaded model files are pinned to specific revisions" comes with the
  exception that some Whisper sizes have no entry in WHISPER_MODEL_REVISIONS;
* SECURITY.md names every use of the Hugging Face token the code makes.

The code is read as text / with `ast` only (no GUI or torch import), so this
runs in the engine suite.
"""
import ast
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DOCS = ["README.md", "SECURITY.md"]

# Untracked developer harnesses, never shipped.
_UNTRACKED_DEV_FILES = {"harness.py", "logic_check.py", "logic_check_task.py"}

# Words that only made sense while the in-app security check existed.
REMOVED_FEATURE_PHRASES = [
    "security check",
    "Security and Updates",
    "Security & Updates",
    "pip-audit",
    "osv.dev",
    "services.nvd.nist.gov",
    # "Offline mode" is NOT here any more: since 2026-11-22 it is a real
    # setting again (Settings -> General), see the Offline mode tests below.
    "SCRIBBY_OFFLINE",
    "security_check.py",
]

# Every host the README's network table may name, and why it is reachable.
EXPECTED_NETWORK_HOSTS = {
    "huggingface.co",          # model downloads, token/access and hash checks (huggingface_hub)
    "pypi.org",                # setup.ps1: pip installs
    "files.pythonhosted.org",  # setup.ps1: pip downloads
    "download.pytorch.org",    # setup.ps1: the CUDA torch build (the index)
    # setup.ps1: the torch/torchaudio wheel files -- the cu130 index links to
    # this host (installer task 15, NET-1); probed by the installer preflight.
    "download-r2.pytorch.org",
    "github.com",              # setup.ps1: the llama-cpp-python CUDA wheel; installer: the private Python
    # installer: GitHub's redirect target for the private Python download
    # (installer-helper.ps1 NetworkHosts and its reachability probe).
    "release-assets.githubusercontent.com",
}


def _flat(text):
    return " ".join(text.split())


def _shipped_python_sources():
    paths = list(REPO_ROOT.glob("*.py")) + list((REPO_ROOT / "gui_pyside").glob("*.py"))
    return sorted(p for p in paths if p.name not in _UNTRACKED_DEV_FILES)


def _whisper_sizes_and_pins():
    tree = ast.parse((REPO_ROOT / "transcribe_with_speakers.py").read_text(encoding="utf-8"))
    pinned = None
    choices = None
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "WHISPER_MODEL_REVISIONS"):
            pinned = set(ast.literal_eval(node.value).keys())
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument"
                and any(isinstance(a, ast.Constant) and a.value == "--model" for a in node.args)):
            for kw in node.keywords:
                if kw.arg == "choices":
                    choices = list(ast.literal_eval(kw.value))
    assert pinned is not None and choices, "WHISPER_MODEL_REVISIONS / --model choices not found"
    return choices, pinned


def _network_table_rows():
    """Rows of the README's "network is used only for these things" table."""
    lines = (REPO_ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("| What | Where | When |"))
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append(line)
    assert rows, "README network table has no rows"
    return rows


def _network_table_hosts():
    hosts = set()
    for row in _network_table_rows():
        where = row.split("|")[2]
        hosts.update(re.findall(r"`([a-z0-9.-]+\.[a-z]{2,})`", where))
    return hosts


# ---------------------------------------------------------------- the removed security check

def test_the_security_check_code_is_gone():
    """Premise of the doc checks below: if a security check ever comes back,
    these tests must be revisited together with the docs."""
    assert not (REPO_ROOT / "security_check.py").exists()
    assert not (REPO_ROOT / "gui_pyside" / "security_tab.py").exists()
    assert not (REPO_ROOT / "pinned-packages.lock.json").exists()


@pytest.mark.parametrize("name", PUBLIC_DOCS)
def test_docs_do_not_describe_the_removed_security_check(name):
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    lowered = flat.lower()
    found = [p for p in REMOVED_FEATURE_PHRASES if p.lower() in lowered]
    assert found == [], f"{name} still describes the removed security check: {found}"


def test_security_md_says_the_in_app_check_is_gone():
    flat = _flat((REPO_ROOT / "SECURITY.md").read_text(encoding="utf-8"))
    assert "no longer ships an in-app" in flat, (
        "SECURITY.md must say plainly that the in-app dependency check is gone")


# ---------------------------------------------------------------- network table vs code

def test_shipped_python_only_reaches_hugging_face():
    """No shipped module imports a raw HTTP client, and the only host a
    shipped module names in a URL (besides a spec link in a comment) is
    huggingface.co -- every request goes through huggingface_hub."""
    raw_clients = re.compile(
        r"^\s*(?:import|from)\s+(?:urllib|requests|http\.client|httpx|aiohttp|socket)\b", re.MULTILINE)
    offenders = []
    hosts = set()
    for path in _shipped_python_sources():
        text = path.read_text(encoding="utf-8")
        if raw_clients.search(text):
            offenders.append(path.name)
        hosts.update(re.findall(r"https?://([a-z0-9.-]+)", text))
    assert offenders == []
    assert hosts - {"www.w3.org"} <= {"huggingface.co"}, hosts


def test_readme_network_table_names_exactly_the_reachable_hosts():
    assert _network_table_hosts() == EXPECTED_NETWORK_HOSTS


def test_installer_hosts_are_in_the_readme_table():
    """installer\\installer-helper.ps1 probes (and the installer's Python
    download reaches) exactly the hosts in its NetworkHosts (blocking) and
    WarnOnlyHosts lists; all of them must be named in the README network
    table."""
    helper = (REPO_ROOT / "installer" / "installer-helper.ps1").read_text(encoding="utf-8")
    hosts = set()
    for name in ("NetworkHosts", "WarnOnlyHosts"):
        match = re.search(rf"\$script:{name}\s*=\s*@\(([^)]*)\)", helper)
        assert match, f"{name} not found in installer-helper.ps1"
        found = set(re.findall(r"'([a-z0-9.-]+)'", match.group(1)))
        assert found, f"{name} is empty"
        hosts |= found
    assert hosts <= _network_table_hosts(), hosts - _network_table_hosts()


@pytest.mark.parametrize("name", ["README.md", "QUICKSTART.txt"])
def test_docs_name_the_installers_python_version(name):
    iss = (REPO_ROOT / "installer" / "scribby.iss").read_text(encoding="utf-8")
    match = re.search(r'^#define PyVersion "(\d+\.\d+\.\d+)"', iss, re.MULTILINE)
    assert match, "PyVersion not found in scribby.iss"
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    assert f"Python {match.group(1)}" in flat, f"{name} does not name the installer's Python {match.group(1)}"
    assert "3.12.0" not in flat, f"{name} still names the old 3.12.0 baseline"


def test_readme_network_table_claims_nothing_at_gui_start():
    """With the security check gone nothing contacts the network at GUI
    start (the system scan is local); the table must not claim otherwise."""
    flat_rows = _flat(" ".join(_network_table_rows())).lower()
    assert "gui starts" not in flat_rows and "automatically" not in flat_rows, flat_rows


# ---------------------------------------------------------------- Offline mode

def test_offline_mode_setting_exists_and_forces_hf_hub_offline_in_engine_children():
    """Premise of the README's Offline mode claims: the persisted setting,
    the env the GUI gives every engine child, and the engine honouring it."""
    store_src = (REPO_ROOT / "gui_pyside" / "store.py").read_text(encoding="utf-8")
    workers_src = (REPO_ROOT / "gui_pyside" / "workers.py").read_text(encoding="utf-8")
    engine_src = (REPO_ROOT / "transcribe_with_speakers.py").read_text(encoding="utf-8")
    summarize_src = (REPO_ROOT / "summarize.py").read_text(encoding="utf-8")
    assert re.search(r'"offline_mode":\s*False', store_src), "offline_mode must default to off"
    assert re.search(r'OFFLINE_ENV\s*=\s*\{"HF_HUB_OFFLINE":\s*"1"', workers_src)
    assert "def hub_offline_mode" in engine_src
    assert "offline: bool = False" in summarize_src


def test_readme_hf_telemetry_claim_matches_the_code():
    """README says Hugging Face's optional usage telemetry is off: the GUI
    process, every engine child and the engine itself must set it
    (behaviour pinned by tests/test_hf_telemetry.py and
    gui_pyside/tests/test_hf_telemetry_env.py)."""
    flat = _flat((REPO_ROOT / "README.md").read_text(encoding="utf-8"))
    assert "turns off Hugging Face's optional usage-telemetry request" in flat
    line = 'setdefault("HF_HUB_DISABLE_TELEMETRY", "1")'
    for rel in (("gui_pyside", "main.py"), ("gui_pyside", "workers.py"),
                ("transcribe_with_speakers.py",)):
        assert line in REPO_ROOT.joinpath(*rel).read_text(encoding="utf-8"), rel


def test_readme_says_offline_mode_stops_all_runtime_network_use():
    flat = _flat((REPO_ROOT / "README.md").read_text(encoding="utf-8"))
    assert "**Offline mode** (Settings, General; off by default) stops all network use while Scribby runs" in flat
    assert "`HF_HUB_OFFLINE=1`" in flat
    # The honest limit of the offline integrity check must stay stated.
    assert "is used unchecked" in flat


# ---------------------------------------------------------------- model pinning

@pytest.mark.parametrize("name", PUBLIC_DOCS)
def test_docs_name_every_unpinned_whisper_size(name):
    choices, pinned = _whisper_sizes_and_pins()
    unpinned = [c for c in choices if c not in pinned]
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    for size in unpinned:
        assert f"`{size}`" in flat, f"{name} claims pinned models but does not name unpinned `{size}`"
    if unpinned:
        assert "not pinned" in flat, name


# ---------------------------------------------------------------- token use

def test_security_md_names_every_use_of_the_token():
    """The engine sends the token to Hugging Face for the gated diarization
    pipeline: the download and the hash/integrity check (model_info). Since
    2026-11-25 the GUI also sends it for the first-run access check
    (hf_access.py: HfApi.auth_check) and, when a pasted token is saved,
    through huggingface_hub.login(), whose own `whoami` request validates the
    token before writing it. Scribby itself still makes no role check (the
    removed security check's whoami role check is not back; login() does not
    enforce a role), so SECURITY.md must never claim one. That assertion used
    to be skipped whenever "whoami" appeared in the sources; hf_access.py now
    names it, so it is unconditional -- the guard's intent is unchanged."""
    sources = "\n".join(p.read_text(encoding="utf-8") for p in _shipped_python_sources())
    flat = _flat((REPO_ROOT / "SECURITY.md").read_text(encoding="utf-8"))
    assert "used only to download the gated diarization pipeline" not in flat
    if "model_info(" in sources:
        assert "integrity check" in flat
    if ".auth_check(" in sources:
        assert "access check" in flat
    assert "token's role" not in flat


def test_readme_describes_the_start_time_access_check_and_the_browser_links():
    """Design first-run-token-flow-design.md §13 item 16: the README carries
    the sentence about the one access check on Start (and when it is
    skipped) and says the dialog's link buttons open the user's own browser
    only on a click. Guarded only while the code still makes the check."""
    sources = "\n".join(p.read_text(encoding="utf-8") for p in _shipped_python_sources())
    if ".auth_check(" not in sources:
        pytest.skip("no access check in the shipped code")
    flat = _flat((REPO_ROOT / "README.md").read_text(encoding="utf-8"))
    assert "one access check when you press Start with speaker labels on" in flat
    assert "skipped once the speaker model is downloaded" in flat
    assert "in your own web browser, only when you click them" in flat
    rows = _flat(" ".join(_network_table_rows()))
    assert "one access check when you press Start" in rows, "the check must be a row of the network table"


# ---------------------------------------------------------------- uninstalling

# Doc -> (heading that starts its uninstall section, heading that follows it).
UNINSTALL_DOCS = {
    "README.md": ("## How to uninstall", "## Security"),
    "QUICKSTART.txt": ("12. UNINSTALL", "13. MORE INFORMATION"),
}
UNINSTALL_COMMAND = r"powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1"
# Since the installer: Inno writes exactly one HKCU Uninstall key (scribby.iss
# [Registry], CreateUninstallRegKey=no); setup.ps1 itself writes none.
REGISTRY_SENTENCE = "The installer writes exactly one registry key"


def _uninstall_section(name):
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    start, end = UNINSTALL_DOCS[name]
    begin = text.index(start)
    return _flat(text[begin:text.index(end, begin)])


def _uninstaller_source():
    return (REPO_ROOT / "uninstall.ps1").read_text(encoding="utf-8")


def _uninstaller_model_repos():
    block = _uninstaller_source().split("# BEGIN MODEL REPOS", 1)[1].split("# END MODEL REPOS", 1)[0]
    repos = re.findall(r"'([^']+/[^']+)'", block)
    assert repos, "model table not found in uninstall.ps1"
    return repos


def test_uninstaller_premises_of_the_uninstall_docs():
    """What both docs claim about uninstalling, checked against the scripts:
    the shortcut setup.ps1 creates, the move destinations, the two questions
    and the "Left on purpose" list."""
    script = _uninstaller_source()
    for fragment in (
        "'Scribby Live transcripts'",
        "'Scribby-saved'",
        "'Type yes to delete, anything else to cancel:'",
        "anything else to keep them [default: keep]:",
        "'Left on purpose:'",
        "Your Hugging Face login",
        "Python 3.12, pip's download cache and the NVIDIA driver's cache",
        # An installed copy's own Python is removed: the line then leaves out Python 3.12.
        "\"  pip's download cache and the NVIDIA driver's cache: shared with other programs.\"",
        "Windows microphone permission for Python",
    ):
        assert fragment in script, fragment
    assert "Uninstall Scribby.lnk" in (REPO_ROOT / "setup.ps1").read_text(encoding="utf-8"), (
        "the docs say setup.ps1 creates the Uninstall Scribby shortcut")


@pytest.mark.parametrize("name", list(UNINSTALL_DOCS))
def test_uninstall_section_matches_the_uninstaller(name):
    section = _uninstall_section(name)
    for fragment in (
        "Uninstall Scribby",
        "uninstall.ps1",
        UNINSTALL_COMMAND,
        "-DryRun",
        REGISTRY_SENTENCE,
        # moved, not deleted
        "Scribby Live transcripts",
        "Scribby-saved",
        # shared-cache warning
        "download them again",
        # left on purpose
        "Left on purpose",
        "Hugging Face login",
        "https://huggingface.co/settings/tokens",
        "Python 3.12",
        "pip",
        "NVIDIA driver",
        "microphone",
        # git checkout: second question, default keep
        "second question",
        "git worktree prune",
        # User decision (c) 2026-11-27: a copied folder's shortcut still runs
        # the original folder's uninstaller (the first screen names that folder).
        "uninstalls the original",
    ):
        assert fragment in section, f"{name}: uninstall section lacks {fragment!r}"
    # The old manual procedure is gone.
    assert "Delete the Scribby folder" not in section, name
    # The old blanket claim is gone; only the exact, narrower sentence stays.
    whole = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    assert "no registry entries" not in whole.replace(REGISTRY_SENTENCE, ""), name


def test_readme_names_every_model_the_uninstaller_deletes():
    section = _uninstall_section("README.md")
    whisper = "Systran/faster-whisper-"
    assert whisper in section
    for repo in _uninstaller_model_repos():
        if repo.startswith(whisper):
            assert f"`{repo[len(whisper):]}`" in section, repo
        else:
            assert f"`{repo}`" in section, repo


@pytest.mark.parametrize("name, start, end", [
    ("README.md", "## Installation", "## Hugging Face token for diarization"),
    ("QUICKSTART.txt", "2. INSTALL\n", "3. START SCRIBBY"),
])
def test_install_section_mentions_the_uninstall_shortcut(name, start, end):
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    begin = text.index(start)
    assert "Uninstall Scribby" in _flat(text[begin:text.index(end, begin)]), name


def test_pytorch_file_host_is_probed_before_and_during_setup():
    """NET-1 (installer task 15): the PyTorch cu130 index links its wheel
    files to download-r2.pytorch.org. An allow-list without that host must
    be caught by the installer preflight and by setup.ps1's own reachability
    check -- in both only as a WARNING (user decision 2026-12-07: if PyTorch
    moves its file host, released installers must still install). The README
    must not claim the installer blocks on it."""
    helper = (REPO_ROOT / "installer" / "installer-helper.ps1").read_text(encoding="utf-8")
    warn = re.search(r"\$script:WarnOnlyHosts\s*=\s*@\(([^)]*)\)", helper)
    assert warn and "'download-r2.pytorch.org'" in warn.group(1)
    block = re.search(r"\$script:NetworkHosts\s*=\s*@\(([^)]*)\)", helper)
    assert block and "download-r2" not in block.group(1)
    assert "re-check" in helper.lower() and "before each release" in helper
    readme = _flat((REPO_ROOT / "README.md").read_text(encoding="utf-8"))
    assert "`download-r2.pytorch.org` answers (if not, it only warns" in readme
    setup = (REPO_ROOT / "setup.ps1").read_text(encoding="utf-8")
    assert "$TorchFilesHost = 'download-r2.pytorch.org'" in setup
    assert "Url = 'https://' + $TorchFilesHost + '/'" in setup
    header = setup[:setup.index("#>")]
    assert "download-r2.pytorch.org" in header
