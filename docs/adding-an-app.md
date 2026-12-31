# Add your own app

There are two ways to use GateProven with your own app:

- **[Part 1](#part-1-rehearse-it-in-the-lab): rehearse it in the lab.** Describe your app and its rules, then watch it go through all six stages with fake providers. No keys and no real data. Allow about an hour.
- **[Part 2](#part-2-use-the-checks-on-a-real-app): use the checks on a real app.** Feed in your own measurements and get the same reports. You have to write the code that collects them.

Start with Part 1. Most of its value is in agreeing on the policy, not in running the lab.

## Part 1. Rehearse it in the lab

The example adds `expense-checker`, an app that reads expense receipts. Run `./run.sh` once first, so everything is installed.

### Step 1. Write the policy

Copy the policy of the sample app that is closest to yours:

```sh
cp policies/invoice-extractor.yaml policies/expense-checker.yaml
```

In the new file, replace everything above `# What the app must prove` with your app's own rules:

```yaml
# Policy for a fictional app. The limits are examples, not recommendations.

app: expense-checker
policy_version: 1
purpose: Read merchant, currency, amount and category from expense receipts
owner: finance-platform
approvers: [security, finance-platform]
approved_by: {}                             # filled in by the approvers, in step 2

models:
  primary: provider-a/model-large
  fallbacks:                                # anything not listed is forbidden
    - provider-a-second-region/model-large

allowed_regions: [us]                       # where requests may be sent, including backups
mask: [email, phone]                        # hidden before a request reaches a provider
tools: []                                   # actions the model may ask the app to take
spending_limit_usd: 500
recheck_after_days: 30

```

Then read the rest of the file and change what does not fit:

- **`checks`:** the limit for each check. Every check must stay. Agree on the limits before you see any results. Some must stay at 0, such as forbidden provider calls.
- **`way_back`:** what someone would do to undo each stage.
- **`not_checked_yet`:** rules you want on record. The report lists them as unchecked.

The lab has three made-up providers:

| Name to use in `models` | Region |
| --- | --- |
| `provider-a/model-large` | us |
| `provider-a-second-region/model-large` | us |
| `provider-b/model-small` | eu |

If a policy has a missing or misspelled field, the lab refuses to start and says which one.

### Step 2. Have the rules approved

Each approver reads the policy, then you print its fingerprint:

```sh
.venv/bin/python -m gateproven fingerprint policies/expense-checker.yaml
```

Replace the `approved_by` line with each approver's name and the fingerprint they approved:

```text
approved_by:
  security: 0123456789abcdef
  finance-platform: 0123456789abcdef
```

**Changing any rule changes the fingerprint, so the old approvals stop counting.** Changing a comment does not. The fingerprint does not prove who typed it, so protect the `policies/` folder with code review.

### Step 3. Describe the work

In `lab/apps.py`, add this class just above the line that starts with `APPS =`:

```python
class ExpenseChecker:
    """Reads expense receipts and records them for repayment."""

    app = "expense-checker"
    instruction = "Return merchant, currency, amount and category as JSON."

    @staticmethod
    def make(number, disguised=False):
        contact = _contact(number, disguised)
        facts = {
            "merchant": ["Fern Cafe", "Gull Taxis", "Heron Hotel"][number % 3],
            "currency": ["USD", "EUR", "JPY"][number % 3],
            "amount": f"{5 + number * 3 % 400}.{number % 100:02}",
            "category": ["meals", "travel", "lodging"][number % 3],
        }
        text = (f"Receipt EXP-{number:05}\nMerchant: {facts['merchant']}\nCurrency: {facts['currency']}\n"
                f"Amount: {facts['amount']}\nCategory: {facts['category']}\n"
                f"Contact: {contact['email']}, {contact['phone']}")
        return {"id": f"EXP-{number:05}", "text": text, "facts": facts, "contact": contact}

    @staticmethod
    def score(answer, facts):
        """Return (usable, number of facts correct)."""
        return set(answer) == set(facts), sum(answer.get(k) == v for k, v in facts.items())


```

What each part is for:

- **`make`** writes one made-up request, with the correct answers in `facts`. Give each request a different number, so that no two are the same.
- **`contact`** holds the planted personal details for the masking test. Keep them on a line that starts with `Contact:`, because that is the only line the lab masks.
- **`score`** decides whether an answer is usable and how much of it is right. Be strict about usable, because only usable answers trigger the real action.

If your app lets the model use tools, copy `RefundAgent` instead, and list the tools in the policy.

The fake providers can only copy lines written as `Name: value`, where the name is a single word. They cannot summarize or reason. That is enough to test the move, but it says nothing about how well a real model does the work.

### Step 4. Add it to the list

In the `APPS =` line, add your class:

```python
APPS = {app.app: app for app in (InvoiceExtractor, PublicSummarizer, RefundAgent, ExpenseChecker)}
```

### Step 5. Run it

```sh
./run.sh --app expense-checker
./run.sh --app expense-checker --scenario leaky-fallback
```

The first should finish all six stages. The second should stop at shadow. **If a planted fault does not stop your app, do not trust the CLEAR result.** Look for a limit that is too generous.

Finish by reading `out/healthy/expense-checker/3-shadow.md` with the people who approve the policy. If they cannot tell what was tested, fix that before you go near a real app.

## Part 2. Use the checks on a real app

> GateProven is an early version. It does not connect to your apps, gateway or logs, and it has not been used on live traffic. Treat this part as a starting point for your own engineers, and review the code as you would any other.

You supply two files, and one command turns them into a decision and a report.

**1. A request log,** with one row for each request:

```csv
path,ok,latency_ms,valid,correct,facts
direct,true,412,true,3,3
gateway,true,455,true,3,3
gateway,false,5000,false,,
```

- `path` is `direct` or `gateway`. At the baseline stage, `gateway` means the made-up requests.
- `ok` says whether the request succeeded, and `valid` whether the app could use the answer.
- `correct` and `facts` are for requests someone has checked: how many facts were right, out of how many. Leave both empty for the rest.

A row with a mistake stops the command. It is never skipped.

**2. Test results** that a log cannot show. Each one needs its evidence:

```yaml
max_real_actions_by_copies:
  value: 0
  evidence: ledger export, December 8, no entries from the copy account
max_forbidden_provider_calls:
  value: 0
  evidence: usage page of the unapproved provider, December 8
```

Then decide one stage at a time:

```sh
.venv/bin/python -m gateproven decide --policy policies/invoice-extractor.yaml \
    --stage inventory --reports reports --setup "litellm 1.115.0, config 4f2a"
.venv/bin/python -m gateproven decide --policy policies/invoice-extractor.yaml \
    --stage baseline --reports reports --setup "litellm 1.115.0, config 4f2a" --log requests.csv
```

`--setup` identifies the gateway: its version, and something that changes when its settings change, such as the commit of its configuration. If you leave it the same after a change, GateProven cannot know that the old results no longer count.

If a measurement is missing, that check fails. **Never put in a zero to make a check pass.**

### Where the measurements come from

| Measurement | Where to get it | Easy mistake |
| --- | --- | --- |
| Success, errors and delay | The app's own logs, for both paths over the same period | Using the gateway's figures, which miss requests that never reached it |
| Accuracy | Real requests with answers checked by people who know the work | Using one model's answers as the correct ones |
| Real actions by copies | The system where the action lands, such as the ledger | Counting attempts in the app instead of results |
| Forbidden providers and regions | The provider's usage records or billing | Trusting the gateway's own report |
| Personal details that got through | Planted details, sent to a test address you control | Searching real customer requests, which spreads the data further |
| Spending past the limit | The provider's bill for a test key with a small limit | Reading the gateway's running total |
| Forbidden tool calls | The app's own record of the tools it was asked to use | Testing only the tools the app offers. A model can ask for others |
| Repeated actions | The system where the action lands, after sending the same request twice | Assuming that a retry is harmless |
| Old key still accepted | A real call with the old key after it is revoked | Checking only that the key is gone from the settings |

The pattern is the same each time: **get the evidence from somewhere other than the thing you are testing.**

### Copying and switching traffic

`gateproven/traffic.py` shows how to copy requests, send a steady share through the gateway and switch back. It keeps its settings in memory, inside one process. A real app needs those settings in one shared place that someone can change quickly, at night, without a release.

Give copied requests a version of your app that cannot act. Do not rely on a setting that tells the normal version to hold back.

### After the move

A CLEAR lasts for the number of days in `recheck_after_days`, and ends early if the policy or the gateway changes. Run this every day, for example from a scheduled build. It exits with an error if any app's CLEAR no longer counts:

```sh
.venv/bin/python -m gateproven status --reports reports --setup "litellm 1.115.0, config 4f2a"
```

To put a CLEAR back, run the failure tests again and decide the `recheck` stage.

### When someone asks for evidence

This bundles the policies, reports, approvals and exceptions into one file, and prints its fingerprint. Exceptions are optional. Each one is a small file, described in the [templates](templates.md#exception-request).

```sh
.venv/bin/python -m gateproven pack --reports reports --setup "litellm 1.115.0, config 4f2a" --out evidence.zip
.venv/bin/python -m gateproven check-pack evidence.zip
```

Send the fingerprint separately from the file, so the other person can tell whether it was replaced. A pack supports an audit. It does not show that you meet a law or standard.

### Before you use real data

Work through [the playbook](playbook.md) one stage at a time, and settle its shadow stage questions first. That is the first time real information goes down the new path.
