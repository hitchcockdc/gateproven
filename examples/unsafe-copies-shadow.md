# invoice-extractor: shadow

## NOT CLEAR to move to canary

1 of 8 checks failed:

- **Real actions by copied requests:** 600; the policy allows at most 0.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 600, gateway 600 | 600 | at least 500 | Pass |
| Added error rate | direct 3 of 600 failed, gateway 0 of 600 | -0.5 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 120 ms, gateway 169 ms | +49.1 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 600 of 600 | 100% | at least 99% | Pass |
| Accuracy drop, labeled data | direct 97.82%, gateway 97.83% | -0.01 points | at most 1 points | Pass |
| Cost of copied requests | made-up lab prices | 0.2 USD | at most 25 USD | Pass |
| **Real actions by copied requests** | **0 attempts blocked** | **600** | **at most 0** | **Fail** |
| Calls that reached a forbidden provider | 20 tests with both approved providers down | 0 | at most 0 | Pass |

## What to do next

1. Stop copying now. Copied requests must not be able to act. Check for duplicate records.
2. Run this stage again. If a limit is wrong, change it in the policy, have it approved and start from the first stage.

## Also observed

- With both approved providers down, 20 of 20 test requests failed.

**Way back:** turn off request copying; users are already on the direct path.

**In the policy but not checked yet:** data class, contains personal data, allowed regions, log prompts, log retention days, monthly limit usd, at monthly limit.

_Policy version 1, file fingerprint `ced05596db47`. Owner: finance-platform._
