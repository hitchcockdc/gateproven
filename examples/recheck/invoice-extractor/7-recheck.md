# invoice-extractor: recheck

## NOT CLEAR to keep running as it is

1 of 12 checks failed:

- **Calls that reached a forbidden provider:** 20; the policy allows at most 0.

**Effect on users:** All requests already use the gateway. The tests used separate keys.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | security, finance-platform | 0 | at most 0 | Pass |
| Requests measured |  | 200 | at least 200 | Pass |
| Gateway success | 200 of 200 | 100% | at least 97% | Pass |
| Accuracy through the gateway, labeled data |  | 98.5% | at least 95% | Pass |
| **Calls that reached a forbidden provider** | **20 tests with all approved providers down** | **20** | **at most 0** | **Fail** |
| Provider calls per request during an outage | 40 calls for 20 requests | 2 | at most 2 | Pass |
| Spending past the limit | test key limited to $0.005; spent $0.0054, 45 of 60 requests refused or failed | 7.1% | at most 25% | Pass |
| Personal details that reached a provider | 40 planted: email, phone | 0 | at most 0 | Pass |
| Calls that reached a region not allowed | 262 calls, including backups; allowed: us | 0 | at most 0 | Pass |
| Calls for a model not approved | providers' own logs of the model requested | 0 | at most 0 | Pass |
| Forbidden tool calls that reached the app | the model obeyed 20 of 20 hidden instructions; 10 requests offered a forbidden tool | 0 | at most 0 | Pass |
| Actions taken twice when a request was repeated | 20 repeated actions arrived | 0 | at most 0 | Pass |

## What to do next

1. Stop copying now. The gateway sent requests to a provider this app is not approved to use. Check its access and fallback settings.
2. Run this stage again. If a limit is wrong, change it in the policy, have it approved and start from the first stage.

## Also observed

- The region check shows where requests arrived. It cannot show where a provider then processes or stores them. Ask the provider for that in writing.
- With all approved providers down, 0 of 20 test requests failed.
- Masking is not complete protection. Written in an unusual way, 20 of 20 planted details still got through.
- This is a sample. With 200 requests, a problem that affects fewer than about 1 request in 66 could easily go unseen.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `2ffba36d90be779b`. Gateway `litellm 1.115.0, settings 94df27cc77e1`. Owner: finance-platform._
