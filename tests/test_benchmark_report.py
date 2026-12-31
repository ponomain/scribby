"""docs/benchmarks.md and its charts show the numbers of benchmarks/results.json."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks"))

import make_report  # noqa: E402


def test_page_and_charts_match_the_results():
    stale = [path.name for path, content in make_report.files().items()
             if path.read_text(encoding="utf-8") != content]
    assert not stale, "run benchmarks/make_report.py"
