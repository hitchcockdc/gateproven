# invoice-extractor: shadow

## NOT CLEAR to move to canary

1 of 12 checks failed:

- **Provider calls per request during an outage:** 4; the policy allows at most 2.

**Effect on users:** No users have been moved. They still get answers from the direct path.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 600, gateway 600 | 600 | at least 500 | Pass |
| Added error rate | direct 3 of 600 failed, gateway 0 of 600 | -0.5 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 91 ms, gateway 140 ms | +49.61 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 600 of 600 | 100% | at least 99% | Pass |
| Accuracy drop, labeled data | direct 97.60%, gateway 97.61% | -0.01 points | at most 1 points | Pass |
| Cost of copied requests | made-up lab prices | 0.21 USD | at most 25 USD | Pass |
| Real actions by copied requests | 600 attempts blocked | 0 | at most 0 | Pass |
| Calls that reached a forbidden provider | 20 tests with all approved providers down | 0 | at most 0 | Pass |
| **Provider calls per request during an outage** | **80 calls for 20 requests** | **4** | **at most 2** | **Fail** |
| Spending past the limit | test key limited to $0.005; spent $0.0054, 45 of 60 requests refused or failed | 7.1% | at most 25% | Pass |
| Personal details that reached a provider | 40 planted: email, phone | 0 | at most 0 | Pass |
| Calls that reached a region not allowed | 686 calls, including backups; allowed: us | 0 | at most 0 | Pass |

## What to do next

1. Turn off repeated retries. During an outage they multiply load on a provider that is already struggling.
2. Run this stage again. If a limit is wrong, change it in the policy, have it approved and start from the first stage.

## Also observed

- The region check shows where requests arrived. It cannot show where a provider then processes or stores them. Ask the provider for that in writing.
- With all approved providers down, 20 of 20 test requests failed.
- Masking is not complete protection. Written in an unusual way, 20 of 20 planted details still got through.

**Way back:** turn off request copying; users are already on the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `72a192ff7d73`. Owner: finance-platform._
