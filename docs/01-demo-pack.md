# Demo Pack: read this before the call

> Everything the sales rep needs for the 30-minute call with NVIDIA Marketplace: the catalog, the use cases,
> five demo queries with their real answers, and how to run the call.

> **In plain words:** the sales rep doesn't need to understand the code. They need three things: the spreadsheet, five questions to ask live, and what the agent will answer. All three are on this page.

## The catalog

**Download:** [nvidia_marketplace_catalog.xlsx](../catalog/nvidia_marketplace_catalog.xlsx)
**Built from:** the 20 datasheet PDFs, by a plain Python pipeline (no AI)
**Checked:** 44 of 44 hand-checked values correct

How to read it in one minute:

→ **Catalog sheet:** one row per product. Use the filter arrows in the header. Hover any cell to see the file and page.
→ **Empty cell:** the datasheet doesn't say. It never means "No".
→ **Yellow cell:** the value has a condition (for example "without dGPU") or came from the summary text.
→ **Orange cell:** another datasheet disagrees. See the Review sheet.
→ **Review sheet:** 14 things a person should know, the conflicts first.

## Who is on the call, and what each one cares about

| Person | What they care about | What to show them |
|---|---|---|
| Director of Applications Engineering | Accuracy. Will it give a customer a wrong spec? | Sources on every number; the conflict it caught; "not stated" instead of a guess |
| Sales team (2 people) | Faster answers for distributors and customers | The "which product fits" query; the comparison query |

## The use cases

1. **Which product fits my spec?** A customer lists needs (temperature, power supply, cameras, cooling). The agent filters the catalog, and lists near-misses with the exact missing value.
2. **How do two products compare?** Side by side, with the warnings that matter (sparse vs dense TOPS, plate temperature vs air temperature, pin-compatibility).
3. **Where does the datasheet say that?** Any number, with file, page and table row.
4. **Spot the traps.** Two datasheets disagree; a number needs an optional part; a product is end-of-life.
5. **Know what isn't there.** Price, lead time, unstated specs: it says so and says who to ask.

## The five demo queries

<!-- fig: three-questions -->

Each one is a different type. Four of the type names are the ones Rapidflare uses in its own Jetson benchmark
(Rapidbench: Selection, Compare, Absence, Multi-step); the fifth, "where is it in the datasheet", is the third pain
point in the sales rep's message. The answers are the agent's real, recorded output, with the tools it called and the cost:
**[read the 5 answers →](../demo/answers.md)**

| # | Type | The question | What it proves |
|---|---|---|---|
| 1 | Selection | Fanless box, -20 °C, 24 V supply, 2 PoE cameras | One confirmed fit (Vecow EAC-2100); near-misses named with the missing value; the EOL box not recommended |
| 2 | Compare | AGX Orin 64GB vs AGX Orin Industrial for a factory robot | Same hardware, different heat and power limits; warns the TOPS numbers aren't on the same basis |
| 3 | Spec lookup + source | Does the Orin Nano 8GB give 67 TOPS at 15 W? | No: 40 TOPS at up to 15 W; 67 TOPS needs Super mode, up to 25 W; page and row given |
| 4 | Multi-step | NRU-120S TOPS vs its AGX Xavier module | Catches 22 vs 32 TOPS between two datasheets and says to ask |
| 5 | Absence | Price and lead time of the IGX Orin 700 | "Not stated in the datasheet", no invented price |

## How we would roll it out

They named two kinds of user: customers on the website, and their own Sales team. Roll out in that order, the
reverse way round:

1. **Week 1: one product family, internal only.** Their applications engineers "grill the agent" for 30 minutes
   with their hardest real questions. That call is the first evaluation.
2. **Pilot: their Sales team and applications engineers.** Every wrong or weak answer becomes a test question and a
   fix (a registry line, a correction or a tool change). The pass rate is measured before anyone else sees it.
3. **Distributors**, then **the website**, once the scores hold. Decide per audience what they see: for example,
   Review conflicts may stay internal while EOL warnings show to everyone.

## A 30-minute call

| Minutes | What | Point to make |
|---|---|---|
| 0–5 | Their problem in their words | "Your engineers answer the same three questions all day." |
| 5–10 | Open the Excel; hover a cell; open Review | Every value has its page. The catalog flags its own doubts. |
| 10–20 | Queries 1, 3 and 4 live | Real answers, real sources, and it catches a trap. |
| 20–25 | Query 5, then one of *their* questions | It says "not stated" instead of guessing. |
| 25–30 | What happens next | Their full datasheet set, their real customer emails, a pilot. |

## Why us, and not a generic chatbot

→ **A chatbot reads PDFs at question time and can mix up look-alike numbers.** We read them once, check them, and store each number in its own typed column (base vs Super mode, sparse vs dense, air vs chip temperature).
→ **A chatbot answers from text it found.** Our agent answers from a checked catalog, and every number must come from a tool result.
→ **A chatbot can't tell you when two datasheets disagree.** Our Review sheet does, before any customer asks.
→ **Their engineers can fix a value once** (corrections file) and every rebuild keeps it.
→ **The data matters more than the model.** Rapidflare's own Jetson benchmark (Rapidbench, Nov 2026) puts general
  models at roughly 17% with no tools and 48% with web search, against about 92% with a structured catalog. This demo
  shows the same thing on a small scale: a cheap model (GPT-5 mini) answers correctly because the catalog and the
  tools do the hard work.

## Known limits (say them before they ask)

→ The 20 datasheets are short samples. Real 100-page datasheets need more work: see [Limits & v2](08-limits-and-v2.md).
→ No price, stock or lead time: that needs their store or ERP data.
→ The TOPS basis (sparse or dense) is printed for only 3 products, so many TOPS numbers can't be compared exactly.
