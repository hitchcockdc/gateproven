"""Bundle the evidence into one file that shows whether anything inside was changed."""

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .crossing import ORDER, passed, record_path, standing
from .exceptions import load_exceptions, state
from .report import cell

LIMITS = [
    "It supports an audit. It does not show that you meet any law, contract or standard.",
    "The fingerprints show whether a file changed after the pack was made. They do not show that the "
    "measurements were honest, or who made the pack. Send the pack's own fingerprint separately.",
    "Approvals are names in a policy file. Your code review records show who really wrote them.",
    "It covers only what each policy checks. Each report lists what was not checked.",
]


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def make_pack(policies, policy_paths, reports, setup, out, exceptions=None, now=None):
    """Write the pack and return its fingerprint."""
    now = now or datetime.now(timezone.utc)
    waivers = load_exceptions(exceptions) if exceptions else []
    files = {f"policies/{Path(path).name}": Path(path).read_bytes() for path in policy_paths}
    files |= {f"exceptions/{w['file']}": (Path(exceptions) / w["file"]).read_bytes() for w in waivers}
    lines = ["# Evidence pack", "", f"Made {now:%Y-%m-%d %H:%M} UTC. Gateway `{setup}`.", "",
             "## Where each app stood", "", "| App | Owner | Status | Why |", "| --- | --- | --- | --- |"]
    decisions, approvals = [], []
    for policy in policies:
        now_at = standing(policy, reports, setup, now)
        why = now_at.reason or "; ".join(c["label"] for c in now_at.failed)
        lines.append(f"| {policy.app} | {cell(policy.data['owner'])} | {now_at.status} | {cell(why)} |")
        for name in policy.data["approvers"]:
            given = policy.data["approved_by"].get(name)
            result = "approved" if given == policy.digest else "older rules only" if given else "missing"
            approvals.append(f"| {policy.app} | {cell(name)} | `{policy.digest}` | {result} |")
        for stage in ORDER:
            path = record_path(reports, policy.app, stage)
            if not path.exists():
                continue
            record = json.loads(path.read_text())
            for source in (path, path.with_suffix(".md")):
                files[f"reports/{policy.app}/{source.name}"] = source.read_bytes()
            decisions.append(f"| {policy.app} | {stage} | {'CLEAR' if passed(record) else 'NOT CLEAR'} | "
                             f"{record['decided_at'][:10]} | {record['expires_at'][:10]} | "
                             f"[report](reports/{policy.app}/{path.with_suffix('.md').name}) |")
    lines += ["", "## Every decision", "", "| App | Stage | Decision | Decided | Good until | Report |",
              "| --- | --- | --- | --- | --- | --- |", *decisions,
              "", "## Approvals", "", "| App | Approver | Rules | Result |", "| --- | --- | --- | --- |", *approvals,
              "", "## Exceptions", ""]
    if waivers:
        lines += ["| App | Rule | Ends | State | Approved by |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {cell(w['app'])} | {cell(w['rule'])} | {w['ends']} | {state(w, now.date())} | "
                  f"{cell(', '.join(w['approved_by']))} |" for w in waivers]
    else:
        lines.append("None on file. This pack cannot show exceptions that nobody wrote down.")
    lines += ["", "## What this pack does not prove", "", *(f"- {limit}" for limit in LIMITS), ""]
    files["README.md"] = "\n".join(lines).encode()
    files["fingerprints.json"] = json.dumps(
        {name: _digest(data) for name, data in sorted(files.items())}, indent=2).encode()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as pack:
        for name, data in sorted(files.items()):
            pack.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), data)
    return _digest(Path(out).read_bytes())


def check_pack(path):
    """Return a list of problems. An empty list means the files match and the decisions add up."""
    problems = []
    with zipfile.ZipFile(path) as pack:
        names = pack.namelist()
        if len(names) != len(set(names)):
            problems.append("a file appears more than once")
        if "fingerprints.json" not in names:
            return [*problems, "fingerprints.json is missing"]
        expected = json.loads(pack.read("fingerprints.json"))
        actual = set(names) - {"fingerprints.json"}
        problems += [f"{name} is missing" for name in sorted(set(expected) - actual)]
        problems += [f"{name} was added" for name in sorted(actual - set(expected))]
        for name in sorted(actual & set(expected)):
            data = pack.read(name)
            if _digest(data) != expected[name]:
                problems.append(f"{name} was changed")
            elif name.startswith("reports/") and name.endswith(".json"):
                record = json.loads(data)
                if (record["decision"] == "CLEAR") != passed(record):
                    problems.append(f"{name} says {record['decision']}, but its measurements do not")
    return problems
