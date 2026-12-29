"""Follow the written guides exactly, so they cannot drift away from the code."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUIDE = (ROOT / "docs" / "adding-an-app.md").read_text()
YAML = re.findall(r"```yaml\n(.*?)```", GUIDE, re.S)
PYTHON = re.findall(r"```python\n(.*?)```", GUIDE, re.S)


@pytest.fixture
def project(tmp_path):
    """A copy of the project with the guide's new app added, step by step."""
    for name in ("gateproven", "lab", "policies"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    marker = "# What the app must prove"
    copied = (tmp_path / "policies" / "invoice-extractor.yaml").read_text()
    (tmp_path / "policies" / "expense-checker.yaml").write_text(YAML[0] + marker + copied.split(marker, 1)[1])
    apps = tmp_path / "lab" / "apps.py"
    before, line, after = re.split(r"^(APPS = .*\n)", apps.read_text(), flags=re.M)
    assert line.startswith("APPS =")
    apps.write_text(before + PYTHON[0] + PYTHON[1] + after)
    return tmp_path


@pytest.mark.parametrize("scenario, last_stage, code", [("healthy", "6-retire", 0), ("leaky-fallback", "3-shadow", 1)])
def test_adding_an_app(project, scenario, last_stage, code):
    result = subprocess.run([sys.executable, "-m", "lab.demo", "--app", "expense-checker", "--scenario", scenario],
                            cwd=project, capture_output=True, text=True)
    assert result.returncode == code, result.stdout + result.stderr
    folder = project / "out" / scenario / "expense-checker"
    assert sorted(folder.glob("*.json"))[-1].stem == last_stage
    baseline = json.loads((folder / "2-baseline.json").read_text())
    assert all(check["passed"] for check in baseline["checks"])


def test_using_the_checks_on_a_real_app(tmp_path):
    shutil.copytree(ROOT / "gateproven", tmp_path / "gateproven")
    shutil.copytree(ROOT / "policies", tmp_path / "policies")
    result = subprocess.run([sys.executable, "-c", PYTHON[2]], cwd=tmp_path, capture_output=True, text=True)
    assert result.stdout.strip() == "CLEAR", result.stderr
    assert (tmp_path / "reports" / "invoice-extractor" / "2-baseline.md").exists()
