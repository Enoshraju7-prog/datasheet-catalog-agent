# Datasheet → Catalog: NVIDIA Marketplace take-home

> Twenty product datasheets (PDF) go in. One Excel catalog comes out, in one run, with **no AI model in the pipeline**.
> Every value points to the file, page and table row it was printed on. A small agent then answers customer questions
> from that catalog only, with sources.

**Website (Demo Pack + how it works):** https://datasheet-catalog-agent.vercel.app
**The catalog:** [`catalog/nvidia_marketplace_catalog.xlsx`](catalog/nvidia_marketplace_catalog.xlsx)
**Author:** Enosh RD · Rapidflare Forward Deployed Engineer take-home · v1, December 2026

## Results (v1)

| What | Result |
|---|---|
| PDFs read | 20 of 20 → 20 products |
| Spec-table rows read | 466 of 466, 0 read problems |
| Values in the catalog | 591, every one with file + page (+ table row when it came from a table) |
| Hand-checked values ([`evals/golden_values.csv`](evals/golden_values.csv)) | **44 / 44 correct** |
| Problems the pipeline flagged itself (Review sheet) | 14: 1 conflict, 5 warnings, 4 gaps, 4 info |
| Tests | 28 passing (`uv run pytest`) |
| Demo queries answered by the agent | 5 / 5, no number that a tool did not return ([`demo/answers.md`](demo/answers.md)) |
| AI cost | Pipeline: $0 (no AI). Agent: about $0.05 for all 5 demo queries (GPT-5 mini) |
| Same PDFs → same catalog | Yes. Content fingerprint `6fe24ec09ec55dae` |

## 1. How to run it

You need Python 3.12+ and [uv](https://docs.astral.sh/uv/). Put the 20 datasheet PDFs in `data/datasheets/`
(they are not in this repo).

```bash
uv sync                      # install
uv run build-catalog         # 20 PDFs -> catalog/nvidia_marketplace_catalog.xlsx (no AI, no key needed)
uv run check-catalog         # score the catalog against the 44 hand-checked values
uv run pytest                # 28 tests, including "no AI library is imported by the pipeline"
```

**Optional: ask the catalog questions.** The agent needs one OpenAI or Azure OpenAI key (see `.env.example`).

```bash
cp .env.example .env         # paste one key; spending is capped (AI_SPEND_CAP_USD, default $2)
uv run ask "Does the Jetson Orin Nano 8GB give 67 TOPS at 15 W?"
uv run demo                  # end to end: build the catalog -> ask the 5 demo queries -> write demo/answers.md
```

**Or use it from Claude Desktop** (no key needed; Claude does the thinking, our tools give the facts).
Add this to `~/Library/Application Support/Claude/claude_desktop_config.json`, then restart Claude Desktop:

```json
{ "mcpServers": { "nvidia-marketplace-catalog": {
    "command": "uv", "args": ["run", "--directory", "/path/to/this/repo", "catalog-mcp"] } } }
```

## 2. The whole workflow

```mermaid
flowchart TD
  P["20 datasheet PDFs"] --> R["1 · read_pdf.py<br/>title, summary, spec table + page/row"]
  R --> S["2 · summary.py<br/>a few careful rules on the summary text"]
  R --> F["3 · fields.py + parse.py<br/>field registry: printed name → field, unit, type"]
  S --> L["4 · link.py<br/>box → module, module → family"]
  F --> L
  L --> C["5 · checks.py<br/>min ≤ max, Super ≥ base, box vs module,<br/>summary vs table, EOL, gaps"]
  K["config/corrections.csv<br/>human fixes, re-applied every run"] --> C
  C --> X["6 · write_excel.py<br/>Catalog · Facts · Relations · Review · Fields · About"]
  X --> G["evals: 44 hand-checked values<br/>uv run check-catalog"]
  X --> T["src/agent/tools.py<br/>7 read-only tools"]
  T --> A1["uv run ask / demo<br/>our agent loop + GPT-5 mini"]
  T --> A2["MCP server<br/>Claude Desktop"]
```

Steps 1–6 are the pipeline: plain Python, no AI (a test checks the imports). AI appears only in the agent, which reads
the finished Excel through read-only tools and must cite the file and page for every number.

## 3. The catalog format, and why

One Excel file, six sheets. Each sheet answers one question a reader has.

| Sheet | One row per | Why it exists |
|---|---|---|
| **Catalog** | product (20) | The sales and applications view: filter and compare. Units are in the headers, ranges split into min/max, every cell has a hover note with its source. |
| **Facts** | value (591) | The proof: value, unit, condition, the exact printed text, file, page, table row, and *how* it was found (table, summary, derived, corrected). Nothing is lost here, even fields not shown on Catalog. |
| **Relations** | link (29) | Which box is built on which module, module families, pin-compatibility, separate SKUs. |
| **Review** | finding (14) | Conflicts, warnings and gaps the checks found. A person reads this first. |
| **Fields** | column (88) | The data dictionary: what each column means, its unit, how many products state it, and which customer question it answers. |
| **About** | — | How to read the file, the pipeline version, the content fingerprint and the SHA-256 of every input PDF. |

**The design choices that matter most:**

- **One row per product, one unit per column.** A filter like "TOPS ≥ 100" only works if every cell in the column is a number in the same unit.
- **Look-alike numbers get their own columns.** Base TOPS vs Super-mode TOPS, the TOPS basis (sparse/dense, as printed), FP4 TFLOPS vs INT8 TOPS, device air temperature vs the module's junction (TJ) and plate (TTP) limits, the module power envelope vs a box's input voltage. Mixing any of these gives a customer a wrong answer.
- **Empty means "not stated in the datasheet", never "No".** The pipeline never guesses.
- **The table wins.** The summary sentence only fills gaps; if it disagrees with the table, both are kept and the cell goes on the Review sheet.
- **Colours:** yellow = the value has a condition (for example "without dGPU") or came from the summary; orange = another datasheet disagrees.
- **A field registry** ([`config/fields.csv`](config/fields.csv)) maps each printed attribute name to a field, type and unit. An attribute the registry does not know is kept as text and listed on Review, never dropped.
- **Corrections are permanent.** A human fix goes in [`config/corrections.csv`](config/corrections.csv) and is re-applied on every run, so rebuilding never loses it.

## 4. Where extraction fell short, what would break, and where an LLM would help

**Where it fell short on these 20 PDFs**

- **The summary rules are brittle.** Price, part numbers, "up to 125 W without dGPU", lifecycle year and the sparse/dense basis come from a few regular expressions on the summary sentence. They work on these sentences; a reworded sentence would be missed (it would show as a gap, not a wrong value).
- **One check is only a keyword.** The IGX Orin 700 "1,705 TOPS" warning fires because the description says "dGPU". It is honest about the doubt, but it is not understanding.
- **Some names don't resolve.** "Jetson T5000" and "Jetson Orin NX 8GB" are named in other datasheets but are not products in this set. They are listed on Review with the closest match, not linked.
- **A box that names only a module family** (Vecow EAC-2100 → "Xavier NX") is compared with the only module of that family in the set. The 8 GB vs 16 GB warning may be a different module variant, not an error.
- **The TOPS basis is stated for only 3 of the 15 products that print TOPS.** The catalog can't make the others comparable; it says so.

**What would break with a different layout**

- The reader expects **one ruled spec table per page** (pdfplumber finds it by its lines). Real NVIDIA datasheets are 50–100 pages with many tables, footnotes, and one column per SKU. Those would need table detection by headings, multi-column variants and footnote handling.
- **Scanned PDFs** (no text layer) would need OCR, which is itself a model.
- **New attribute names or units** ("TDP", "15W-25W", "Operating temperature (ambient)") would not match the registry. They would be kept as text and listed on Review, not lost, but someone must map them.
- A table that **continues onto the next page** would be read as two tables.

**Where an LLM would have helped (outside the pipeline, behind the same checks)**

- **Suggesting registry rows** for unknown attribute names ("TDP" → `power_max`), which a person approves in `fields.csv`.
- **Reading free text**: summary sentences, footnotes and conditions ("measured at 25 °C", "with dGPU"), where my regex rules are weakest.
- **Drafting golden values** from a page image for a person to confirm.

In every case the LLM proposes, the same parsers and checks verify, and a person approves the change. The catalog
never gets a value that no rule or person accepted.

## 5. What I noticed reviewing my own catalog and agent, and what I'd change

**Catalog**

- First score was 43/44. The one miss was my own typing in the golden file (a missing space in a wrapped
  vibration string), not the pipeline. Now 44/44.
- The Review sheet caught the two real traps in the set: the NRU-120S prints 22 TOPS while its AGX Xavier module
  prints 32, and the IGX Orin 700's 1,705 TOPS may need the optional discrete GPU. Neither is "fixed"; both go to the
  sales rep as questions.
- The 12 products without a stated TOPS basis are one grouped finding, not 12 rows, so the real problems stay visible.

**Agent (from testing with real questions)**

| What went wrong | Why | Fix | Status |
|---|---|---|---|
| "Fits" included an EOL box with "Fan/Fanless" cooling | The prompt didn't define "fits" | Rule: every requirement stated and met; hedges go under "possible"; EOL never recommended | ✅ |
| Answer stopped at the step limit | No forced final answer | Final call with tools switched off | ✅ |
| A table row number was flagged as an invented number | Citation "rows 14,18" read as 1418 | Citation-aware grounding check | ✅ |
| Near-miss products were buried in a list of 15 modules | `find_products` listed every product with any missing value, even ones that already failed a stated filter | Only products whose stated values all pass are "not stated" candidates; test added | ✅ |
| 24 V on a 12–24 V input was called a fit without comment | The tool returns ranges, not "at the edge" | Tool should flag edge values | ⬜ v2 |
| AI Blox's single Ethernet port was used only sometimes | Depends on whether the model asks for the full product | Tool should return related values itself | ⬜ v2 |
| Claude Desktop answers had no (file p.N) sources | The client's own style beat our instruction | Return a ready citation string with every value | ⬜ v2 |
| "275 sparse ≈ 138 dense" appeared in an answer | It is a rule of thumb in **our** caveat text, not a datasheet value | Label it as our estimate | ⬜ v2 |
| Tool replies were large (about 22 KB for one comparison) | `compare_products` returns all ~40 fields; `review_findings` returns all 14 | Key fields by default; filter findings by product | ⬜ v2 |

## Repo layout

```text
src/catalog/        THE PIPELINE (no AI): read_pdf → summary → fields + parse → link → checks → write_excel; build.py runs it
src/agent/          THE AGENT: tools.py (7 read-only tools), mcp_server.py, agent.py (loop), llm.py, prompt.py, demo.py
config/             fields.csv (field registry), corrections.csv (human fixes)
catalog/            nvidia_marketplace_catalog.xlsx (the output)
evals/              golden_values.csv (44 hand-checked values) + check_catalog.py
demo/               queries.json (the 5 demo queries) + answers.md (the agent's recorded answers)
docs/ + site/       the website (Demo Pack and how it works), built from these Markdown files
tests/              28 tests
```

## AI tools I used

I used Claude Code as a pair programmer for much of the code and the docs. The catalog design, the golden values
(checked by hand against the PDFs) and the review of every answer are mine.
