"""Record decisions and stop an app from skipping a stage."""

import json
from pathlib import Path

from .policy import STAGES


class NotClear(RuntimeError):
    pass


class Crossing:
    def __init__(self, policy, folder):
        self.policy = policy
        self.folder = Path(folder) / policy.app
        self.folder.mkdir(parents=True, exist_ok=True)

    def _record(self, stage):
        return self.folder / f"{STAGES.index(stage) + 1}-{stage}.json"

    def require_previous(self, stage):
        """The stage before must be CLEAR under this exact policy file."""
        index = STAGES.index(stage)
        if index == 0:
            return
        before = STAGES[index - 1]
        path = self._record(before)
        if not path.exists():
            raise NotClear(f"{stage} cannot start: {before} has no decision yet")
        record = json.loads(path.read_text())
        if record["policy_digest"] != self.policy.digest:
            raise NotClear(f"{stage} cannot start: the policy changed after {before}. Start again.")
        if record["decision"] != "CLEAR":
            raise NotClear(f"{stage} cannot start: {before} is NOT CLEAR")

    def decide(self, stage, checks, notes=(), context=None):
        """Save the decision and return True only if every check passed."""
        from .report import render

        self.require_previous(stage)
        # A new decision makes every later one out of date.
        for later in STAGES[STAGES.index(stage) + 1:]:
            for old in (self._record(later), self._record(later).with_suffix(".md")):
                old.unlink(missing_ok=True)
        clear = bool(checks) and all(check.passed for check in checks)
        record = {
            "app": self.policy.app,
            "stage": stage,
            "decision": "CLEAR" if clear else "NOT CLEAR",
            "policy_version": self.policy.version,
            "policy_digest": self.policy.digest,
            "context": context or {},
            "notes": list(notes),
            "checks": [check.as_dict() for check in checks],
        }
        path = self._record(stage)
        path.write_text(json.dumps(record, indent=2) + "\n")
        path.with_suffix(".md").write_text(render(self.policy, record))
        return clear
