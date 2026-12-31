import pytest

from gateproven.__main__ import main
from gateproven.measure import LogError, from_log, read_log, read_tests

from .test_rules import SAMPLE

HEADER = "path,ok,latency_ms,valid,correct,facts\n"
GOOD_ROWS = "".join(f"{path},true,{90 + n % 20},true,3,3\n" for path in ("direct", "gateway") for n in range(120))


def log(tmp_path, rows, header=HEADER):
    path = tmp_path / "requests.csv"
    path.write_text(header + rows)
    return path


@pytest.mark.parametrize("rows", [
    "sideways,true,1,true,3,3\n", "direct,yes,1,true,3,3\n", "direct,true,fast,true,3,3\n",
    "direct,true,nan,true,3,3\n", "direct,true,-1,true,3,3\n", "direct,true,1,true,4,3\n", "direct,true,1\n",
    "direct,true,1,true,3,3,9\n"])
def test_a_bad_row_is_refused_and_not_skipped(tmp_path, rows):
    with pytest.raises(LogError, match="line 2"):
        read_log(log(tmp_path, rows))


def test_a_missing_or_extra_column_is_refused(tmp_path):
    for header in ("path,ok\n", HEADER.replace("ok", "okay"), HEADER.strip() + ",ok\n"):
        with pytest.raises(LogError, match="columns"):
            read_log(log(tmp_path, "", header))


def test_numbers_from_a_log(tmp_path):
    rows = "direct,true,100,true,3,3\ndirect,true,100,true,3,3\ngateway,true,130,true,2,3\ngateway,false,9000,false,,\n"
    measured, _ = from_log("canary", read_log(log(tmp_path, rows)), "test")
    assert measured["max_added_error_rate_points"] == 50
    assert measured["max_added_p95_latency_ms"] == 30       # the failed request is counted as an error, not as slow
    assert round(measured["max_accuracy_drop_points"], 1) == 33.3


def test_unlabeled_requests_do_not_count_as_accurate(tmp_path):
    paths = read_log(log(tmp_path, "direct,true,100,true,,\ngateway,true,100,true,,\n"))
    accuracy = from_log("baseline", paths, "test")[0]["min_direct_accuracy_percent"]
    assert accuracy != accuracy         # not measured


def test_results_need_evidence(tmp_path):
    path = tmp_path / "tests.yaml"
    path.write_text("max_direct_calls: {value: 0, evidence: ''}")
    with pytest.raises(LogError, match="evidence"):
        read_tests(path)


def test_decide_command(tmp_path, capsys):
    def decide(stage, *more):
        return main(["decide", "--policy", SAMPLE, "--stage", stage, "--reports", str(tmp_path / "reports"),
                     "--setup", "gateway 1", *map(str, more)])
    assert decide("baseline") == 2                      # inventory has not been decided
    assert decide("inventory") == 0
    assert decide("baseline") == 1                      # nothing measured
    assert decide("baseline", "--log", log(tmp_path, GOOD_ROWS)) == 0
    assert decide("shadow", "--log", log(tmp_path, GOOD_ROWS * 5)) == 1     # no failure tests
    assert "inventory has no decision yet" in capsys.readouterr().err
    text = (tmp_path / "reports" / "invoice-extractor" / "3-shadow.md").read_text()
    assert "Personal details that reached a provider** |  | **not measured**" in text
