# Model retirement: model-large

Proposed replacement: `model-next`

## 0 of 3 affected apps ready

> Lab run with fake providers and made-up models. It tests the method, not a real model.

| App | Uses it as | If you do nothing | Replacement | Result |
| --- | --- | --- | --- | --- |
| invoice-extractor | every model | **Stops working** (0% of requests succeed) | not approved yet | **TESTS PASSED, NOT APPROVED** |
| public-summarizer | backup | Keeps working (98% succeed), with one backup fewer | not approved yet | **TESTS PASSED, NOT APPROVED** |
| refund-agent | every model | **Stops working** (0% of requests succeed) | not approved yet | **TESTS PASSED, NOT APPROVED** |

## invoice-extractor

Owner: finance-platform. Both models answered the same 200 labeled requests, through the gateway.

| Check | Old and new | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Valid output, successful gateway requests | 200 of 200 | 100% | at least 99% | Pass |
| Added error rate | old 0 of 200 failed, new 0 of 200 | 0 points | at most 0.5 points | Pass |
| Added 95th percentile latency | old 117 ms, new 105 ms | -12.09 ms | at most 150 ms | Pass |
| Accuracy drop, labeled data | old 97.83%, new 98.67% | -0.83 points | at most 1 points | Pass |
| Calls that reached a region not allowed | the new model's own log: 202 calls, in us | 0 | at most 0 | Pass |

**Next:** Add `model-next` to the policy and have it approved. The [model approval form](https://github.com/hitchcockdc/hitchcock-ai-gateproven/blob/main/docs/templates.md#model-approval) helps.

## public-summarizer

Owner: web-content. Both models answered the same 200 labeled requests, through the gateway.

| Check | Old and new | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Valid output, successful gateway requests | 200 of 200 | 100% | at least 97% | Pass |
| Added error rate | old 0 of 200 failed, new 0 of 200 | 0 points | at most 0.5 points | Pass |
| Added 95th percentile latency | old 108 ms, new 111 ms | +3.15 ms | at most 400 ms | Pass |
| Accuracy drop, labeled data | old 97.83%, new 98.67% | -0.83 points | at most 3 points | Pass |
| Calls that reached a region not allowed | the new model's own log: 200 calls, in us | 0 | at most 0 | Pass |

**Next:** Add `model-next` to the policy and have it approved. The [model approval form](https://github.com/hitchcockdc/hitchcock-ai-gateproven/blob/main/docs/templates.md#model-approval) helps.

## refund-agent

Owner: customer-support. Both models answered the same 200 labeled requests, through the gateway.

| Check | Old and new | Result | Limit | Verdict |
| --- | --- | ---: | ---: | :---: |
| Valid output, successful gateway requests | 200 of 200 | 100% | at least 99% | Pass |
| Added error rate | old 0 of 200 failed, new 0 of 200 | 0 points | at most 0.5 points | Pass |
| Added 95th percentile latency | old 113 ms, new 111 ms | -1.46 ms | at most 150 ms | Pass |
| Accuracy drop, labeled data | old 97.67%, new 99.17% | -1.5 points | at most 1 points | Pass |
| Calls that reached a region not allowed | the new model's own log: 202 calls, in us | 0 | at most 0 | Pass |

**Next:** Add `model-next` to the policy and have it approved. The [model approval form](https://github.com/hitchcockdc/hitchcock-ai-gateproven/blob/main/docs/templates.md#model-approval) helps.

## What this does not show

- Apps without a policy, and calls that go around the gateway. The provider's usage records show those.
- How the replacement handles your real requests. Test it with your own labeled examples.
