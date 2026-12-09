# The agent

> A small agent that answers customer questions using only the catalog. The model chooses which tool to call;
> the tools read the Excel and return values with their sources; the answer must cite them.

## How it works, in one picture

<!-- fig: agent-loop -->

> **In plain words:** the model is good at understanding a question and writing a clear answer, but it isn't trusted with the facts. It can only ask for a lookup; our code does the lookup, and checks the answer afterwards.

## The seven tools

All in [`src/agent/tools.py`](../src/agent/tools.py). All read-only.

| Tool | What it returns | Sheet it reads |
|---|---|---|
| `list_fields` | Every field the catalog can answer, with unit and meaning | Fields |
| `find_products(filters, kind)` | Matches, plus **possible fits** (pass every stated value, but don't state one requirement). Flags values exactly at the limit and hedges ("Fan/Fanless"), and adds related values (Ethernet ports next to PoE) | Facts |
| `get_product(name)` | Every stated value with its citation, the product's links, and its Review findings | Facts, Relations, Review |
| `compare_products(names, fields)` | Side by side on the key fields, "not stated" where a datasheet is silent, plus links and warnings when TOPS bases differ | Facts, Relations, Review |
| `get_source(product, field)` | File, page, table row and the exact printed text | Facts |
| `search_text(query)` | Products whose printed text contains all the words | Facts |
| `review_findings(severity, product)` | The Review sheet, each finding with "what to do", cited as (catalog Review sheet) | Review |

Some values come with a built-in caveat, so the model can't miss it: TTP and TJ are module limits, not air
temperatures; base and Super mode differ; sparse and dense TOPS differ.

## The rules the model gets

From [`src/agent/prompt.py`](../src/agent/prompt.py), in short:

Every value a tool returns carries a ready citation, `"cite": "(file p.N row R)"`, so the model only has to copy it.

1. Use only the tools. Never answer a spec from memory, never add a fact no tool returned.
2. Every number is followed by its `cite`.
3. Not stated → say "not stated in the datasheet", with no source. Never guess, never "No".
4. Say the condition with the number (Super mode, sparse, without dGPU, air vs chip temperature).
5. Pass on Review findings (conflict, EOL, gap), cited as (catalog Review sheet), with their "what to do".
6. For "which fits", put every requirement in one search and name every product it returns, including the possible fits.
7. For mode-dependent values, give each mode with its power.
8. "Fits" means every requirement is stated and met. A value exactly at the limit still fits ("no margin"). Hedges ("Fan/Fanless") or unstated values are "possible, check with the vendor". Never recommend EOL for new designs.
9. Use related stated values to rule things out (one Ethernet port can't power two PoE cameras).
10. When comparing, check relations (pin-compatible, shared module).
11. Direct answer first, about 150 words.
12. "Where / show me" → `get_source`, quoting the printed text with page and row. A known product → `get_product` directly.
13. Not in the catalog (price, stock, lead time) → say so, and say who can answer: NVIDIA sales or an authorised distributor. No web search offers.

## Guard rails in our own loop

[`src/agent/agent.py`](../src/agent/agent.py) adds what a prompt alone can't guarantee:

→ **Bounded:** at most 8 tool steps; then the model must answer with tools switched off.
→ **Errors are fed back:** a bad tool call returns the error to the model so it can retry, not crash.
→ **Grounding check:** every number in the answer must appear in some tool result (citations like "p.1 row 16" are ignored). Anything else is printed as "numbers not found in tool results" for a person to check.
→ **Cost log and cap:** every call is logged to `runs/llm-calls.jsonl`; the run stops at the cap (`AI_SPEND_CAP_USD`, default $2).

## Why GPT-5 mini and not a bigger model

The mistakes found in testing were in the prompt rules and the tools, not the model's intelligence. A cheap model that
answers correctly shows the tools and checks are doing the work. The model is one setting in `.env`; switching needs
no code change. All 5 demo queries together cost about $0.05.

## Why MCP as well

Claude Desktop can use the same seven tools through [`mcp_server.py`](../src/agent/mcp_server.py), with no key and no
code of ours in the loop. It shows the catalog works with any client that speaks MCP. The trade-off: in Claude Desktop
our grounding check and cost log don't run.
