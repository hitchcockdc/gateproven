"""Follow the written guides exactly, so they cannot drift away from the code."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from gateproven.exceptions import load_exceptions

ROOT = Path(__file__).resolve().parent.parent
GUIDE = (ROOT / "docs" / "adding-an-app.md").read_text()


def blocks(kind):
    return re.findall(rf"```{kind}\n(.*?)```", GUIDE, re.S)


YAML, PYTHON, CSV, SHELL = blocks("yaml"), blocks("python"), blocks("csv"), blocks("sh")


def shell(command, folder):
    command = command.replace(".venv/bin/python", sys.executable)
    return subprocess.run(command, shell=True, cwd=folder, capture_output=True, text=True)


@pytest.fixture
def project(tmp_path):
    """A copy of the project with the guide's new app added, step by step."""
    for name in ("gateproven", "lab", "policies"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    policy = tmp_path / "policies" / "expense-checker.yaml"
    assert shell(next(s for s in SHELL if s.startswith("cp ")), tmp_path).returncode == 0
    marker = "# What the app must prove"
    policy.write_text(YAML[0] + marker + policy.read_text().split(marker, 1)[1])
    shown = shell(next(s for s in SHELL if "fingerprint" in s), tmp_path).stdout
    assert "waiting for finance-platform, security" in shown
    lines = "".join(f"  {name}: {shown.split()[0]}\n" for name in ("security", "finance-platform"))
    policy.write_text(re.sub(r"approved_by: .*\n", f"approved_by:\n{lines}", policy.read_text()))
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
    for name in ("gateproven", "policies"):
        shutil.copytree(ROOT / name, tmp_path / name)
    header, direct, gateway, _ = CSV[0].splitlines()
    (tmp_path / "requests.csv").write_text("\n".join([header, *[direct] * 150, *[gateway] * 150]) + "\n")
    decide = next(s for s in SHELL if "decide" in s)
    result = shell(decide, tmp_path)
    assert result.stdout.count("CLEAR: read") == 2 and "NOT CLEAR" not in result.stdout, result.stderr
    assert (tmp_path / "reports" / "invoice-extractor" / "2-baseline.md").exists()

    # Results from the second file count too, but the checks it leaves out still fail.
    (tmp_path / "tests.yaml").write_text(YAML[1])
    shadow = decide.strip().splitlines()[-2:]
    result = shell("\n".join(shadow).replace("baseline", "shadow") + " --tests tests.yaml", tmp_path)
    assert result.stdout.startswith("NOT CLEAR"), result.stderr
    record = json.loads((tmp_path / "reports" / "invoice-extractor" / "3-shadow.json").read_text())
    assert {c["name"]: c["passed"] for c in record["checks"]}["max_real_actions_by_copies"]

    pack = next(s for s in SHELL if "check-pack" in s).replace("policies/", "policies/")
    assert "Nothing was changed" in shell(pack, tmp_path).stdout
    status = shell(next(s for s in SHELL if "status" in s), tmp_path)
    assert status.returncode == 1 and "invoice-extractor: Stopped at shadow" in status.stdout


def test_exception_template_is_accepted(tmp_path):
    text = (ROOT / "docs" / "templates.md").read_text()
    (tmp_path / "one.yaml").write_text(re.search(r"```yaml\n(.*?)```", text, re.S).group(1))
    assert load_exceptions(tmp_path)[0]["app"] == "old-reporting-tool"
