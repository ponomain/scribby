"""The public docs/privacy.md and SECURITY.md must describe the app's network use and
model pinning the way the code actually behaves (pre-publication security gate,
2026-11-16; updated 2026-11-22 when the in-app security check was removed).

Claims guarded here:

* the in-app dependency/vulnerability check ("Security & Updates", pip-audit
  via osv.dev, PyPI and NVD lookups, its SCRIBBY_OFFLINE switch) no longer
  exists, so neither doc may describe it, advise running it, or list its
  hosts;
* the Offline mode setting added on 2026-11-22 (a different feature from
  the removed check's old "Offline" switch: it stops ALL runtime network
  use) exists in the code exactly as docs/privacy.md describes it;
* the network table names exactly the hosts the shipped code and setup.ps1
  can reach -- the Python sources talk to huggingface.co (through
  huggingface_hub) and, since 2026-12-12, to api.github.com for the update
  check (update_check.py, the only module with a raw HTTP client);
* the update check is the ONLY request that may happen at GUI start
  (design approved 2026-12-12: approving it replaced the old "nothing goes
  online when the GUI starts" promise). The
  docs must say it is weekly, that Offline mode and its own switch turn it
  off, what GitHub sees (the IP address and the fixed User-Agent), and that
  it only notifies -- never that the app downloads or installs updates;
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
PRIVACY_DOC = "docs/privacy.md"  # carries the network table, update check and Offline mode
PUBLIC_DOCS = [PRIVACY_DOC, "SECURITY.md"]
# SECURITY.md links to docs/privacy.md for the update check instead of repeating it.
UPDATE_CHECK_DOCS = [PRIVACY_DOC]
# The removed security check must not come back in any public doc.
NO_REMOVED_CHECK_DOCS = ["README.md", PRIVACY_DOC, "SECURITY.md"]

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

# Every host the network table in docs/privacy.md may name, and why it is reachable.
EXPECTED_NETWORK_HOSTS = {
    "huggingface.co",          # model downloads, token/access and hash checks (huggingface_hub)
    "pypi.org",                # setup.ps1: pip installs
    "files.pythonhosted.org",  # setup.ps1: pip downloads
    "download.pytorch.org",    # setup.ps1: the CUDA torch build (the index)
    # setup.ps1: the torch/torchaudio wheel files -- the cu130 index links to
    # this host (installer task 15, NET-1); probed by the installer preflight.
    "download-r2.pytorch.org",
    "api.github.com",          # update check (update_check.py): weekly at GUI start and on the Settings button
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
    """Rows of the "network is used only for these things" table in docs/privacy.md."""
    lines = (REPO_ROOT / PRIVACY_DOC).read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("| What | Where | When |"))
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append(line)
    assert rows, f"{PRIVACY_DOC} network table has no rows"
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


@pytest.mark.parametrize("name", NO_REMOVED_CHECK_DOCS)
def test_docs_do_not_describe_the_removed_security_check(name):
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    lowered = flat.lower()
    found = [p for p in REMOVED_FEATURE_PHRASES if p.lower() in lowered]
    assert found == [], f"{name} still describes the removed security check: {found}"


def test_security_md_says_the_in_app_check_is_gone():
    flat = _flat((REPO_ROOT / "SECURITY.md").read_text(encoding="utf-8"))
    assert "Scribby does not check its dependencies for vulnerabilities" in flat, (
        "SECURITY.md must say plainly that Scribby makes no dependency check")


# ---------------------------------------------------------------- network table vs code

UPDATE_CHECK_MODULE = "update_check.py"
UPDATE_CHECK_HOST = "api.github.com"
# update_check.py names exactly these: the API it asks, and the fixed releases
# page it hands to the user's browser (RELEASES_PAGE_URL; browser traffic).
UPDATE_CHECK_MODULE_HOSTS = {UPDATE_CHECK_HOST, "github.com"}

_RAW_HTTP_CLIENTS = re.compile(
    r"^\s*(?:import|from)\s+(?:urllib|requests|http\.client|httpx|aiohttp|socket)\b", re.MULTILINE)


def _update_check_tree():
    return ast.parse((REPO_ROOT / UPDATE_CHECK_MODULE).read_text(encoding="utf-8"))


def _module_constant(tree, name):
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} not found in {UPDATE_CHECK_MODULE}")


def test_shipped_python_reaches_only_hugging_face_and_the_update_check():
    """Only update_check.py imports a raw HTTP client, and it names exactly
    api.github.com (the request) and github.com (the releases page the
    browser opens). Every other shipped module names no host but
    huggingface.co (besides a spec link in a comment) -- those requests go
    through huggingface_hub."""
    offenders = []
    other_hosts = set()
    for path in _shipped_python_sources():
        text = path.read_text(encoding="utf-8")
        hosts = set(re.findall(r"https?://([a-z0-9.-]+)", text))
        if path.name == UPDATE_CHECK_MODULE:
            assert _RAW_HTTP_CLIENTS.search(text), "premise: update_check.py makes its own request"
            assert hosts == UPDATE_CHECK_MODULE_HOSTS, hosts
            continue
        if _RAW_HTTP_CLIENTS.search(text):
            offenders.append(path.name)
        other_hosts |= hosts
    assert offenders == [], f"raw HTTP client outside {UPDATE_CHECK_MODULE}: {offenders}"
    assert other_hosts - {"www.w3.org"} <= {"huggingface.co"}, other_hosts


def test_the_update_check_request_goes_only_to_api_github_com_from_one_seam():
    """The request URL is a constant on api.github.com over https, and the
    only place that opens a connection is `_fetch()` (the single network
    seam the docs' "one HTTPS request" claim rests on)."""
    tree = _update_check_tree()
    api = _module_constant(tree, "RELEASES_API_URL")
    assert api.startswith(f"https://{UPDATE_CHECK_HOST}/"), api
    page = _module_constant(tree, "RELEASES_PAGE_URL")
    assert page.startswith("https://github.com/"), page
    fetch = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_fetch")
    inside = {id(n) for n in ast.walk(fetch)}
    opens = [n for n in ast.walk(tree)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr in {"open", "urlopen"}]
    assert opens, "premise: _fetch() opens the connection"
    assert all(id(n) in inside for n in opens), [n.lineno for n in opens if id(n) not in inside]


@pytest.mark.parametrize("name", UPDATE_CHECK_DOCS)
def test_docs_qualify_the_one_request_claim(name):
    """Review 2026-12-12: "one request" alone was not exact. The docs must
    also say that a same-host redirect adds a request (update_check.py
    follows only those, a bounded number) and that the system proxy is used
    (urllib's default ProxyHandler)."""
    tree = _update_check_tree()
    handler = next(n for n in tree.body
                   if isinstance(n, ast.ClassDef) and n.name == "_SameHostRedirectHandler")
    limit = [ast.literal_eval(n.value) for n in handler.body
             if isinstance(n, ast.Assign) and any(
                 isinstance(t, ast.Name) and t.id == "max_redirections" for t in n.targets)]
    assert limit and 0 < limit[0] <= 5, "premise: redirects are limited in update_check.py"
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    phrase = f"one HTTPS request to `{UPDATE_CHECK_HOST}`"
    assert flat.count(phrase) == 1, f"{name} must say once: {phrase}"
    # Not _sentences(): "e.g." inside the claim would split it.
    claim = flat[flat.index(phrase):][:300]
    assert "redirect on the same host" in claim and "adds a request" in claim, claim
    assert "system proxy" in claim, claim


def test_network_table_names_exactly_the_reachable_hosts():
    assert _network_table_hosts() == EXPECTED_NETWORK_HOSTS


def test_installer_hosts_are_in_the_network_table():
    """installer\\installer-helper.ps1 probes (and the installer's Python
    download reaches) exactly the hosts in its NetworkHosts (blocking) and
    WarnOnlyHosts lists; all of them must be named in the network table
    of docs/privacy.md."""
    helper = (REPO_ROOT / "installer" / "installer-helper.ps1").read_text(encoding="utf-8")
    hosts = set()
    for name in ("NetworkHosts", "WarnOnlyHosts"):
        match = re.search(rf"\$script:{name}\s*=\s*@\(([^)]*)\)", helper)
        assert match, f"{name} not found in installer-helper.ps1"
        found = set(re.findall(r"'([a-z0-9.-]+)'", match.group(1)))
        assert found, f"{name} is empty"
        hosts |= found
    assert hosts <= _network_table_hosts(), hosts - _network_table_hosts()


INSTALL_DOC = "docs/install.md"


@pytest.mark.parametrize("name", ["README.md", INSTALL_DOC])
def test_docs_name_the_installers_python_version(name):
    iss = (REPO_ROOT / "installer" / "scribby.iss").read_text(encoding="utf-8")
    match = re.search(r'^#define PyVersion "(\d+\.\d+\.\d+)"', iss, re.MULTILINE)
    assert match, "PyVersion not found in scribby.iss"
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    assert f"Python {match.group(1)}" in flat, f"{name} does not name the installer's Python {match.group(1)}"


@pytest.mark.parametrize("name", ["README.md", INSTALL_DOC, "CONTRIBUTING.md", "CHANGELOG.md"])
def test_docs_do_not_name_the_old_python_baseline(name):
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    assert "3.12.0" not in flat, f"{name} still names the old 3.12.0 baseline"


# Words that place a request at GUI start / without a click. Looked for in a
# row's "What" and "When" cells only ("Where" describes the installer's own
# sequence, e.g. "before it starts"). "press Start" is the Start button, a click.
_START_TIME_WORDS = re.compile(
    r"\bautomatic(?:ally)?\b|\bstart(?:s|ed|ing|-up|up)?\b|\blaunch(?:es|ed|ing)?\b|\bopens\b",
    re.IGNORECASE)
_WEEKLY = re.compile(r"once a week|every week|weekly|every 7 days|once in 7 days", re.IGNORECASE)
# The old promise the update check replaced; it must not survive anywhere.
_OLD_NO_START_REQUEST_CLAIMS = ("starting the gui does not go online",
                                "nothing goes online when the gui starts",
                                "nothing contacts the network at gui start")
# Claims that the app itself fetches or applies an update. The update check
# only notifies. "<subject> downloads/installs ... version" (a negated "does
# not download" never matches: the verb form differs); "auto-update" / "updates
# itself" are allowed only in a negated sentence ("there is no auto-update").
_APP_ACTS_ON_UPDATE = re.compile(
    r"\b(?:scribby|the app|the application|the gui|it)\s+(?:also\s+|then\s+|automatically\s+)*"
    r"(?:downloads|installs|fetches)\b[^.]{0,40}?\b(?:update|version|release)",
    re.IGNORECASE)
_SELF_UPDATE = re.compile(r"\bauto-?updat|\bupdates itself\b|\bself-updat", re.IGNORECASE)
_NEGATION = re.compile(r"\b(?:not|never|no|nothing|without)\b|n't\b", re.IGNORECASE)
UPDATE_SWITCH_LABEL = "Check every week"
NOTIFY_ONLY_PHRASE = "does not download or install"


def _cells(row):
    parts = row.split("|")
    return parts[1], parts[2], parts[3]


def _sentences(flat):
    return re.split(r"(?<=[.!?])\s+", flat)


def test_the_update_check_is_the_only_start_time_request():
    """Exactly one network-table row may happen at GUI start / without a
    click: the update check, on api.github.com, weekly."""
    start_rows = []
    update_rows = []
    for row in _network_table_rows():
        what, where, when = _cells(row)
        hosts = set(re.findall(r"`([a-z0-9.-]+\.[a-z]{2,})`", where))
        if UPDATE_CHECK_HOST in hosts:
            update_rows.append(row)
        if _START_TIME_WORDS.search((what + " " + when).replace("press Start", "press the button")):
            start_rows.append(row)
    assert len(update_rows) == 1, f"exactly one table row must name `{UPDATE_CHECK_HOST}`: {update_rows}"
    assert start_rows == update_rows, (
        "only the update-check row may say it happens at start / automatically", start_rows)
    _, _, when = _cells(update_rows[0])
    assert _WEEKLY.search(when), f"the update-check row must say it runs at most weekly: {when!r}"


def test_main_starts_the_update_check_and_window_creation_does_not():
    """Premise of the docs' "at start" claim: `main()` starts the check (after
    the window exists), `MainWindow.__init__` never does, so building a window
    (tests, the harness) makes no request."""
    tree = ast.parse((REPO_ROOT / "gui_pyside" / "main.py").read_text(encoding="utf-8"))

    def calls_check(fn):
        return [n for n in ast.walk(fn)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == "start_update_check"]

    main_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    assert len(calls_check(main_fn)) == 1
    window = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "MainWindow")
    init_fn = next(n for n in window.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
    assert calls_check(init_fn) == []


@pytest.mark.parametrize("name", UPDATE_CHECK_DOCS)
def test_docs_describe_the_update_check_honestly(name):
    """Weekly, switched off by Offline mode and by its own switch, what GitHub
    sees (matching the Settings caption: IP address + the fixed User-Agent),
    and notify-only."""
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    sentences = _sentences(flat)
    about_check = [s for s in sentences if "update check" in s.lower()]
    assert about_check, f"{name} must name the update check (the words 'update check')"
    assert _WEEKLY.search(flat), f"{name} must say the update check is weekly"
    assert any("Offline mode" in s for s in about_check), (
        f"{name}: a sentence must say Offline mode stops the update check")

    settings_src = (REPO_ROOT / "gui_pyside" / "settings_tab.py").read_text(encoding="utf-8")
    assert f'self.tr("{UPDATE_SWITCH_LABEL}")' in settings_src, "premise: the switch label changed"
    assert f'"{UPDATE_SWITCH_LABEL}"' in flat, f"{name} must name the switch \"{UPDATE_SWITCH_LABEL}\""

    user_agent = _module_constant(_update_check_tree(), "USER_AGENT")
    assert "IP address" in flat, f"{name} must say GitHub sees your IP address"
    assert user_agent in flat, f"{name} must name the fixed User-Agent {user_agent!r}"

    assert NOTIFY_ONLY_PHRASE in flat, f"{name} must say the app {NOTIFY_ONLY_PHRASE!r} updates"


@pytest.mark.parametrize("name", PUBLIC_DOCS)
def test_docs_make_no_stale_or_overstated_update_check_claim(name):
    """The negative half of the two update-check tests above, kept on every
    public doc: SECURITY.md links to docs/privacy.md for the details but must
    not bring back an unqualified, outdated or self-updating claim."""
    flat = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
    assert "one request to" not in flat, f"{name} still has the unqualified 'one request' claim"
    lowered = flat.lower()
    stale = [c for c in _OLD_NO_START_REQUEST_CLAIMS if c in lowered]
    assert stale == [], f"{name} still promises no request at start: {stale}"
    claims = [s for s in _sentences(flat)
              if _APP_ACTS_ON_UPDATE.search(s)
              or (_SELF_UPDATE.search(s) and not _NEGATION.search(s))]
    assert claims == [], f"{name} must not claim the app downloads or installs updates: {claims}"


# ---------------------------------------------------------------- Offline mode

def test_offline_mode_setting_exists_and_forces_hf_hub_offline_in_engine_children():
    """Premise of the Offline mode claims in docs/privacy.md: the persisted setting,
    the env the GUI gives every engine child, and the engine honouring it."""
    store_src = (REPO_ROOT / "gui_pyside" / "store.py").read_text(encoding="utf-8")
    workers_src = (REPO_ROOT / "gui_pyside" / "workers.py").read_text(encoding="utf-8")
    engine_src = (REPO_ROOT / "transcribe_with_speakers.py").read_text(encoding="utf-8")
    summarize_src = (REPO_ROOT / "summarize.py").read_text(encoding="utf-8")
    assert re.search(r'"offline_mode":\s*False', store_src), "offline_mode must default to off"
    assert re.search(r'OFFLINE_ENV\s*=\s*\{"HF_HUB_OFFLINE":\s*"1"', workers_src)
    assert "def hub_offline_mode" in engine_src
    assert "offline: bool = False" in summarize_src


def test_hf_telemetry_claim_matches_the_code():
    """docs/privacy.md says Hugging Face's optional usage telemetry is off: the GUI
    process, every engine child and the engine itself must set it
    (behaviour pinned by tests/test_hf_telemetry.py and
    gui_pyside/tests/test_hf_telemetry_env.py)."""
    flat = _flat((REPO_ROOT / PRIVACY_DOC).read_text(encoding="utf-8"))
    assert "turns off Hugging Face's optional usage-telemetry request" in flat
    line = 'setdefault("HF_HUB_DISABLE_TELEMETRY", "1")'
    for rel in (("gui_pyside", "main.py"), ("gui_pyside", "workers.py"),
                ("transcribe_with_speakers.py",)):
        assert line in REPO_ROOT.joinpath(*rel).read_text(encoding="utf-8"), rel


def test_privacy_doc_says_offline_mode_stops_all_runtime_network_use():
    flat = _flat((REPO_ROOT / PRIVACY_DOC).read_text(encoding="utf-8"))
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


def test_privacy_doc_describes_the_start_time_access_check_and_the_browser_links():
    """Design first-run-token-flow-design.md §13 item 16: docs/privacy.md carries
    the sentence about the one access check on Start (and when it is
    skipped) and says the dialog's link buttons open the user's own browser
    only on a click. Guarded only while the code still makes the check."""
    sources = "\n".join(p.read_text(encoding="utf-8") for p in _shipped_python_sources())
    if ".auth_check(" not in sources:
        pytest.skip("no access check in the shipped code")
    flat = _flat((REPO_ROOT / PRIVACY_DOC).read_text(encoding="utf-8"))
    assert "one access check when you press Start with speaker labels on" in flat
    assert "skipped once the speaker model is downloaded" in flat
    assert "in your own web browser, only when you click them" in flat
    rows = _flat(" ".join(_network_table_rows()))
    assert "one access check when you press Start" in rows, "the check must be a row of the network table"


# ---------------------------------------------------------------- uninstalling

# The whole uninstall description; the README only links to it.
UNINSTALL_DOC = "docs/uninstall.md"
# Docs that may not bring back the old "no registry entries" claim.
REGISTRY_CLAIM_DOCS = [UNINSTALL_DOC, "README.md"]
UNINSTALL_COMMAND = r"powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1"
# Since the installer: Inno writes exactly one HKCU Uninstall key (scribby.iss
# [Registry], CreateUninstallRegKey=no); setup.ps1 itself writes none.
REGISTRY_SENTENCE = "The installer writes exactly one registry key"


def _uninstall_section():
    return _flat((REPO_ROOT / UNINSTALL_DOC).read_text(encoding="utf-8"))


def _uninstaller_source():
    return (REPO_ROOT / "uninstall.ps1").read_text(encoding="utf-8")


def _uninstaller_model_repos():
    block = _uninstaller_source().split("# BEGIN MODEL REPOS", 1)[1].split("# END MODEL REPOS", 1)[0]
    repos = re.findall(r"'([^']+/[^']+)'", block)
    assert repos, "model table not found in uninstall.ps1"
    return repos


def test_uninstaller_premises_of_the_uninstall_docs():
    """What docs/uninstall.md claims about uninstalling, checked against the scripts:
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


def test_uninstall_section_matches_the_uninstaller():
    section = _uninstall_section()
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
        assert fragment in section, f"{UNINSTALL_DOC} lacks {fragment!r}"
    # The old manual procedure is gone.
    assert "Delete the Scribby folder" not in section
    # The old blanket claim is gone; only the exact, narrower sentence stays.
    for name in REGISTRY_CLAIM_DOCS:
        whole = _flat((REPO_ROOT / name).read_text(encoding="utf-8"))
        assert "no registry entries" not in whole.replace(REGISTRY_SENTENCE, ""), name


def test_uninstall_doc_names_every_model_the_uninstaller_deletes():
    section = _uninstall_section()
    whisper = "Systran/faster-whisper-"
    assert whisper in section
    for repo in _uninstaller_model_repos():
        if repo.startswith(whisper):
            assert f"`{repo[len(whisper):]}`" in section, repo
        else:
            assert f"`{repo}`" in section, repo


@pytest.mark.parametrize("name, start, end", [
    # The full installation description; the README links to it.
    (INSTALL_DOC, "## Installer", "## From source"),
    (INSTALL_DOC, "## From source", "| Option |"),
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
    moves its file host, released installers must still install). docs/privacy.md
    must not claim the installer blocks on it."""
    helper = (REPO_ROOT / "installer" / "installer-helper.ps1").read_text(encoding="utf-8")
    warn = re.search(r"\$script:WarnOnlyHosts\s*=\s*@\(([^)]*)\)", helper)
    assert warn and "'download-r2.pytorch.org'" in warn.group(1)
    block = re.search(r"\$script:NetworkHosts\s*=\s*@\(([^)]*)\)", helper)
    assert block and "download-r2" not in block.group(1)
    assert "re-check" in helper.lower() and "before each release" in helper
    privacy = _flat((REPO_ROOT / PRIVACY_DOC).read_text(encoding="utf-8"))
    assert "`download-r2.pytorch.org` answers (if not, it only warns" in privacy
    setup = (REPO_ROOT / "setup.ps1").read_text(encoding="utf-8")
    assert "$TorchFilesHost = 'download-r2.pytorch.org'" in setup
    assert "Url = 'https://' + $TorchFilesHost + '/'" in setup
    header = setup[:setup.index("#>")]
    assert "download-r2.pytorch.org" in header
