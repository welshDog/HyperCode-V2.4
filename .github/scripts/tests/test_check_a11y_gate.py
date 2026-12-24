"""The accessibility gate must only pass when pages were really scanned and are clean."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_a11y_gate.py"


def page(url="http://x/", impact=None, passes=1):
    violations = [{"id": "color-contrast", "impact": impact, "help": "h", "nodes": [{}]}] if impact else []
    return {"url": url, "violations": violations, "passes": [{"id": "p"}] * passes}


def run(tmp_path, report, *extra):
    path = tmp_path / "axe.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--report", str(path), "--fail-on", "CRITICAL,HIGH", *extra],
        capture_output=True, text=True, encoding="utf-8",
    )


def test_clean_page_passes(tmp_path):
    assert run(tmp_path, [page()]).returncode == 0
    assert run(tmp_path, page()).returncode == 0


@pytest.mark.parametrize("impact,code", [("critical", 1), ("serious", 1), ("moderate", 0), ("minor", 0)])
def test_only_high_and_critical_block(tmp_path, impact, code):
    assert run(tmp_path, [page(impact=impact)]).returncode == code


def test_a_problem_on_any_page_blocks_and_names_the_page(tmp_path):
    result = run(tmp_path, [page("http://x/a"), page("http://x/b", "critical")])
    assert result.returncode == 1
    assert "http://x/b" in result.stdout


@pytest.mark.parametrize("report", [[], {}, "text", [page(passes=0)], [page(), "junk"]])
def test_nothing_scanned_is_not_a_pass(tmp_path, report):
    assert run(tmp_path, report).returncode == 2


def test_missing_pages_are_not_a_pass(tmp_path):
    assert run(tmp_path, [page()], "--expect-pages", "2").returncode == 2
    assert run(tmp_path, [page(), page()], "--expect-pages", "2").returncode == 0
