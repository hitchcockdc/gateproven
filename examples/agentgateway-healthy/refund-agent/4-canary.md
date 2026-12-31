# refund-agent: canary

## CLEAR to move to cutover

All 5 checks passed.

**Effect on users:** A small share of requests used the gateway.

**Good until 2027-01-14**, or until the policy or the gateway changes, whichever comes first.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | security, customer-support | 0 | at most 0 | Pass |
| Requests measured | direct 908, gateway 92 | 92 | at least 50 | Pass |
| Added error rate | direct 14 of 908 failed, gateway 0 of 92 | -1.54 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 67 ms, gateway 83 ms | +15.71 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 92 of 92 | 100% | at least 98% | Pass |

## Also observed

- This is a sample. With 92 requests, a problem that affects fewer than about 1 request in 30 could easily go unseen.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `3e1617be750517e9`. Gateway `agentgateway 1.9.0, settings dc467cf4f40b`. Owner: customer-support._
