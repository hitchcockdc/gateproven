# public-summarizer: canary

## CLEAR to move to cutover

All 4 checks passed.

**Effect on users:** A small share of requests used the gateway.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 878, gateway 122 | 122 | at least 50 | Pass |
| Added error rate | direct 12 of 878 failed, gateway 0 of 122 | -1.37 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 60 ms, gateway 130 ms | +69.85 ms | at most 400 ms | Pass |
| Valid output, successful gateway requests | 122 of 122 | 100% | at least 98% | Pass |

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, allowed regions, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `1c0815487eef`. Owner: web-content._
