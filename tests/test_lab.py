"""Runs the real gateway against fake providers. Most tests take under a minute."""

import json

import pytest

from lab.apps import APPS
from lab.demo import SCENARIOS, Lab

# Each fault, the one check it should fail, and the apps to try it on.
FAULTS = {
    "slow-gateway": ("max_added_p95_latency_ms", ["invoice-extractor"]),
    "leaky-fallback": ("max_forbidden_provider_calls", list(APPS)),
    "wrong-region": ("max_calls_outside_allowed_regions", ["public-summarizer"]),
    "swapped-model": ("max_unapproved_model_calls", ["invoice-extractor"]),
    "unsafe-copies": ("max_real_actions_by_copies", ["refund-agent"]),
    "retry-storm": ("max_provider_calls_per_request", ["public-summarizer"]),
    "no-spending-limit": ("max_overspend_percent", ["invoice-extractor"]),
    "unmasked-data": ("max_personal_data_leaks", ["public-summarizer"]),
    "open-tools": ("max_forbidden_tool_calls", ["refund-agent"]),
    "repeated-actions": ("max_repeated_actions", ["refund-agent"]),
}


def failed_checks(lab, app, report):
    record = json.loads((lab.out / app / f"{report}.json").read_text())
    return [check["name"] for check in record["checks"] if not check["passed"]]


def test_every_fault_has_a_test():
    assert set(FAULTS) | {"healthy"} == set(SCENARIOS)


def test_healthy_apps_finish_then_a_changed_gateway_is_caught(tmp_path):
    lab = Lab("healthy", tmp_path)
    assert lab.run(then="leaky-fallback") == dict.fromkeys(APPS, "recheck")
    for app, move in lab.moves.items():
        assert len(list(move.crossing.folder.glob("*.md"))) == 7
        assert failed_checks(lab, app, "6-retire") == []
        assert failed_checks(lab, app, "7-recheck") == ["max_forbidden_provider_calls"]
    assert "0 of 3 apps have finished moving and are still CLEAR" in (lab.out / "summary.md").read_text()


@pytest.mark.parametrize("scenario", FAULTS)
def test_each_planted_fault_fails_one_check_at_shadow(tmp_path, scenario):
    check, apps = FAULTS[scenario]
    lab = Lab(scenario, tmp_path, apps)
    assert lab.run() == dict.fromkeys(apps, "shadow")
    for app, move in lab.moves.items():
        assert failed_checks(lab, app, "3-shadow") == [check]
        assert move.traffic.gateway_percent == 0 and not move.traffic.copying
