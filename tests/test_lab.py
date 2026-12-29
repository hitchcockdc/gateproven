"""Runs the real gateway against fake providers. Each run takes under a minute."""

import json

import pytest

from lab.demo import Lab

POLICY = "policies/invoice-extractor.yaml"


def failed(lab, stage_file):
    record = json.loads((lab.crossing.folder / stage_file).read_text())
    return [check["name"] for check in record["checks"] if not check["passed"]]


def test_healthy_app_finishes(tmp_path):
    lab = Lab(POLICY, "healthy", tmp_path)
    assert lab.run() is None
    assert len(list(lab.crossing.folder.glob("*.md"))) == 6


@pytest.mark.parametrize("scenario, expected", [
    ("slow-gateway", "max_added_p95_latency_ms"),
    ("leaky-fallback", "max_forbidden_provider_calls"),
    ("unsafe-copies", "max_real_actions_by_copies"),
])
def test_each_planted_fault_is_caught(tmp_path, scenario, expected):
    lab = Lab(POLICY, scenario, tmp_path)
    assert lab.run() == "shadow"
    assert failed(lab, "3-shadow.json") == [expected]
    assert lab.traffic.gateway_percent == 0 and not lab.traffic.copying
