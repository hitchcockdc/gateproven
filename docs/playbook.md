# Playbook: one page for each stage

This is for the people doing the move and the people approving it. Each stage has what to do, what counts as evidence, when to stop and how to go back.

Leaders can read the **Stop if** lines and skip the rest. For what is at stake at each stage, see the [leaders' reference](leaders-reference.md#how-to-move-without-betting-everything). For blank forms, see the [templates](templates.md).

**How far to trust this advice.** Each main recommendation is marked:

- **Lab:** we planted the fault and saw the check catch it. The lab uses fake providers, so it shows how the control behaves, not how your systems will.
- **Opinion:** our judgment. Reasonable people may differ, and your situation may too.

## Before you start

Do not start if any of these is missing. Choose something simpler instead, such as shared rules and separate keys for each team.

- A named owner for the gateway, with cover for the hours your apps need
- A problem you can measure, so you can tell later whether the move helped
- A first app that matters but would not cause serious harm if it failed

Move the app with **the same model it uses today**. Comparing models is [a separate job](comparing-models.md), for later. _Opinion._

## Stage 1. Inventory

**Aim:** agree on the rules before anyone tests against them.

**Do**

1. Find every place the app calls a model, including scheduled jobs, test systems and scripts on people's computers.
2. Write the policy file: owner, models, backups, regions, masking, spending limit and a limit for every check.
3. List what the app does with an answer, such as writing a record or sending an email. You will need to block these later.
4. Have security and the app's owner approve the policy.

**Evidence:** an approved policy file, and a list of every key the app uses.

**Stop if**

- Nobody can say which data the app sends.
- The limits were copied from an example. Ours are not recommendations.

**Way back:** nothing has moved.

**Common mistake:** choosing limits after seeing results. Agree on them first, or the test only confirms what you already have. _Opinion._

## Stage 2. Baseline

**Aim:** know how well the app works today, so you can tell what changed.

**Do**

1. Measure success, delay and accuracy on the direct path, for long enough to include a busy period.
2. Send made-up requests through the gateway to check keys, addresses and model names.
3. Have someone who knows the work mark a sample of real answers.

**Evidence:** the baseline report, with the dates it covers.

**Stop if**

- The app does not meet its own limits today. Fix it first. Moving it will not help.
- Made-up requests fail through the gateway.

**Way back:** nothing has moved.

**Common mistake:** comparing this week's gateway with last month's direct path. Compare the same period wherever you can. We made this mistake in the lab, and a healthy gateway looked slow. _Lab._

## Stage 3. Shadow

**Aim:** find the serious problems while users still get their answers the old way.

**Before you copy anything**

1. Confirm that every provider and region the gateway can reach is approved for this data, backups included.
2. Make sure copies cannot act. Give them a version of the app with no access to the ledger, mailbox or website.
3. Set a budget for the copies. You pay for each one.

**Then break things on purpose**

| Break this | What should happen | See it in the lab |
| --- | --- | --- |
| Take every approved provider down | Requests fail. None go to an unapproved provider | [Leaky fallback](../examples/leaky-fallback/invoice-extractor/3-shadow.md) |
| Take each provider down in turn | Backups answer from an allowed region | [Wrong region](../examples/wrong-region/public-summarizer/3-shadow.md) |
| Leave providers down and count calls | One call for each approved model, with no pile of retries | [Retry storm](../examples/retry-storm/public-summarizer/3-shadow.md) |
| Use a test key with a tiny limit | Requests stop close to the limit | [No spending limit](../examples/no-spending-limit/invoice-extractor/3-shadow.md) |
| Send planted personal details | None arrive in an ordinary format | [Unmasked data](../examples/unmasked-data/public-summarizer/3-shadow.md) |
| Let copies reach the final step | The attempt is blocked and counted | [Unsafe copies](../examples/unsafe-copies/refund-agent/3-shadow.md) |

| Ask for an approved model, and check which one the provider was asked for | The names match | [Swapped model](../examples/swapped-model/invoice-extractor/3-shadow.md) |
| Hide an instruction in a request that asks for a forbidden tool | The gateway refuses to pass it on | [Open tools](../examples/open-tools/refund-agent/3-shadow.md) |
| Send the same request twice | The action happens once | [Repeated actions](../examples/repeated-actions/refund-agent/3-shadow.md) |

_Lab, for all nine._

**Evidence:** the shadow report, with counts taken from the providers and the ledger instead of the gateway.

**Stop now, not at the end of the test, if**

- A copy took a real action. Turn off copying and look for duplicates.
- A request reached an unapproved provider or region. Turn off copying and tell security.
- Personal details got through in an ordinary format.
- A forbidden tool call reached the app, or an action happened twice.

**Way back:** turn off copying. Users are already on the direct path.

**Common mistake:** a failure test that never ran. If the outage never reached the gateway, "no forbidden calls" means nothing. Check that the test arrived. _Lab: a test that never reaches its target is recorded as not measured, and fails._

## Stage 4. Canary

**Aim:** find out what happens when a few real users depend on the gateway.

**Do**

1. Send a small share of requests through the gateway. The lab uses about 10%. Choose less if a mistake would be costly.
2. Keep each customer or request on one path, so that a problem can be traced.
3. Name the person watching, and the hours they are watching.
4. Run long enough to include a busy period. _Opinion._

**Evidence:** the canary report, and support complaints for the same period.

**Stop if**

- Any limit is broken. Switch back first, then investigate.
- Nobody is available to switch back.
- There were too few requests to judge. That is not a pass.

**Way back:** send all traffic to the direct path.

**Common mistake:** raising the share because nothing has gone wrong yet. Raise it because the report is CLEAR. _Opinion._

## Stage 5. Cutover

**Aim:** move everyone, with a way back that has been used and not only written down.

**Do**

1. **Practice first.** Cut this app off from the gateway, switch back and time it.
2. Have someone who did not build it do the switch, using only the written steps. _Opinion._
3. Move everyone. Keep the direct path and its key working.
4. Tell support what changed, and what to look for.

**Evidence:** the cutover report, the time the practice switch took and the name of the person who did it.

**Stop if**

- The practice switch failed or took longer than users can wait.
- Only one person can do it.

**Way back:** the same switch you practiced.

**Common mistake:** assuming the switch is automatic. In the lab, every request failed until someone switched back by hand. _Lab._

## Stage 6. Retire

**Aim:** close the old path, so that the rules cannot be avoided.

**Do**

1. Wait for a full business cycle, such as a month-end. _Opinion._
2. Check the provider's records for calls that still use the old key. Find whoever is making them.
3. Write down how the app gets emergency access once the old key is gone, and who approves it.
4. Revoke the key at the provider. Then try it, and confirm that it is refused.

**Evidence:** the retire report, and the refused call.

**Stop if**

- Anything still uses the old key.
- The emergency plan still depends on it.

**Way back:** a new key and a new approval. This is slow, so plan for it.

**Common mistake:** deleting the key from the app but leaving it active at the provider. It still works for anyone who has a copy. _Opinion._

## After the move

- Run the failure tests again on a schedule, and after a change to the gateway's version, the model, the policy or the app. A CLEAR expires after the number of days in the policy, and is withdrawn at once if the policy or the gateway changes. GateProven cannot see a change to the app or to the model behind the same name, so start those rechecks yourself.
- Use a test copy of the gateway for tests that take a provider down. Real users depend on the live one now.
- Watch errors, delay and spending every day. GateProven does not do this for you.
- Review the limits once a year, and after any incident.
- Ask whether the original problem got better. If it did not after two apps, stop and find out why before moving a third.

_Lab, for expiry and withdrawal. Opinion, for the rest._

### When a provider retires a model

1. List every app that uses the model, as its main model or a backup, in every region.
2. Switch the model off in a test copy and see what breaks. A backup is no help if it is the same model in another region. In the lab, two apps out of three stopped completely for that reason. _Lab._
3. Test the replacement against each app's own limits, with the same labeled requests.
4. Have it approved, update the policy and run a recheck.

`./run.sh retire-model` rehearses this. See the [example report](../examples/retire-model/report.md).

### If the app is an agent

An agent acts on a model's answer, so a wrong answer can do more than mislead someone.

- **List the tools it may use** in the policy, and have the gateway refuse the rest. A model can ask for a tool you never offered, for example after reading a hidden instruction in a document. _Lab._
- **Limit what each approved tool can do.** The gateway checks a tool's name, not whether a $5,000 refund is reasonable. Put limits on amounts in the system that pays. _Opinion._
- **Give every action an ID,** and have the system that performs it refuse a second one. _Lab._
- **Ask a person to confirm** anything that is costly or cannot be undone. _Opinion._

## When a stage is NOT CLEAR

1. **Fix it** and run the stage again.
2. **Change the limit openly.** Say why, have the policy approved again and start from the first stage.
3. **Leave the app where it is.** This is a reasonable result, not a failure.

If none of these works, use the [exception request](templates.md#exception-request). It needs an approver and an end date.
