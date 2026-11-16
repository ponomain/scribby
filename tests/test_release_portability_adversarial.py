"""Adversarial QA of the 2026-11-07 release-portability change (security_check
derives its paths from its own location), beyond test_release_portability.py.

1. The module really is relocatable: copied under a path with spaces,
   parentheses and Cyrillic (the shape of a user's "C:\\Users\\<name>\\...\\Scribby copy"),
   every derived path follows the copy and nothing points back at the checkout
   this was developed in.
2. A mistyped flag must not silently turn an offline-intended run into an
   online one (xfail: real defect, see the marker).
"""
import importlib.util
import os
import shutil
import sys
from pathlib import Path

import pytest

import security_check as sc

REPO_ROOT = Path(__file__).resolve().parent.parent
DEV_ROOT_RE = r"Local Projects[\\/]+Scribby"


def _import_copy(tmp_path):
    folder = tmp_path / "Проект Скрибби (копия) 1"
    folder.mkdir()
    shutil.copy(REPO_ROOT / "security_check.py", folder / "security_check.py")
    spec = importlib.util.spec_from_file_location("security_check_relocated", folder / "security_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return folder, module


def test_relocated_copy_derives_every_path_from_where_it_lives(tmp_path):
    folder, mod = _import_copy(tmp_path)
    root = str(folder)
    assert mod.PROJECT_ROOT == root
    assert mod.VENV_PYTHON == os.path.join(root, "venv312", "Scripts", "python.exe")
    assert mod.VENV_GUI_PYTHON == os.path.join(root, "venv_gui", "Scripts", "python.exe")
    assert mod.VENV_GUI_SITE_PACKAGES == os.path.join(root, "venv_gui", "Lib", "site-packages")
    assert mod.PINNED_BASELINE_PATH == os.path.join(root, "pinned-packages.lock.json")
    assert mod.KNOWN_IOC_PATHS == [
        os.path.join(root, "venv312", "Lib", "site-packages", "lightning", "_runtime")]


def test_relocated_copy_has_no_path_constant_pointing_at_the_dev_checkout(tmp_path):
    import re

    _folder, mod = _import_copy(tmp_path)
    leaks = {}
    for name in dir(mod):
        value = getattr(mod, name)
        flat = [value] if isinstance(value, str) else [v for v in value if isinstance(v, str)] \
            if isinstance(value, (list, tuple)) else []
        hits = [v for v in flat if re.search(DEV_ROOT_RE, v, re.IGNORECASE)]
        if hits:
            leaks[name] = hits
    assert leaks == {}


def test_relocated_copy_with_no_venvs_does_not_crash_on_the_path_helpers(tmp_path):
    """A fresh checkout has no venv312/venv_gui yet: listing packages must
    degrade to an error value, never raise out of the helper."""
    _folder, mod = _import_copy(tmp_path)
    installed, error = mod.get_installed_versions(mod.VENV_PYTHON, offline=True)
    assert error  # a message, not an exception
    assert not installed


class _Scanned(Exception):
    pass


def _tripwired(monkeypatch, argv):
    monkeypatch.delenv(sc.OFFLINE_ENV, raising=False)
    monkeypatch.setattr(sys, "argv", ["security_check.py", *argv])

    def tripwire(*a, **k):
        raise _Scanned(argv)

    for name in ("run_pip_outdated", "build_findings", "generate_pinned_baseline"):
        monkeypatch.setattr(sc, name, tripwire)


@pytest.mark.parametrize("flag", ["--ofline", "--offine", "--OFFLINE", "--off", "-x", "--update-pinned"])
def test_an_unknown_flag_is_rejected_before_any_scan_starts(monkeypatch, capsys, flag):
    """Was a P3 defect (fixed 2026-11-07): an unknown flag was taken as the
    output folder and a full ONLINE run started."""
    _tripwired(monkeypatch, [flag])

    with pytest.raises(SystemExit) as exc:
        sc.main()

    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert flag in err and "usage" in err.lower()


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_prints_usage_and_exits_0_without_scanning(monkeypatch, capsys, flag):
    _tripwired(monkeypatch, [flag])

    with pytest.raises(SystemExit) as exc:
        sc.main()

    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "usage" in out.lower() and "--offline" in out


@pytest.mark.parametrize("argv,offline,output_dir", [
    ([r"C:\out"], False, r"C:\out"),
    ([r"C:\out", "--offline"], True, r"C:\out"),
    (["", "--offline"], True, ""),
    ([], False, ""),
    (["--offline"], True, ""),
    (["--", "-folder"], False, "-folder"),
])
def test_the_exact_gui_command_lines_still_parse(argv, offline, output_dir):
    """workers.build_security_check_args(): <output_dir> [--offline]."""
    args = sc.parse_args(argv)
    assert args.offline is offline
    assert args.output_dir == output_dir
    assert args.update_pinned_baseline is False
