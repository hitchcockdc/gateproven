# Where each app stands

**0 of 1 apps have finished moving and are still CLEAR. 1 needs attention.**

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| App | Owner | Status | Stages passed | Latest report |
| --- | --- | --- | --- | --- |
| refund-agent | customer-support | **Stopped at shadow** | 2 of 6 | [shadow](refund-agent/3-shadow.md) |

## Needs attention

- **refund-agent** (customer-support): actions taken twice when a request was repeated was 20; the policy allows at most 0.

## The rules differ by app

| App | Approved models | Allowed regions | Approved tools | Masked before sending | Spending limit | Recheck after |
| --- | --- | --- | --- | --- | ---: | ---: |
| refund-agent | provider-a/model-large, provider-a-second-region/model-large | us | issue_refund | email, phone | $800 | 14 days |
