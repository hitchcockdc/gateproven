# public-summarizer: cutover

## CLEAR to move to retire

All 5 checks passed.

**Effect on users:** All requests used the gateway, and the direct path was still available.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 200, gateway 400 | 200 | at least 200 | Pass |
| Added error rate | direct 3 of 200 failed, gateway 0 of 400 | -1.5 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 65 ms, gateway 131 ms | +65.44 ms | at most 400 ms | Pass |
| Valid output, successful gateway requests | 400 of 400 | 100% | at least 97% | Pass |
| Direct path success with the gateway cut off | 197 of 200 | 98.5% | at least 95% | Pass |

## Also observed

- With this app cut off from the gateway and before rolling back, 20 of 20 requests failed. The switch back is manual.
- The direct path figures come from the rollback rehearsal, moments before the switch.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `718897a25b28`. Owner: web-content._
