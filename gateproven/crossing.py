"""Record decisions, keep the stages in order, and withdraw a CLEAR that no longer holds."""

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .checks import evaluate, meets
from .policy import RECHECK, REQUIRED_CHECKS, STAGES

ORDER = [*STAGES, RECHECK]


class NotClear(RuntimeError):
    pass


def _now():
    return datetime.now(timezone.utc)


def record_path(folder, app, stage):
    return Path(folder) / app / f"{ORDER.index(stage) + 1}-{stage}.json"


def passed(record):
    """Work the decision out again from the measurements. Never trust the word CLEAR."""
    try:
        checks = record["checks"]
        expected = {"max_missing_approvals"} | REQUIRED_CHECKS.get(record["stage"], set())
        return {check["name"] for check in checks} == expected and all(
            meets(check["name"], check["value"], check["threshold"]) for check in checks)
    except (KeyError, TypeError):
        return False


def outdated(record, policy, setup, now):
    """Return why this record no longer counts, or None if it still does."""
    if record.get("policy_digest") != policy.digest:
        return "the policy changed"
    if record.get("setup") != setup:
        return "the gateway changed"
    if {c["name"]: c["threshold"] for c in record["checks"]} != policy.limits(record["stage"]):
        return "its limits do not match the policy"
    if policy.missing_approvals:
        return f"approval is missing from {', '.join(policy.missing_approvals)}"
    decided = datetime.fromisoformat(record["decided_at"])
    if decided > now + timedelta(minutes=5):
        return "it is dated in the future"
    expires = decided + timedelta(days=policy.data["recheck_after_days"])
    if now >= expires:
        return f"it expired on {expires:%Y-%m-%d}"
    return None


@dataclass
class Standing:
    """Where an app is now, which can differ from what its last report said."""
    status: str
    stage: str | None = None
    stages_passed: int = 0
    current: bool = False           # True only while a CLEAR still counts
    failed: list = field(default_factory=list)
    reason: str = ""


def standing(policy, folder, setup, now=None):
    now = now or _now()
    for stage in reversed(ORDER):
        path = record_path(folder, policy.app, stage)
        if path.exists():
            break
    else:
        return Standing("Not started")
    record, number = json.loads(path.read_text()), min(ORDER.index(stage), len(STAGES))
    if not passed(record):
        failed = [c for c in record["checks"] if not meets(c["name"], c["value"], c["threshold"])]
        status = "Failed its recheck" if stage == RECHECK else f"Stopped at {stage}"
        return Standing(status, stage, number, failed=failed, reason="" if failed else "its report is incomplete")
    why = outdated(record, policy, setup, now)
    done = stage in (RECHECK, STAGES[-1])
    number = len(STAGES) if done else number + 1
    if why:
        return Standing("CLEAR withdrawn", stage, number, reason=why)
    return Standing("Move complete" if done else f"Clear to start {ORDER[number]}", stage, number, current=True)


class Crossing:
    """One app's decisions. `setup` identifies the gateway being tested: its version and settings."""

    def __init__(self, policy, folder, setup, context=None, clock=_now):
        if not isinstance(setup, str) or not setup.strip():
            raise ValueError("setup must identify the gateway's version and settings")
        self.policy, self.root, self.setup = policy, Path(folder), setup
        self.context, self.clock = context or {}, clock
        self.folder = self.root / policy.app
        self.folder.mkdir(parents=True, exist_ok=True)

    def _record(self, stage):
        return record_path(self.root, self.policy.app, stage)

    def report(self, stage):
        return self._record(stage).with_suffix(".md")

    def require_previous(self, stage):
        index = ORDER.index(stage)
        if index == 0:
            return
        before = ORDER[index - 1]
        path = self._record(before)
        if not path.exists():
            raise NotClear(f"{stage} cannot start: {before} has no decision yet")
        record = json.loads(path.read_text())
        if not passed(record):
            raise NotClear(f"{stage} cannot start: {before} is NOT CLEAR")
        # A recheck exists for the day when the old result no longer counts.
        why = None if stage == RECHECK else outdated(record, self.policy, self.setup, self.clock())
        if why:
            raise NotClear(f"{stage} cannot start: {before} no longer counts, because {why}. Start again.")

    def start(self, stage):
        """Call before testing. Withdraws the old result, so a test that crashes leaves no CLEAR behind."""
        self.require_previous(stage)
        for later in ORDER[ORDER.index(stage):]:
            for old in (self._record(later), self._record(later).with_suffix(".md")):
                old.unlink(missing_ok=True)

    def decide(self, stage, measured=None, evidence=None, notes=()):
        """Compare measurements with the policy, save the report and return True only if all pass."""
        from .report import render

        self.start(stage)
        missing = self.policy.missing_approvals
        measured = {**(measured or {}), "max_missing_approvals": len(missing)}
        evidence = {**(evidence or {}), "max_missing_approvals":
                    f"waiting for {', '.join(missing)}" if missing else ", ".join(self.policy.data["approvers"])}
        limits = self.policy.limits(stage)
        unknown = set(measured) - set(limits)
        if unknown:
            raise ValueError(f"not a check for {stage}: {', '.join(sorted(unknown))}")
        checks = evaluate(limits, measured, evidence)
        now = self.clock()
        record = {
            "app": self.policy.app,
            "stage": stage,
            "decision": "CLEAR" if all(check.passed for check in checks) else "NOT CLEAR",
            "decided_at": now.isoformat(timespec="seconds"),
            "expires_at": (now + timedelta(days=self.policy.data["recheck_after_days"])).isoformat(timespec="seconds"),
            "setup": self.setup,
            "policy_version": self.policy.version,
            "policy_digest": self.policy.digest,
            "context": self.context,
            "notes": list(notes),
            "checks": [check.as_dict() for check in checks],
        }
        path = self._record(stage)
        path.with_suffix(".md").write_text(render(self.policy, record))
        path.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
        return record["decision"] == "CLEAR"
