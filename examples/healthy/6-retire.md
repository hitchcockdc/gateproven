# invoice-extractor: retire

## CLEAR: the move is complete

All 4 checks passed.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured |  | 200 | at least 100 | Pass |
| Direct calls still being made | provider's own log during 200 requests | 0 | at most 0 | Pass |
| Times the old direct key was accepted | 20 attempts after revoking it | 0 | at most 0 | Pass |
| Gateway success | 200 of 200 | 100% | at least 97% | Pass |

**Way back:** issue a new direct key, which needs approval from security.

**In the policy but not checked yet:** data class, contains personal data, allowed regions, log prompts, log retention days, monthly limit usd, at monthly limit.

_Policy version 1, file fingerprint `ced05596db47`. Owner: finance-platform._
