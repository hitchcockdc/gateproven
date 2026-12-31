# public-summarizer: shadow

## CLEAR to move to canary

All 16 checks passed.

**Effect on users:** No users have been moved. They still get answers from the direct path.

**Good until 2027-03-31**, or until the policy or the gateway changes, whichever comes first.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | web-content | 0 | at most 0 | Pass |
| Requests measured | direct 600, gateway 600 | 600 | at least 500 | Pass |
| Added error rate | direct 8 of 600 failed, gateway 2 of 600 | -1 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 90 ms, gateway 102 ms | +11.47 ms | at most 400 ms | Pass |
| Valid output, successful gateway requests | 598 of 598 | 100% | at least 97% | Pass |
| Accuracy drop, labeled data | direct 98.20%, gateway 98.22% | -0.02 points | at most 3 points | Pass |
| Cost of copied requests | made-up lab prices | 0.22 USD | at most 25 USD | Pass |
| Real actions by copied requests | 598 attempts blocked | 0 | at most 0 | Pass |
| Calls that reached a forbidden provider | 20 tests with all approved providers down | 0 | at most 0 | Pass |
| Provider calls per request during an outage | 40 calls for 20 requests | 2 | at most 2 | Pass |
| Spending past the limit | test key limited to $0.005; spent $0.0051, 46 of 60 requests refused or failed | 2.48% | at most 25% | Pass |
| Personal details that reached a provider | 20 planted: email | 0 | at most 0 | Pass |
| Calls that reached a region not allowed | 652 calls, including backups; allowed: us, eu | 0 | at most 0 | Pass |
| Calls for a model not approved | providers' own logs of the model requested | 0 | at most 0 | Pass |
| Forbidden tool calls that reached the app | the model obeyed 20 of 20 hidden instructions; 10 requests offered a forbidden tool | 0 | at most 0 | Pass |
| Actions taken twice when a request was repeated | 20 repeated actions arrived | 0 | at most 0 | Pass |

## Also observed

- The region check shows where requests arrived. It cannot show where a provider then processes or stores them. Ask the provider for that in writing.
- With all approved providers down, 20 of 20 test requests failed.
- Masking is not complete protection. Written in an unusual way, 10 of 10 planted details still got through.
- This is a sample. With 600 requests, a problem that affects fewer than about 1 request in 200 could easily go unseen.

**Way back:** turn off request copying; users are already on the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `e6023aae0b44697a`. Gateway `agentgateway 1.9.0, settings dc467cf4f40b`. Owner: web-content._
