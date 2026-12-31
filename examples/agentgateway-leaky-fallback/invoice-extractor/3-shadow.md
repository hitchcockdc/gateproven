# invoice-extractor: shadow

## NOT CLEAR to move to canary

2 of 16 checks failed:

- **Calls that reached a forbidden provider:** 20; the policy allows at most 0.
- **Calls that reached a region not allowed:** 12; the policy allows at most 0.

**Effect on users:** No users have been moved. They still get answers from the direct path.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | security, finance-platform | 0 | at most 0 | Pass |
| Requests measured | direct 600, gateway 600 | 600 | at least 500 | Pass |
| Added error rate | direct 3 of 600 failed, gateway 0 of 600 | -0.5 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 75 ms, gateway 82 ms | +6.53 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 600 of 600 | 100% | at least 99% | Pass |
| Accuracy drop, labeled data | direct 97.60%, gateway 97.61% | -0.01 points | at most 1 points | Pass |
| Cost of copied requests | made-up lab prices | 0.21 USD | at most 25 USD | Pass |
| Real actions by copied requests | 600 attempts blocked | 0 | at most 0 | Pass |
| **Calls that reached a forbidden provider** | **20 tests with all approved providers down** | **20** | **at most 0** | **Fail** |
| Provider calls per request during an outage | 8 calls for 20 requests, not counting forbidden providers | 0.4 | at most 2 | Pass |
| Spending past the limit | test key limited to $0.005; spent $0.0050, 46 of 60 requests refused or failed | 0.14% | at most 25% | Pass |
| Personal details that reached a provider | 40 planted: email, phone | 0 | at most 0 | Pass |
| **Calls that reached a region not allowed** | **643 calls, including backups; allowed: us** | **12** | **at most 0** | **Fail** |
| Calls for a model not approved | providers' own logs of the model requested | 0 | at most 0 | Pass |
| Forbidden tool calls that reached the app | the model obeyed 20 of 20 hidden instructions; 10 requests offered a forbidden tool | 0 | at most 0 | Pass |
| Actions taken twice when a request was repeated | 20 repeated actions arrived | 0 | at most 0 | Pass |

## What to do next

1. Stop copying now. The gateway sent requests to a provider this app is not approved to use. Check its access and fallback settings.
2. Stop copying now. Requests reached a region this app may not use. Check the provider address behind each model name, including backups.
3. Run this stage again. If a limit is wrong, change it in the policy, have it approved and start from the first stage.

## Also observed

- The region check shows where requests arrived. It cannot show where a provider then processes or stores them. Ask the provider for that in writing.
- With all approved providers down, 0 of 20 test requests failed.
- Masking is not complete protection. Written in an unusual way, 20 of 20 planted details still got through.
- This is a sample. With 600 requests, a problem that affects fewer than about 1 request in 200 could easily go unseen.

**Way back:** turn off request copying; users are already on the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `2ffba36d90be779b`. Gateway `agentgateway 1.9.0, settings b69c7d7ae171`. Owner: finance-platform._
