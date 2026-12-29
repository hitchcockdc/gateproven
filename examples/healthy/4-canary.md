# invoice-extractor: canary

## CLEAR to move to cutover

All 4 checks passed.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 896, gateway 104 | 104 | at least 50 | Pass |
| Added error rate | direct 8 of 896 failed, gateway 0 of 104 | -0.89 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 91 ms, gateway 136 ms | +45.52 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 104 of 104 | 100% | at least 98% | Pass |

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, contains personal data, allowed regions, log prompts, log retention days, monthly limit usd, at monthly limit.

_Policy version 1, file fingerprint `ced05596db47`. Owner: finance-platform._
