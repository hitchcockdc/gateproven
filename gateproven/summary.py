"""One page across all apps, for the people who approve the moves."""

from pathlib import Path

from .crossing import record_path, standing
from .policy import STAGES
from .report import cell


def summarize(policies, folder, setup, lab=False, now=None):
    policies = list(policies)
    standings = [standing(policy, folder, setup, now) for policy in policies]
    done = sum(s.current and s.status == "Move complete" for s in standings)
    stopped = sum(bool(s.stage) and not s.current for s in standings)
    lines = ["# Where each app stands", "",
             f"**{done} of {len(policies)} apps have finished moving and are still CLEAR. {stopped} "
             f"{'needs' if stopped == 1 else 'need'} attention.**", ""]
    if lab:
        lines += ["> Lab run with fake providers. It tests the checks, not a real model or a real saving.", ""]
    lines += ["| App | Owner | Status | Stages passed | Latest report |", "| --- | --- | --- | --- | --- |"]
    attention = []
    for policy, now_at in zip(policies, standings):
        status = now_at.status if now_at.current or not now_at.stage else f"**{now_at.status}**"
        report = "No report yet"
        if now_at.stage:
            page = record_path("", policy.app, now_at.stage).with_suffix(".md").as_posix()
            report = f"[{now_at.stage}]({page})"
        lines.append(f"| {policy.app} | {cell(policy.data['owner'])} | {status} | "
                     f"{now_at.stages_passed} of {len(STAGES)} | {report} |")
        who = f"**{policy.app}** ({policy.data['owner']})"
        attention += [f"{who}: {check['label'].lower()} was {check['result']}; the policy allows {check['limit']}."
                      for check in now_at.failed]
        if now_at.reason:
            attention.append(f"{who}: its last result no longer counts, because {now_at.reason}. Test it again.")
    if attention:
        lines += ["", "## Needs attention", ""] + [f"- {item}" for item in attention]
    lines += ["", "## The rules differ by app", "",
              "| App | Approved models | Allowed regions | Approved tools | Masked before sending | Spending limit | "
              "Recheck after |", "| --- | --- | --- | --- | --- | ---: | ---: |"]
    lines += [f"| {p.app} | {', '.join(p.allowed_models)} | {', '.join(p.data['allowed_regions'])} "
              f"| {', '.join(p.data['tools']) or 'none'} | {', '.join(p.data['mask']) or 'nothing'} "
              f"| ${p.data['spending_limit_usd']:,} | {p.data['recheck_after_days']} days |" for p in policies]
    path = Path(folder) / "summary.md"
    path.write_text("\n".join(lines) + "\n")
    return path
