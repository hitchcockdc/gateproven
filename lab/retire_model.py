"""A model is being switched off. Which apps depend on it, and is the replacement ready?"""

import argparse
import math
import shutil
import sys
from pathlib import Path

import yaml

from gateproven.checks import evaluate
from gateproven.policy import load

from .apps import APPS, BlockedActions, Client
from .demo import FALLBACKS, PROVIDER_KEY, REGIONS, compare, ok_percent, send
from .gateway import ROOT, Gateway
from .providers import FakeProvider

NEW_MODELS = {      # made-up replacements, and how often each one gets a fact wrong
    "provider-a/model-next": 0.01,
    "provider-a/model-mini": 0.20,
}
# Taken from each app's own policy, so the replacement is held to the limits already agreed.
LIMITS = ["min_valid_output_percent", "max_added_error_rate_points", "max_added_p95_latency_ms",
          "max_accuracy_drop_points", "max_calls_outside_allowed_regions"]


def dependents(policies, model):
    """Return {app: "main model" or "backup"} for every policy that names the model."""
    roles = {}
    for policy in policies:
        if model in policy.allowed_models:
            roles[policy.app] = "main model" if policy.allowed_models[0] == model else "backup"
    return roles


def verdict(checks, approved):
    if not all(check.passed for check in checks):
        return "NOT READY"
    return "READY" if approved else "TESTS PASSED, NOT APPROVED"


def trial_policy(policy, old, new, folder):
    """A copy of the policy that swaps the model. It is used only by a test key."""
    primary, *backups = [new if name == old else name for name in policy.allowed_models if name == old or name != new]
    data = policy.data | {"app": f"{policy.app}-trial", "approved_by": {},
                          "models": {"primary": primary, "fallbacks": backups}}
    path = folder / f"{data['app']}.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    return path


def render(old, new, rows, safe):
    ready = sum(row["verdict"] == "READY" for row in rows)
    lines = [f"# Model retirement: {old}", "", f"Proposed replacement: `{new}`", ""]
    if not rows:
        return "\n".join([*lines, "## No app in the policies uses this model", "",
                          "That covers only apps that have a policy. Check the provider's usage records too.", ""])
    lines += [f"## {ready} of {len(rows)} affected apps ready", "",
              "> Lab run with fake providers and made-up models. It tests the method, not a real model.", "",
              "| App | Uses it as | If you do nothing | Replacement | Result |", "| --- | --- | --- | --- | --- |"]
    for row in rows:
        if row["nothing"] < 50:
            effect = f"**Stops working** ({row['nothing']:.0f}% of requests succeed)"
        elif row["role"] == "main model":
            effect = f"Runs on its backup ({row['nothing']:.0f}% succeed), with less protection"
        else:
            effect = f"Keeps working ({row['nothing']:.0f}% succeed), with one backup fewer"
        lines.append(f"| {row['app']} | {row['role']} | {effect} | "
                     f"{'approved' if row['approved'] else 'not approved yet'} | **{row['verdict']}** |")
    if safe:
        lines += ["", f"**Not affected:** {', '.join(safe)}."]
    for row in rows:
        lines += ["", f"## {row['app']}", "", f"Owner: {row['owner']}. Both models answered the same "
                  f"{row['count']} labeled requests, through the gateway.", "",
                  "| Check | Old and new | Result | Limit | Verdict |", "| --- | --- | ---: | ---: | :---: |"]
        for check in row["checks"]:
            mark = "" if check.passed else "**"
            cells = [check.label, check.evidence.replace("direct", "old").replace("gateway", "new"),
                     check.result, check.limit, "Pass" if check.passed else "Fail"]
            lines.append("| " + " | ".join(f"{mark}{text}{mark}" if text else "" for text in cells) + " |")
        if row["verdict"] == "NOT READY":
            step = "Fix the failed checks, or try a different replacement."
        elif row["approved"]:
            step = "Change the main model in the policy, then start again from the first stage or run a recheck."
        else:
            step = f"Add `{new}` to the policy and have it approved. The [model approval form]" \
                   "(https://github.com/hitchcockdc/gateproven/blob/main/docs/templates.md#model-approval) helps."
        lines += ["", f"**Next:** {step}"]
    lines += ["", "## What this does not show", "",
              "- Apps without a policy, and calls that go around the gateway. The provider's usage records show those.",
              "- How the replacement handles your real requests. Test it with your own labeled examples.", ""]
    return "\n".join(lines)


def run(old, new, out="out", count=200):
    """Return one row per affected app."""
    out = Path(out) / "retire-model"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    paths = {app: ROOT / "policies" / f"{app}.yaml" for app in APPS}
    policies = {app: load(path) for app, path in paths.items()}
    roles = dependents(policies.values(), old)
    safe = [app for app in policies if app not in roles]
    print(f"\n{old} is being retired. Proposed replacement: {new}")
    known = {name for entry in FALLBACKS for names in entry.values() for name in names} | set(NEW_MODELS)
    if {old, new} - known or old == new:
        raise ValueError(f"choose two different models from: {', '.join(sorted(known))}")
    page = out / "report.md"
    if not roles:
        page.write_text(render(old, new, [], safe))
        return []

    providers = {name: FakeProvider(name, {PROVIDER_KEY}, region) for name, region in REGIONS.items()}
    for name, mistakes in NEW_MODELS.items():
        providers[name.split("/")[0]].weak_models[name.split("/")[1]] = mistakes
    trials = {app: trial_policy(policies[app], old, new, out) for app in roles}
    keys = {f"fake-{app}": {"app": app, "limit_usd": 50} for app in roles}
    keys |= {f"fake-{app}-trial": {"app": f"{app}-trial", "limit_usd": 50} for app in roles}
    gateway = Gateway(out / "gateway", [paths[app] for app in roles] + list(trials.values()), keys, PROVIDER_KEY,
                      providers, sorted(known), FALLBACKS)
    rows = []
    try:
        gateway.start()
        for app, role in roles.items():
            policy, kind = policies[app], APPS[app]

            def client(model, key):
                return Client(kind, gateway.url, key, model, BlockedActions())

            items = [kind.make(number) for number in range(count)]
            before = send(client(old, f"fake-{app}"), items)
            company, model = new.split("/")
            calls = providers[company].models[PROVIDER_KEY, model]
            after = send(client(new, f"fake-{app}-trial"), items)
            calls = providers[company].models[PROVIDER_KEY, model] - calls
            measured, evidence = compare(before, after)
            reached = calls >= 0.9 * count      # otherwise a backup answered, not the replacement
            region = providers[company].region
            measured["max_calls_outside_allowed_regions"] = 0 if region in policy.data["allowed_regions"] else calls
            evidence["max_calls_outside_allowed_regions"] = f"{calls} calls to the {region} region"
            if not reached:
                measured = dict.fromkeys(measured, math.nan)
            limits = {name: policy.limits("shadow")[name] for name in LIMITS}
            checks = evaluate(limits, measured, evidence)

            # Switch the old model off, change nothing else, and see what this app's users would get.
            old_company, old_model = old.split("/")
            providers[old_company].switched_off.add(old_model)
            today = send(client(policy.allowed_models[0], f"fake-{app}"), [kind.make(n) for n in range(count, count + 60)])
            providers[old_company].switched_off.clear()

            approved = new in policy.allowed_models and not policy.missing_approvals
            rows.append({"app": app, "owner": policy.data["owner"], "role": role, "approved": approved,
                         "nothing": ok_percent(today), "checks": checks, "count": count,
                         "verdict": verdict(checks, approved)})
            print(f"  {app:<18} {role:<11} {rows[-1]['verdict']}", flush=True)
    finally:
        gateway.stop()
        for provider in providers.values():
            provider.close()
    page.write_text(render(old, new, rows, safe))
    print(f"\n  Read {page}")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="provider-a/model-large")
    parser.add_argument("--replacement", default="provider-a/model-next")
    parser.add_argument("--out", default="out")
    args = parser.parse_args()
    try:
        rows = run(args.model, args.replacement, args.out)
    except ValueError as error:
        parser.error(str(error))
    return 0 if all(row["verdict"] == "READY" for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
