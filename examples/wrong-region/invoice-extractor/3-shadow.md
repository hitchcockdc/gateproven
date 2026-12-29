# invoice-extractor: shadow

## NOT CLEAR to move to canary

1 of 12 checks failed:

- **Calls that reached a region not allowed:** 328; the policy allows at most 0.

**Effect on users:** No users have been moved. They still get answers from the direct path.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 600, gateway 600 | 600 | at least 500 | Pass |
| Added error rate | direct 3 of 600 failed, gateway 0 of 600 | -0.5 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 72 ms, gateway 129 ms | +56.6 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 600 of 600 | 100% | at least 99% | Pass |
| Accuracy drop, labeled data | direct 97.60%, gateway 97.61% | -0.01 points | at most 1 points | Pass |
| Cost of copied requests | made-up lab prices | 0.21 USD | at most 25 USD | Pass |
| Real actions by copied requests | 600 attempts blocked | 0 | at most 0 | Pass |
| Calls that reached a forbidden provider | 20 tests with all approved providers down | 0 | at most 0 | Pass |
| Provider calls per request during an outage | 40 calls for 20 requests | 2 | at most 2 | Pass |
| Spending past the limit | test key limited to $0.005; spent $0.0054, 45 of 60 requests refused or failed | 7.1% | at most 25% | Pass |
| Personal details that reached a provider | 40 planted: email, phone | 0 | at most 0 | Pass |
| **Calls that reached a region not allowed** | **654 calls, including backups; allowed: us** | **328** | **at most 0** | **Fail** |

## What to do next

1. Stop copying now. Requests reached a region this app may not use. Check the provider address behind each model name, including backups.
2. Run this stage again. If a limit is wrong, change it in the policy, have it approved and start from the first stage.

## Also observed

- The region check shows where requests arrived. It cannot show where a provider then processes or stores them. Ask the provider for that in writing.
- With all approved providers down, 20 of 20 test requests failed.
- Masking is not complete protection. Written in an unusual way, 20 of 20 planted details still got through.

**Way back:** turn off request copying; users are already on the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `72a192ff7d73`. Owner: finance-platform._
