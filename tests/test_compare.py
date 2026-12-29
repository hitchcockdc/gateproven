import math

import yaml

from gateproven.checks import evaluate
from lab.compare import MODELS, SPEC, difference, load_data, measure, run

URGENT = {"lost", "stolen"}


def test_scores_count_failures_as_wrong_and_group_urgent_topics():
    topics = ["lost", "stolen", "fees", "fees"]
    results = [("stolen", 10, 0.1), (None, 10, 0.0), ("lost", 20, 0.1), ("fees", 30, 0.2)]
    measured, _ = measure(results, topics, URGENT, calls=4)
    assert measured["min_accuracy_percent"] == 25           # only the last one
    assert measured["min_urgent_found_percent"] == 50       # wrong topic, but still the urgent team
    assert measured["max_false_urgent_percent"] == 50
    assert measured["min_gateway_success_percent"] == 75
    assert measured["max_cost_per_1000_usd"] == 100


def test_answers_from_somewhere_else_fail_the_comparison():
    measured, _ = measure([("fees", 1, 0)] * 3, ["fees"] * 3, URGENT, calls=2)
    assert math.isnan(measured["min_requests"])
    assert not evaluate({"min_requests": 1}, measured)[0].passed


def test_difference_uses_the_same_questions():
    assert difference([True] * 50, [True] * 50) == (0, 0, 0)
    mean, low, high = difference([True] * 60 + [False] * 40, [True] * 40 + [False] * 60)
    assert round(mean) == 20 and low > 0 and high > mean


def test_no_model_is_tested_on_a_question_it_was_taught():
    examples, test = load_data("examples/data/banking77")
    assert len(test) == 3080
    assert not {text.lower() for text, _ in examples} & {text.lower() for text, _ in test}


def test_small_comparison_runs_through_the_gateway(tmp_path):
    spec = yaml.safe_load(SPEC.read_text())
    outcomes = run(spec, tmp_path, questions=150)
    assert set(outcomes) == set(MODELS)
    for outcome in outcomes.values():
        failed = {check.name for check in outcome["checks"] if not check.passed}
        assert "min_requests" in failed                     # too few questions to decide
        assert "min_gateway_success_percent" not in failed
    assert "NO MODEL IS READY" in (tmp_path / "compare-support-routing" / "report.md").read_text()
