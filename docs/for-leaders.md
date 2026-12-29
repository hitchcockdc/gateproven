# For leaders: should you adopt a shared LLM gateway?

A shared LLM gateway is one service that sits between your apps and the companies that provide AI models. It can hold the keys, apply the rules and track the spending in one place. It also becomes something many apps depend on.

This guide helps you decide whether you need one, and what to ask for if you go ahead. It is general guidance, not a business case. The numbers have to come from your own organization.

## Do you need one?

| A gateway is more likely to help if | You can probably wait if |
| --- | --- |
| Several teams call model providers on their own | One or two apps use AI |
| Nobody can say what AI costs by team | One team owns all the spending |
| Different data needs different rules | Every app uses public data |
| You use, or expect to use, more than one provider | You use one provider and are happy with it |
| Security reviews repeat the same questions for each app | One review covers everything |

If most of your answers fall on the right, start with a shared standard for keys, spending and approved models. It costs less, and you can add a gateway later.

## What you gain, and what you take on

| You gain | You take on |
| --- | --- |
| One place to control access and keys | One service whose failure can affect many apps |
| Spending by team | A team to run it, including out of hours if your apps need that |
| The same basic rules everywhere | A target for attackers, because it holds valuable keys |
| An easier way to change providers | Extra delay on every request |
| One record of activity | Decisions about how much of that activity to store |

## Questions to answer before approving it

1. **Problem:** what goes wrong today, and how often?
2. **Owner:** which team runs the gateway, and who is on call?
3. **Outage:** what does each important app do when the gateway is down?
4. **Data:** which kinds of data may go to which providers?
5. **Spending:** when a team reaches its limit, do its requests stop, wait or continue with an alert?
6. **Exceptions:** who can approve an app that does not use the gateway, and when does that approval end?
7. **Cost:** what will the gateway cost to run, including people's time?
8. **Buy or run:** would a paid service cost less than running open source software yourselves?

If nobody can own the gateway or answer the outage question, do not approve it yet.

## How to move without betting everything

Start with one app that matters enough to teach you something, but would not cause serious harm if it failed. Add a second app with different rules. Then decide whether to continue.

Each app passes through six stages. The first three move no users:

| Stage | What you are being asked to accept |
| --- | --- |
| 1. Inventory | We know what this app does, who owns it and what rules apply |
| 2. Baseline | We know how well it works today |
| 3. Shadow | We tested the gateway with copied requests, and it met the limits |
| 4. Canary | A small share of requests may use the gateway |
| 5. Cutover | All requests may use it, and we have practiced switching back |
| 6. Retire | We are ready to give up the old path |

**Pay most attention before stage 6.** Until then, switching back is quick. Afterward, it needs a new key and a new approval.

## What to ask for

Ask for the summary page, not a status meeting. Here are two real examples from the lab:

- [Both apps finished](../examples/healthy/summary.md)
- [Both apps stopped](../examples/leaky-fallback/summary.md), because the gateway sent requests to a provider they were not approved to use

When an app is NOT CLEAR, there are three reasonable responses: fix the problem, change the limit openly and have it approved, or leave the app where it is. Going ahead anyway is not one of them.

## When to stop

Pause the program if any of these is true:

- The gateway has no owner.
- The first two apps show no benefit that anyone outside the project can see.
- Teams keep asking for exceptions, which suggests the gateway does not meet their needs.
- The cost of running it is higher than the problem it solves.

## What a CLEAR result does not tell you

It means the listed checks passed. It does not prove that a model gives good answers, that the gateway can handle your busiest day, or that you meet a law or standard. Each report lists the policy rules that were not checked.
