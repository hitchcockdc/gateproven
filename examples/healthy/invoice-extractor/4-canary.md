# invoice-extractor: canary

## CLEAR to move to cutover

All 4 checks passed.

**Effect on users:** A small share of requests used the gateway.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 899, gateway 101 | 101 | at least 50 | Pass |
| Added error rate | direct 8 of 899 failed, gateway 0 of 101 | -0.89 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 59 ms, gateway 100 ms | +41.11 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 101 of 101 | 100% | at least 98% | Pass |

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, allowed regions, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `1f41e5593192`. Owner: finance-platform._
