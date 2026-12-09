# Datasheets in, one catalog out

> NVIDIA Marketplace's applications engineers answer the same three questions all day: *which product fits my spec,
> how do these two compare, and where does the datasheet say that?* This project turns 20 product datasheets into one
> Excel catalog where every value points to its page, then shows an agent answering those questions from it, with sources.

## The idea in one picture

```mermaid
flowchart LR
  P["20 datasheet PDFs"] --> PL["Pipeline<br/>plain Python, no AI"]
  PL --> X["One Excel catalog<br/>591 values, each with file + page"]
  X --> T["7 read-only tools"]
  T --> Q["Agent answers<br/>with sources"]
  X --> R["Review sheet<br/>conflicts, gaps, EOL"]
```

→ **The pipeline has no AI in it.** Same PDFs, same catalog, every time. A test fails if an AI library is imported.
→ **Every number has proof.** File, page, table row and the exact printed text.
→ **The agent can only read.** It picks a tool; the tool reads the Excel; the answer must cite the page.
→ **It says "not stated" instead of guessing.** Price, lead time, a missing spec: it says so and suggests who to ask.

## The whole project on one page

<!-- fig: overview -->

> **In plain words:** think of a card catalog for electronics. Twenty product brochures go in; one tidy spreadsheet comes out, and every number in it has a sticky note saying which brochure and which page it came from. Then an assistant answers customer questions by looking things up in that spreadsheet, never from memory.

## Start here

| If you are… | Read |
|---|---|
| The sales rep, before the call | [Demo Pack](01-demo-pack.md) → [5 demo queries](../demo/answers.md) → [Questions & assumptions](02-questions-and-assumptions.md) |
| An engineer reviewing the code | [Architecture](03-architecture.md) → [Pipeline](04-pipeline.md) → [Testing & findings](07-testing-and-findings.md) |
| Curious what comes next | [Limits & v2](08-limits-and-v2.md) |
