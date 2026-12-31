# Templates

Copy these into your own tickets or documents. Delete the lines you do not need, but keep the ones in bold.

- [Stage sign-off](#stage-sign-off)
- [Exception request](#exception-request)
- [Model approval](#model-approval)

## Stage sign-off

One for each stage, attached to the report.

```text
App:
Stage finished:
Report (link):
**Decision:** move on / fix and run again / leave the app where it is

**What was not checked, and who is confirming it:**
What could still go wrong that the report would not show:

**Who can switch back, and how long it took in practice:**
Who is watching after this change, and until when:

**Approved by (name and date):**
```

## Exception request

For an app that needs to skip the gateway or break one of its rules.

```text
App and owner:
**Which rule, and for how long:**
**End date** (an exception without one is refused):

Why the rule cannot be met:
What could go wrong, and who would be affected:
What we will do to reduce that risk:
How the app will meet the rule by the end date:

**Approved by (name and date):**
Reviewed again on:
```

To include exceptions in an evidence pack, save each one as a file in its own folder, and add `--exceptions` with that folder's name. An exception without an end date, or longer than 180 days, is refused:

```yaml
app: old-reporting-tool
rule: must use the gateway
reason: being replaced in the spring
risk: its spending is not tracked
approved_by: [security]
starts: 2027-01-04
ends: 2027-03-31
```

## Model approval

For adding a model to an app's approved list, as a main model or a backup.

```text
Model, version and provider:
App, and the work it will do:
Main model or backup:
Date the provider plans to retire it, if known:

**Data it will receive:**
**Regions where requests go, and where the provider stores data** (link to the written commitment):
Does the provider keep requests, or use them for training?

Comparison report (link):
**Limits agreed before the test (date):**
Mistakes we saw that matter most, and how we will catch them:
Cost for each 1,000 requests, and where the price came from:

**Approved by (name and date):**
Reviewed again on (or when the provider changes the model):
```
