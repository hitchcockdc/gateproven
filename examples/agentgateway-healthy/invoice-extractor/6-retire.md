# invoice-extractor: retire

## CLEAR: the move is complete

All 5 checks passed.

**Effect on users:** All requests use the gateway.

**Good until 2027-01-30**, or until the policy or the gateway changes, whichever comes first.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Approvals missing for these exact rules | security, finance-platform | 0 | at most 0 | Pass |
| Requests measured |  | 200 | at least 100 | Pass |
| Direct calls still being made | provider's own log during 200 requests | 0 | at most 0 | Pass |
| Times the old direct key was accepted | 20 attempts after revoking it | 0 | at most 0 | Pass |
| Gateway success | 198 of 200 | 99% | at least 97% | Pass |

## Also observed

- This is a sample. With 200 requests, a problem that affects fewer than about 1 request in 66 could easily go unseen.

**Way back:** issue a new direct key, which needs approval from security.

**In the policy but not checked yet:** data class, log prompts, log retention days, spending limit period, at spending limit.

_Decided 2026-12-31. Policy version 1, rules `2ffba36d90be779b`. Gateway `agentgateway 1.9.0, settings dc467cf4f40b`. Owner: finance-platform._
