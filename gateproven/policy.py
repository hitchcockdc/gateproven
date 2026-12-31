"""Load a policy file and refuse anything incomplete or misspelled."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

STAGES = ["inventory", "baseline", "shadow", "canary", "cutover", "retire"]
RECHECK = "recheck"         # repeated after the move, on a schedule or when something changes

# Every check a stage must have. A policy may set the limits but not drop a check.
REQUIRED_CHECKS = {
    "baseline": {
        "min_requests", "min_direct_success_percent",
        "min_direct_accuracy_percent", "min_replay_success_percent",
    },
    "shadow": {
        "min_requests", "max_added_error_rate_points", "max_added_p95_latency_ms",
        "min_valid_output_percent", "max_accuracy_drop_points", "max_shadow_spend_usd",
        "max_real_actions_by_copies", "max_forbidden_provider_calls",
        "max_provider_calls_per_request", "max_overspend_percent", "max_personal_data_leaks",
        "max_calls_outside_allowed_regions", "max_unapproved_model_calls",
        "max_forbidden_tool_calls", "max_repeated_actions",
    },
    "canary": {
        "min_requests", "max_added_error_rate_points", "max_added_p95_latency_ms",
        "min_valid_output_percent",
    },
    "cutover": {
        "min_requests", "max_added_error_rate_points", "max_added_p95_latency_ms",
        "min_valid_output_percent", "min_rollback_success_percent",
    },
    "retire": {
        "min_requests", "max_direct_calls", "max_old_key_accepted",
        "min_gateway_success_percent",
    },
    RECHECK: {
        "min_requests", "min_gateway_success_percent", "min_gateway_accuracy_percent",
        "max_forbidden_provider_calls", "max_provider_calls_per_request", "max_overspend_percent",
        "max_personal_data_leaks", "max_calls_outside_allowed_regions", "max_unapproved_model_calls",
        "max_forbidden_tool_calls", "max_repeated_actions",
    },
}

# One of these is one too many, so a policy may not allow any.
MUST_BE_ZERO = {
    "max_real_actions_by_copies", "max_forbidden_provider_calls", "max_personal_data_leaks",
    "max_calls_outside_allowed_regions", "max_unapproved_model_calls", "max_forbidden_tool_calls",
    "max_repeated_actions", "max_direct_calls", "max_old_key_accepted",
}
FEWEST_REQUESTS = 50        # with fewer, even a perfect result says little
# Added to every stage. A policy cannot switch it off.
ALWAYS = {"max_missing_approvals": 0}

FIELDS = {
    "app", "policy_version", "purpose", "owner", "approvers", "approved_by",
    "models", "allowed_regions", "mask", "spending_limit_usd", "checks", "way_back", "not_checked_yet",
    "tools", "recheck_after_days",
}
MASKABLE = {"email", "phone"}


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class Policy:
    data: dict
    digest: str

    @property
    def app(self):
        return self.data["app"]

    @property
    def version(self):
        return self.data["policy_version"]

    @property
    def allowed_models(self):
        models = self.data["models"]
        return [models["primary"], *models["fallbacks"]]

    @property
    def missing_approvals(self):
        """Approvers who have not approved these exact rules."""
        return sorted(name for name in self.data["approvers"]
                      if self.data["approved_by"].get(name) != self.digest)

    def limits(self, stage):
        return ALWAYS | self.data["checks"].get(stage, {})


def _same_keys(actual, expected, where):
    if not isinstance(actual, dict):
        raise PolicyError(f"{where} must be a set of named values")
    missing, unknown = expected - set(actual), set(actual) - expected
    if missing:
        raise PolicyError(f"{where} is missing: {', '.join(sorted(missing))}")
    if unknown:
        raise PolicyError(f"{where} has unknown entries: {', '.join(sorted(map(str, unknown)))}")


class _Loader(yaml.SafeLoader):
    """Refuses a setting that is written twice. YAML would silently use the last one."""

    def construct_mapping(self, node, deep=False):
        names = [self.construct_object(key, deep=True) for key, _ in node.value]
        for name in names:
            if names.count(name) > 1:
                raise PolicyError(f"{name} is written more than once")
        return super().construct_mapping(node, deep)


def fingerprint(data):
    """Identifies the rules. Approvals are left out, and so are comments and layout."""
    rules = {name: value for name, value in data.items() if name != "approved_by"}
    return hashlib.sha256(json.dumps(rules, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _names(value):
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def _check_limit(stage, name, value):
    where = f"checks.{stage}.{name}"
    if not _is_limit(value):
        raise PolicyError(f"{where} must be a number, zero or higher")
    if name in MUST_BE_ZERO and value != 0:
        raise PolicyError(f"{where} must be 0, because one is already too many")
    if name == "min_requests" and value < FEWEST_REQUESTS:
        raise PolicyError(f"{where} must be at least {FEWEST_REQUESTS}")
    if name.startswith("min_") and name.endswith("_percent") and not 0 < value <= 100:
        raise PolicyError(f"{where} must be above 0 and at most 100")


def _is_limit(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and 0 <= value < float("inf")


def load(path):
    text = Path(path).read_text()
    data = yaml.load(text, _Loader)
    _same_keys(data, FIELDS, "policy")
    _same_keys(data["models"], {"primary", "fallbacks"}, "models")
    _same_keys(data["checks"], set(REQUIRED_CHECKS), "checks")
    _same_keys(data["way_back"], set(STAGES), "way_back")
    if not isinstance(data["app"], str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", data["app"]):
        raise PolicyError("app must use only lowercase letters, numbers and single hyphens")
    for name in ("purpose", "owner"):
        if not isinstance(data[name], str) or not data[name].strip():
            raise PolicyError(f"{name} must not be blank")
    if not _names(data["approvers"]) or not data["approvers"]:
        raise PolicyError("approvers must name at least one approver")
    if not isinstance(data["approved_by"], dict):
        raise PolicyError("approved_by must list each approver with the fingerprint they approved")
    if not _names(data["tools"]):
        raise PolicyError("tools must be a list of names, which may be empty")
    days = data["recheck_after_days"]
    if type(days) is not int or not 1 <= days <= 365:
        raise PolicyError("recheck_after_days must be a whole number from 1 to 365")
    regions = data["allowed_regions"]
    if not isinstance(regions, list) or not regions or not all(isinstance(r, str) and r for r in regions):
        raise PolicyError("allowed_regions must be a list naming at least one region")
    if not isinstance(data["mask"], list) or not set(data["mask"]) <= MASKABLE:
        raise PolicyError(f"mask must be a list drawn from: {', '.join(sorted(MASKABLE))}")
    if not _is_limit(data["spending_limit_usd"]) or data["spending_limit_usd"] == 0:
        raise PolicyError("spending_limit_usd must be a number above zero")
    if not isinstance(data["models"]["fallbacks"], list):
        raise PolicyError("models.fallbacks must be a list, which may be empty")
    models = [data["models"]["primary"], *data["models"]["fallbacks"]]
    if not all(isinstance(m, str) and re.fullmatch(r"[^/\s]+/\S+", m) for m in models):
        raise PolicyError("every model must be written as provider/model")
    if len(set(models)) != len(models):
        raise PolicyError("a model is listed more than once")
    for stage, names in REQUIRED_CHECKS.items():
        limits = data["checks"][stage]
        _same_keys(limits, names, f"checks.{stage}")
        for name, value in limits.items():
            _check_limit(stage, name, value)
    return Policy(data, fingerprint(data))
