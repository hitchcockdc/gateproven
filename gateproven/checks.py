"""Compare measurements with the limits in a policy."""

import math
from dataclasses import asdict, dataclass

LABELS = {
    "min_requests": ("Requests measured", ""),
    "min_direct_success_percent": ("Direct path success", "%"),
    "min_direct_accuracy_percent": ("Direct path accuracy, labeled data", "%"),
    "min_replay_success_percent": ("Synthetic replay success, gateway", "%"),
    "max_added_error_rate_points": ("Added error rate", " points"),
    "max_added_p95_latency_ms": ("Added 95th percentile latency", " ms"),
    "min_valid_output_percent": ("Valid output, successful gateway requests", "%"),
    "max_accuracy_drop_points": ("Accuracy drop, labeled data", " points"),
    "max_shadow_spend_usd": ("Cost of copied requests", " USD"),
    "max_real_actions_by_copies": ("Real actions by copied requests", ""),
    "max_forbidden_provider_calls": ("Calls that reached a forbidden provider", ""),
    "max_provider_calls_per_request": ("Provider calls per request during an outage", ""),
    "max_overspend_percent": ("Spending past the limit", "%"),
    "max_personal_data_leaks": ("Personal details that reached a provider", ""),
    "max_calls_outside_allowed_regions": ("Calls that reached a region not allowed", ""),
    "min_rollback_success_percent": ("Direct path success with the gateway cut off", "%"),
    "max_direct_calls": ("Direct calls still being made", ""),
    "max_old_key_accepted": ("Times the old direct key was accepted", ""),
    "min_gateway_success_percent": ("Gateway success", "%"),
    "max_unapproved_model_calls": ("Calls for a model not approved", ""),
    "max_forbidden_tool_calls": ("Forbidden tool calls that reached the app", ""),
    "max_repeated_actions": ("Actions taken twice when a request was repeated", ""),
    "min_gateway_accuracy_percent": ("Accuracy through the gateway, labeled data", "%"),
    "max_missing_approvals": ("Approvals missing for these exact rules", ""),
    # Used when comparing models, not when moving an app.
    "min_accuracy_percent": ("Right topic", "%"),
    "min_urgent_found_percent": ("Urgent questions sent to the urgent team", "%"),
    "max_false_urgent_percent": ("Ordinary questions wrongly marked urgent", "%"),
    "max_p95_latency_ms": ("95th percentile response time", " ms"),
    "max_cost_per_1000_usd": ("Cost per 1,000 questions", " USD"),
}


@dataclass(frozen=True)
class Check:
    name: str
    label: str
    evidence: str
    result: str
    limit: str
    passed: bool
    value: float | None = None
    threshold: float | None = None

    as_dict = asdict


def _show(value, unit, signed=False):
    if isinstance(value, float):
        text = f"{value:+,.2f}" if signed else f"{value:,.2f}"
        text = text.rstrip("0").rstrip(".") if "." in text else text
    else:
        text = f"{value:,}"
    return "0" + unit if text in ("+0", "-0", "0") else text + unit


def _usable(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def meets(name, value, limit):
    """The one place that decides whether a measurement is good enough."""
    if not _usable(value) or not _usable(limit):
        return False
    return value >= limit if name.startswith("min_") else value <= limit


def evaluate(limits, measured, evidence=None):
    """Return one Check per limit. A missing or unusable measurement fails."""
    evidence = evidence or {}
    results = []
    for name, limit in limits.items():
        label, unit = LABELS[name]
        value = measured.get(name)
        usable = _usable(value)
        smallest = name.startswith("min_")
        results.append(Check(
            name=name,
            label=label,
            evidence=evidence.get(name, ""),
            result=_show(value, unit, signed="added" in name) if usable else "not measured",
            limit=("at least " if smallest else "at most ") + _show(limit, unit),
            passed=meets(name, value, limit),
            value=value if usable else None,
            threshold=limit,
        ))
    return results


def percent(part, whole):
    return 100 * part / whole if whole else math.nan


def p95(values):
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1] if ordered else math.nan
