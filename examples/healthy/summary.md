# Where each app stands

**2 of 2 apps have finished moving. 0 stopped by a failed check.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| invoice-extractor | finance-platform | Move complete | 6 of 6 | [retire](invoice-extractor/6-retire.md) |
| public-summarizer | web-content | Move complete | 6 of 6 | [retire](public-summarizer/6-retire.md) |

## The rules differ by app

| App | Approved models | Masked before sending | Spending limit |
| --- | --- | --- | ---: |
| invoice-extractor | provider-a/model-large, provider-a-second-region/model-large | email, phone | $1,200 |
| public-summarizer | provider-b/model-small, provider-a/model-large | email | $300 |
