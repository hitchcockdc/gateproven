import json
import math
from datetime import datetime, timedelta, timezone

import pytest
import yaml

from gateproven.checks import evaluate, p95
from gateproven.crossing import ORDER, Crossing, NotClear, standing
from gateproven.policy import MUST_BE_ZERO, STAGES, PolicyError, fingerprint, load
from gateproven.summary import summarize
from gateproven.traffic import Traffic

SAMPLE = "policies/invoice-extractor.yaml"
NOW = datetime(2027, 1, 15, 12, tzinfo=timezone.utc)
SETUP = "gateway 1, settings abc"


def save(tmp_path, data, approve=False, name="policy"):
    if approve:
        data["approved_by"] = dict.fromkeys(data["approvers"], fingerprint(data))
    path = tmp_path / f"{name}.yaml"
    path.write_text(yaml.safe_dump(data))
    return path


def changed(tmp_path, edit, approve=False):
    data = yaml.safe_load(open(SAMPLE))
    edit(data)
    return save(tmp_path, data, approve)


def crossing(folder, policy=None, setup=SETUP, now=NOW):
    return Crossing(policy or load(SAMPLE), folder, setup, clock=lambda: now)


def good(policy, stage):
    """Measurements that just meet every limit."""
    return {name: limit for name, limit in policy.limits(stage).items() if name != "max_missing_approvals"}


def decide(move, stage, **changes):
    return move.decide(stage, good(move.policy, stage) | changes)


def finish(move, last="retire"):
    for stage in ORDER[:ORDER.index(last) + 1]:
        assert decide(move, stage)


@pytest.mark.parametrize("edit", [
    lambda d: d.pop("owner"),
    lambda d: d.update(owner=" "),
    lambda d: d.update(owner=None),
    lambda d: d.update(ownr="typo"),
    lambda d: d.update(app="../../elsewhere"),
    lambda d: d.update(approvers=[]),
    lambda d: d.update(approvers=[""]),
    lambda d: d.update(approved_by=["security"]),
    lambda d: d.update(tools="issue_refund"),
    lambda d: d.update(recheck_after_days=0),
    lambda d: d.update(recheck_after_days=9999),
    lambda d: d["models"].update(primary=None),
    lambda d: d["models"].update(primary="model-without-a-provider"),
    lambda d: d["models"].update(fallbacks=[d["models"]["primary"]]),
    lambda d: d["checks"]["shadow"].update(min_requests=0),
    lambda d: d["checks"]["shadow"].update(min_valid_output_percent=0),
    lambda d: d["checks"]["shadow"].update(min_valid_output_percent=101),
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


def test_a_limit_that_must_be_zero_cannot_be_raised(tmp_path):
    data = yaml.safe_load(open(SAMPLE))
    seen = set()
    for stage, limits in data["checks"].items():
        for name in MUST_BE_ZERO & set(limits):
            seen.add(name)
            with pytest.raises(PolicyError, match="must be 0"):
                load(changed(tmp_path, lambda d: d["checks"][stage].update({name: 1})))
    assert seen == MUST_BE_ZERO


def test_a_setting_written_twice_is_refused(tmp_path):
    path = tmp_path / "policy.yaml"
    path.write_text(open(SAMPLE).read() + "\nspending_limit_usd: 999999\n")
    with pytest.raises(PolicyError, match="more than once"):
        load(path)


def test_approval_covers_only_the_rules_that_were_read(tmp_path):
    assert load(SAMPLE).missing_approvals == []
    looser = load(changed(tmp_path, lambda d: d.update(spending_limit_usd=999999)))
    assert looser.missing_approvals == ["finance-platform", "security"]
    assert not crossing(tmp_path, looser).decide("inventory")
    assert crossing(tmp_path, load(save(tmp_path, dict(looser.data), approve=True))).decide("inventory")


def test_comments_do_not_cancel_an_approval(tmp_path):
    path = tmp_path / "policy.yaml"
    path.write_text("# a new comment\n" + open(SAMPLE).read())
    assert load(path).missing_approvals == []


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
    move = crossing(tmp_path)
    with pytest.raises(NotClear):
        move.start("shadow")
    assert decide(move, "inventory")
    assert not decide(move, "baseline", min_requests=1)
    with pytest.raises(NotClear):
        decide(move, "shadow")
    assert decide(move, "baseline") and decide(move, "shadow")


@pytest.mark.parametrize("stage", ORDER[1:])
def test_leaving_out_any_measurement_is_not_clear(tmp_path, stage):
    move = crossing(tmp_path)
    finish(move, ORDER[ORDER.index(stage) - 1])
    for name in good(move.policy, stage):
        measured = good(move.policy, stage)
        del measured[name]
        assert not move.decide(stage, measured)
    assert decide(move, stage)


def test_a_misspelled_measurement_is_refused(tmp_path):
    with pytest.raises(ValueError, match="not a check"):
        crossing(tmp_path).decide("inventory", {"max_direct_cals": 0})


def edit_record(move, stage, change):
    path = move.folder / f"{ORDER.index(stage) + 1}-{stage}.json"
    record = json.loads(path.read_text())
    change(record)
    path.write_text(json.dumps(record))


def test_writing_clear_on_a_failed_report_changes_nothing(tmp_path):
    move = crossing(tmp_path)
    decide(move, "inventory")
    decide(move, "baseline", min_requests=1)

    def forge(record):
        record["decision"] = "CLEAR"
        for check in record["checks"]:
            check["passed"] = True
    edit_record(move, "baseline", forge)
    with pytest.raises(NotClear):
        move.start("shadow")
    assert standing(move.policy, tmp_path, SETUP, NOW).status == "Stopped at baseline"


def test_deleting_a_failed_check_from_a_report_changes_nothing(tmp_path):
    move = crossing(tmp_path)
    decide(move, "inventory")
    decide(move, "baseline", min_requests=1)
    edit_record(move, "baseline", lambda r: r.update(checks=[c for c in r["checks"] if c["passed"]]))
    with pytest.raises(NotClear):
        move.start("shadow")
    assert not standing(move.policy, tmp_path, SETUP, NOW).current


def test_loosening_a_limit_inside_a_report_changes_nothing(tmp_path):
    move = crossing(tmp_path)
    decide(move, "inventory")
    decide(move, "baseline", min_requests=60)

    def loosen(record):
        next(c for c in record["checks"] if c["name"] == "min_requests")["threshold"] = 50
    edit_record(move, "baseline", loosen)
    with pytest.raises(NotClear, match="limits do not match"):
        move.start("shadow")


def test_a_test_that_crashes_leaves_no_clear_behind(tmp_path):
    move = crossing(tmp_path)
    finish(move, "shadow")
    move.start("shadow")            # and then the test crashes
    with pytest.raises(NotClear):
        move.start("canary")


def test_changed_policy_starts_again(tmp_path):
    decide(crossing(tmp_path), "inventory")
    newer = load(changed(tmp_path, lambda d: d.update(policy_version=2), approve=True))
    with pytest.raises(NotClear, match="policy changed"):
        crossing(tmp_path, newer).start("baseline")


def test_changed_gateway_starts_again(tmp_path):
    finish(crossing(tmp_path), "shadow")
    with pytest.raises(NotClear, match="gateway changed"):
        crossing(tmp_path, setup="gateway 2").start("canary")


def test_clear_expires(tmp_path):
    finish(crossing(tmp_path), "shadow")
    days = load(SAMPLE).data["recheck_after_days"]
    crossing(tmp_path, now=NOW + timedelta(days=days - 1)).require_previous("canary")
    with pytest.raises(NotClear, match="expired"):
        crossing(tmp_path, now=NOW + timedelta(days=days)).start("canary")
    with pytest.raises(NotClear, match="future"):
        crossing(tmp_path, now=NOW - timedelta(days=1)).start("canary")


def test_repeating_a_stage_cancels_later_decisions(tmp_path):
    move = crossing(tmp_path)
    finish(move, "shadow")
    decide(move, "inventory")
    with pytest.raises(NotClear):
        decide(move, "shadow")


def test_recheck_restores_a_clear_that_was_withdrawn(tmp_path):
    policy = load(SAMPLE)
    with pytest.raises(NotClear):
        crossing(tmp_path).start("recheck")     # only for apps that finished the move
    finish(crossing(tmp_path))
    assert standing(policy, tmp_path, SETUP, NOW).current
    late = NOW + timedelta(days=60)
    assert "expired" in standing(policy, tmp_path, SETUP, late).reason
    assert standing(policy, tmp_path, "gateway 2", NOW).reason == "the gateway changed"
    move = crossing(tmp_path, setup="gateway 2", now=late)
    assert not decide(move, "recheck", max_forbidden_provider_calls=1)
    assert standing(policy, tmp_path, "gateway 2", late).status == "Failed its recheck"
    assert decide(move, "recheck")
    assert standing(policy, tmp_path, "gateway 2", late).current


def test_gateway_must_be_identified(tmp_path):
    with pytest.raises(ValueError):
        crossing(tmp_path, setup=" ")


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

    def page():
        return summarize([done, stopped], tmp_path, SETUP, now=NOW).read_text()
    assert page().count("Not started") == 2
    finish(crossing(tmp_path, done))
    move = crossing(tmp_path, stopped)
    decide(move, "inventory")
    decide(move, "baseline", min_requests=1)
    assert "**1 of 2 apps have finished moving and are still CLEAR. 1 needs attention.**" in page()
    assert "Move complete | 6 of 6" in page() and "**Stopped at baseline** | 1 of 6" in page()


def test_summary_withdraws_an_old_clear(tmp_path):
    finish(crossing(tmp_path))
    text = summarize([load(SAMPLE)], tmp_path, "gateway 2", now=NOW).read_text()
    assert "0 of 1 apps" in text and "CLEAR withdrawn" in text and "the gateway changed" in text
