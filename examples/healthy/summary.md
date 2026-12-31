# Where each app stands

**3 of 3 apps have finished moving and are still CLEAR. 0 need attention.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| invoice-extractor | finance-platform | Move complete | 6 of 6 | [retire](invoice-extractor/6-retire.md) |
| public-summarizer | web-content | Move complete | 6 of 6 | [retire](public-summarizer/6-retire.md) |
| refund-agent | customer-support | Move complete | 6 of 6 | [retire](refund-agent/6-retire.md) |

## The rules differ by app

| App | Approved models | Allowed regions | Approved tools | Masked before sending | Spending limit | Recheck after |
| --- | --- | --- | --- | --- | ---: | ---: |
| invoice-extractor | provider-a/model-large, provider-a-second-region/model-large | us | none | email, phone | $1,200 | 30 days |
| public-summarizer | provider-b/model-small, provider-a/model-large | us, eu | none | email | $300 | 90 days |
| refund-agent | provider-a/model-large, provider-a-second-region/model-large | us | issue_refund | email, phone | $800 | 14 days |
