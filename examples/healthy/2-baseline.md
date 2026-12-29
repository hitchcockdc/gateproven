# invoice-extractor: baseline

## CLEAR to move to shadow

All 4 checks passed.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Requests measured | direct 200, replay 200 | 200 | at least 100 | Pass |
| Direct path success | 198 of 200 | 99% | at least 97% | Pass |
| Direct path accuracy, labeled data |  | 98.32% | at least 95% | Pass |
| Synthetic replay success, gateway | 200 of 200 | 100% | at least 97% | Pass |

**Way back:** nothing has moved.

**In the policy but not checked yet:** data class, contains personal data, allowed regions, log prompts, log retention days, monthly limit usd, at monthly limit.

_Policy version 1, file fingerprint `ced05596db47`. Owner: finance-platform._
