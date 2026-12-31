"""Send the same real questions to several models through the gateway, and compare them."""

import argparse
import csv
import json
import math
import shutil
import sys
import time
import urllib.request
from pathlib import Path

import yaml

from gateproven.checks import evaluate, p95, percent

from .demo import send
from .gateway import ROOT, Gateway
from .providers import FakeProvider, completion
from .small_models import NearestExamples, WordCounts

SPEC = ROOT / "comparisons" / "support-routing.yaml"
KEY, PROVIDER_KEY = "fake-comparison", "fake-gateway-key"
MODELS = {
    "nearest-examples": ("Finds the 10 most similar labeled questions", lambda e: NearestExamples(e, 10)),
    "word-counts": ("Learns which words go with each topic", WordCounts),
    "word-counts-small": ("The same, taught with only 20 questions per topic", lambda e: WordCounts(e, 20)),
}


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return [(row["text"].strip(), row["category"]) for row in csv.DictReader(file)]


def load_data(folder):
    """Return (labeled examples to learn from, questions to test with), with no overlap."""
    folder = ROOT / folder
    test = read(folder / "test.csv")
    seen = {text.lower() for text, _ in test}
    return [(text, topic) for text, topic in read(folder / "train.csv") if text.lower() not in seen], test


class ModelProvider(FakeProvider):
    """Serves one real, small model. Unlike the lab's fake providers, its answers are earned."""

    def __init__(self, name, model):
        super().__init__(name, {PROVIDER_KEY})
        self.model = model

    def answer(self, authorization, body):
        key = authorization.removeprefix("Bearer ")
        if key not in self.keys:
            return 401, {"error": {"message": "invalid key", "type": "authentication_error"}}
        with self.lock:
            self.calls[key] += 1
        prompt = body["messages"][-1]["content"]
        return 200, completion(body["model"], prompt, self.model(prompt.rsplit("Question: ", 1)[1]))


def ask(url, model, prompt, price):
    """Return (answer or None if the request failed, milliseconds, cost)."""
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
    request = urllib.request.Request(url + "/chat/completions", body, {
        "Content-Type": "application/json", "Authorization": f"Bearer {KEY}"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    start = time.perf_counter()
    try:
        with opener.open(request, timeout=30) as reply:
            data = json.load(reply)
        answer = data["choices"][0]["message"]["content"].strip()
    except (OSError, ValueError, KeyError):
        return None, (time.perf_counter() - start) * 1000, 0.0
    usage = data["usage"]
    cost = (usage["prompt_tokens"] * price["input"] + usage["completion_tokens"] * price["output"]) / 1e6
    return answer, (time.perf_counter() - start) * 1000, cost


def measure(results, topics, urgent, calls):
    """Score one model. A failed request counts as a wrong answer."""
    answers = [answer for answer, _, _ in results]
    flagged = [answer in urgent for answer in answers]
    is_urgent = [topic in urgent for topic in topics]
    found = sum(f and u for f, u in zip(flagged, is_urgent))
    false = sum(f and not u for f, u in zip(flagged, is_urgent))
    ordinary, ok = len(topics) - sum(is_urgent), sum(a is not None for a in answers)
    right = sum(a == t for a, t in zip(answers, topics))
    measured = {
        # If the model's own log disagrees, some answers came from somewhere else.
        "min_requests": len(results) if calls == len(results) else math.nan,
        "min_gateway_success_percent": percent(ok, len(results)),
        "min_accuracy_percent": percent(right, len(results)),
        "min_urgent_found_percent": percent(found, sum(is_urgent)),
        "max_false_urgent_percent": percent(false, ordinary),
        "max_p95_latency_ms": p95([ms for answer, ms, _ in results if answer is not None]),
        "max_cost_per_1000_usd": 1000 * sum(cost for _, _, cost in results) / len(results),
    }
    evidence = {
        "min_requests": f"the model's own log shows {calls:,} calls",
        "min_gateway_success_percent": f"{ok:,} of {len(results):,}",
        "min_accuracy_percent": f"{right:,} of {len(results):,}",
        "min_urgent_found_percent": f"{found:,} of {sum(is_urgent):,}",
        "max_false_urgent_percent": f"{false:,} of {ordinary:,}",
        "max_p95_latency_ms": "small models on one computer, through the gateway",
        "max_cost_per_1000_usd": "made-up prices",
    }
    return measured, evidence


def difference(ours, theirs):
    """Accuracy difference in points on the same questions, with a 95% range for chance."""
    gaps = [int(a) - int(b) for a, b in zip(ours, theirs)]
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((gap - mean) ** 2 for gap in gaps) / max(1, len(gaps) - 1) / len(gaps))
    return tuple(100 * value for value in (mean, mean - 1.96 * spread, mean + 1.96 * spread))


def render(spec, outcomes, test):
    names = list(outcomes)
    ready = [name for name in names if all(check.passed for check in outcomes[name]["checks"])]
    topics = [topic for _, topic in test]
    right = {name: [a == t for a, t in zip(outcomes[name]["answers"], topics)] for name in names}
    lines = [f"# Model comparison: {spec['name']}", "", f"**{spec['question']}**", ""]
    lines += [f"## {'Worth a live trial: ' + ', '.join(ready) if ready else 'NO MODEL IS READY for a live trial'}", "",
              f"{len(ready)} of {len(names)} models met every limit, on {len(test):,} questions.", "",
              "> Real customer questions and real answers from three small models that run on your own computer. "
              "They are not language models, and the prices are made up. This shows how to compare models. "
              "It says nothing about any commercial model.", "",
              "| Check | Limit | " + " | ".join(
                  f"{name}{' (current)' if name == spec['current'] else ''}" for name in names) + " |",
              "| --- | ---: |" + " ---: |" * len(names)]
    for row in zip(*(outcomes[name]["checks"] for name in names)):
        cells = [check.result if check.passed else f"**{check.result} (fail)**" for check in row]
        lines.append(f"| {row[0].label} | {row[0].limit} | " + " | ".join(cells) + " |")
    lines += ["", "## Is the accuracy difference real?", "",
              f"Compared with `{spec['current']}` on the same questions. If the range includes zero, "
              "the difference could be chance.", "",
              "| Model | Difference | Likely range |", "| --- | ---: | ---: |"]
    for name in names:
        if name != spec["current"]:
            mean, low, high = difference(right[name], right[spec["current"]])
            lines.append(f"| {name} | {mean:+.1f} points | {low:+.1f} to {high:+.1f} |")
    best = max(names, key=lambda name: sum(right[name]))
    urgent = set(spec["urgent_topics"])
    missed = [(text, topic, answer) for (text, topic), answer in zip(test, outcomes[best]["answers"])
              if topic in urgent and answer not in urgent]
    if missed:
        lines += ["", "## Urgent questions the most accurate model missed", "",
                  f"The first {min(5, len(missed))} of {len(missed)} that `{best}` sent to an ordinary team. "
                  "Read these before trusting any average.", "",
                  "| Customer's question | Should be | Model said |", "| --- | --- | --- |"]
        for text, topic, answer in missed[:5]:
            text = " ".join(text.split()).replace("|", "/")
            lines.append(f"| {text} | {topic} | {answer} |")
    lines += ["", "## The models", ""] + [f"- `{name}`: {MODELS[name][0]}." for name in names]
    lines += ["", "Evidence for each model: " + "; ".join(
        f"`{name}`, {outcomes[name]['checks'][0].evidence}" for name in names) + ".", "",
        f"Questions: Banking77, by PolyAI, CC BY 4.0. See `{spec['data']}/README.md`.", ""]
    return "\n".join(lines)


def run(spec, out, questions=None):
    """Return {model: its checks and answers}. `questions` limits the test, for a quick look."""
    out = Path(out) / f"compare-{spec['name']}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    examples, test = load_data(spec["data"])
    if questions:
        test = test[::max(1, len(test) // questions)]      # the file is sorted by topic, so take an even spread
    topics = sorted({topic for _, topic in examples})
    names = [spec["current"], *spec["candidates"]]
    unknown = (set(names) - set(MODELS)) | (set(spec["urgent_topics"]) - set(topics))
    if unknown:
        raise ValueError(f"not a known model or topic: {', '.join(sorted(unknown))}")
    instruction = "Reply with the one topic that fits the question.\nTopics: " + ", ".join(topics) + "\nQuestion: "

    # The test key gets its own policy. With no fallbacks, one model can never answer for another.
    policy = yaml.safe_load((ROOT / "policies" / "public-summarizer.yaml").read_text())
    routes = {name: f"{name}/{name}" for name in names}
    policy |= {"app": "model-comparison", "mask": [], "approved_by": {}, "models": {
        "primary": routes[names[0]], "fallbacks": [routes[name] for name in names[1:]]}}
    policy_path = out / "test-key-policy.yaml"
    policy_path.write_text(yaml.safe_dump(policy, sort_keys=False))

    print(f"\n{spec['question']}\n  Teaching {len(names)} small models from {len(examples):,} labeled questions")
    providers = {name: ModelProvider(name, MODELS[name][1](examples)) for name in names}
    gateway = Gateway(out / "gateway", [policy_path], {KEY: {"app": "model-comparison", "limit_usd": 50}},
                      PROVIDER_KEY, providers, list(routes.values()), [])
    outcomes = {}
    try:
        gateway.start()
        for name in names:
            results = send(lambda item: ask(gateway.url, routes[name], instruction + item[0],
                                            spec["prices"][name]), test)
            measured, evidence = measure(results, [t for _, t in test], set(spec["urgent_topics"]),
                                         providers[name].calls[PROVIDER_KEY])
            checks = evaluate(spec["limits"], measured, evidence)
            outcomes[name] = {"checks": checks, "answers": [answer for answer, _, _ in results]}
            failed = [check.label for check in checks if not check.passed]
            print(f"  {name:<18} {'met every limit' if not failed else 'failed: ' + ', '.join(failed)}", flush=True)
    finally:
        gateway.stop()
        for provider in providers.values():
            provider.close()
    page = out / "report.md"
    page.write_text(render(spec, outcomes, test))
    print(f"\n  Read {page}")
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", default=SPEC, type=Path)
    parser.add_argument("--questions", type=int, help="use about this many questions, for a quick look")
    parser.add_argument("--out", default="out")
    args = parser.parse_args()
    run(yaml.safe_load(args.spec.read_text()), args.out, args.questions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
