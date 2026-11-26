"""`.gitignore` hygiene guards (finding G1, 2026-11-12).

G1: `.gitignore` once contained `hf_token*` to keep the secret token FILE out
of the repo. The glob also matched the SOURCE module `hf_token.py`, which the
engine, the GUI and the tests import, so a published
checkout would have failed at import time. Nothing guarded against its return.

What this file pins (all against the REAL `.gitignore`, without needing a git
repository in the project folder -- there is none yet):

1. Every first-party module that shipped code actually imports (resolved by
   AST-parsing the imports of the root modules, `gui_pyside`, and both test
   suites) is NOT ignored, and neither is any other `.py` file except the three
   deliberate throwaway scripts.
2. Files that must be public are not ignored (docs, setup/requirements, the
   version module, pytest.ini files, translations, icon, summary template,
   issue templates, `.gitignore` itself).
3. Files that must stay private ARE ignored (internal docs, agent files, venvs,
   design hand-offs, `nul`, `*.lnk`, `*.wav`, `*.log`, the secret token files).
4. A census of everything under the project: any ignored directory or
   source-like file outside a known allowlist is reported, so an over-broad new
   rule cannot silently hide source.
5. Mutation checks: the same check function is fed a temp copy of `.gitignore`
   with the G1 rule (`hf_token*`) and several similar mistakes added, and must
   report them (the real `.gitignore` is never edited).

Two engines answer "is this path ignored?":
- (a) real git: the `.gitignore` text is written into a throwaway temp repo
  and queried with `git check-ignore --no-index -v` (skipped, with a reason,
  if `git` is not on PATH). The project folder itself is never touched.
- (b) a small pure-Python matcher, enough for the pattern shapes this file
  uses. It is cross-checked against (a) on every path this suite asks about,
  and against the `pathspec` library when that happens to be installed.

Case: git on Windows runs with `core.ignorecase=true`, so (a) is
case-insensitive there; (b) is case-sensitive. Every path asked about uses the
exact on-disk spelling, so the two agree.
"""
import ast
import fnmatch
import functools
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUI = ROOT / "gui_pyside"
GITIGNORE = ROOT / ".gitignore"

# Throwaway GUI verification scripts: ignored on purpose (their docstrings say
# "not part of the shipped app"). They are excluded from the importer set and
# from the "every .py is public" rule, and asserted to stay ignored instead.
DELIBERATELY_IGNORED_PY = {
    "gui_pyside/harness.py",
    "gui_pyside/logic_check.py",
    "gui_pyside/logic_check_task.py",
}

_GIT = shutil.which("git")
needs_git = pytest.mark.skipif(
    _GIT is None, reason="git is not on PATH; the real-git engine (a) cannot run"
)


# --------------------------------------------------------------------------
# Engine (a): real git in a throwaway repo
# --------------------------------------------------------------------------

def git_check_ignore(gitignore_text, paths, workdir):
    """{path: rule} for every path git ignores under `gitignore_text`
    (rule = 'source:line:pattern'); paths git does not ignore are absent."""
    workdir = Path(workdir)
    env = dict(os.environ)
    # Keep the answer independent of the developer's own git configuration
    # (a global core.excludesFile would otherwise add ignore rules).
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    if not (workdir / ".git").is_dir():
        subprocess.run([_GIT, "init", "-q"], cwd=workdir, env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (workdir / ".gitignore").write_text(gitignore_text, encoding="utf-8", newline="\n")
    paths = list(paths)
    stdin = b"".join(p.replace("\\", "/").encode("utf-8") + b"\0" for p in paths)
    proc = subprocess.run(
        [_GIT, "check-ignore", "--no-index", "-v", "-n", "-z", "--stdin"],
        cwd=workdir, env=env, input=stdin, capture_output=True,
    )
    # exit 0 = something ignored, 1 = nothing ignored, anything else = error
    assert proc.returncode in (0, 1), proc.stderr.decode("utf-8", "replace")
    fields = proc.stdout.decode("utf-8").split("\0")
    out = {}
    for i in range(0, len(fields) - 3, 4):
        source, lineno, pattern, path = fields[i:i + 4]
        if pattern and not pattern.startswith("!"):
            out[path] = f"{source}:{lineno}:{pattern}"
    return out


# --------------------------------------------------------------------------
# Engine (b): minimal pure-Python gitignore matcher
# --------------------------------------------------------------------------

def _glob_to_regex(glob):
    """gitignore glob -> regex source: `*`/`?` never cross `/`, `[...]` is a
    character class, `**` crosses directories."""
    i, n, out = 0, len(glob), []
    while i < n:
        c = glob[i]
        if c == "*":
            if glob.startswith("**/", i):
                out.append("(?:.*/)?")
                i += 3
                continue
            if glob.startswith("**", i):
                out.append(".*")
                i += 2
                continue
            out.append("[^/]*")
        elif c == "?":
            out.append("[^/]")
        elif c == "[":
            j = glob.find("]", i + 2)
            if j == -1:
                out.append(re.escape(c))
            else:
                body = glob[i + 1:j]
                if body.startswith("!"):
                    body = "^" + body[1:]
                out.append("[" + body.replace("\\", "\\\\") + "]")
                i = j
        elif c == "\\" and i + 1 < n:
            i += 1
            out.append(re.escape(glob[i]))
        else:
            out.append(re.escape(c))
        i += 1
    return "".join(out)


def parse_gitignore(text):
    """-> list of (negated, dir_only, anchored, compiled regex)."""
    rules = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        if negated:
            line = line[1:]
        dir_only = line.endswith("/")
        line = line.rstrip("/")
        anchored = "/" in line
        line = line.lstrip("/")
        rules.append((negated, dir_only, anchored, re.compile(_glob_to_regex(line) + r"\Z")))
    return rules


def python_is_ignored(rules, path, is_dir=False):
    """Git's rule: a path is ignored if the LAST matching rule for it (or for
    one of its parent directories, which then cannot be re-included) ignores."""
    comps = [c for c in path.replace("\\", "/").split("/") if c]
    for depth in range(1, len(comps) + 1):
        dir_here = depth < len(comps) or is_dir
        prefix = "/".join(comps[:depth])
        state = False
        for negated, dir_only, anchored, rx in rules:
            if dir_only and not dir_here:
                continue
            if rx.match(prefix if anchored else comps[depth - 1]):
                state = not negated
        if state:
            return True
    return False


def python_check_ignore(gitignore_text, paths, workdir=None):
    rules = parse_gitignore(gitignore_text)
    return {p: "python" for p in paths if python_is_ignored(rules, p)}


ENGINES = [
    pytest.param(git_check_ignore, id="git", marks=needs_git),
    pytest.param(python_check_ignore, id="python"),
]


@pytest.fixture
def workdir(tmp_path):
    d = tmp_path / "gitrepo"
    d.mkdir()
    return d  # removed with tmp_path by pytest


# --------------------------------------------------------------------------
# First-party import discovery
# --------------------------------------------------------------------------

def _rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def candidate_py_files():
    """Every .py a published checkout would hold: root modules, gui_pyside
    modules, and both test suites (recursively). Not venvs, not caches."""
    files = set(ROOT.glob("*.py")) | set(GUI.glob("*.py"))
    for tests_dir in (ROOT / "tests", GUI / "tests"):
        files |= {p for p in tests_dir.rglob("*.py") if "__pycache__" not in p.parts}
    return sorted(p for p in files if _rel(p) not in DELIBERATELY_IGNORED_PY)


def _module_files(roots, dotted):
    """Project files a dotted module name resolves to, searching `roots` like
    sys.path would: pkg/__init__.py for every package level plus the module."""
    parts = dotted.split(".")
    found = set()
    for base in roots:
        for i in range(1, len(parts) + 1):
            as_module = base.joinpath(*parts[:i]).with_suffix(".py")
            as_package = base.joinpath(*parts[:i], "__init__.py")
            for cand in (as_module, as_package):
                if cand.is_file():
                    found.add(cand.resolve())
    return found


def imported_project_files(py_file):
    """First-party files `py_file` imports (any nesting, so lazy imports inside
    functions count). Import roots mirror how the code runs: the project root,
    `gui_pyside` (it is put on sys.path, there is no package __init__), the
    tests dir and the importing file's own directory."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    roots = [ROOT, GUI, ROOT / "tests", py_file.parent]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found |= _module_files(roots, alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = py_file.parent
                for _ in range(node.level - 1):
                    base = base.parent
                bases = [base]
            else:
                bases = roots
            if node.module:
                found |= _module_files(bases, node.module)
            for alias in node.names:  # `from pkg import submodule`
                dotted = f"{node.module}.{alias.name}" if node.module else alias.name
                found |= _module_files(bases, dotted)
        elif isinstance(node, ast.Call):
            # importlib.import_module("x") / __import__("x") with a literal name
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if (name in ("import_module", "__import__") and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                found |= _module_files(roots, node.args[0].value)
    return found


@functools.lru_cache(maxsize=1)
def _first_party_imports_cached():
    """{project-relative posix path of an imported file: sorted importers}"""
    importers = {}
    for py in candidate_py_files():
        for target in imported_project_files(py):
            if target != py.resolve():
                importers.setdefault(_rel(target), set()).add(_rel(py))
    return {k: tuple(sorted(v)) for k, v in importers.items()}


def first_party_imports():
    return {k: list(v) for k, v in _first_party_imports_cached().items()}


def check_no_ignored_sources(gitignore_text, check_ignore, workdir):
    """Raises AssertionError naming each ignored import target / .py file."""
    imports = first_party_imports()
    all_py = {_rel(p) for p in candidate_py_files()}
    asked = sorted(set(imports) | all_py)
    ignored = check_ignore(gitignore_text, asked, workdir)
    problems = []
    for path in asked:
        if path in ignored:
            who = imports.get(path)
            why = f"imported by {', '.join(who[:3])}" if who else "a shipped .py file"
            problems.append(f"{path} ({why}) is ignored by rule {ignored[path]}")
    assert not problems, (
        "a published checkout would be missing source files:\n  " + "\n  ".join(problems)
    )


def test_discovery_finds_the_known_core_modules():
    """Guards the discovery itself: if import resolution silently found
    nothing, the checks below would pass vacuously."""
    imports = first_party_imports()
    assert "hf_token.py" in imports
    assert "transcribe_with_speakers.py" in imports["hf_token.py"]
    assert any(i.startswith("gui_pyside/") for i in imports["hf_token.py"])
    assert any(i.startswith("tests/") for i in imports["hf_token.py"])
    for expected in ("summarize.py", "transcribe_with_speakers.py",
                     "gui_pyside/store.py", "gui_pyside/workers.py",
                     "tests/fixtures/audio.py"):
        assert expected in imports, f"{expected} not discovered as imported"
    assert not set(imports) & DELIBERATELY_IGNORED_PY


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_no_imported_or_shipped_python_file_is_ignored(check_ignore, workdir):
    check_no_ignored_sources(GITIGNORE.read_text(encoding="utf-8"), check_ignore, workdir)


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_deliberately_ignored_throwaway_scripts_stay_ignored(check_ignore, workdir):
    present = [p for p in sorted(DELIBERATELY_IGNORED_PY) if (ROOT / p).is_file()]
    if not present:
        pytest.skip("the throwaway GUI scripts no longer exist")
    ignored = check_ignore(GITIGNORE.read_text(encoding="utf-8"), present, workdir)
    assert sorted(ignored) == present


# --------------------------------------------------------------------------
# Public / private lists
# --------------------------------------------------------------------------

# Relative globs (posix). Entries matching nothing on disk are skipped.
MUST_BE_PUBLIC = [
    ".gitignore", ".gitattributes",
    "README.md", "LICENSE", "NOTICE.md", "SECURITY.md", "CHANGELOG.md",
    "I18N-GLOSSARY.md",
    "setup.ps1", "requirements-engine.txt", "requirements-gui.txt",
    "scribby_version.py",
    "pytest.ini", "gui_pyside/pytest.ini",
    "run_transcribe.ps1",
    "uninstall.ps1", "uninstall-manifest.txt", "make_uninstall_manifest.py",
    "hf_token.py",  # the G1 victim, named explicitly
    "gui_pyside/translations/*.ts", "gui_pyside/translations/*.qm",
    "assets/icon/*",
    "summary_templates/default.md",
    ".github/ISSUE_TEMPLATE/*",
    "tests/conftest.py", "gui_pyside/tests/conftest.py",
]

# Literal relative paths; need not exist (a rule applies regardless).
MUST_BE_PRIVATE = [
    "HANDOFF.md", "SECURITY-TRUST-BOUNDARY.md", "SYSTEM-BOUNDARY.md",
    "release-readiness-plan.md", "live-consent-legal-brief.md",
    "first-run-token-flow-design.md",
    "feature-roadmap.md", "CLAUDE.md", "WORKLOG.md",
    "qa-adversarial-findings-2026-09-14.md",
    "ui-localization-plan.md", "some-new-plan.md", "docs/nested-plan.md",
    ".claude/skills/whisper-cuda-troubleshooting/SKILL.md",
    ".claude/settings.local.json",
    "design_handoff_scribby_ui/README.md",
    "design_handoff_anything_new/deep/dir/file.html",
    "venv312/Scripts/python.exe", "venv312/pyvenv.cfg",
    "venv_gui/Lib/site-packages/PySide6/__init__.py",
    "nul", "Transcribe (drag audio here).lnk",
    "sample.wav", "live_recording_2026-11-12_10-00-00.wav", "x.log",
    "hf_token", "hf_token.txt",  # secret token FILES
    "gui_pyside_pilot/anything.py",
]
# Globs expanded against the real tree, so the real private files are covered.
MUST_BE_PRIVATE_GLOBS = ["*-plan.md", "qa-adversarial-findings-*.md", "*.lnk", "*.log",
                         "*.wav", ".claude/**/*", "design_handoff_*/**/*"]


def _expand(globs):
    out = []
    for g in globs:
        hits = sorted(p for p in ROOT.glob(g) if p.is_file())
        out.extend(_rel(p) for p in hits)
    return out


@pytest.mark.parametrize("entry", MUST_BE_PUBLIC)
@pytest.mark.parametrize("check_ignore", ENGINES)
def test_public_files_are_not_ignored(entry, check_ignore, workdir):
    paths = _expand([entry])
    if not paths:
        pytest.skip(f"{entry}: nothing on disk matches yet")
    ignored = check_ignore(GITIGNORE.read_text(encoding="utf-8"), paths, workdir)
    assert not ignored, f"must be public but ignored: {ignored}"


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_private_files_are_ignored(check_ignore, workdir):
    paths = sorted(set(MUST_BE_PRIVATE) | set(_expand(MUST_BE_PRIVATE_GLOBS)))
    ignored = check_ignore(GITIGNORE.read_text(encoding="utf-8"), paths, workdir)
    leaked = [p for p in paths if p not in ignored]
    assert not leaked, f"must stay private but would be published: {leaked}"


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_gitignore_and_pytest_ini_files_are_tracked(check_ignore, workdir):
    paths = [".gitignore", "pytest.ini", "gui_pyside/pytest.ini"]
    for p in paths:
        assert (ROOT / p).is_file(), f"{p} is missing"
    ignored = check_ignore(GITIGNORE.read_text(encoding="utf-8"), paths, workdir)
    assert not ignored, f"must be tracked but ignored: {ignored}"


# --------------------------------------------------------------------------
# Census: nothing source-like may be ignored unless we expect it
# --------------------------------------------------------------------------

# Ignored DIRECTORIES that are expected to exist (name or glob, any depth).
EXPECTED_IGNORED_DIRS = ["venv*", ".venv", "env", "__pycache__", ".pytest_cache",
                         ".mypy_cache", ".ruff_cache", "htmlcov", "build", "dist",
                         "*.egg-info", ".claude", "design_handoff_*", "gui_pyside_pilot",
                         "huggingface", "models", ".vscode", ".idea"]
# Ignored FILES of source-like types that are expected (project-relative globs).
SOURCE_LIKE_EXT = {".py", ".ts", ".qm", ".ini", ".json", ".ps1", ".bat", ".yml", ".yaml",
                   ".toml", ".cfg", ".md", ".png", ".ico", ".svg", ".txt", ".html",
                   ".css", ".lock", ".gitattributes", ".gitignore"}
EXPECTED_IGNORED_SOURCE_LIKE = [
    # internal documents (see MUST_BE_PRIVATE)
    "HANDOFF.md", "SECURITY-TRUST-BOUNDARY.md", "SYSTEM-BOUNDARY.md",
    "feature-roadmap.md", "qa-adversarial-findings-*.md", "release-readiness-plan.md",
    "*-plan.md", "WORKLOG*", "CLAUDE.md", "live-consent-legal-brief.md",
    "first-run-token-flow-design.md",
    # developer-machine leftovers
    "unused.txt", "gui_pyside/harness.py", "gui_pyside/logic_check.py",
    "gui_pyside/logic_check_task.py",
    # secrets
    "hf_token.txt", "token*.txt",
    # run output / verification stamps
    "verified_model_hashes.json", "*_result.json", "*_speakers.json",
    "*_transcript_speakers.*",
]


def _walk_project():
    """Yield (relpath, is_dir) for the project tree, not descending into
    directories the Python engine already ignores (git doesn't either)."""
    rules = parse_gitignore(GITIGNORE.read_text(encoding="utf-8"))
    stack = [ROOT]
    while stack:
        d = stack.pop()
        for entry in os.scandir(d):
            rel = _rel(entry.path)
            if rel == ".git":
                continue
            if entry.is_dir(follow_symlinks=False):
                yield rel, True
                if not python_is_ignored(rules, rel, is_dir=True):
                    stack.append(Path(entry.path))
            else:
                yield rel, False


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_census_no_unexpected_ignored_source(check_ignore, workdir):
    text = GITIGNORE.read_text(encoding="utf-8")
    entries = list(_walk_project())
    # Directory-only rules (`models/`) need the path to be a directory; both
    # engines see that through a child path, so ask about a probe file inside.
    asked = {}
    for rel, is_dir in entries:
        asked[rel + "/.probe" if is_dir else rel] = (rel, is_dir)
    ignored = check_ignore(text, sorted(asked), workdir)
    unexpected = []
    for key in sorted(ignored):
        rel, is_dir = asked[key]
        name = rel.rsplit("/", 1)[-1]
        if is_dir:
            if not any(fnmatch.fnmatch(name, g) for g in EXPECTED_IGNORED_DIRS):
                unexpected.append(f"dir  {rel}/ <- {ignored[key]}")
            continue
        if Path(name).suffix.lower() not in SOURCE_LIKE_EXT and name not in (".gitignore",):
            continue  # logs, media, bytecode, weights, shortcuts: fine to ignore
        parts = rel.split("/")
        if any(fnmatch.fnmatch(p, g) for p in parts[:-1] for g in EXPECTED_IGNORED_DIRS):
            continue  # inside an ignored dir (nested files of e.g. .pytest_cache)
        if not any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(name, g)
                   for g in EXPECTED_IGNORED_SOURCE_LIKE):
            unexpected.append(f"file {rel} <- {ignored[key]}")
    assert not unexpected, (
        "ignored but not in the expected-private allowlist (over-broad rule?):\n  "
        + "\n  ".join(unexpected)
    )


# --------------------------------------------------------------------------
# Mutation checks: the guards must FAIL for bad rules (real file untouched)
# --------------------------------------------------------------------------

def _mutated(extra_line):
    return GITIGNORE.read_text(encoding="utf-8").rstrip("\n") + "\n" + extra_line + "\n"


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_mutation_g1_rule_is_caught(check_ignore, workdir):
    """Putting `hf_token*` back must make the import check fail, naming
    hf_token.py. If this test ever fails, the guard above is toothless."""
    with pytest.raises(AssertionError, match=r"hf_token\.py"):
        check_no_ignored_sources(_mutated("hf_token*"), check_ignore, workdir)


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_mutation_g1_rule_is_also_caught_by_public_list(check_ignore, workdir):
    ignored = check_ignore(_mutated("hf_token*"), ["hf_token.py", "hf_token.txt"], workdir)
    assert "hf_token.py" in ignored


@pytest.mark.parametrize("bad_rule, victim", [
    ("hf_token*", "hf_token.py"),
    ("*token*", "hf_token.py"),
    ("*.py", "transcribe_with_speakers.py"),
    ("gui_pyside/", "gui_pyside/store.py"),
    ("tests/", "tests/conftest.py"),
    ("*_version.py", "scribby_version.py"),
    ("*.md", "README.md"),
    ("*.ts", "gui_pyside/translations/scribby_ru.ts"),
    ("*.qm", "gui_pyside/translations/scribby_ru.qm"),
    ("*.ini", "pytest.ini"),
    ("assets/", "assets/icon/scribby.ico"),
    (".gitignore", ".gitignore"),
    ("requirements*.txt", "requirements-gui.txt"),
    ("summary_templates/", "summary_templates/default.md"),
    ("LICENSE", "LICENSE"),
])
@pytest.mark.parametrize("check_ignore", ENGINES)
def test_mutation_bad_rules_hit_the_public_files(check_ignore, workdir, bad_rule, victim):
    """Each plausible over-broad rule must be seen hitting a must-be-public
    path by the engines the public-file test uses."""
    ignored = check_ignore(_mutated(bad_rule), [victim], workdir)
    assert victim in ignored, f"`{bad_rule}` was not detected as ignoring {victim}"


@pytest.mark.parametrize("check_ignore", ENGINES)
def test_mutation_missing_private_rule_is_caught(check_ignore, workdir):
    text = "\n".join(
        line for line in GITIGNORE.read_text(encoding="utf-8").splitlines()
        if line.strip() not in ("/HANDOFF.md", "hf_token.txt")
    )
    ignored = check_ignore(text, ["HANDOFF.md", "hf_token.txt"], workdir)
    assert ignored == {}, "removing the rules should un-ignore both files"


# --------------------------------------------------------------------------
# Engine agreement: (b) must not drift from (a) / pathspec
# --------------------------------------------------------------------------

def _agreement_paths():
    paths = set(MUST_BE_PRIVATE) | set(_expand(MUST_BE_PUBLIC)) | set(first_party_imports())
    paths |= {"hf_token.py", "hf_token", "gui_pyside/hf_token.txt", "a/b/token_x.txt",
              "models/x/y.bin", "docs/models/readme.md", "build/lib/x.py",
              "x.pyc", "x.pyo", "x.pyd", "x.pya", "out.log", "sub/out.log",
              "unused.txt", "sub/unused.txt", "gui_pyside/harness.py", "harness.py",
              "a_result.json", "x/a_speakers.json", "env/x", "src/env.py",
              ".env", ".env.local", "k.pem", "x/y.key", "x.gguf", "CLAUDE.md",
              "sub/CLAUDE.md", "sub/HANDOFF.md", "WORKLOGfoo.md", "docs/WORKLOG.md"}
    return sorted(paths)


@needs_git
def test_python_matcher_agrees_with_real_git(workdir):
    text = GITIGNORE.read_text(encoding="utf-8")
    paths = _agreement_paths()
    via_git = set(git_check_ignore(text, paths, workdir))
    via_python = set(python_check_ignore(text, paths))
    assert via_python == via_git, (
        f"python-only: {sorted(via_python - via_git)}; git-only: {sorted(via_git - via_python)}"
    )


def test_python_matcher_agrees_with_pathspec_when_installed():
    pathspec = pytest.importorskip("pathspec", reason="pathspec is not installed in this venv")
    text = GITIGNORE.read_text(encoding="utf-8")
    spec = pathspec.PathSpec.from_lines("gitwildmatch", text.splitlines())
    paths = _agreement_paths()
    via_spec = {p for p in paths if spec.match_file(p)}
    assert via_spec == set(python_check_ignore(text, paths))
