# public-summarizer: canary

## CLEAR to move to cutover

All 5 checks passed.

**Effect on users:** A small share of requests used the gateway.

**Good until 2027-03-31**, or until the policy or the gateway changes, whichever comes first.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | web-content | 0 | at most 0 | Pass |
| Requests measured | direct 878, gateway 122 | 122 | at least 50 | Pass |
| Added error rate | direct 12 of 878 failed, gateway 0 of 122 | -1.37 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 65 ms, gateway 84 ms | +18.57 ms | at most 400 ms | Pass |
| Valid output, successful gateway requests | 122 of 122 | 100% | at least 98% | Pass |

## Also observed

- This is a sample. With 122 requests, a problem that affects fewer than about 1 request in 40 could easily go unseen.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `e6023aae0b44697a`. Gateway `agentgateway 1.9.0, settings dc467cf4f40b`. Owner: web-content._
