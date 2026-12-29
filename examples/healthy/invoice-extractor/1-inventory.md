# invoice-extractor: inventory

## CLEAR to move to baseline

All 2 checks passed.

**Effect on users:** No users have been moved.

> Lab run with fake providers. It tests the checks, not a real model or a real saving.

| Check | Evidence | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Policy file is complete | every required field is present | yes | yes | Pass |
| Named approvers have approved | read from the policy file | yes | yes | Pass |

**Way back:** nothing has moved.

**In the policy but not checked yet:** data class, allowed regions, log prompts, log retention days, spending limit period, at spending limit.

_Policy version 1, file fingerprint `1f41e5593192`. Owner: finance-platform._
