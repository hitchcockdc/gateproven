# Comparing models on real work

Once an app uses a shared gateway, trying another model can be a settings change instead of a rebuild. You can send the same questions to several models, compare the answers and choose with evidence.

That is one of the more valuable things a gateway makes possible. It is also a separate decision from moving to the gateway. **Move first with the same model, then compare models.** If you change both at once and something gets worse, you will not know which one caused it.

- **Leaders:** read the next three sections.
- **Engineers:** go to [Run your own comparison](#run-your-own-comparison).

## Why it is worth doing

- **Public rankings do not know your work.** A model that leads a general test may do poorly on your invoices or your customers' questions.
- **The best model for one job may be the wrong one for another.** Some jobs need accuracy at any price. Others need a fast, cheap answer that is good enough.
- **Averages hide the mistakes that matter.** You need to see which questions a model gets wrong, not only how many.
- **Models change.** A test you can repeat lets you check a new version before your customers do.

## What companies have published

These are the companies' own accounts. We have not checked their results, and each has an interest in the story it tells.

| Company | What it says it does | What to take from it |
| --- | --- | --- |
| [GitHub Copilot](https://github.blog/ai-and-ml/generative-ai/how-we-evaluate-models-for-github-copilot/) (January 2025) | Tries new models through a proxy server, without changing the product's code. Runs more than 4,000 offline tests, then tries major changes on its own staff | A layer in the middle makes models easy to swap and test |
| [Intercom](https://openai.com/index/intercom) (July 2025, published by OpenAI, one of its suppliers) | Tests models on transcripts of real support conversations, then runs live trials that compare resolution rates and customer satisfaction. Had results for one new model within 48 hours | A test you have already built lets you move quickly |
| [Thomson Reuters](https://www.thomsonreuters.com/en-us/posts/innovation/legal-ai-benchmarking-evaluating-long-context-performance-for-llms/) (April 2025) | Uses several models, chosen by task. Runs broad tests, then task tests, then a review by lawyers before release. Found that models often stay accurate on much shorter documents than advertised | Test the claim that matters to you, and keep experts in the decision |
| [Uber](https://www.uber.com/blog/genai-gateway/) (July 2024) | Offers several outside and in-house models through one gateway, used by close to 30 teams. Says that hiding personal details adds delay and can make answers worse | Test with your protections switched on, not only with clean text |

## Four examples

The first one is real, and you can run it. The other three are illustrations to adapt. Their limits are starting points for discussion, not recommendations.

### 1. Sorting customer questions (real results)

**The decision:** which model should decide which team gets a customer's question?

**The data:** [Banking77](../examples/data/banking77/README.md), a public set of 13,083 questions that customers asked an online bank. Each has a label that says what it is about.

**What we did:** we sent the same 3,080 questions to three models through a real gateway. They are small models that run on your own computer. They are not language models like the ones you would buy, but they really learn and they really make mistakes. Only the prices are made up.

| | Limit | Current model | Model B | Model C |
| --- | ---: | ---: | ---: | ---: |
| Right topic | at least 80% | 79.3% | **86.2%** | 71.9% |
| Urgent questions sent to the urgent team | at least 95% | 88.3% | **95.0%** | 85.4% |
| Cost per 1,000 questions (made-up prices) | at most $2.50 | $1.45 | $0.48 | $0.12 |
| Result | | Not ready | **Worth a live trial** | Not ready |

In the report, these are `nearest-examples`, `word-counts` and `word-counts-small`.

**What a leader should notice:**

- **The cheapest model is not the bargain.** Model C costs a quarter as much as Model B, but it misses about one urgent question in seven.
- **The winner only just passed.** Model B sent 228 of 240 urgent questions to the right team, exactly at the limit. One more miss would have failed it. A careful team would test more urgent questions before relying on it.
- **The average hides a serious mistake.** Model B read "My card got lost." as a question about a machine that kept the card. That customer would have waited in the wrong queue. A simple rule or a person should catch cases like this, whichever model you choose.

**The decision it supports:** try Model B on a small share of live questions, with a safety net for lost and stolen cards. It does not support switching everyone at once.

[Read the full report](../examples/compare-support-routing/report.md).

### 2. Reading invoices and receipts (illustration)

- **The decision:** can a cheaper model read routine invoices, with a stronger one kept for difficult ones?
- **Data:** a few hundred of your own past invoices, with the correct totals already in your ledger. To practice first, use [CORD](https://github.com/clovaai/cord), 1,000 labeled receipts from Indonesia (CC BY 4.0).
- **Compare:** correct supplier, date and total; cost per invoice; and how often the model is wrong without saying it is unsure.
- **Watch for:** a wrong total that looks right. It costs far more than a blank field that a person fills in. Score it separately.
- **Possible outcomes:** use the cheaper model for all invoices, use it only for simple layouts, or stay as you are.

### 3. Finding risky contract terms (illustration)

- **The decision:** which model is good enough to help a lawyer review contracts faster?
- **Data:** contracts your lawyers have already reviewed. To practice first, use [CUAD](https://ieee-dataport.org/documents/cuad-contract-understanding-atticus-dataset-legal-ai-and-contract-review), 510 commercial contracts with 41 types of clause marked by experts (CC BY 4.0).
- **Compare:** the share of important clauses found, false alarms per contract, and accuracy on your longest contracts as well as the average ones.
- **Watch for:** missed clauses. A false alarm costs a minute of a lawyer's time. A missed clause could cost much more.
- **Possible outcomes:** use the model to suggest clauses for a lawyer to confirm. The test does not support removing the lawyer.

### 4. Summarizing public articles (illustration)

- **The decision:** is a less expensive model good enough for content that carries little risk?
- **Data:** 100 of your own published articles.
- **Compare:** facts that are wrong or invented, which summary your editors prefer when they cannot see which model wrote it, delay and cost.
- **Watch for:** using one AI model to grade another without checking it. Have people score a sample first, and see whether the AI grader agrees with them.
- **Possible outcomes:** if editors cannot tell the difference, choose the cheaper one.

## Testing with your own data

Your own data gives the most useful answer and carries the most risk. Agree on these points before anyone runs a test:

1. **Permission.** Every model in the test needs approval to receive this data, just as it would in live use. A test sends real information to a real company.
2. **Less data.** Remove personal details you do not need. Then test with the same masking you will use live, because masking can change the answers.
3. **A fair sample.** Include busy days, rare cases, angry customers and every language you serve, not only tidy examples.
4. **Correct answers from people.** Someone who knows the work decides what is right. Where two experts disagree, the model cannot be marked fairly.
5. **Limits chosen first.** Agree on what is good enough before you see the results. Otherwise it is easy to pick a favorite and then find the reason.
6. **A spending cap.** Work out the cost first: questions × models × price for each question.

Public data is a safe place to practice, but commercial models may have seen it during training, which makes them look better than they are. Use it to test your method, then decide with your own data.

## From test to live use

1. **Offline test:** past questions, no users involved. This is what the lab does.
2. **Shadow:** copy live questions to the new model and compare the answers. Users still see the old ones.
3. **Small live trial:** give the new model a small share of requests and watch real outcomes, such as repeat calls or corrections.
4. **Everyone,** with the old model ready to switch back on.

A better score in step 1 is a reason to go to step 2. It is not proof that customers will be better off.

## Run your own comparison

You need nothing beyond the normal setup, and no keys:

```sh
./run.sh compare                    # all 3,080 questions for each model, about four minutes
./run.sh compare --questions 300    # a quick look; too few to pass the minimum
```

The settings are in [`comparisons/support-routing.yaml`](../comparisons/support-routing.yaml): the current model, the candidates, the urgent topics, the limits and the prices. Change a limit, run it again and see how the answer moves. The code is in [`lab/compare.py`](../lab/compare.py).

How the comparison is kept fair:

- **Every model gets the same questions,** with the same wording, through the same gateway.
- **No model can answer for another.** The test key has no fallbacks, and each model's own log must show the same number of calls as the test sent.
- **A failed request counts as a wrong answer.** An unreliable model cannot hide behind its successes.
- **No model is tested on a question it was taught.**
- **The report shows whether a difference could be chance,** using the same questions for each pair of models.

### What it cannot do yet

It does not connect to commercial models. Doing that needs provider keys, a spending cap and data you are allowed to send. The example also has one correct answer for each question. Summaries and conversations need people, or a carefully checked grader, to score them.
