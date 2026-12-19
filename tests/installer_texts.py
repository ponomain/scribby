"""Readers for the installer texts in installer\\lang\\scribby-<code>.isl (no Qt)."""
import ast
import os
import re
import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LANG_DIR = PROJECT_ROOT / "installer" / "lang"

# What the "compile check" copies: everything scribby.iss reads from {#StageDir}.
_STAGE_FILES = ("installer/scribby.iss", "installer/installer-helper.ps1", "uninstall-manifest.txt",
                "LICENSE", "assets/icon/scribby.ico")


def language_entries(iss_text: str) -> list[tuple[str, str]]:
    """(name, MessagesFile) of every [Languages] line, in order."""
    body = re.search(r"^\[Languages\]\s*$(.*?)(?=^\[|\Z)", iss_text, re.M | re.S)
    assert body, "no [Languages] section"
    return re.findall(r'^Name: "(\w+)"; MessagesFile: "([^"]*)"', body.group(1), re.M)


def messages(section: str = "CustomMessages") -> dict[tuple[str, str], str]:
    """{(code, name): value} from one section of every scribby-<code>.isl."""
    found = {}
    for path in sorted(LANG_DIR.glob("scribby-*.isl")):
        code = path.stem.removeprefix("scribby-")
        current = None
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            head = re.match(r"^\[(\w+)\]\s*$", line)
            if head:
                current = head.group(1)
                continue
            m = re.match(r"^(\w+)=(.*)$", line)
            if m and current == section:
                key = (code, m.group(1))
                assert key not in found, f"duplicate message {key} in {path.name}"
                found[key] = m.group(2)
    return found


def app_ui_locales() -> list[tuple[str, str]]:
    """SUPPORTED_UI_LOCALES of gui_pyside/i18n.py, read without importing PySide6."""
    tree = ast.parse((PROJECT_ROOT / "gui_pyside" / "i18n.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SUPPORTED_UI_LOCALES" for t in node.targets):
            return [tuple(pair) for pair in ast.literal_eval(node.value)]
    raise AssertionError("SUPPORTED_UI_LOCALES not found in gui_pyside/i18n.py")


def iscc_path() -> Path | None:
    local = os.environ.get("LOCALAPPDATA")
    path = Path(local) / "Programs" / "Inno Setup 6" / "ISCC.exe" if local else None
    return path if path and path.is_file() else None


def compile_scratch(tmp_path: Path) -> tuple[int, str]:
    """Compile a small copy of the script (no venv in the stage); returns (exit code, output)."""
    iscc = iscc_path()
    assert iscc, "ISCC.exe not found"
    stage, out = tmp_path / "iscc-stage", tmp_path / "iscc-out"
    for rel in _STAGE_FILES:
        (stage / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROJECT_ROOT / rel, stage / rel)
    run = subprocess.run(
        [str(iscc), "/DAppVersion=0.0.1", "/DMinDriverMajor=580", f"/DStageDir={stage}",
         f"/DLangDir={LANG_DIR}", f"/O{out}", str(stage / "installer" / "scribby.iss")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    shutil.rmtree(out, ignore_errors=True)  # the built setup .exe is never kept or run
    return run.returncode, run.stdout + run.stderr
