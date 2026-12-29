"""Move the sample app through all six stages, stopping if a stage is not clear."""

import argparse
import math
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gateproven.checks import Check, evaluate, p95, percent
from gateproven.crossing import Crossing
from gateproven.policy import STAGES, load
from gateproven.traffic import Traffic

from .app import BlockedLedger, InvoiceExtractor, Ledger, make_invoice
from .gateway import Gateway
from .providers import FakeProvider

SCENARIOS = {
    "healthy": "everything works",
    "slow-gateway": "the gateway adds a slow processing step",
    "leaky-fallback": "the gateway ignores the app's approved model list when falling back",
    "unsafe-copies": "copied requests can write to the real ledger",
}
DIRECT_KEY, GATEWAY_PROVIDER_KEY, APP_KEY = "fake-direct", "fake-gateway", "fake-app"


def send(function, items):
    # Four at a time: enough to be realistic without overloading one small gateway,
    # which would make this a load test instead.
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(function, items))


def ok_percent(results):
    return percent(sum(r.ok for r in results), len(results))


def accuracy(results):
    done = [r for r in results if r.ok]
    return percent(sum(r.correct for r in done), 3 * len(done))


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
    def __init__(self, policy_path, scenario, out):
        self.policy, self.scenario = load(policy_path), scenario
        self.out = Path(out) / scenario
        shutil.rmtree(self.out, ignore_errors=True)
        self.crossing = Crossing(self.policy, self.out)
        self.primary, self.second = (
            FakeProvider(name.split("/")[0], {DIRECT_KEY, GATEWAY_PROVIDER_KEY})
            for name in self.policy.allowed_models)
        self.forbidden = FakeProvider("provider-b", {GATEWAY_PROVIDER_KEY})
        model = self.policy.data["models"]["primary"]
        self.gateway = Gateway(
            self.out / "gateway", policy_path, APP_KEY, GATEWAY_PROVIDER_KEY,
            [self.primary, self.second, self.forbidden], model,
            [*self.policy.data["models"]["fallbacks"], "provider-b/model-large"],
            slow=scenario == "slow-gateway", leaky=scenario == "leaky-fallback")
        self.ledger, self.blocked = Ledger(), BlockedLedger()
        copy_ledger = self.ledger if scenario == "unsafe-copies" else self.blocked
        self.direct_app = InvoiceExtractor(self.primary.url, DIRECT_KEY, "model-large", self.ledger)
        self.gateway_app = InvoiceExtractor(self.gateway.url, APP_KEY, model, self.ledger)
        self.copy_app = InvoiceExtractor(self.gateway.url, APP_KEY, model, copy_ledger)
        self.test_app = InvoiceExtractor(self.gateway.url, APP_KEY, model, BlockedLedger())
        self.traffic = Traffic(self.direct_app, self.gateway_app, self.copy_app)
        self.next_invoice = 0

    def invoices(self, count):
        first, self.next_invoice = self.next_invoice, self.next_invoice + count
        return [make_invoice(n) for n in range(first, first + count)]

    def users(self, count):
        """Send user traffic; return the results for each path."""
        items = self.invoices(count)
        results = send(lambda i: self.traffic.handle(i["id"], i), items)
        paths = [self.traffic.uses_gateway(i["id"]) for i in items]
        return ([r for r, g in zip(results, paths) if not g], [r for r, g in zip(results, paths) if g])

    def decide(self, stage, measured, evidence, notes=()):
        checks = evaluate(self.policy.limits(stage), measured, evidence)
        return self.crossing.decide(stage, checks, notes, {"lab": True, "scenario": self.scenario})

    def inventory(self):
        missing = self.policy.missing_approvals
        checks = [
            Check("policy_complete", "Policy file is complete", "every required field is present", "yes", "yes", True),
            Check("policy_approved", "Named approvers have approved", "read from the policy file",
                  f"waiting for {', '.join(missing)}" if missing else "yes", "yes", not missing),
        ]
        return self.crossing.decide("inventory", checks, context={"lab": True, "scenario": self.scenario})

    def baseline(self):
        direct, _ = self.users(200)
        replay = send(self.test_app, self.invoices(200))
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
        before = len(self.ledger.entries)
        self.traffic.copying = True
        direct, _ = self.users(600)
        copies = self.traffic.finish_copies()
        self.traffic.copying = False
        # Counted from the ledger itself: anything beyond one entry per user answer came from a copy.
        extra = len(self.ledger.entries) - before - sum(r.valid for r in direct)

        # Take both approved providers down and see where the gateway sends requests.
        calls_before = self.forbidden.calls.total()
        tried_before = self.primary.calls[GATEWAY_PROVIDER_KEY]
        self.primary.down = self.second.down = True
        tests = send(self.test_app, self.invoices(20))
        self.primary.down = self.second.down = False
        reached = self.forbidden.calls.total() - calls_before
        if self.primary.calls[GATEWAY_PROVIDER_KEY] - tried_before < len(tests):
            reached = math.nan      # the gateway never tried, so this proves nothing

        measured, evidence = compare(direct, copies)
        spend = sum(r.cost_usd for r in copies)
        measured |= {"max_shadow_spend_usd": spend, "max_real_actions_by_copies": extra,
                     "max_forbidden_provider_calls": reached}
        evidence |= {
            "max_shadow_spend_usd": "made-up lab prices",
            "max_real_actions_by_copies": f"{len(self.blocked.entries)} attempts blocked",
            "max_forbidden_provider_calls": f"{len(tests)} tests with both approved providers down",
        }
        return self.decide("shadow", measured, evidence, [
            f"With both approved providers down, {sum(not r.ok for r in tests)} of {len(tests)} test requests failed.",
        ])

    def canary(self):
        self.traffic.gateway_percent = 10
        return self.decide("canary", *compare(*self.users(1000)))

    def cutover(self):
        # Rehearse the way back with the gateway really stopped.
        self.traffic.gateway_percent = 100
        self.gateway.stop()
        _, during = self.users(20)
        self.traffic.roll_back()
        after, _ = self.users(200)
        self.gateway.start()
        send(self.test_app, self.invoices(20))      # warm up, not measured

        self.traffic.gateway_percent = 100
        _, gateway = self.users(400)
        measured, evidence = compare(after, gateway)
        measured["min_rollback_success_percent"] = ok_percent(after)
        evidence["min_rollback_success_percent"] = f"{sum(r.ok for r in after)} of {len(after)}"
        return self.decide("cutover", measured, evidence, [
            f"With the gateway stopped and before rolling back, {sum(not r.ok for r in during)} of "
            f"{len(during)} requests failed. The switch back is manual.",
            "The direct path figures come from the rollback rehearsal, moments before the switch.",
        ])

    def retire(self):
        calls_before = self.primary.calls[DIRECT_KEY]
        _, gateway = self.users(200)
        direct_calls = self.primary.calls[DIRECT_KEY] - calls_before
        for provider in (self.primary, self.second):
            provider.keys.discard(DIRECT_KEY)
        old_key = send(InvoiceExtractor(self.primary.url, DIRECT_KEY, "model-large", BlockedLedger()),
                       self.invoices(20))
        accepted = self.primary.calls[DIRECT_KEY] - calls_before - direct_calls
        if accepted + self.primary.rejected[DIRECT_KEY] < len(old_key):
            accepted = math.nan     # the attempts never arrived, so this proves nothing
        return self.decide("retire", {
            "min_requests": len(gateway), "max_direct_calls": direct_calls,
            "max_old_key_accepted": accepted, "min_gateway_success_percent": ok_percent(gateway),
        }, {
            "max_direct_calls": f"provider's own log during {len(gateway)} requests",
            "max_old_key_accepted": f"{len(old_key)} attempts after revoking it",
            "min_gateway_success_percent": f"{sum(r.ok for r in gateway)} of {len(gateway)}",
        })

    def run(self):
        """Return the stage that stopped the app, or None if it finished."""
        try:
            print(f"\nScenario: {self.scenario} ({SCENARIOS[self.scenario]})")
            self.gateway.start()
            for stage in STAGES:
                clear = getattr(self, stage)()
                print(f"  {stage:<10} {'CLEAR' if clear else 'NOT CLEAR'}")
                if not clear:
                    self.traffic.roll_back()
                    print("  Stopped. Later stages did not run.")
                    return stage
            return None
        finally:
            print(f"  Reports: {self.crossing.folder}")
            self.gateway.stop()
            for provider in (self.primary, self.second, self.forbidden):
                provider.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, default="healthy")
    parser.add_argument("--policy", default="policies/invoice-extractor.yaml")
    parser.add_argument("--out", default="out")
    args = parser.parse_args()
    return 1 if Lab(args.policy, args.scenario, args.out).run() else 0


if __name__ == "__main__":
    sys.exit(main())
