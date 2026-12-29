# invoice-extractor: cutover

## CLEAR to move to retire

All 5 checks passed.

**Effect on users:** All requests used the gateway, and the direct path was still available.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 200, gateway 400 | 200 | at least 200 | Pass |
| Added error rate | direct 1 of 200 failed, gateway 0 of 400 | -0.5 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 74 ms, gateway 115 ms | +41.71 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 400 of 400 | 100% | at least 99% | Pass |
| Direct path success with the gateway cut off | 199 of 200 | 99.5% | at least 95% | Pass |

## Also observed

- With this app cut off from the gateway and before rolling back, 20 of 20 requests failed. The switch back is manual.
- The direct path figures come from the rollback rehearsal, moments before the switch.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, allowed regions, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `1f41e5593192`. Owner: finance-platform._
