"""Load a policy file and refuse anything incomplete or misspelled."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import yaml

STAGES = ["inventory", "baseline", "shadow", "canary", "cutover", "retire"]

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
        "max_calls_outside_allowed_regions",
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
}

FIELDS = {
    "app", "policy_version", "purpose", "owner", "approvers", "approved_by",
    "models", "allowed_regions", "mask", "spending_limit_usd", "checks", "way_back", "not_checked_yet",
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
        return sorted(set(self.data["approvers"]) - set(self.data["approved_by"]))

    def limits(self, stage):
        return self.data["checks"][stage]


def _same_keys(actual, expected, where):
    if not isinstance(actual, dict):
        raise PolicyError(f"{where} must be a set of named values")
    missing, unknown = expected - set(actual), set(actual) - expected
    if missing:
        raise PolicyError(f"{where} is missing: {', '.join(sorted(missing))}")
    if unknown:
        raise PolicyError(f"{where} has unknown entries: {', '.join(sorted(map(str, unknown)))}")


def _is_limit(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and 0 <= value < float("inf")


def load(path):
    text = Path(path).read_text()
    data = yaml.safe_load(text)
    _same_keys(data, FIELDS, "policy")
    _same_keys(data["models"], {"primary", "fallbacks"}, "models")
    _same_keys(data["checks"], set(REQUIRED_CHECKS), "checks")
    _same_keys(data["way_back"], set(STAGES), "way_back")
    for name in ("approvers", "approved_by"):
        if not isinstance(data[name], list):
            raise PolicyError(f"{name} must be a list")
    if not data["approvers"]:
        raise PolicyError("approvers must name at least one approver")
    regions = data["allowed_regions"]
    if not isinstance(regions, list) or not regions or not all(isinstance(r, str) and r for r in regions):
        raise PolicyError("allowed_regions must be a list naming at least one region")
    if not isinstance(data["mask"], list) or not set(data["mask"]) <= MASKABLE:
        raise PolicyError(f"mask must be a list drawn from: {', '.join(sorted(MASKABLE))}")
    if not _is_limit(data["spending_limit_usd"]) or data["spending_limit_usd"] == 0:
        raise PolicyError("spending_limit_usd must be a number above zero")
    if not isinstance(data["models"]["fallbacks"], list):
        raise PolicyError("models.fallbacks must be a list, which may be empty")
    for stage, names in REQUIRED_CHECKS.items():
        limits = data["checks"][stage]
        _same_keys(limits, names, f"checks.{stage}")
        for name, value in limits.items():
            if not _is_limit(value):
                raise PolicyError(f"checks.{stage}.{name} must be a number, zero or higher")
    return Policy(data, hashlib.sha256(text.encode()).hexdigest()[:12])
