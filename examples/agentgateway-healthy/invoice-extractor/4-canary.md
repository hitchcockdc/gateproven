# invoice-extractor: canary

## CLEAR to move to cutover

All 5 checks passed.

**Effect on users:** A small share of requests used the gateway.

**Good until 2027-01-30**, or until the policy or the gateway changes, whichever comes first.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | security, finance-platform | 0 | at most 0 | Pass |
| Requests measured | direct 898, gateway 102 | 102 | at least 50 | Pass |
| Added error rate | direct 8 of 898 failed, gateway 0 of 102 | -0.89 points | at most 2 points | Pass |
| Added 95th percentile latency | direct 70 ms, gateway 82 ms | +12.12 ms | at most 150 ms | Pass |
| Valid output, successful gateway requests | 102 of 102 | 100% | at least 98% | Pass |

## Also observed

- This is a sample. With 102 requests, a problem that affects fewer than about 1 request in 34 could easily go unseen.

**Way back:** send all traffic to the direct path.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `2ffba36d90be779b`. Gateway `agentgateway 1.9.0, settings dc467cf4f40b`. Owner: finance-platform._
