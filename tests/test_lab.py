"""Runs the real gateway against fake providers. Each test takes one to three minutes."""

import json

import pytest

from lab.apps import APPS
from lab.demo import SCENARIOS, Lab

FAULTS = {
    "slow-gateway": "max_added_p95_latency_ms",
    "leaky-fallback": "max_forbidden_provider_calls",
    "unsafe-copies": "max_real_actions_by_copies",
    "retry-storm": "max_provider_calls_per_request",
    "no-spending-limit": "max_overspend_percent",
    "wrong-region": "max_calls_outside_allowed_regions",
    "unmasked-data": "max_personal_data_leaks",
}


def test_every_fault_has_a_test():
    assert set(FAULTS) | {"healthy"} == set(SCENARIOS)


def test_healthy_apps_finish(tmp_path):
    lab = Lab("healthy", tmp_path)
    assert lab.run() == dict.fromkeys(APPS)
    for move in lab.moves.values():
        assert len(list(move.crossing.folder.glob("*.md"))) == 6
    assert f"{len(APPS)} of {len(APPS)} apps have finished" in (lab.out / "summary.md").read_text()


@pytest.mark.parametrize("scenario", FAULTS)
def test_each_planted_fault_stops_every_app(tmp_path, scenario):
    lab = Lab(scenario, tmp_path)
    assert lab.run() == dict.fromkeys(APPS, "shadow")
    for move in lab.moves.values():
        record = json.loads((move.crossing.folder / "3-shadow.json").read_text())
        assert [c["name"] for c in record["checks"] if not c["passed"]] == [FAULTS[scenario]]
        assert move.traffic.gateway_percent == 0 and not move.traffic.copying
