# invoice-extractor: inventory

## CLEAR to move to baseline

All 2 checks passed.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Policy file is complete | every required field is present | yes | yes | Pass |
| Named approvers have approved | read from the policy file | yes | yes | Pass |

**Way back:** nothing has moved.

**In the policy but not checked yet:** data class, contains personal data, allowed regions, log prompts, log retention days, monthly limit usd, at monthly limit.

_Policy version 1, file fingerprint `ced05596db47`. Owner: finance-platform._
