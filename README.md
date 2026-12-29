# GateProven

**Move AI apps onto a shared LLM gateway, and prove each step is safe before you take it.**

Several teams in your company call model providers directly. You want them on one shared gateway. Choosing a gateway is the easier part. The harder part is moving live apps without breaking them, leaking data or losing a way back.

GateProven gives each app a policy file and checks it at every stage of the move. Each stage ends in a short report with one answer: **CLEAR** or **NOT CLEAR**. An app that is not clear cannot start the next stage.

> **Status: early version.** It runs two sample apps in a lab with fake providers. It is not ready to manage real traffic.

## Start here

- **Deciding whether to adopt a gateway?** Read the [two-page brief for leaders](docs/for-leaders.md). It has no code. The [full reference](docs/leaders-reference.md) goes deeper.
- **Moving apps onto one?** Read on, run the lab, then use the [playbook](docs/playbook.md) for each stage. To try your own app, see [adding an app](docs/adding-an-app.md).
- **Choosing between models?** See [comparing models on real work](docs/comparing-models.md), with an example that uses real customer questions.
- **Just looking?** Compare a [run where both apps finished](examples/healthy/summary.md) with a [run where both were stopped](examples/leaky-fallback/summary.md).

## Try it

You need Python 3.11 or later on Linux or macOS. No accounts or paid keys are needed. The first run downloads about 150 packages.

```sh
./run.sh
```

This starts a real LiteLLM gateway on your machine and moves both sample apps onto it. It usually takes two to three minutes. Reports are saved in `out/`, starting with `summary.md`.

The two apps share the gateway but not the rules:

| | `invoice-extractor` | `public-summarizer` |
| --- | --- | --- |
| Work | Reads internal invoices | Summarizes published articles |
| Approved providers | A, and A's second region | B, then A |
| Allowed regions | US | US and EU |
| Masked before sending | Email addresses and phone numbers | Email addresses |
| Added delay allowed | 150 ms | 400 ms |
| Spending limit | $1,200 | $300 |

The rules are in [`policies/`](policies/). A provider that one app may use is forbidden to the other.

### Break it on purpose

Each of these plants one fault in the gateway or the lab. Both apps should be stopped at the shadow stage, before any user is moved.

| Command | Fault |
| --- | --- |
| `./run.sh --scenario slow-gateway` | One request in ten is held up |
| `./run.sh --scenario leaky-fallback` | Requests can fall back to an unapproved provider |
| `./run.sh --scenario wrong-region` | An approved model name also points to a region no app may use |
| `./run.sh --scenario unsafe-copies` | Copied requests can take real actions |
| `./run.sh --scenario retry-storm` | Providers that are down are tried twice as often |
| `./run.sh --scenario no-spending-limit` | Spending limits are ignored |
| `./run.sh --scenario unmasked-data` | Personal details are sent as they are |

Add `--app invoice-extractor` to run one app.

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
- **Changing the policy starts the app again** from the first stage.

## Who it is for

**Engineers** who have to move several teams onto a shared gateway, and **leaders** who have to decide whether to adopt one and approve each move.

You probably do not need this if you have one or two AI apps, one provider and no shared policy to enforce.

## What it does not do

- **It is not a gateway.** It works around an existing one, currently LiteLLM.
- **It does not judge commercial models.** The move is tested with scripted providers, and the comparison uses three small models. Neither says anything about a model you would buy.
- **It is not a compliance certificate.** CLEAR means the listed checks passed, and nothing more. The leaders' reference explains [what a CLEAR result does not tell you](docs/leaders-reference.md#what-a-clear-result-does-not-tell-you).
- **It does not check everything in the policy yet.** Data class, logging and what happens at the spending limit are recorded but not checked. Every report says so.
- **The region check has limits.** It shows which region each request arrived in, at the shadow stage. It cannot show where a provider then processes or stores the data.
- **Masking is not complete protection.** The lab masks ordinary email addresses and phone numbers. Details written in an unusual way still get through, and every shadow report shows how many.
- **Spending limits are basic.** The lab keeps a running total in memory. It does not reset each month, and it restarts with the gateway.
- **It trusts the approvals written in the policy file.** Protect that file with code review.
- **It switches back by hand.** Nothing rolls back automatically yet.
- **It does not test full load.** The lab sends a few requests at a time.

## What is in here

| Path | Purpose |
| --- | --- |
| `docs/for-leaders.md` | Two-page brief: whether to adopt a gateway, and what to ask for |
| `docs/leaders-reference.md` | The same decisions in full, with what is at stake |
| `docs/comparing-models.md` | Choosing between models, with examples |
| `docs/playbook.md` | What to do at each stage, when to stop and how to go back |
| `docs/adding-an-app.md` | Trying your own app in the lab, then using the checks on a real one |
| `docs/templates.md` | Blank forms for sign-off, exceptions and model approval |
| `comparisons/` | Settings for a model comparison |
| `policies/` | One policy file per app |
| `gateproven/` | Policy rules, checks, stage order, reports and the traffic switch |
| `lab/` | The two sample apps, fake providers and gateway setup |
| `examples/` | Reports from real lab runs, and the public test questions |
| `tests/` | `test_rules.py` takes a second, `test_compare.py` under a minute, `test_guides.py` about two minutes, and `test_lab.py` several |

Run the tests after `./run.sh` has set things up:

```sh
.venv/bin/python -m pytest tests/test_rules.py
```

## Next

1. Try it with people outside the project, both engineers and leaders
2. A second gateway, to show the approach is not tied to LiteLLM

## Safety note

LiteLLM is pinned to 1.115.0 and every package is checked against a recorded hash, because [two LiteLLM releases were compromised in March 2026](https://docs.litellm.ai/blog/security-update-march-2026). The lab uses only fake keys and does not pass your own keys to the gateway.

## Credit and license

This project was prompted by a social media comment about designing a shared LLM gateway for fifteen teams. We could not find the comment again to credit its author. If you wrote it, please open an issue and we will add your name. The text, design and code here are original.

The customer questions in `examples/data/banking77/` are from PolyAI, under [CC BY 4.0](examples/data/banking77/README.md).

No license has been chosen yet for the rest.
