# invoice-extractor: canary

## CLEAR to move to cutover

All 4 checks passed.

**Effect on users:** A small share of requests used the gateway.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 901, gateway 99 | 99 | at least 50 | Pass |
| Added error rate | direct 8 of 901 failed, gateway 0 of 99 | -0.89 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 72 ms, gateway 122 ms | +49.79 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 99 of 99 | 100% | at least 98% | Pass |

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `72a192ff7d73`. Owner: finance-platform._
