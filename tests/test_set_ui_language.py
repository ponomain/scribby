"""installer/set_ui_language.py: writes ui_language into the app's settings.json."""
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys

import pytest

import installer_texts
from installer_texts import PROJECT_ROOT

SCRIPT = PROJECT_ROOT / "installer" / "set_ui_language.py"


def _run(tmp_path, *args):
    env = dict(os.environ, APPDATA=str(tmp_path))
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True,
                          env=env, stdin=subprocess.DEVNULL, timeout=60)


def _settings(tmp_path):
    return tmp_path / "Scribby" / "settings.json"


def test_set_ui_language_creates_file_when_missing(tmp_path):
    r = _run(tmp_path, "--locale", "de")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(_settings(tmp_path).read_text(encoding="utf-8")) == {"ui_language": "de"}


def test_set_ui_language_keeps_other_keys_and_first_run(tmp_path):
    path = _settings(tmp_path)
    path.parent.mkdir()
    before = {"first_run_done": False, "language": "auto", "ui_language": "en", "x": [1]}
    path.write_text(json.dumps(before), encoding="utf-8")
    r = _run(tmp_path, "--locale", "pt_BR")
    assert r.returncode == 0, r.stdout + r.stderr
    after = json.loads(path.read_text(encoding="utf-8"))
    assert list(after.items()) == list({**before, "ui_language": "pt_BR"}.items())


@pytest.mark.parametrize("content", [b"{not json", b"\xef\xbb\xbf{\"ui_language\": \"en\"}", b"[1,2]"],
                         ids=["broken", "bom", "list"])
def test_set_ui_language_leaves_unreadable_file_untouched(tmp_path, content):
    path = _settings(tmp_path)
    path.parent.mkdir()
    path.write_bytes(content)
    r = _run(tmp_path, "--locale", "ru")
    assert r.returncode == 3, r.stdout + r.stderr
    assert path.read_bytes() == content


@pytest.mark.parametrize("code", ["xx", "", "pt-BR"])
def test_set_ui_language_refuses_unknown_code(tmp_path, code):
    r = _run(tmp_path, "--locale", code)
    assert r.returncode == 2, r.stdout + r.stderr
    assert not _settings(tmp_path).exists()


def test_set_ui_language_write_failure_leaves_no_temp(tmp_path):
    path = _settings(tmp_path)
    path.parent.mkdir()
    path.write_text('{"ui_language": "en"}', encoding="utf-8")
    os.chmod(path, stat.S_IREAD)  # on Windows: the read-only attribute
    try:
        r = _run(tmp_path, "--locale", "de")
    finally:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    assert r.returncode == 4, r.stdout + r.stderr
    assert list(path.parent.glob(".settings-*.tmp")) == []
    assert path.read_text(encoding="utf-8") == '{"ui_language": "en"}'


def test_set_ui_language_codes_match_the_app():
    spec = importlib.util.spec_from_file_location("set_ui_language", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = tuple(c for c, _ in installer_texts.app_ui_locales())
    assert module.UI_LOCALES == app
    setup = (PROJECT_ROOT / "setup.ps1").read_text(encoding="utf-8")
    m = re.search(r"\[ValidateSet\(([^)]*)\)\]\s*\[string\]\$UiLanguage", setup)
    assert m, "no ValidateSet for -UiLanguage in setup.ps1"
    assert tuple(re.findall(r"'([^']+)'", m.group(1))) == app
