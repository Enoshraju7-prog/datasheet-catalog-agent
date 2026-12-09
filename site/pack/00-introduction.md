# Datasheet catalog and agent

> A demo pack for the NVIDIA Marketplace call: one checked catalog built from their 20 Jetson datasheets, and an agent that answers spec questions with the page each number comes from.

> **Reviewing this take-home for Rapidflare?** This site is written for the sales rep, so it stays short. The code is [on GitHub](https://github.com/Enoshraju7-prog/datasheet-catalog-agent). The architecture, the pipeline, the tests and [what changed in v2](https://datasheet-catalog-agent.vercel.app/whats-new/) are on the [engineering site](https://datasheet-catalog-agent.vercel.app/).

NVIDIA Marketplace's applications engineers answer the same questions every day: which product fits this spec, how do these two compare, and where does the datasheet say that? Customers on their website find it hard to choose, so they email instead.

This demo turns their 20 datasheets into one Excel catalog, with no AI in that step. An agent then answers questions from that catalog only, and gives the source of every number.

<!-- fig: catalog-preview -->

## What you can show

- **The catalog.** 20 products, 591 values, and each value has its file, page and table row. See [Open the catalog](01-open-the-catalog.md).
- **The agent.** Questions in plain English; answers with sources; "not stated" instead of a guess. See [Ask the agent](02-ask-the-agent.md).
- **The proof.** 44 of 44 hand-checked values are correct, and 39 of 39 agent test runs passed. See [How accurate is it?](06-accuracy.md).

## Before the call, read these

1. [Use cases](03-use-cases.md): the five questions, who is on the call, and why this beats a chatbot.
2. [Demo queries](04-demo-queries.md): five questions with the answers the agent gave.
3. [Questions and assumptions](../../docs/02-questions-and-assumptions.md): what to ask the prospect.
4. [Limits](07-limits.md): what to say before they ask.

Engineers: the code and README are [on GitHub](https://github.com/Enoshraju7-prog/datasheet-catalog-agent); architecture, code tour and test findings are on the [engineering site](https://datasheet-catalog-agent.vercel.app/).
