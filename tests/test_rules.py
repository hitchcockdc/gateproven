import math

import pytest
import yaml

from gateproven.checks import Check, evaluate, p95
from gateproven.crossing import Crossing, NotClear
from gateproven.policy import STAGES, PolicyError, load
from gateproven.summary import summarize
from gateproven.traffic import Traffic

SAMPLE = "policies/invoice-extractor.yaml"
GOOD = Check("min_requests", "Requests", "", "1", "1", True)
BAD = Check("min_requests", "Requests", "", "0", "1", False)


def changed(tmp_path, edit):
    data = yaml.safe_load(open(SAMPLE))
    edit(data)
    path = tmp_path / "policy.yaml"
    path.write_text(yaml.safe_dump(data))
    return path


@pytest.mark.parametrize("edit", [
    lambda d: d.pop("owner"),
    lambda d: d.update(ownr="typo"),
    lambda d: d.update(approvers=[]),
    lambda d: d.pop("allowed_regions"),
    lambda d: d.update(allowed_regions=[]),
    lambda d: d.update(allowed_regions="us"),
    lambda d: d.update(mask=["emial"]),
    lambda d: d.update(spending_limit_usd=0),
    lambda d: d["checks"]["shadow"].pop("max_real_actions_by_copies"),
    lambda d: d["checks"]["shadow"].update(max_added_p95_latency_ms="150"),
    lambda d: d["checks"]["shadow"].update(max_added_p95_latency_ms=True),
    lambda d: d["checks"]["shadow"].update(max_added_p95_latency_ms=math.nan),
    lambda d: d["checks"]["shadow"].update(max_added_p95_latency_ms=math.inf),
])
def test_bad_policies_are_refused(tmp_path, edit):
    with pytest.raises(PolicyError):
        load(changed(tmp_path, edit))


def test_missing_approval_is_reported(tmp_path):
    assert load(SAMPLE).missing_approvals == []
    path = changed(tmp_path, lambda d: d.update(approved_by=["finance-platform"]))
    assert load(path).missing_approvals == ["security"]


@pytest.mark.parametrize("value, passed", [(150, True), (150.1, False), (-5, True)])
def test_highest_allowed_value(value, passed):
    assert evaluate({"max_added_p95_latency_ms": 150}, {"max_added_p95_latency_ms": value})[0].passed is passed


@pytest.mark.parametrize("value, passed", [(99.0, True), (98.9, False)])
def test_lowest_allowed_value(value, passed):
    assert evaluate({"min_valid_output_percent": 99.0}, {"min_valid_output_percent": value})[0].passed is passed


@pytest.mark.parametrize("measured", [{}, {"max_direct_calls": math.nan}, {"max_direct_calls": None}])
def test_missing_measurement_fails(measured):
    check = evaluate({"max_direct_calls": 0}, measured)[0]
    assert not check.passed and check.result == "not measured"


def test_p95():
    assert p95(range(1, 101)) == 95
    assert math.isnan(p95([]))


def test_stages_cannot_be_skipped(tmp_path):
    crossing = Crossing(load(SAMPLE), tmp_path)
    with pytest.raises(NotClear):
        crossing.decide("shadow", [GOOD])
    assert crossing.decide("inventory", [GOOD])
    assert not crossing.decide("baseline", [BAD])
    with pytest.raises(NotClear):
        crossing.decide("shadow", [GOOD])
    assert crossing.decide("baseline", [GOOD])
    assert crossing.decide("shadow", [GOOD])


def test_no_checks_is_not_clear(tmp_path):
    assert not Crossing(load(SAMPLE), tmp_path).decide("inventory", [])


def test_changed_policy_starts_again(tmp_path):
    assert Crossing(load(SAMPLE), tmp_path).decide("inventory", [GOOD])
    path = changed(tmp_path, lambda d: d.update(policy_version=2))
    with pytest.raises(NotClear, match="policy changed"):
        Crossing(load(path), tmp_path).decide("baseline", [GOOD])


def test_repeating_a_stage_cancels_later_decisions(tmp_path):
    crossing = Crossing(load(SAMPLE), tmp_path)
    for stage in ("inventory", "baseline", "shadow"):
        crossing.decide(stage, [GOOD])
    crossing.decide("inventory", [GOOD])
    with pytest.raises(NotClear):
        crossing.decide("shadow", [GOOD])


def test_users_get_the_direct_answer_when_a_copy_differs():
    traffic = Traffic(lambda r: "direct", lambda r: "gateway", lambda r: "copy")
    traffic.copying = True
    assert traffic.handle("a", {}) == "direct"
    assert traffic.finish_copies() == ["copy"]


def test_canary_is_steady_and_roll_back_is_total():
    traffic = Traffic(lambda r: "direct", lambda r: "gateway")
    traffic.gateway_percent = 10
    ids = [str(n) for n in range(2000)]
    chosen = [i for i in ids if traffic.uses_gateway(i)]
    assert 140 < len(chosen) < 260
    assert chosen == [i for i in ids if traffic.uses_gateway(i)]
    traffic.roll_back()
    assert not any(traffic.uses_gateway(i) for i in ids)


def test_summary_shows_finished_stopped_and_waiting(tmp_path):
    done, stopped = load(SAMPLE), load("policies/public-summarizer.yaml")
    text = summarize([done, stopped], tmp_path).read_text()
    assert text.count("Not started") == 2
    crossing = Crossing(done, tmp_path)
    for stage in STAGES:
        crossing.decide(stage, [GOOD])
    Crossing(stopped, tmp_path).decide("inventory", [BAD])
    text = summarize([done, stopped], tmp_path).read_text()
    assert "**1 of 2 apps have finished moving. 1 stopped" in text
    assert "Move complete | 6 of 6" in text and "**Stopped at inventory** | 0 of 6" in text


def test_summary_ignores_reports_from_an_older_policy(tmp_path):
    Crossing(load(SAMPLE), tmp_path).decide("inventory", [GOOD])
    newer = load(changed(tmp_path, lambda d: d.update(policy_version=2)))
    assert "Not started" in summarize([newer], tmp_path).read_text()
