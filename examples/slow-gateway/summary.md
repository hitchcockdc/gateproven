# Where each app stands

**0 of 1 apps have finished moving and are still CLEAR. 1 needs attention.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| invoice-extractor | finance-platform | **Stopped at shadow** | 2 of 6 | [shadow](invoice-extractor/3-shadow.md) |

## Needs attention

- **invoice-extractor** (finance-platform): added 95th percentile latency was +601.16 ms; the policy allows at most 150 ms.

## The rules differ by app

| App | Approved models | Allowed regions | Approved tools | Masked before sending | Spending limit | Recheck after |
| --- | --- | --- | --- | --- | ---: | ---: |
| invoice-extractor | provider-a/model-large, provider-a-second-region/model-large | us | none | email, phone | $1,200 | 30 days |
