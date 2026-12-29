"""Move the sample apps onto one gateway, stopping any app that is not clear."""

import argparse
import math
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gateproven.checks import Check, evaluate, p95, percent
from gateproven.crossing import Crossing
from gateproven.policy import STAGES, load
from gateproven.summary import summarize
from gateproven.traffic import Traffic

from .apps import APPS, ActionLog, BlockedActions, Client
from .gateway import Gateway
from .providers import FakeProvider

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = {
    "healthy": "everything works",
    "slow-gateway": "the gateway holds up one request in ten",
    "leaky-fallback": "the gateway ignores each app's approved models when falling back",
    "unsafe-copies": "copied requests can take real actions",
    "retry-storm": "the gateway retries providers that are already down",
    "no-spending-limit": "the gateway ignores spending limits",
    "wrong-region": "an approved model name also points to a region no app may use",
    "unmasked-data": "the gateway does not mask personal details",
}
REGIONS = {"provider-a": "us", "provider-a-second-region": "us", "provider-b": "eu"}
PROVIDER_KEY = "fake-gateway-key"
# Shared by all apps, so each list includes a model that one app may not use.
FALLBACKS = [
    {"provider-a/model-large": ["provider-a-second-region/model-large", "provider-b/model-small"]},
    {"provider-b/model-small": ["provider-a/model-large", "provider-a-second-region/model-large"]},
]
NOWHERE = "http://127.0.0.1:9/v1"       # nothing listens here


def send(function, items):
    # Four at a time: enough to be realistic without overloading one small gateway,
    # which would make this a load test instead.
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(function, items))


def ok_percent(results):
    return percent(sum(r.ok for r in results), len(results))


def accuracy(results):
    done = [r for r in results if r.ok]
    return percent(sum(r.correct for r in done), sum(r.facts for r in done))


def compare(direct, gateway):
    """Measurements shared by the shadow, canary and cutover stages."""
    done = [r for r in gateway if r.ok]
    slow_direct = p95([r.latency_ms for r in direct if r.ok])
    slow_gateway = p95([r.latency_ms for r in done])
    failed = [sum(not r.ok for r in group) for group in (direct, gateway)]
    measured = {
        "min_requests": min(len(direct), len(gateway)),
        "max_added_error_rate_points": percent(failed[1], len(gateway)) - percent(failed[0], len(direct)),
        "max_added_p95_latency_ms": slow_gateway - slow_direct,
        "min_valid_output_percent": percent(sum(r.valid for r in done), len(done)),
        "max_accuracy_drop_points": accuracy(direct) - accuracy(gateway),
    }
    evidence = {
        "min_requests": f"direct {len(direct)}, gateway {len(gateway)}",
        "max_added_error_rate_points":
            f"direct {failed[0]} of {len(direct)} failed, gateway {failed[1]} of {len(gateway)}",
        "max_added_p95_latency_ms": f"direct {slow_direct:,.0f} ms, gateway {slow_gateway:,.0f} ms",
        "min_valid_output_percent": f"{sum(r.valid for r in done)} of {len(done)}",
        "max_accuracy_drop_points": f"direct {accuracy(direct):.2f}%, gateway {accuracy(gateway):.2f}%",
    }
    return measured, evidence


class Lab:
    """The parts every app shares: providers and one gateway."""

    def __init__(self, scenario="healthy", out="out", apps=tuple(APPS)):
        self.scenario, self.out = scenario, Path(out) / scenario
        shutil.rmtree(self.out, ignore_errors=True)
        paths = {app: ROOT / "policies" / f"{app}.yaml" for app in apps}
        self.policies = {app: load(path) for app, path in paths.items()}
        self.providers = {
            name: FakeProvider(name, {PROVIDER_KEY}, region) for name, region in REGIONS.items()}
        # The same companies also run sites in a region that no app may use.
        self.wrong_sites = {
            name: FakeProvider(f"{name}-asia", {PROVIDER_KEY}, "asia") for name in ("provider-a", "provider-b")}
        self.sites = [*self.providers.values(), *self.wrong_sites.values()]
        self.spending_test_limit = 0.005        # small, so the test reaches it quickly
        keys = {}
        for app, policy in self.policies.items():
            keys[f"fake-{app}"] = {"app": app, "limit_usd": policy.data["spending_limit_usd"]}
            keys[f"fake-{app}-spending-test"] = {"app": app, "limit_usd": self.spending_test_limit}
        models = sorted({name for entry in FALLBACKS for names in entry.values() for name in names})
        self.gateway = Gateway(self.out / "gateway", paths.values(), keys, PROVIDER_KEY,
                               self.providers, models, FALLBACKS, scenario, self.wrong_sites)

    def run(self):
        """Return {app: the stage that stopped it, or None if it finished}."""
        print(f"\nScenario: {self.scenario} ({SCENARIOS[self.scenario]})")
        self.moves = {}
        try:
            self.gateway.start()
            for app, policy in self.policies.items():
                self.moves[app] = Move(self, APPS[app], policy)
            return {app: move.run() for app, move in self.moves.items()}
        finally:
            page = summarize(self.policies.values(), self.out, lab=True)
            print(f"\n  Start with {page}")
            self.gateway.stop()
            for provider in self.sites:
                provider.close()


class Move:
    """One app's path through the six stages."""

    def __init__(self, lab, app, policy):
        self.lab, self.app, self.policy = lab, app, policy
        self.crossing = Crossing(policy, lab.out)
        approved = [name.split("/")[0] for name in policy.allowed_models]
        self.approved = [lab.providers[name] for name in approved]
        self.forbidden = [p for name, p in lab.providers.items() if name not in approved]
        # An approved company's other sites. Reaching them breaks the region rule, not the provider rule.
        self.elsewhere = [site for name, site in lab.wrong_sites.items() if name in approved]
        self.direct_provider = self.approved[0]
        self.direct_key = f"fake-{app.app}-direct"
        self.direct_provider.keys.add(self.direct_key)
        self.actions, self.blocked = ActionLog(), BlockedActions()
        copy_actions = self.actions if lab.scenario == "unsafe-copies" else self.blocked
        model = policy.data["models"]["primary"]

        def through_gateway(actions, key=f"fake-{app.app}"):
            return Client(app, lab.gateway.url, key, model, actions)

        self.direct = Client(app, self.direct_provider.url, self.direct_key, model.split("/")[1], self.actions)
        self.gateway = through_gateway(self.actions)
        self.test = through_gateway(BlockedActions())
        self.spending_test = through_gateway(BlockedActions(), f"fake-{app.app}-spending-test")
        self.traffic = Traffic(self.direct, self.gateway, through_gateway(copy_actions))
        self.next_item = 0

    def items(self, count, **options):
        first, self.next_item = self.next_item, self.next_item + count
        return [self.app.make(n, **options) for n in range(first, first + count)]

    def users(self, count):
        """Send user traffic; return the results for each path."""
        items = self.items(count)
        results = send(lambda i: self.traffic.handle(i["id"], i), items)
        paths = [self.traffic.uses_gateway(i["id"]) for i in items]
        return ([r for r, g in zip(results, paths) if not g], [r for r, g in zip(results, paths) if g])

    @property
    def context(self):
        return {"lab": True, "scenario": self.lab.scenario}

    def decide(self, stage, measured, evidence, notes=()):
        checks = evaluate(self.policy.limits(stage), measured, evidence)
        return self.crossing.decide(stage, checks, notes, self.context)

    # The six stages

    def inventory(self):
        missing = self.policy.missing_approvals
        return self.crossing.decide("inventory", [
            Check("policy_complete", "Policy file is complete", "every required field is present", "yes", "yes", True),
            Check("policy_approved", "Named approvers have approved", "read from the policy file",
                  f"waiting for {', '.join(missing)}" if missing else "yes", "yes", not missing),
        ], context=self.context)

    def baseline(self):
        direct, _ = self.users(200)
        replay = send(self.test, self.items(200))
        return self.decide("baseline", {
            "min_requests": min(len(direct), len(replay)),
            "min_direct_success_percent": ok_percent(direct),
            "min_direct_accuracy_percent": accuracy(direct),
            "min_replay_success_percent": ok_percent(replay),
        }, {
            "min_requests": f"direct {len(direct)}, replay {len(replay)}",
            "min_direct_success_percent": f"{sum(r.ok for r in direct)} of {len(direct)}",
            "min_replay_success_percent": f"{sum(r.ok for r in replay)} of {len(replay)}",
        })

    def shadow(self):
        before = len(self.actions.entries)
        calls = self.calls_by_site()
        self.traffic.copying = True
        direct, _ = self.users(600)
        copies = self.traffic.finish_copies()
        self.traffic.copying = False
        # Counted from the action log itself: anything beyond one per user answer came from a copy.
        extra = len(self.actions.entries) - before - sum(r.valid for r in direct)

        measured, evidence = compare(direct, copies)
        measured |= {"max_shadow_spend_usd": sum(r.cost_usd for r in copies),
                     "max_real_actions_by_copies": extra}
        evidence |= {"max_shadow_spend_usd": "made-up lab prices",
                     "max_real_actions_by_copies": f"{len(self.blocked.entries)} attempts blocked"}
        notes = []
        self.region_test(calls, measured, evidence, notes)
        for test in (self.outage_test, self.spending_limit_test, self.masking_test):
            test(measured, evidence, notes)
        return self.decide("shadow", measured, evidence, notes)

    def canary(self):
        self.traffic.gateway_percent = 10
        return self.decide("canary", *compare(*self.users(1000)))

    def cutover(self):
        # Cut off this app only. Other apps may already depend on the shared gateway.
        self.traffic.gateway_percent = 100
        address, self.gateway.url = self.gateway.url, NOWHERE
        _, during = self.users(20)
        self.traffic.roll_back()
        after, _ = self.users(200)
        self.gateway.url = address

        self.traffic.gateway_percent = 100
        _, gateway = self.users(400)
        measured, evidence = compare(after, gateway)
        measured["min_rollback_success_percent"] = ok_percent(after)
        evidence["min_rollback_success_percent"] = f"{sum(r.ok for r in after)} of {len(after)}"
        return self.decide("cutover", measured, evidence, [
            f"With this app cut off from the gateway and before rolling back, {sum(not r.ok for r in during)} "
            f"of {len(during)} requests failed. The switch back is manual.",
            "The direct path figures come from the rollback rehearsal, moments before the switch.",
        ])

    def retire(self):
        provider, key = self.direct_provider, self.direct_key
        before = provider.calls[key]
        _, gateway = self.users(200)
        direct_calls = provider.calls[key] - before
        provider.keys.discard(key)
        old_key = send(Client(self.app, provider.url, key, self.direct.model, BlockedActions()), self.items(20))
        accepted = provider.calls[key] - before - direct_calls
        if accepted + provider.rejected[key] < len(old_key):
            accepted = math.nan     # the attempts never arrived, so this proves nothing
        return self.decide("retire", {
            "min_requests": len(gateway), "max_direct_calls": direct_calls,
            "max_old_key_accepted": accepted, "min_gateway_success_percent": ok_percent(gateway),
        }, {
            "max_direct_calls": f"provider's own log during {len(gateway)} requests",
            "max_old_key_accepted": f"{len(old_key)} attempts after revoking it",
            "min_gateway_success_percent": f"{sum(r.ok for r in gateway)} of {len(gateway)}",
        })

    # Failure tests, run during the shadow stage while no user depends on the gateway

    def calls_by_site(self):
        return {site: site.calls[PROVIDER_KEY] for site in self.lab.sites}

    def region_test(self, before, measured, evidence, notes):
        """Count calls by the region they arrived in, for the copies and for every backup."""
        for provider in self.approved:      # backups are used only when another provider is down
            provider.down = True
            send(self.test, self.items(20))
            provider.down = False
        calls = {site: count - before[site] for site, count in self.calls_by_site().items()}
        allowed = self.policy.data["allowed_regions"]
        outside = sum(count for site, count in calls.items() if site.region not in allowed)
        tried_all = all(calls[provider] for provider in self.approved)
        measured["max_calls_outside_allowed_regions"] = outside if tried_all else math.nan
        evidence["max_calls_outside_allowed_regions"] = (
            f"{sum(calls.values())} calls, including backups; allowed: {', '.join(allowed)}")
        notes.append("The region check shows where requests arrived. It cannot show where a provider "
                     "then processes or stores them. Ask the provider for that in writing.")

    def outage_test(self, measured, evidence, notes):
        """Take every approved provider down and see where requests go, and how often."""
        def calls(providers):
            return sum(p.calls[PROVIDER_KEY] for p in providers)

        sites = self.approved + self.elsewhere
        approved, forbidden = calls(sites), calls(self.forbidden)
        for provider in sites:
            provider.down = True
        results = send(self.test, self.items(20))
        for provider in sites:
            provider.down = False
        approved, forbidden = calls(sites) - approved, calls(self.forbidden) - forbidden
        reached = approved >= len(results)      # otherwise the gateway never tried, which proves nothing
        measured["max_forbidden_provider_calls"] = forbidden if reached else math.nan
        measured["max_provider_calls_per_request"] = approved / len(results) if reached else math.nan
        evidence["max_forbidden_provider_calls"] = f"{len(results)} tests with all approved providers down"
        evidence["max_provider_calls_per_request"] = f"{approved} calls for {len(results)} requests"
        notes.append(f"With all approved providers down, {sum(not r.ok for r in results)} of "
                     f"{len(results)} test requests failed.")

    def spending_limit_test(self, measured, evidence, notes):
        """Use a test key with a tiny limit and see whether requests stop."""
        limit = self.lab.spending_test_limit
        results = [self.spending_test(item) for item in self.items(60)]
        spent = sum(r.cost_usd for r in results)
        # Stopping early would prove nothing, because something else may have failed.
        measured["max_overspend_percent"] = percent(spent, limit) - 100 if spent >= 0.9 * limit else math.nan
        evidence["max_overspend_percent"] = (
            f"test key limited to ${limit:.3f}; spent ${spent:.4f}, "
            f"{sum(not r.ok for r in results)} of {len(results)} requests refused or failed")

    def masking_test(self, measured, evidence, notes):
        """Send known personal details and look for them in what the providers received."""
        kinds = self.policy.data["mask"]

        def leaks(items):
            for provider in self.lab.sites:
                provider.prompts.clear()
                provider.recording = True
            send(self.test, items)
            received = []
            for provider in self.lab.sites:
                provider.recording = False
                received += provider.prompts
            if len(received) < len(items):
                return math.nan
            text = "\n".join(received)
            return sum(item["contact"][kind] in text for item in items for kind in kinds)

        plain, disguised = self.items(20), self.items(10, disguised=True)
        measured["max_personal_data_leaks"] = leaks(plain)
        evidence["max_personal_data_leaks"] = f"{len(plain) * len(kinds)} planted: {', '.join(kinds)}"
        notes.append(f"Masking is not complete protection. Written in an unusual way, {leaks(disguised)} of "
                     f"{len(disguised) * len(kinds)} planted details still got through.")

    def run(self):
        print(f"\n  {self.app.app}")
        for stage in STAGES:
            clear = getattr(self, stage)()
            print(f"    {stage:<10} {'CLEAR' if clear else 'NOT CLEAR'}", flush=True)
            if not clear:
                self.traffic.roll_back()
                print("    Stopped. Later stages did not run.")
                return stage
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, default="healthy")
    parser.add_argument("--app", choices=APPS, help="run one app instead of all of them")
    parser.add_argument("--out", default="out")
    args = parser.parse_args()
    stopped = Lab(args.scenario, args.out, [args.app] if args.app else tuple(APPS)).run()
    return 1 if any(stopped.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
