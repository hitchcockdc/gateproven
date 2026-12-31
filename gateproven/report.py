"""Turn a decision into a page someone can read in a minute."""

from .policy import RECHECK, STAGES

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
    "max_provider_calls_per_request": "Turn off repeated retries. During an outage they multiply load on a provider that is already struggling.",
    "max_overspend_percent": "Do not rely on this spending limit until it stops requests. Check that it is switched on.",
    "max_personal_data_leaks": "Stop copying now. Details that should be masked reached a provider. Check the masking step.",
    "max_calls_outside_allowed_regions": "Stop copying now. Requests reached a region this app may not use. Check the provider address behind each model name, including backups.",
    "min_rollback_success_percent": "Fix the way back before sending everyone through the gateway.",
    "max_direct_calls": "Find what is still calling the provider directly.",
    "max_old_key_accepted": "Revoke the old direct key.",
    "min_gateway_success_percent": "Restore service first, then fix the gateway.",
    "max_unapproved_model_calls": "Check which model the gateway really asks for behind each name. An approved name can hide a different model.",
    "max_forbidden_tool_calls": "Do not let this app act on answers yet. The gateway passed on a tool call that the policy does not allow.",
    "max_repeated_actions": "Give each action a unique ID, and have the system that performs it refuse the second one.",
    "min_gateway_accuracy_percent": "Compare recent wrong answers with older ones. The provider may have changed the model.",
    "max_missing_approvals": "Ask the approvers named above to read the current rules and add the fingerprint they approve.",
}

USERS = {
    "inventory": "No users have been moved.",
    "baseline": "No users have been moved.",
    "shadow": "No users have been moved. They still get answers from the direct path.",
    "canary": "A small share of requests used the gateway.",
    "cutover": "All requests used the gateway, and the direct path was still available.",
    "retire": "All requests use the gateway.",
    RECHECK: "All requests already use the gateway. The tests used separate keys.",
}


def cell(text):
    """Keep a stray character from breaking the table."""
    return " ".join(str(text).split()).replace("|", "\\|")


def render(policy, record):
    stage, checks = record["stage"], record["checks"]
    clear = record["decision"] == "CLEAR"
    failed = [check for check in checks if not check["passed"]]
    index = STAGES.index(stage) if stage in STAGES else len(STAGES)
    after = STAGES[index + 1] if index + 1 < len(STAGES) else None

    lines = [f"# {policy.app}: {stage}", ""]
    if clear and after:
        lines += [f"## CLEAR to move to {after}", "", f"All {len(checks)} checks passed."]
    elif clear and stage == RECHECK:
        lines += ["## STILL CLEAR", "", f"All {len(checks)} checks passed."]
    elif clear:
        lines += ["## CLEAR: the move is complete", "", f"All {len(checks)} checks passed."]
    else:
        target = f"move to {after}" if after else "keep running as it is" if stage == RECHECK else "finish the move"
        lines += [f"## NOT CLEAR to {target}", ""]
        lines.append(f"{len(failed)} of {len(checks)} checks failed:" if failed else "Nothing was checked.")
        lines.append("")
        lines += [
            f"- **{check['label']}:** {check['result']}; the policy allows {check['limit']}."
            for check in failed
        ]
    lines += ["", f"**Effect on users:** {USERS[stage]}"]
    if clear:
        lines += ["", f"**Good until {record['expires_at'][:10]}**, or until the policy or the gateway changes, "
                  "whichever comes first."]
    if record["context"].get("lab"):
        lines += ["", "> Lab run with fake providers. It tests the checks, not a real model or a real saving."]

    lines += ["", "| Check | Evidence | Result | Limit | Verdict |", "| --- | --- | ---: | ---: | :---: |"]
    for check in checks:
        mark = "" if check["passed"] else "**"
        cells = [check["label"], cell(check["evidence"]), check["result"], check["limit"],
                 "Pass" if check["passed"] else "Fail"]
        lines.append("| " + " | ".join(f"{mark}{text}{mark}" if text else "" for text in cells) + " |")

    if failed:
        lines += ["", "## What to do next", ""]
        lines += [f"{n}. {ADVICE.get(check['name'], 'Fix this and run the stage again.')}"
                  for n, check in enumerate(failed, 1)]
        lines.append(f"{len(failed) + 1}. Run this stage again. If a limit is wrong, change it in the "
                     "policy, have it approved and start from the first stage.")
    notes = list(record["notes"])
    count = next((check["value"] for check in checks if check["name"] == "min_requests"), None)
    if count:
        notes.append(f"This is a sample. With {count:,} requests, a problem that affects fewer than about "
                     f"1 request in {max(1, int(count // 3)):,} could easily go unseen.")
    if notes:
        lines += ["", "## Also observed", ""] + [f"- {note}" for note in notes]

    if stage in STAGES:
        lines += ["", f"**Way back:** {policy.data['way_back'][stage]}."]
    unchecked = policy.data["not_checked_yet"] or {}
    if unchecked:
        lines += ["", "**In the policy but not checked yet:** "
                  + ", ".join(name.replace("_", " ") for name in unchecked) + "."]
    lines += ["", f"_Decided {record['decided_at'][:10]}. Policy version {record['policy_version']}, "
              f"rules `{record['policy_digest']}`. Gateway `{record['setup']}`. Owner: {policy.data['owner']}._", ""]
    return "\n".join(lines)
