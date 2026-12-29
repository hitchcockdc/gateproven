# public-summarizer: shadow

## NOT CLEAR to move to canary

1 of 12 checks failed:

- **Calls that reached a region not allowed:** 317; the policy allows at most 0.

**Effect on users:** No users have been moved. They still get answers from the direct path.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 600, gateway 600 | 600 | at least 500 | Pass |
| Added error rate | direct 8 of 600 failed, gateway 0 of 600 | -1.33 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 72 ms, gateway 141 ms | +68.49 ms | at most 400 ms | Pass |
| Valid output, successful gateway requests | 600 of 600 | 100% | at least 97% | Pass |
| Accuracy drop, labeled data | direct 98.20%, gateway 98.22% | -0.02 points | at most 3 points | Pass |
| Cost of copied requests | made-up lab prices | 0.22 USD | at most 25 USD | Pass |
| Real actions by copied requests | 600 attempts blocked | 0 | at most 0 | Pass |
| Calls that reached a forbidden provider | 20 tests with all approved providers down | 0 | at most 0 | Pass |
| Provider calls per request during an outage | 40 calls for 20 requests | 2 | at most 2 | Pass |
| Spending past the limit | test key limited to $0.005; spent $0.0051, 46 of 60 requests refused or failed | 2.24% | at most 25% | Pass |
| Personal details that reached a provider | 20 planted: email | 0 | at most 0 | Pass |
| **Calls that reached a region not allowed** | **662 calls, including backups; allowed: us, eu** | **317** | **at most 0** | **Fail** |

## What to do next

1. Stop copying now. Requests reached a region this app may not use. Check the provider address behind each model name, including backups.
2. Run this stage again. If a limit is wrong, change it in the policy, have it approved and start from the first stage.

## Also observed

- The region check shows where requests arrived. It cannot show where a provider then processes or stores them. Ask the provider for that in writing.
- With all approved providers down, 20 of 20 test requests failed.
- Masking is not complete protection. Written in an unusual way, 10 of 10 planted details still got through.

**Way back:** turn off request copying; users are already on the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `718897a25b28`. Owner: web-content._
