"""Runs the real gateway against fake providers. Most tests take under a minute."""

import json

import pytest

from gateproven.crossing import standing
from lab.agentgateway import NOT_PLANTED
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


# agentgateway sets a failing provider aside, so this fault also sends everyday requests to another region.
ALSO_FAILS = {("agentgateway", "leaky-fallback"): {"max_calls_outside_allowed_regions"}}


def stops_at_shadow(folder, scenario, gateway):
    check, apps = FAULTS[scenario]
    lab = Lab(scenario, folder, apps, gateway)
    assert lab.run() == dict.fromkeys(apps, "shadow")
    for app, move in lab.moves.items():
        failed = failed_checks(lab, app, "3-shadow")
        assert check in failed and set(failed) <= {check} | ALSO_FAILS.get((gateway, scenario), set())
        assert move.traffic.gateway_percent == 0 and not move.traffic.copying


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
    stops_at_shadow(tmp_path, scenario, "litellm")


@pytest.mark.parametrize("scenario", sorted(set(FAULTS) - NOT_PLANTED))
def test_second_gateway_catches_the_same_faults(tmp_path, scenario):
    stops_at_shadow(tmp_path, scenario, "agentgateway")


def test_moving_to_a_second_gateway_withdraws_every_clear(tmp_path):
    lab = Lab("healthy", tmp_path, ["refund-agent"], "agentgateway")
    assert lab.run() == {"refund-agent": None}
    policy = lab.policies["refund-agent"]
    assert standing(policy, lab.out, lab.gateway.setup).current
    assert standing(policy, lab.out, "litellm 1.115.0, settings abc").reason == "the gateway changed"
