# For leaders: should you adopt a shared LLM gateway?

A two-page brief. The [full reference](leaders-reference.md) explains each point and what is at stake.

A shared LLM gateway is one service that sits between your apps and the companies that provide AI models. It can hold the keys, apply the rules and track spending in one place. It also becomes something many apps depend on, so a fault in it can affect all of them at once.

## Do you need one?

**Probably yes** if several teams call AI providers on their own, nobody can say what each team spends, or different data needs different rules.

**Probably not yet** if you have one or two AI apps, one provider and one team paying. Start with a shared standard for keys, spending and approved models. You can add a gateway later.

## Eight questions to ask first

You need a clear answer from a named person, not a technical explanation.

| Question | Warning sign |
| --- | --- |
| 1. What problem are we solving? | A list of features instead of a problem |
| **2. Who owns it, and who is on call?** | "The project team will look after it for now" |
| **3. What happens when it is down?** | "It is very reliable" |
| **4. Which data may go to which provider, and where?** | "It removes personal data, so it does not matter" |
| 5. What happens at the spending limit? | A limit nobody has tested |
| 6. Who approves exceptions, and when do they end? | Nobody can say how many exist |
| 7. How is the gateway itself protected? | Nobody knows how long replacing every key would take |
| 8. What will it cost, including people? | "It is open source, so it is free" |

**Do not approve the move until questions 2, 3 and 4 have answers.** They are the ones most likely to hurt customers or expose data. [More on each question](leaders-reference.md#questions-to-answer-before-approving-it).

## How the move works

Move one app first, then a second with different rules, then decide whether to continue. Each app goes through six stages, and each ends in a one-page report that says CLEAR or NOT CLEAR.

| Stage | What happens | Who is affected if it goes wrong |
| --- | --- | --- |
| 1. Inventory | Write down the app's owner, models and rules | Nobody |
| 2. Baseline | Measure how well it works today | Nobody |
| 3. Shadow | Test with copies of real requests, and break things on purpose | No users, but data and spending are at risk |
| 4. Canary | Let a small share of requests through | A few users |
| 5. Cutover | Practice switching back, then move everyone | All of the app's users |
| 6. Retire | Switch off the old keys | All of the app's users, and going back is slow |

**Slow down for stage 6.** You can undo the earlier stages quickly. Undoing this one takes a new key and a new approval.

When an app is NOT CLEAR, fix it, change the limit openly, or leave the app where it is. Going ahead anyway teaches every team that the checks are optional.

See a [run where every app finished](../examples/healthy/summary.md) and a [run where every app was stopped](../examples/leaky-fallback/summary.md). [More on each stage](leaders-reference.md#how-to-move-without-betting-everything).

## What a CLEAR result does not tell you

CLEAR means the app passed the listed checks, within the limits you approved, at the time of the test. It does not tell you that:

- the limits were sensible, or every rule was checked
- the AI gives good answers
- it will cope with your busiest day, or still be true next month
- personal data is fully protected, or stays in one country once a provider has it
- the gateway is secure, or that you meet a law or standard

**Say** "The app passed the agreed checks for this stage." **Do not say** "The app is safe" or "The app is compliant." [What to ask for as well](leaders-reference.md#what-a-clear-result-does-not-tell-you).

## What you can do afterward

With a gateway in place, you can send the same real questions to several models and choose with evidence. In our example, the cheapest of three small models missed about one urgent customer question in seven. Treat this as a separate decision, after the move. [See the examples](comparing-models.md).

Two more things to ask for:

- **A recheck.** A CLEAR expires, and is withdrawn when the rules or the gateway change. Ask when each app was last checked.
- **A retirement drill.** Providers switch old models off. In our lab, two of three apps would have stopped completely, because their backup was the same model in another region. [See the report](../examples/retire-model/report.md).

If a model can take actions, such as issuing refunds, ask which actions it is allowed to take, and what stops it from doing one twice.

## When to stop

Pause if the gateway has no owner, if the first two apps show no benefit that outsiders can see, if teams keep asking for exceptions, or if it costs more than the problem it solves.

**Before you sign anything, ask: what could still go wrong that this report would not show?** A team that understands its own system will have an answer.
