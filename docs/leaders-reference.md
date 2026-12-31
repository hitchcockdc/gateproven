# Leaders' reference: adopting a shared LLM gateway

This is the full guide. If you have a few minutes, read the [two-page brief](for-leaders.md) instead and come back here for detail.

It is general guidance, not a business case or legal advice. The numbers have to come from your own organization.

- [Do you need one?](#do-you-need-one)
- [What you gain, and what you take on](#what-you-gain-and-what-you-take-on)
- [Eight questions to answer before approving it](#questions-to-answer-before-approving-it)
- [The six stages, and what is at stake in each](#how-to-move-without-betting-everything)
- [What to ask for](#what-to-ask-for)
- [When to stop](#when-to-stop)
- [What a CLEAR result does not tell you](#what-a-clear-result-does-not-tell-you)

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
| An easier way to [compare and change models](comparing-models.md) | Extra delay on every request |
| One record of activity | Decisions about how much of that activity to store |

## Questions to answer before approving it

Each question below has a cost if it goes unanswered. You do not need to know the technology to ask them. You need a clear answer, from a named person.

### 1. What problem are we solving?

**What it means:** describe what goes wrong today, how often, and who it affects. "Everyone is building a gateway" is not a problem. "We cannot tell which team caused last month's AI bill" is.

**What is at stake:** without a clear problem, you cannot tell whether the gateway worked. You could fund a permanent service that nobody can justify or easily remove.

- **Good answer:** one or two specific problems, with a measure for each that you can check again in six months.
- **Warning sign:** a list of features instead of a problem.

### 2. Who owns it, and who is on call?

**What it means:** one team is responsible for keeping the gateway running, updating it and answering other teams. This is ongoing work, not a project that ends.

**What is at stake:** once several apps depend on the gateway, a problem nobody owns becomes a problem for all of them. Urgent fixes wait while people work out whose job it is.

- **Good answer:** a named team, with time set aside and cover for the hours your apps need.
- **Warning sign:** "The project team will look after it for now."

### 3. What happens when the gateway is down?

**What it means:** today, a fault in one app's connection usually affects that app. With a shared gateway, one fault can affect every app at once.

**What is at stake:** customers may lose several services at the same moment. An app that handles this well might show a simple message or use a slower manual process. An app with no plan just fails.

- **Good answer:** a written plan for each important app, which has been practiced.
- **Warning sign:** "The gateway is very reliable." Every service fails at some point.

### 4. Which data may go to which provider?

**What it means:** every request to an AI model sends information to whoever runs that model. Decide which kinds of information each provider may receive, and in which countries.

**What is at stake:** customer, employee or confidential information could reach a company you have no agreement with. You cannot call it back. Depending on the data, you may have to tell customers or regulators.

The risk is easy to miss, because it can happen during an outage. If the approved provider is down, a badly configured gateway may quietly send the request to another one, and the app will appear to work normally. The same can happen with countries: an approved provider may have sites in several, and one wrong address sends requests to the wrong one.

- **Good answer:** a short list of data types and approved providers, agreed with security and legal, that also applies to backups.
- **Warning sign:** "The gateway removes personal data, so it does not matter." Automatic masking misses things. In our lab, it caught ordinary email addresses and phone numbers, but missed every one we wrote in an unusual way.

### 5. What happens when a team reaches its spending limit?

**What it means:** a limit can stop requests, make them wait, or let them continue and send an alert. Each choice suits different apps.

**What is at stake:** too loose, and a fault or a busy week can produce a bill nobody expected. Too strict, and you could switch off a customer service in the middle of the day to save a small amount.

- **Good answer:** a choice for each app, made by someone who understands what stopping it would cost.
- **Warning sign:** one rule for every app, or a limit nobody has tested. A limit that is written down but not working looks the same as one that works, until the bill arrives.

### 6. Who can approve an exception, and when does it end?

**What it means:** some apps will have a good reason not to use the gateway, or to break one of its rules. Decide who may say yes, and for how long.

**What is at stake:** without an end date, exceptions become permanent. You then pay for a gateway while the riskiest apps go around it, and your reports suggest more control than you have.

- **Good answer:** a named approver, a written reason, an end date and a list you can see.
- **Warning sign:** nobody can say how many exceptions exist.

### 7. How is the gateway itself protected?

**What it means:** the gateway holds the keys to every AI provider you use, and your apps' requests pass through it. That makes it valuable to an attacker.

**What is at stake:** one break-in could expose many teams at once. This is not only a theory. In March 2026, [two releases of LiteLLM](https://docs.litellm.ai/blog/security-update-march-2026), a widely used open source gateway, were altered to steal passwords and keys.

- **Good answer:** limited access, controlled updates, and a practiced way to replace every key quickly.
- **Warning sign:** updates install themselves, or nobody knows how long replacing the keys would take.

### 8. What will it cost, and should we buy it instead?

**What it means:** open source software may be free to download, but it is not free to run. Count people's time, hosting, security reviews and support, then compare that with a paid service.

**What is at stake:** the software is often the smaller cost. If you leave out people's time, you may approve something that looks cheap and then takes skilled engineers away from other work for years.

- **Good answer:** a yearly cost for both choices, including people, compared with the problem in question 1.
- **Warning sign:** "It is open source, so it is free."

### If you cannot get answers

**Do not approve the move yet if questions 2, 3 or 4 have no answer.** Those are the ones most likely to hurt customers or expose data. The others can be settled during a small trial, as long as someone owns each one.

## How to move without betting everything

Start with one app that matters enough to teach you something, but would not cause serious harm if it failed. Add a second app with different rules. Then decide whether to continue.

Each app passes through six stages. The risk to users rises as you go, and so should your attention:

| Stage | Who is affected if it goes wrong | How hard it is to go back |
| --- | --- | --- |
| 1. Inventory | Nobody | Nothing to undo |
| 2. Baseline | Nobody | Nothing to undo |
| 3. Shadow | No users directly, but data and spending are at risk | Stop copying |
| 4. Canary | A small share of requests | Quick switch |
| 5. Cutover | Everyone who uses the app | Quick switch, if it was practiced |
| 6. Retire | Everyone who uses the app | Slow: needs a new key and approval |

### Stage 1. Inventory: know what you have

**What happens:** the team writes down what the app does, who owns it, which models it uses and which rules it must follow.

**What is at stake:** rules nobody wrote down cannot be checked. If this stage is rushed, every later "pass" is measured against the wrong thing. It can also turn up AI use that nobody knew about.

**Ask:** who agreed to these rules, and did security see them?

**You are accepting that:** these are the right rules for this app.

### Stage 2. Baseline: know how well it works today

**What happens:** the team measures the app as it is now: how often it fails, how long it takes and how accurate it is. Then it sends made-up requests through the gateway to check the basics.

**What is at stake:** without a "before", nobody can prove what changed. If users complain later, you will be left with opinions about whether the gateway is to blame.

**Ask:** is the app good enough today? Moving a poor app gives you a poor app in a new place.

**You are accepting that:** this is a fair picture of normal service.

### Stage 3. Shadow: test with real work, without real consequences

**What happens:** users still get their answers the old way. Behind the scenes, copies of their requests go through the gateway and the results are compared. The team also breaks things on purpose, to see whether the protections work.

**What is at stake:** this is your best chance to find serious problems before users do. It has risks of its own:

- **Data:** the copies contain real information, so the data rules must already apply.
- **Duplicate actions:** if a copied request can act, you could pay an invoice twice or email a customer twice.
- **Cost:** you pay for each copied request as well as the original.

**Ask:** which failures did we cause on purpose, and what happened? If the answer is "none", the test is not finished.

**You are accepting that:** the gateway is safe enough for a small number of real users.

### Stage 4. Canary: let a few requests through

**What happens:** a small share of real requests, about 10% in our lab, now depends on the gateway. Everyone else stays on the old path.

**What is at stake:** real users can now be affected, but only a few. If you skip this stage, the first people to find a problem could be all of your customers at once. If you rush it, you may miss problems that appear only at busy times, such as month-end.

**Ask:** did the trial include a busy period, and who was watching?

**You are accepting that:** what worked for a few is ready for everyone.

### Stage 5. Cutover: move everyone

**What happens:** the team first practices switching back. Then all requests go through the gateway, while the old path stays ready.

**What is at stake:** a gateway problem now affects every user of this app. How long it lasts depends on how quickly you can switch back. In our lab, every request failed while the app was cut off, until someone switched it back by hand.

**Ask:** who can switch back, how long did it take in practice, and can they do it at night?

**You are accepting that:** the whole app may depend on the gateway, because the way back works.

### Stage 6. Retire: close the old path

**What happens:** the old keys are switched off, so the app can reach its AI provider only through the gateway.

**What is at stake:** there is risk on both sides.

- **Too early:** you lose your quick way back while problems may still appear.
- **Too late, or never:** old keys keep working. People can go around your rules and spending limits, and a stolen key is still useful to a thief.

**Ask:** has the app run through a full business cycle, and is anything still using the old key?

**You are accepting that:** you are ready to depend on the gateway, and the emergency plan no longer relies on the old path.

**This is the decision to slow down for.** You can undo the earlier stages quickly. Undoing this one takes a new key and a new approval.

## What to ask for

Ask for the summary page, not a status meeting. Here are two real examples from the lab:

- [Every app finished](../examples/healthy/summary.md)
- [Every app stopped](../examples/leaky-fallback/summary.md), because the gateway sent requests to a provider they were not approved to use

When an app is NOT CLEAR, there are three reasonable responses:

1. Fix the problem and run the stage again.
2. Change the limit openly, and have the new limit approved.
3. Leave the app where it is.

Going ahead anyway is not one of them. It teaches every team that the checks are optional.

The [templates](templates.md) include a sign-off form and an exception request.

## When to stop

Pause the program if any of these is true:

- The gateway has no owner.
- The first two apps show no benefit that anyone outside the project can see.
- Teams keep asking for exceptions, which suggests the gateway does not meet their needs.
- The cost of running it is higher than the problem it solves.

## What a CLEAR result does not tell you

**CLEAR means one thing: the app passed the listed checks, within the limits you approved, at the time of the test.** That is useful evidence for a decision. It is not a guarantee, and it does not make the decision for you.

The danger is reading more into it. A green result can end a conversation that should have continued. These are the gaps to keep in mind:

| CLEAR does not tell you that | Ask for this as well |
| --- | --- |
| The rules were the right ones | A yearly review of the limits, and one after any incident |
| The AI gives good answers | A review of real answers by people who know the work |
| It will cope with your busiest day | A load test at your expected peak, with room to spare |
| It will still be true next month | Ongoing monitoring, and a new check after changes |
| Every rule was checked | A named person for each unchecked rule |
| Personal data is fully protected | Limits on what is sent in the first place |
| The gateway is secure | A separate security review |
| You meet a law or standard | Advice from your legal and compliance teams |

### The rules may be wrong

**What is not proven:** the checks compare the app with the limits in its policy. They cannot tell you whether those limits make sense.

**What is at stake:** a generous limit makes almost anything pass. If the policy allows answers to be two seconds slower, the report can say CLEAR while customers give up waiting.

**Ask:** who chose each limit, and what would a user notice if we only just met it?

### The AI may still give poor answers

**What is not proven:** the checks ask whether the gateway changed how the app performs. If the app gave poor answers before, it can give equally poor answers afterward and still pass.

**What is at stake:** people may act on wrong information and trust it more because a report said CLEAR. This matters most when answers affect money, health, jobs or legal rights.

**Ask:** who reviews real answers, how often, and what happens when they find a bad one? [Comparing models on real work](comparing-models.md) shows one way to test this.

### Your busiest day may be different

**What is not proven:** the lab sends only a few requests at a time. It does not copy your peak, such as month-end, a product launch or a major news event.

**What is at stake:** a gateway that works well on a quiet day can slow down or fail when everyone needs it. Because it is shared, one busy app can also slow down the others.

**Ask:** what is our expected peak, have we tested above it, and which apps get priority if there is not enough room?

### Things change after the test

**What is not proven:** a report describes one moment. Providers update their models, teams change their apps and the gateway gets new versions. A CLEAR does expire, after a number of days you choose, and it is withdrawn if the policy or the gateway changes. But GateProven does not watch an app day to day, and it cannot see a provider change a model without telling you.

**What is at stake:** you could rely on a result that stopped being true months ago, and find out from a customer.

**Ask:** what do we watch every day, and which changes mean we run the checks again?

### Some rules were not checked

**What is not proven:** GateProven records some rules without checking them yet. These include the type of data, whether requests are stored, how long records are kept, and what happens when spending reaches its limit. Every report lists them near the end.

**What is at stake:** a rule that is written down can look like a rule that is enforced. For example, a policy could say "delete after 30 days" while records are kept for years, and the report could still say CLEAR.

**A checked rule has limits too.** The lab checks which region each request arrives in, including when a backup takes over. It does this at the shadow stage only. It cannot see where a provider then processes or stores the information, or who can open it. "US only" needs a written commitment from the provider as well as a passed check.

**Ask:** for each unchecked rule, who confirms it, and how? Where has the provider promised to keep our data?

### Some personal data can still get through

**What is not proven:** the masking check uses planted details in ordinary formats. It does not prove that every name, account number or unusual spelling is caught.

**What is at stake:** a passed check can encourage teams to send more sensitive information than they should. Once a provider has received it, you may not be able to get it back.

**Ask:** does this app need to send personal data at all? The safest detail is the one you never send.

### Security and legal duties are separate

**What is not proven:** the checks do not look for ways to break into the gateway. They also do not measure you against any law, contract or industry standard.

**What is at stake:** presenting a CLEAR report as proof of security or compliance could mislead a customer, an auditor or your own board. If something then goes wrong, that claim becomes a problem of its own.

**Ask:** what have our security and legal teams reviewed themselves, and when?

### How to describe a CLEAR result

The words matter when you pass the result on:

- **Say:** "The app passed the agreed checks for this stage. These rules were not checked, and this is who is confirming them."
- **Do not say:** "The app is safe", "The app is compliant" or "The AI has been approved."

**Before you sign off, ask one last question: what could still go wrong that this report would not show?** A team that understands its own system will have an answer.
