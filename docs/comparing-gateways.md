# Two gateways, the same tests

The lab runs the same apps, policies and failure tests on two open source gateways: [LiteLLM](https://github.com/BerriAI/litellm) 1.115.0 and [agentgateway](https://github.com/agentgateway/agentgateway) 1.9.0. On both, all three apps passed all six stages.

**This is not a ranking.** It covers only the rules in these policies, with fake providers and one setup of each product. Both can do more than the lab uses.

## How each rule was enforced

| Rule | LiteLLM in this lab | agentgateway in this lab |
| --- | --- | --- |
| Each app has its own key | Lab code | Settings |
| A key reaches only approved models | Settings, given by lab code | Settings, with a separate model name for each app |
| Backups are approved too | Checked for each backup | Follows the list you write. It does not check the list |
| Spending limit for each key | Lab code, total kept in memory | Settings, total kept in memory |
| Personal details are masked | Lab code, on the contact line only | Settings, on the whole message |
| Forbidden tools are refused | Lab code | Settings, as short rules |
| Streamed answers are refused | Lab code | Settings, as short rules |

LiteLLM has its own keys, budgets and masking options. The lab uses [its own code](../lab/gateway_plugins.py) for them so that it can run without a database or extra services. A real rollout should look at the built-in versions first.

## What surprised us with agentgateway

- **A key is checked against the name the app asks for, not the provider behind it.** If someone adds an unapproved provider to an app's list of backups, the gateway uses it. That is the `leaky-fallback` fault, and it stopped every app.
- **A failing provider is set aside for a while.** With the short setting used here, one failed request moved an app's traffic to its backup for about a second. So a bad backup list matters every day, not only during an outage. In our run, the same fault also sent everyday requests to a region that was not allowed.
- **A blocked tool request still looks like a success.** The gateway replaces the answer with the words "tool not approved", but the status code stays 200. The sample app rejects it because it cannot read the answer. Check that your app does the same.
- **Masking searches the whole message.** A loose pattern for phone numbers can also hide dates. The lab accepts only numbers that start with `+`, so others get through.

## What the lab cannot tell you

- **`slow-gateway` was not tested on agentgateway.** We found no simple setting that adds a delay. The delay check itself still runs.
- **The delays are not a benchmark.** In the example runs, the slowest 5% of requests took about 40 to 55 ms longer through LiteLLM and 2 to 12 ms longer through agentgateway. That is one short run of each on one small machine, and the LiteLLM figure includes the lab's own code.
- **The model comparison and the retirement drill run only on LiteLLM.**

## See the results

| Run | LiteLLM | agentgateway |
| --- | --- | --- |
| Everything works | [report](../examples/healthy/summary.md) | [report](../examples/agentgateway-healthy/summary.md) |
| An unapproved backup | [report](../examples/leaky-fallback/summary.md) | [report](../examples/agentgateway-leaky-fallback/summary.md) |

Changing gateways counts as a change, so every CLEAR is withdrawn and each app starts again.

## Try another gateway

Write a class like the one in [`lab/agentgateway.py`](../lab/agentgateway.py). It turns the policies into the gateway's own settings, starts it and says what name an app should ask for. Then add it to `GATEWAYS` in `lab/demo.py`.

Run every planted fault before you trust a CLEAR. **If a fault does not stop the apps, the test or the setup is wrong.**
