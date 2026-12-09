# Architecture

> Two separate halves. The pipeline builds the catalog once, with no AI. The agent only reads the finished catalog
> through seven read-only tools. The "brain" can change (GPT-5 mini or Claude); the facts stay the same.

## The whole picture

<!-- fig: two-lanes -->

> **In plain words:** there are two jobs. Job one turns the PDFs into a spreadsheet: plain code, no AI, done once. Job two answers questions: an AI decides *which lookup* to do, but the lookup itself is plain code reading the spreadsheet. You can swap the AI; the spreadsheet stays the same.

## The two halves

```mermaid
flowchart TD
  subgraph B["1 · Build: no AI"]
    P["20 PDFs"] --> PL["src/catalog<br/>6 steps, plain Python"]
    K["config/fields.csv<br/>config/corrections.csv"] --> PL
    PL --> X["catalog/nvidia_marketplace_catalog.xlsx"]
  end
  subgraph A["2 · Answer: AI picks tools"]
    X --> T["src/agent/tools.py<br/>7 read-only tools"]
    T --> L1["Terminal: uv run ask<br/>our loop + GPT-5 mini"]
    T --> L2["Claude Desktop<br/>through the MCP server"]
  end
```

**Why split it like this?** The brief forbids AI in the pipeline, and it's also the safer design: the catalog can be
checked once (44/44 hand-checked values, 43 tests) and then trusted. The agent can't change it.

## What happens when someone asks a question

```mermaid
sequenceDiagram
  participant U as You
  participant L as Loop (agent.py or Claude Desktop)
  participant M as Model (GPT-5 mini or Claude)
  participant T as tools.py
  participant X as Excel (Facts, Fields, Relations, Review)
  U->>L: "Does the Orin Nano 8GB give 67 TOPS at 15 W?"
  L->>M: question + rules + tool menu
  M->>L: please run get_product("Jetson Orin Nano 8GB")
  L->>T: run it (on your machine)
  T->>X: read the rows
  X-->>T: values + file, page, row
  T-->>L: JSON result
  L->>M: here is the result
  M->>L: answer, citing the pages
  L->>U: answer (+ grounding check in the terminal)
```

→ **The model only asks.** Our Python decides what runs, and every tool only reads.
→ **The model never sees the whole Excel.** Only the small results the tools return.
→ **The loop is bounded.** At most 8 tool steps, then a final answer is forced.
→ **The terminal loop checks every number** in the answer against the tool results, and logs the cost.

## Two ways in, same toolbox

| | Terminal (`uv run ask`) | Claude Desktop |
|---|---|---|
| Model | GPT-5 mini (OpenAI or Azure key in `.env`) | Whichever Claude model is picked |
| Loop | Ours: `src/agent/agent.py` | Claude Desktop's |
| Tools | The 7 Python functions, called directly | The same 7, through `src/agent/mcp_server.py` |
| Rules | `src/agent/prompt.py` | The same text, sent as the server's instructions |
| Grounding check and cost log | Yes | No (Claude Desktop runs its own loop) |

**MCP** is only a plug: it lets another app (Claude Desktop) open our toolbox. There is no AI inside the MCP server.

## What stays on your machine

→ The PDFs, the Excel and the tools all stay local.
→ Only the question and the small tool results go to the model provider.
→ The PDFs are never committed (the brief says they aren't needed).
