"""Turn a decision into a page someone can read in a minute."""

from .policy import STAGES

ADVICE = {
    "min_requests": "Collect more requests before deciding.",
    "min_direct_success_percent": "Fix the direct path first. It is the standard the gateway is compared with.",
    "min_direct_accuracy_percent": "Fix the app or its labeled data before moving it.",
    "min_replay_success_percent": "Check the gateway's address, keys and model names.",
    "max_added_error_rate_points": "Compare failed gateway requests with the same requests on the direct path.",
    "max_added_p95_latency_ms": "Find where the gateway spends the extra time. Check its region and added processing steps first.",
    "min_valid_output_percent": "Look at the rejected answers. The gateway may be changing the request or the reply.",
    "max_accuracy_drop_points": "Confirm both paths use the same model and settings.",
    "max_shadow_spend_usd": "Copy a smaller sample of requests.",
    "max_real_actions_by_copies": "Stop copying now. Copied requests must not be able to act. Check for duplicate records.",
    "max_forbidden_provider_calls": "Stop copying now. The gateway sent requests to a provider this app is not approved to use. Check its access and fallback settings.",
    "min_rollback_success_percent": "Fix the way back before sending everyone through the gateway.",
    "max_direct_calls": "Find what is still calling the provider directly.",
    "max_old_key_accepted": "Revoke the old direct key.",
    "min_gateway_success_percent": "Restore direct access if users are affected, then fix the gateway.",
}


def render(policy, record):
    stage, checks = record["stage"], record["checks"]
    clear = record["decision"] == "CLEAR"
    failed = [check for check in checks if not check["passed"]]
    index = STAGES.index(stage)
    after = STAGES[index + 1] if index + 1 < len(STAGES) else None

    lines = [f"# {policy.app}: {stage}", ""]
    if clear and after:
        lines += [f"## CLEAR to move to {after}", "", f"All {len(checks)} checks passed."]
    elif clear:
        lines += ["## CLEAR: the move is complete", "", f"All {len(checks)} checks passed."]
    else:
        target = f"move to {after}" if after else "finish the move"
        lines += [f"## NOT CLEAR to {target}", ""]
        lines.append(f"{len(failed)} of {len(checks)} checks failed:" if failed else "Nothing was checked.")
        lines.append("")
        lines += [
            f"- **{check['label']}:** {check['result']}; the policy allows {check['limit']}."
            for check in failed
        ]
    if record["context"].get("lab"):
        lines += ["", "> Lab run with fake providers. It tests the checks, not a real model or a real saving."]

    lines += ["", "| Check | Evidence | Result | Limit | Verdict |", "| --- | --- | ---: | ---: | :---: |"]
    for check in checks:
        mark = "" if check["passed"] else "**"
        cells = [check["label"], check["evidence"], check["result"], check["limit"],
                 "Pass" if check["passed"] else "Fail"]
        lines.append("| " + " | ".join(f"{mark}{cell}{mark}" if cell else "" for cell in cells) + " |")

    if failed:
        lines += ["", "## What to do next", ""]
        lines += [f"{n}. {ADVICE.get(check['name'], 'Fix this and run the stage again.')}"
                  for n, check in enumerate(failed, 1)]
        lines.append(f"{len(failed) + 1}. Run this stage again. If a limit is wrong, change it in the "
                     "policy, have it approved and start from the first stage.")
    if record["notes"]:
        lines += ["", "## Also observed", ""] + [f"- {note}" for note in record["notes"]]

    lines += ["", f"**Way back:** {policy.data['way_back'][stage]}."]
    unchecked = policy.data["not_checked_yet"] or {}
    if unchecked:
        lines += ["", "**In the policy but not checked yet:** "
                  + ", ".join(name.replace("_", " ") for name in unchecked) + "."]
    lines += ["", f"_Policy version {record['policy_version']}, file fingerprint `{record['policy_digest']}`. "
              f"Owner: {policy.data['owner']}._", ""]
    return "\n".join(lines)
