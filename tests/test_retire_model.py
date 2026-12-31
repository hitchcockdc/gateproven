import yaml

from gateproven.policy import load
from lab.apps import APPS
from lab.retire_model import dependents, run, swap


def test_dependents_covers_every_region_and_every_role():
    policies = [load(f"policies/{app}.yaml") for app in APPS]
    assert dependents(policies, "model-large") == {
        "invoice-extractor": "every model", "public-summarizer": "backup", "refund-agent": "every model"}
    assert dependents(policies, "model-small") == {"public-summarizer": "main model"}
    assert dependents(policies, "model") == {}


def test_swap_keeps_the_provider_and_changes_only_whole_names():
    assert swap(["a/model-large", "b/model-large-2"], "model-large", "new") == ["a/new", "b/model-large-2"]


def test_a_good_replacement_passes_but_still_needs_approval(tmp_path):
    rows = {row["app"]: row for row in run("model-large", "model-next", tmp_path)}
    assert {row["verdict"] for row in rows.values()} == {"TESTS PASSED, NOT APPROVED"}
    assert rows["invoice-extractor"]["nothing"] == 0 and rows["public-summarizer"]["nothing"] > 90


def test_a_weak_replacement_is_not_ready(tmp_path):
    for row in run("model-large", "model-mini", tmp_path):
        assert row["verdict"] == "NOT READY"
        assert [c.name for c in row["checks"] if not c.passed] == ["max_accuracy_drop_points"]
