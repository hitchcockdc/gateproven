# GateProven

**Move AI apps onto a shared LLM gateway, and prove each step is safe before you take it.**

Several teams in your company call model providers directly. You want them on one shared gateway. Choosing a gateway is the easier part. The harder part is moving live apps without breaking them, leaking data or losing a way back.

GateProven gives each app a policy file and checks it at every stage of the move. Each stage ends in a short report with one answer: **CLEAR** or **NOT CLEAR**. An app that is not clear cannot start the next stage.

> **Status: early version.** It runs one sample app in a lab with fake providers. It is not ready to manage real traffic.

## Try it

You need Python 3.11 or later on Linux or macOS. No accounts or paid keys are needed. The first run downloads about 150 packages.

```sh
./run.sh
```

This starts a real LiteLLM gateway on your machine and moves the sample app through all six stages, usually in one to two minutes. Then try a run with a planted fault:

```sh
./run.sh --scenario slow-gateway      # the gateway adds a delay
./run.sh --scenario leaky-fallback    # the gateway may fall back to an unapproved provider
./run.sh --scenario unsafe-copies     # copied requests can write real records
```

Each of these is stopped at the shadow stage, before any user is moved. Reports are saved in `out/`.

**No time to run it?** Read a [run that was stopped](examples/leaky-fallback-shadow.md), a [run that passed](examples/healthy/3-shadow.md) and the [policy](policies/invoice-extractor.yaml) behind both.

## The six stages

| Stage | What happens | Clear when |
| --- | --- | --- |
| 1. Inventory | Record the app's owner, models and limits | The policy is complete and approved |
| 2. Baseline | Measure the direct path, then replay synthetic requests through the gateway | Both meet the policy |
| 3. Shadow | Copy requests to the gateway; users still get the direct answer | The gateway is close enough, and copies did nothing real |
| 4. Canary | Send about 10% of requests through the gateway | Limits still hold |
| 5. Cutover | Stop the gateway to rehearse the way back, then send everyone through it | The rehearsal worked and limits hold |
| 6. Retire | Revoke the old direct key | The provider rejects the old key and sees no direct calls |

The model stays the same throughout. Changing models is a separate decision, made after the move, so that a failure has one likely cause instead of two.

## Why you can trust the checks

- **They look for evidence outside the gateway.** Forbidden calls are counted in the provider's own log. Real actions are counted in the ledger itself.
- **A missing measurement fails.** So does a test that never reached its target.
- **Checks cannot be quietly removed.** A policy with a missing or misspelled check is refused.
- **Changing the policy starts the app again** from the first stage.

## Who it is for

**Mainly platform engineers** moving several teams onto a shared gateway. The reports are also written for the security, finance and delivery leads who approve each move.

You probably do not need this if you have one or two AI apps, one provider and no shared policy to enforce.

## What it does not do

- **It is not a gateway.** It works around an existing one, currently LiteLLM.
- **It does not judge model quality.** The lab's provider is a simple script. It shows that the checks work, not that a model is good.
- **It is not a compliance certificate.** CLEAR means the listed checks passed, and nothing more.
- **It does not check everything in the policy yet.** Data class, region, logging and monthly spending are recorded but not checked. Every report says so.
- **It trusts the approvals written in the policy file.** Protect that file with code review.
- **It switches back by hand.** Nothing rolls back automatically yet.
- **It does not test full load.** The lab sends a few requests at a time.

## What is in here

| Path | Purpose |
| --- | --- |
| `policies/` | One policy file per app |
| `gateproven/` | Policy rules, checks, stage order, reports and the traffic switch |
| `lab/` | The sample app, fake providers and gateway setup |
| `examples/` | Reports from real lab runs |
| `tests/` | `test_rules.py` takes a second; `test_lab.py` runs the gateway and takes a few minutes |

Run the tests after `./run.sh` has set things up:

```sh
.venv/bin/python -m pytest tests/test_rules.py
```

## Next

1. A second sample app with different rules
2. More drills: retry storms, spending limits and missed personal data
3. A short playbook for each stage, including when to stop
4. A second gateway, to show the approach is not tied to LiteLLM

## Safety note

LiteLLM is pinned to 1.115.0 and every package is checked against a recorded hash, because [two LiteLLM releases were compromised in March 2026](https://docs.litellm.ai/blog/security-update-march-2026). The lab uses only fake keys and does not pass your own keys to the gateway.

## Credit and license

This project was prompted by a social media post about designing a shared LLM gateway for fifteen teams. _Author and link to be added before publication._ The text, design and code here are original.

No license has been chosen yet.
