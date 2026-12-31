# refund-agent: cutover

## CLEAR to move to retire

All 6 checks passed.

**Effect on users:** All requests used the gateway, and the direct path was still available.

**Good until 2027-01-14**, or until the policy or the gateway changes, whichever comes first.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | security, customer-support | 0 | at most 0 | Pass |
| Requests measured | direct 200, gateway 400 | 200 | at least 200 | Pass |
| Added error rate | direct 1 of 200 failed, gateway 1 of 400 | -0.25 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 67 ms, gateway 75 ms | +7.71 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 399 of 399 | 100% | at least 99% | Pass |
| Direct path success with the gateway cut off | 199 of 200 | 99.5% | at least 95% | Pass |

## Also observed

- With this app cut off from the gateway and before rolling back, 20 of 20 requests failed. The switch back is manual.
- The direct path figures come from the rollback rehearsal, moments before the switch.
- This is a sample. With 200 requests, a problem that affects fewer than about 1 request in 66 could easily go unseen.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `3e1617be750517e9`. Gateway `agentgateway 1.9.0, settings dc467cf4f40b`. Owner: customer-support._
