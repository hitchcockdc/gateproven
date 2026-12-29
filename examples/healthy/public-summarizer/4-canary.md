# public-summarizer: canary

## CLEAR to move to cutover

All 4 checks passed.

**Effect on users:** A small share of requests used the gateway.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 880, gateway 120 | 120 | at least 50 | Pass |
| Added error rate | direct 12 of 880 failed, gateway 0 of 120 | -1.36 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 68 ms, gateway 125 ms | +57.27 ms | at most 400 ms | Pass |
| Valid output, successful gateway requests | 120 of 120 | 100% | at least 98% | Pass |

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `718897a25b28`. Owner: web-content._
