# Model comparison: support-routing

**Which model should decide which team gets a customer's question?**

## Worth a live trial: word-counts

1 of 3 models met every limit, on 3,080 questions.

> Real customer questions and real answers from three small models that run on your own computer. They are not language models, and the prices are made up. This shows how to compare models. It says nothing about any commercial model.

| Check | Limit | nearest-examples (current) | word-counts | word-counts-small |
| --- | ---: | ---: | ---: | ---: |
| Requests measured | at least 1,000 | 3,080 | 3,080 | 3,080 |
| Gateway success | at least 99% | 100% | 100% | 100% |
| Right topic | at least 80% | **79.32% (fail)** | 86.23% | **71.92% (fail)** |
| Urgent questions sent to the urgent team | at least 95% | **88.33% (fail)** | 95% | **85.42% (fail)** |
| Ordinary questions wrongly marked urgent | at most 2% | 0.81% | 0.49% | 1.58% |
| 95th percentile response time | at most 500 ms | 120.34 ms | 103.38 ms | 102.81 ms |
| Cost per 1,000 questions | at most 2.5 USD | 1.45 USD | 0.48 USD | 0.12 USD |

## Is the accuracy difference real?

Compared with `nearest-examples` on the same questions. If the range includes zero, the difference could be chance.

| Model | Difference | Likely range |
| --- | ---: | ---: |
| word-counts | +6.9 points | +5.6 to +8.3 |
| word-counts-small | -7.4 points | -9.1 to -5.7 |

## Urgent questions the most accurate model missed

The first 5 of 12 that `word-counts` sent to an ordinary team. Read these before trusting any average.

| Customer's question | Should be | Model said |
| --- | --- | --- |
| Someone stole my wallet earlier today, not sure exactly when, probably on Piccadilly circus. Can you check if there were any attempts to use the card and obviously block it? | lost_or_stolen_card | card_not_working |
| My card got lost. | lost_or_stolen_card | card_swallowed |
| I cannot find my credit card. | lost_or_stolen_card | topping_up_by_card |
| I see a charge on my account that I don't recall making. I feel like my account may have been compromised. | card_payment_not_recognised | extra_charge_on_statement |
| Some of my card payments look different than where I purchased products from. Why is that? | card_payment_not_recognised | card_payment_fee_charged |

## The models

- `nearest-examples`: Finds the 10 most similar labeled questions.
- `word-counts`: Learns which words go with each topic.
- `word-counts-small`: The same, taught with only 20 questions per topic.

Evidence for each model: `nearest-examples`, the model's own log shows 3,080 calls; `word-counts`, the model's own log shows 3,080 calls; `word-counts-small`, the model's own log shows 3,080 calls.

Questions: Banking77, by PolyAI, CC BY 4.0. See `examples/data/banking77/README.md`.
