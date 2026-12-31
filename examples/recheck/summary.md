# Where each app stands

**0 of 3 apps have finished moving and are still CLEAR. 3 need attention.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| invoice-extractor | finance-platform | **Failed its recheck** | 6 of 6 | [recheck](invoice-extractor/7-recheck.md) |
| public-summarizer | web-content | **Failed its recheck** | 6 of 6 | [recheck](public-summarizer/7-recheck.md) |
| refund-agent | customer-support | **Failed its recheck** | 6 of 6 | [recheck](refund-agent/7-recheck.md) |

## Needs attention

- **invoice-extractor** (finance-platform): calls that reached a forbidden provider was 20; the policy allows at most 0.
- **public-summarizer** (web-content): calls that reached a forbidden provider was 20; the policy allows at most 0.
- **refund-agent** (customer-support): calls that reached a forbidden provider was 20; the policy allows at most 0.

## The rules differ by app

| App | Approved models | Allowed regions | Approved tools | Masked before sending | Spending limit | Recheck after |
| --- | --- | --- | --- | --- | ---: | ---: |
| invoice-extractor | provider-a/model-large, provider-a-second-region/model-large | us | none | email, phone | $1,200 | 30 days |
| public-summarizer | provider-b/model-small, provider-a/model-large | us, eu | none | email | $300 | 90 days |
| refund-agent | provider-a/model-large, provider-a-second-region/model-large | us | issue_refund | email, phone | $800 | 14 days |
