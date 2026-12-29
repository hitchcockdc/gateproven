# invoice-extractor: cutover

## CLEAR to move to retire

All 5 checks passed.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 200, gateway 400 | 200 | at least 200 | Pass |
| Added error rate | direct 0 of 200 failed, gateway 0 of 400 | 0 points | at most 0.5 points | Pass |
| Added 95th percentile latency | direct 96 ms, gateway 162 ms | +66.07 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 400 of 400 | 100% | at least 99% | Pass |
| Direct path success with the gateway stopped | 200 of 200 | 100% | at least 95% | Pass |

## Also observed

- With the gateway stopped and before rolling back, 20 of 20 requests failed. The switch back is manual.
- The direct path figures come from the rollback rehearsal, moments before the switch.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, contains personal data, allowed regions, log prompts, log retention days, monthly limit usd, at monthly limit.

_Policy version 1, file fingerprint `ced05596db47`. Owner: finance-platform._
