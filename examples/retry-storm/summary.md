# Where each app stands

**0 of 1 apps have finished moving and are still CLEAR. 1 needs attention.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| public-summarizer | web-content | **Stopped at shadow** | 2 of 6 | [shadow](public-summarizer/3-shadow.md) |

## Needs attention

- **public-summarizer** (web-content): provider calls per request during an outage was 4; the policy allows at most 2.

## The rules differ by app

| App | Approved models | Allowed regions | Approved tools | Masked before sending | Spending limit | Recheck after |
| --- | --- | --- | --- | --- | ---: | ---: |
| public-summarizer | provider-b/model-small, provider-a/model-large | us, eu | none | email | $300 | 90 days |
