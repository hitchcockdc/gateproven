"""One page across all apps, for the people who approve the moves."""

import json
from pathlib import Path

from .policy import STAGES


def summarize(policies, folder, lab=False):
    rows, waiting = [], []
    for policy in policies:
        records = []
        for number, stage in enumerate(STAGES, 1):
            path = Path(folder) / policy.app / f"{number}-{stage}.json"
            if path.exists():
                record = json.loads(path.read_text())
                if record["policy_digest"] == policy.digest:
                    records.append((record, f"{policy.app}/{path.with_suffix('.md').name}"))
        if not records:
            rows.append((policy, "Not started", "", "No report yet"))
            continue
        record, link = records[-1]
        stage = record["stage"]
        failed = [check for check in record["checks"] if not check["passed"]]
        if failed:
            state = f"**Stopped at {stage}**"
            waiting += [f"**{policy.app}** ({policy.data['owner']}): {check['label'].lower()} was "
                        f"{check['result']}; the policy allows {check['limit']}." for check in failed]
        elif stage == STAGES[-1]:
            state = "Move complete"
        else:
            state = f"Clear to start {STAGES[STAGES.index(stage) + 1]}"
        rows.append((policy, state, f"{STAGES.index(stage) + (not failed)} of {len(STAGES)}", f"[{stage}]({link})"))

    done = sum(state == "Move complete" for _, state, _, _ in rows)
    stopped = sum(state.startswith("**Stopped") for _, state, _, _ in rows)
    lines = ["# Where each app stands", "",
             f"**{done} of {len(rows)} apps have finished moving. {stopped} stopped by a failed check.**", ""]
    if lab:
        lines += ["> Lab run with fake providers. It tests the checks, not a real model or a real saving.", ""]
    lines += ["| App | Owner | Status | Stages passed | Latest report |", "| --- | --- | --- | --- | --- |"]
    lines += [f"| {policy.app} | {policy.data['owner']} | {state} | {passed} | {report} |"
              for policy, state, passed, report in rows]
    if waiting:
        lines += ["", "## Needs attention", ""] + [f"- {item}" for item in waiting]
    lines += ["", "## The rules differ by app", "",
              "| App | Approved models | Allowed regions | Masked before sending | Spending limit |",
              "| --- | --- | --- | --- | ---: |"]
    lines += [f"| {p.app} | {', '.join(p.allowed_models)} "
              f"| {', '.join(p.data['allowed_regions'])} | {', '.join(p.data['mask']) or 'nothing'} "
              f"| ${p.data['spending_limit_usd']:,} |" for p in policies]
    path = Path(folder) / "summary.md"
    path.write_text("\n".join(lines) + "\n")
    return path
