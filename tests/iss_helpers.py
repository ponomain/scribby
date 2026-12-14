"""Readers for installer\\scribby.iss shared by the static .iss tests."""
import re

import pytest

from uninstall_harness import PROJECT_ROOT

ISS = PROJECT_ROOT / "installer" / "scribby.iss"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"


@pytest.fixture(scope="module")
def iss():
    return ISS.read_text(encoding="utf-8-sig")


def sections(text):
    """{section name (lower case): body} of an .iss script."""
    result = {}
    name = None
    for line in text.splitlines():
        m = re.match(r"^\[(\w+)\]\s*$", line)
        if m:
            name = m.group(1).lower()
            result.setdefault(name, [])
            continue
        if name is not None:
            result[name].append(line)
    return {k: "\n".join(v) for k, v in result.items()}


def section(text, name):
    found = sections(text)
    assert name.lower() in found, name
    return found[name.lower()]


def routine(code, name):
    """Body of one top-level Pascal procedure/function, up to the next one."""
    m = re.search(rf"^(?:procedure|function) {name}\b.*?(?=^(?:procedure|function) |\Z)", code, re.M | re.S)
    assert m, f"no routine {name}"
    return m.group(0)


def messages(text):
    """{(lang, name): value} from [CustomMessages]."""
    found = {}
    for line in section(text, "CustomMessages").splitlines():
        m = re.match(r"^(en|ru)\.(\w+)=(.*)$", line)
        if m:
            key = (m.group(1), m.group(2))
            assert key not in found, f"duplicate message {key}"
            found[key] = m.group(3)
    return found
