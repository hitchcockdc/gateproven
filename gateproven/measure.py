"""Turn requests into measurements, either in the lab or from a log file."""

import csv
import math
from dataclasses import dataclass

import yaml

from .checks import p95, percent
from .policy import _Loader


@dataclass
class Request:
    ok: bool
    latency_ms: float
    valid: bool = False
    correct: int = 0
    facts: int = 0


def ok_percent(results):
    return percent(sum(r.ok for r in results), len(results))


def accuracy(results):
    done = [r for r in results if r.ok]
    return percent(sum(r.correct for r in done), sum(r.facts for r in done))


def compare(direct, gateway):
    """Measurements shared by the shadow, canary and cutover stages."""
    done = [r for r in gateway if r.ok]
    slow_direct = p95([r.latency_ms for r in direct if r.ok])
    slow_gateway = p95([r.latency_ms for r in done])
    failed = [sum(not r.ok for r in group) for group in (direct, gateway)]
    measured = {
        "min_requests": min(len(direct), len(gateway)),
        "max_added_error_rate_points": percent(failed[1], len(gateway)) - percent(failed[0], len(direct)),
        "max_added_p95_latency_ms": slow_gateway - slow_direct,
        "min_valid_output_percent": percent(sum(r.valid for r in done), len(done)),
        "max_accuracy_drop_points": accuracy(direct) - accuracy(gateway),
    }
    evidence = {
        "min_requests": f"direct {len(direct)}, gateway {len(gateway)}",
        "max_added_error_rate_points":
            f"direct {failed[0]} of {len(direct)} failed, gateway {failed[1]} of {len(gateway)}",
        "max_added_p95_latency_ms": f"direct {slow_direct:,.0f} ms, gateway {slow_gateway:,.0f} ms",
        "min_valid_output_percent": f"{sum(r.valid for r in done)} of {len(done)}",
        "max_accuracy_drop_points": f"direct {accuracy(direct):.2f}%, gateway {accuracy(gateway):.2f}%",
    }
    return measured, evidence


# Reading a log file

COLUMNS = {"path", "ok", "latency_ms", "valid", "correct", "facts"}
WORDS = {"true": True, "false": False}


class LogError(ValueError):
    pass


def _number(text, kind, where):
    try:
        value = kind(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value < 0:
        raise LogError(f"{where} must be a number, zero or higher")
    return value


def read_log(path):
    """Return {"direct": [...], "gateway": [...]} from a CSV with one row for each request."""
    paths = {"direct": [], "gateway": []}
    with open(path, encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        if set(rows.fieldnames or ()) != COLUMNS or len(rows.fieldnames) != len(COLUMNS):
            raise LogError(f"the log must have exactly these columns: {', '.join(sorted(COLUMNS))}")
        for number, row in enumerate(rows, 2):
            where = f"line {number}:"
            if None in row or None in row.values():
                raise LogError(f"{where} wrong number of values")
            row = {name: value.strip().lower() for name, value in row.items()}
            if row["path"] not in paths:
                raise LogError(f"{where} path must be direct or gateway")
            if row["ok"] not in WORDS or row["valid"] not in WORDS:
                raise LogError(f"{where} ok and valid must be true or false")
            request = Request(WORDS[row["ok"]], _number(row["latency_ms"], float, f"{where} latency_ms"),
                              WORDS[row["valid"]], _number(row["correct"] or "0", int, f"{where} correct"),
                              _number(row["facts"] or "0", int, f"{where} facts"))
            if request.correct > request.facts:
                raise LogError(f"{where} correct cannot be more than facts")
            paths[row["path"]].append(request)
    return paths


def from_log(stage, paths, source):
    """Return the measurements a log can support at this stage, with their evidence."""
    direct, gateway = paths["direct"], paths["gateway"]

    def rate(requests):
        return f"{sum(r.ok for r in requests)} of {len(requests)}, {source}"

    if stage == "baseline":
        measured = {"min_requests": min(len(direct), len(gateway)), "min_direct_success_percent": ok_percent(direct),
                    "min_direct_accuracy_percent": accuracy(direct), "min_replay_success_percent": ok_percent(gateway)}
        evidence = {"min_direct_success_percent": rate(direct), "min_replay_success_percent": rate(gateway)}
    elif stage in ("shadow", "canary", "cutover"):
        measured, evidence = compare(direct, gateway)
        evidence["min_requests"] += f", {source}"
    elif stage in ("retire", "recheck"):
        measured = {"min_requests": len(gateway), "min_gateway_success_percent": ok_percent(gateway),
                    "min_gateway_accuracy_percent": accuracy(gateway)}
        evidence = {"min_gateway_success_percent": rate(gateway)}
    else:
        measured, evidence = {}, {}
    return measured, evidence


def read_tests(path):
    """Read results that a request log cannot show. Each one needs a value and where it came from."""
    with open(path, encoding="utf-8") as file:
        data = yaml.load(file, _Loader) or {}
    if not isinstance(data, dict):
        raise LogError(f"{path} must be a set of named results")
    for name, entry in data.items():
        if not isinstance(entry, dict) or set(entry) != {"value", "evidence"} or not str(entry["evidence"] or "").strip():
            raise LogError(f"{name} needs a value and its evidence")
    return ({name: entry["value"] for name, entry in data.items()},
            {name: str(entry["evidence"]) for name, entry in data.items()})
