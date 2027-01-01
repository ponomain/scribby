"""docs/benchmarks.md and its charts show the numbers of benchmarks/results.json."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks"))

import make_report  # noqa: E402


def test_page_and_charts_match_the_results():
    stale = [path.name for path, content in make_report.files().items()
             if path.read_text(encoding="utf-8") != content]
    assert not stale, "run benchmarks/make_report.py"


def test_russian_site_page_and_charts_are_fully_translated(tmp_path):
    (tmp_path / "ru").mkdir()
    page = "\n".join(f"<!-- generated:{name} -->\n<!-- /generated -->" for name in make_report.SITE_BLOCKS)
    for folder in (tmp_path, tmp_path / "ru"):
        (folder / "benchmarks.html").write_text(page, encoding="utf-8")

    labels = {"en": set(), "ru": set()}
    for path, content in make_report.site_files(tmp_path).items():
        language = "ru" if path.parent.name == "ru" or path.stem.endswith("-ru") else "en"
        labels[language].update(re.findall(r">([^<>]+)</(?:text|th|td)>", content))

    kept = {*make_report.NAMES.values(), *" ".join(make_report.NAMES.values()).split(), *make_report.LANGUAGES}
    assert {label for label in labels["en"] & labels["ru"] if re.search("[A-Za-z]", label)} <= kept
    assert not [label for label in labels["ru"] if re.search(r"\d\.\d", label)]
