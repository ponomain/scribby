"""Write the installer's language into Scribby's settings.json (ui_language only).

Run by setup.ps1 -UiLanguage as: python.exe -I set_ui_language.py --locale <code> [--settings <file>].
Exit codes: 0 written, 2 bad arguments, 3 file exists but is not a JSON object (left untouched),
4 write failed (no temporary file left).
"""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

# Same codes and order as gui_pyside/i18n.py SUPPORTED_UI_LOCALES (pinned by tests).
UI_LOCALES: tuple[str, ...] = ("en", "ru", "zh_CN", "hi", "es", "fr", "ar", "pt_BR", "de")


def settings_path() -> Path:
    """Same location as gui_pyside/store.py SETTINGS_PATH."""
    return Path(os.environ.get("APPDATA", os.path.expanduser("~"))) / "Scribby" / "settings.json"


def set_ui_language(path: Path, locale: str) -> int:
    # Not store.load_settings/save_settings: the first drops unknown keys and turns a broken
    # file into defaults, the second hides write errors.
    if locale not in UI_LOCALES:
        print(f"unknown interface language code: {locale!r}")
        return 2
    data = {}
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            print(f"settings file is not readable JSON ({type(e).__name__}); left unchanged")
            return 3
        if not isinstance(data, dict):
            print("settings file does not hold a JSON object; left unchanged")
            return 3
    data["ui_language"] = locale
    tmp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".settings-", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError as e:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        print(f"could not write the settings file ({type(e).__name__}: {e.strerror})")
        return 4
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"bad arguments: {message}")
        sys.exit(2)


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(description=__doc__.splitlines()[0])
    parser.add_argument("--locale", required=True)
    parser.add_argument("--settings", type=Path)
    args = parser.parse_args(argv)
    return set_ui_language(args.settings or settings_path(), args.locale)


if __name__ == "__main__":
    sys.exit(main())
