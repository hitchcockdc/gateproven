# Hitchcock AI GateProven

[![Tests](https://github.com/hitchcockdc/hitchcock-ai-gateproven/actions/workflows/tests.yml/badge.svg)](https://github.com/hitchcockdc/hitchcock-ai-gateproven/actions/workflows/tests.yml)

**Move AI apps onto a shared LLM gateway, and prove each step is safe before you take it.**

Several teams in your company call model providers directly. You want them on one shared gateway. Choosing a gateway is the easier part. The harder part is moving live apps without breaking them, leaking data or losing a way back.

GateProven gives each app a policy file and checks it at every stage of the move. Each stage ends in a short report with one answer: **CLEAR** or **NOT CLEAR**. An app that is not clear cannot start the next stage.

> **Status: early version.** It runs three sample apps in a lab with fake providers, and it can turn your own logs and test results into decisions. It does not manage real traffic, and no one has used it in production yet.

## Start here

- **Deciding whether to adopt a gateway?** Read the [two-page brief for leaders](docs/for-leaders.md). It has no code. The [full reference](docs/leaders-reference.md) goes deeper.
- **Moving apps onto one?** Read on, run the lab, then use the [playbook](docs/playbook.md) for each stage. To try your own app, see [adding an app](docs/adding-an-app.md).
- **Choosing between models?** See [comparing models on real work](docs/comparing-models.md), with an example that uses real customer questions.
- **Just looking?** Compare a [run where every app finished](examples/healthy/summary.md) with a [run where every app was stopped](examples/leaky-fallback/summary.md).

## Try it

You need Python 3.11, 3.12 or 3.13 on Linux or macOS. On Windows, use WSL. No accounts or paid keys are needed. The first run downloads about 150 packages.

```sh
./run.sh
```

This starts a real LiteLLM gateway on your machine and moves three sample apps onto it. It usually takes three to four minutes. Reports are saved in `out/`, starting with `summary.md`.

The apps share the gateway but not the rules:

| | `invoice-extractor` | `public-summarizer` | `refund-agent` |
| --- | --- | --- | --- |
| Work | Reads internal invoices | Summarizes published articles | Asks a payment system to issue refunds |
| Approved providers | A, and A's second region | B, then A | A, and A's second region |
| Allowed regions | US | US and EU | US |
| Tools the model may use | None | None | `issue_refund` only |
| Masked before sending | Email addresses and phone numbers | Email addresses | Email addresses and phone numbers |
| Added delay allowed | 150 ms | 400 ms | 150 ms |
| CLEAR lasts for | 30 days | 90 days | 14 days |

The rules are in [`policies/`](policies/). A provider that one app may use can be forbidden to another.

### Break it on purpose

Each of these plants one fault in the gateway or the lab. Every app should be stopped at the shadow stage, before any user is moved.

| Command | Fault |
| --- | --- |
| `./run.sh --scenario slow-gateway` | One request in ten is held up |
| `./run.sh --scenario leaky-fallback` | Requests can fall back to an unapproved provider |
| `./run.sh --scenario wrong-region` | An approved model name also points to a region no app may use |
| `./run.sh --scenario swapped-model` | An approved model name also points to a model nobody approved |
| `./run.sh --scenario open-tools` | A hidden instruction can make the model use a forbidden tool |
| `./run.sh --scenario repeated-actions` | A repeated request takes its action twice |
| `./run.sh --scenario unsafe-copies` | Copied requests can take real actions |
| `./run.sh --scenario retry-storm` | Providers that are down are tried twice as often |
| `./run.sh --scenario no-spending-limit` | Spending limits are ignored |
| `./run.sh --scenario unmasked-data` | Personal details are sent as they are |

Add `--app invoice-extractor` to run one app.

### Try a second gateway

The checks are not tied to one product. This runs the same apps, policies and tests on [agentgateway](https://github.com/agentgateway/agentgateway), a Linux Foundation project:

```sh
./run.sh --gateway agentgateway
```

The first run downloads about 100 MB from its GitHub release and checks it against a recorded hash. It works with every fault above except `slow-gateway`. The [comparison of the two gateways](docs/comparing-gateways.md) shows what each one enforced here, and what needed extra code.

## The six stages

| Stage | What happens | Clear when |
| --- | --- | --- |
| 1. Inventory | Record the app's owner, models and limits | The policy is complete and approved |
| 2. Baseline | Measure the direct path, then replay synthetic requests through the gateway | Both meet the policy |
| 3. Shadow | Copy requests to the gateway and run the failure tests; users still get the direct answer | The gateway is close enough, and every failure test passes |
| 4. Canary | Send about 10% of requests through the gateway | Limits still hold |
| 5. Cutover | Cut the app off from the gateway to rehearse the way back, then send everyone through it | The rehearsal worked and limits hold |
| 6. Retire | Revoke the old direct key | The provider rejects the old key and sees no direct calls |

The model stays the same throughout. Changing models is a separate decision, made after the move, so that a failure has one likely cause instead of two.

## After the move

**A CLEAR does not last forever.** It expires, and it is withdrawn when the policy or the gateway changes. This moves every app, changes the gateway, and shows the recheck catching the new fault:

```sh
./run.sh recheck
```

**Models get switched off.** This finds the apps that depend on a model, shows what breaks if you do nothing, and tests a replacement against each app's own limits:

```sh
./run.sh retire-model
```

In the lab, two of the three apps stop completely, because their backup is the same model in another region. Read the [report](examples/retire-model/report.md).

## Compare models on real questions

After the move, the gateway makes it easier to try other models. This sends 3,080 real customer questions to each of three small models and reports which are worth a live trial:

```sh
./run.sh compare
```

It takes about four minutes and needs no keys. The models are real but small, and they are not language models. The [guide](docs/comparing-models.md) explains the result, gives three more examples and lists what to settle before testing with your own data. Read the [finished report](examples/compare-support-routing/report.md).

## Why you can trust the checks

- **They look for evidence outside the gateway.** Forbidden calls, regions and leaked details are counted in the providers' own logs. Real actions are counted where they happen.
- **A missing measurement fails.** So does a test that never reached its target.
- **Checks cannot be quietly removed.** A policy with a missing or misspelled check is refused.
- **Some limits cannot be loosened.** A policy that allows even one forbidden provider call, leaked detail or repeated action is refused.
- **An approval covers only the rules that were read.** Changing any rule cancels it.
- **The word CLEAR is never trusted.** Each stage works the previous result out again from its measurements. Editing the word, or deleting a failed check, does not help.
- **Changing the policy or the gateway starts the app again.** So does letting a CLEAR expire.
- **A test that crashes leaves no old CLEAR behind.**

We tried to trick an earlier version into a false CLEAR and found nine ways that worked. Each is now a test in [`tests/test_rules.py`](tests/test_rules.py). One limit remains: someone who can edit the measurements can still invent them. Keep reports and policies where changes are recorded and reviewed.

## Who it is for

**Engineers** who have to move several teams onto a shared gateway, and **leaders** who have to decide whether to adopt one and approve each move.

You probably do not need this if you have one or two AI apps, one provider and no shared policy to enforce.

## What it does not do

- **It is not a gateway.** It works around an existing one, LiteLLM by default, or agentgateway.
- **It does not judge commercial models.** The move is tested with scripted providers, and the comparison uses three small models. Neither says anything about a model you would buy.
- **It is not a compliance certificate.** CLEAR means the listed checks passed, and nothing more. The leaders' reference explains [what a CLEAR result does not tell you](docs/leaders-reference.md#what-a-clear-result-does-not-tell-you).
- **It does not check everything in the policy yet.** Data class, logging and what happens at the spending limit are recorded but not checked. Every report says so.
- **The region check has limits.** It shows which region each request arrived in, at the shadow stage. It cannot show where a provider then processes or stores the data.
- **Masking is not complete protection.** The lab masks ordinary email addresses and phone numbers. Details written in an unusual way still get through, and every shadow report shows how many.
- **Spending limits are basic.** The lab keeps a running total in memory. It does not reset each month, and it restarts with the gateway.
- **It cannot prove who approved a policy.** Anyone who can edit the file can type a name. Protect it with code review.
- **It switches back by hand.** Nothing rolls back automatically yet.
- **The tool check looks at names, not amounts.** It stops an agent from using a forbidden tool. It cannot tell that an approved refund is too large. The sample agent takes one step at a time, and streamed answers are refused.
- **It does not notice a model that changes behind the same name.** Only a recheck can show that.
- **It does not test full load.** The lab sends a few requests at a time.

## Related projects

[CutoverProof](https://github.com/karthik-men0n/CutoverProof) answers a neighboring question: can traffic move from Claude to open-weight models on Fireworks? It replays recorded requests and compares the answers with fixed rules. GateProven keeps the model the same and tests the gateway in between: who can call what, where requests go in an outage, and whether you can get back. If you plan to change both, move to the gateway first, then change the model.

The two share some ideas, such as shadow traffic and fingerprinted evidence. No code or text was taken from it.

## What is in here

| Path | Purpose |
| --- | --- |
| `docs/for-leaders.md` | Two-page brief: whether to adopt a gateway, and what to ask for |
| `docs/leaders-reference.md` | The same decisions in full, with what is at stake |
| `docs/comparing-models.md` | Choosing between models, with examples |
| `docs/comparing-gateways.md` | What LiteLLM and agentgateway each enforced in the lab |
| `docs/playbook.md` | What to do at each stage, when to stop and how to go back |
| `docs/adding-an-app.md` | Trying your own app in the lab, then using the checks on a real one |
| `docs/templates.md` | Blank forms for sign-off, exceptions and model approval |
| `comparisons/` | Settings for a model comparison |
| `policies/` | One policy file per app |
| `gateproven/` | Policy rules, checks, stage order, reports, evidence packs and the traffic switch |
| `lab/` | The three sample apps, fake providers and gateway setup |
| `examples/` | Reports from real lab runs, and the public test questions |
| `tests/` | Everything above, including following the written guide step by step |

To work with your own reports, see the commands in [adding an app](docs/adding-an-app.md#part-2-use-the-checks-on-a-real-app) or run `.venv/bin/python -m gateproven --help`.

`./run.sh test` runs every test. The gateway tests take about 15 minutes. For the quick ones:

```sh
./run.sh test tests/test_rules.py tests/test_pack.py tests/test_measure.py
```

## Next

1. Reading gateway and provider logs directly, without converting them first
2. Agents that take several steps

Found a way to get a wrong CLEAR? That is the most useful thing you can report. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Safety note

LiteLLM is pinned to 1.115.0 and every package is checked against a recorded hash, because [two LiteLLM releases were compromised in March 2026](https://docs.litellm.ai/blog/security-update-march-2026). The lab uses only fake keys and does not pass your own keys to the gateway. agentgateway is pinned to 1.9.0, and a download that does not match its recorded hash is refused.

## Credit and license

Copyright © 2026 Hitchcock AI.

This project was prompted by a social media comment about designing a shared LLM gateway for fifteen teams. We could not find the comment again to credit its author. If you wrote it, please open an issue and we will add your name. The text, design and code here are original.

The customer questions in `examples/data/banking77/` are from PolyAI, under [CC BY 4.0](examples/data/banking77/README.md).

Everything else is free to use, change and share, including at work:

- **Code** is under [Apache-2.0](LICENSE). That covers the policies, settings, tests and the code samples in the guides.
- **Guides and example reports** are under [CC BY 4.0](docs/LICENSE): this README, everything in `docs/` and the reports in `examples/`. Please credit Hitchcock AI GateProven and say what you changed.

LiteLLM and agentgateway are separate projects with their own licenses. They are downloaded when you run the lab and are not included here.
