# Where each app stands

**0 of 2 apps have finished moving. 2 stopped by a failed check.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| invoice-extractor | finance-platform | **Stopped at shadow** | 2 of 6 | [shadow](invoice-extractor/3-shadow.md) |
| public-summarizer | web-content | **Stopped at shadow** | 2 of 6 | [shadow](public-summarizer/3-shadow.md) |

## Needs attention

- **invoice-extractor** (finance-platform): added 95th percentile latency was +607.73 ms; the policy allows at most 150 ms.
- **public-summarizer** (web-content): added 95th percentile latency was +608.63 ms; the policy allows at most 400 ms.

## The rules differ by app

| App | Approved models | Allowed regions | Masked before sending | Spending limit |
| --- | --- | --- | --- | ---: |
| invoice-extractor | provider-a/model-large, provider-a-second-region/model-large | us | email, phone | $1,200 |
| public-summarizer | provider-b/model-small, provider-a/model-large | us, eu | email | $300 |
