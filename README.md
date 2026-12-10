# Datasheet → Catalog: NVIDIA Marketplace take-home

> Twenty product datasheets (PDF) go in. One Excel catalog comes out, in one run, with **no AI model in the pipeline**.
> Every value points to the file, page and table row it was printed on. A small agent then answers customer questions
> from that catalog only, with sources.

**Demo Pack for the sales rep:** https://datasheet-catalog-demo-pack.vercel.app  
**Videos (about 5 min each):** [Loom 1, solution walkthrough](https://www.loom.com/share/63577d9f24154a9ba0e7e1f24058693a) · [Loom 2, the demo call](https://www.loom.com/share/d596ec68f37448d3a005d54fed9ace2f)  
**Full engineering record:** https://datasheet-catalog-agent.vercel.app, including [what changed in v2](https://datasheet-catalog-agent.vercel.app/whats-new/) and [the automation, run on a real messy zip](https://datasheet-catalog-agent.vercel.app/automation/)  
**The catalog:** [`catalog/nvidia_marketplace_catalog.xlsx`](catalog/nvidia_marketplace_catalog.xlsx)  
**Author:** Enosh RD · Rapidflare Forward Deployed Engineer take-home · v2, December 2026

## Results (v2)

| What | Result |
|---|---|
| PDFs read | 20 of 20 → 20 products |
| Spec-table rows read | 466 of 466, 0 read problems |
| Values in the catalog | 591, every one with file + page (+ table row when it came from a table) |
| Hand-checked values ([`evals/golden_values.csv`](evals/golden_values.csv)) | **44 / 44 correct** |
| Problems the pipeline flagged itself (Review sheet) | 14: 1 conflict, 5 warnings, 4 gaps, 4 info |
| Tests | 47 passing (`uv run pytest`), including 3 that build PDFs in other layouts |
| Agent eval, scored by code ([`evals/agent_eval_report.md`](evals/agent_eval_report.md)) | **39 / 39 runs pass**: 13 questions in Rapidflare's 6 query types × 3 runs. First honest run: 62% (see part 5) |
| Demo queries answered by the agent | 5 / 5, no number that a tool did not return ([`demo/answers.md`](demo/answers.md)) |
| AI cost | Pipeline: $0 (no AI). Agent: about $0.05 for all 5 demo queries (GPT-5 mini) |
| Same PDFs → same catalog | Yes. Content fingerprint `6fe24ec09ec55dae` |

## 1. How to run it

You need Python 3.12+ and [uv](https://docs.astral.sh/uv/). The finished catalog is in the repo, so **asking
questions needs no PDFs**. The 20 datasheet PDFs are only needed to rebuild the catalog (they are not in this repo).

```bash
git clone https://github.com/Enoshraju7-prog/datasheet-catalog-agent && cd datasheet-catalog-agent
uv sync
```

### A. Ask in Claude Desktop: no API key needed

1. Add the tool server to `~/Library/Application Support/Claude/claude_desktop_config.json` (use your real repo path),
   then quit and reopen Claude Desktop:
   ```json
   { "mcpServers": { "nvidia-marketplace-catalog": {
       "command": "uv", "args": ["run", "--directory", "/path/to/datasheet-catalog-agent", "catalog-mcp"] } } }
   ```
2. Make a Claude Desktop **Project** and paste the rules from [`demo/claude-desktop-project.md`](demo/claude-desktop-project.md)
   into its instructions. Without them, Claude Desktop tends to drop the page sources.
3. In a chat inside that project, ask: *"Which fanless boxes work at −20 °C from a 24 V supply?"*

### B. Ask in a terminal: needs one OpenAI or Azure OpenAI key

```bash
cp .env.example .env         # paste ONE key; spending is capped by AI_SPEND_CAP_USD
uv run ask "Does the Jetson Orin Nano 8GB give 67 TOPS at 15 W?"
uv run eval-agent            # 13 questions x 3 runs, checked by code -> evals/agent_eval_report.md (about $0.27)
```

### C. Check and rebuild the catalog: no AI, no key

```bash
uv run pytest                # 47 tests (5 of them need the PDFs and are skipped without them)
uv run check-catalog         # 44 hand-checked values; uses the PDFs in data/datasheets/ if present, else the saved Excel
unzip -j fde-datasheets.zip -d data/datasheets   # the 20 PDFs from the brief (not in this repo)
uv run build-catalog         # 20 PDFs in data/datasheets/ -> catalog/nvidia_marketplace_catalog.xlsx
uv run demo                  # build -> ask the 5 demo queries -> demo/answers.md (needs the PDFs and a key)
```

### D. New datasheets: one command from a zip to a ready agent

receive → build → check → agent check → switch the agent → `READY.md`
([step by step, on a real messy zip](https://datasheet-catalog-agent.vercel.app/automation/)).

```bash
uv run ingest fde-datasheets.zip  # the brief's zip as it is: 20 PDFs -> 20 products, fingerprint 6fe24ec09ec55dae
uv run ingest datasheets.zip  # any zip: every file left out is listed with its reason; the agent switches only if all checks pass
uv run ingest --reset         # back to the committed catalog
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

**Tested on one real NVIDIA datasheet** (the public *Jetson AGX Orin Series Technical Brief*, 21 pages; not in the repo):

- Its specs sit in a **side-by-side table** (32GB | 64GB, e.g. 200 vs 275 TOPS) and a dev-kit table. One PDF holds several products, and the columns are products. My reader expects one product per PDF, with specs as rows.
- **v1 crashed the whole run** on it, and it read one paragraph on page 13 as a spec row ("CPU, and GPU. | With | VPI algorithm").
- **Fixed in v2:** only tables that start with the "Spec type | Attribute | Value" header count, and a file in an unknown layout is **skipped and listed on Review** ("Layout not recognised … NOT in the catalog"). The other 20 still build, with the same fingerprint. Three tests make PDFs in other layouts to prove it.
- Still not done, on purpose: a second reader for side-by-side tables. That is real work per layout (see the automation plan).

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

**What I would change about the structure**

- **Split the Catalog sheet by kind.** 68% of its cells are empty: modules leave 75% of the columns empty, partner
  systems 45%. 46 columns are stated only by systems (input voltage, PoE, I/O) and 18 only by modules (CUDA cores,
  TTP). A *Modules* sheet and a *Systems* sheet, linked through Relations, would be easier to read and filter. The
  Facts sheet would stay as it is.
- **Add a variant (SKU) level.** One row per product works here because each PDF is one product. Real datasheets
  print several SKUs side by side (32GB | 64GB), so the key should become family → SKU, with values on the SKU.
- **Make mode a dimension, not a column pair.** Base and Super-mode TOPS are two columns today. With more power
  modes, the value + condition rows on the Facts sheet should be the source of truth, and the Catalog a view of one
  mode.
- **A database at scale.** At thousands of products, SQLite or DuckDB holds the Facts; the Excel becomes an export.

**Agent (from testing with real questions)**

| Kind | What went wrong | Fix |
|---|---|---|
| Fits my spec | "Fits" included an EOL box with "Fan/Fanless" cooling | Every requirement stated and met; EOL never recommended |
| Compare | One comparison returned about 22 KB | Key fields by default (6 KB) |
| Conflict | Q4 once skipped the "module inside the box" link | The finding carries the link with its source; test added |
| Where is it | "Show me where" got only "p.1" | Quote the printed text with page and row |
| Not stated | Said "Radar Interface" was not stated; the PDF prints "2x CAN-FD" | `get_source` also finds new printed names; test added |
| Score | First run 62%, then 90%, then 39 / 39. Misses: a real bug (PoE "Yes" vs `true`), two weak answers, and my scorer being too strict | Each fix has a test |
| ⬜ Open | Q4 called the module's 32 TOPS "(INT8)"; its datasheet prints no basis | Next: check basis labels, not only numbers |

Full test results (all 22 issues): [Testing & findings](docs/07-testing-and-findings.md#every-agent-issue-from-testing-full-table).

## 6. What I would automate to do this for many companies

**Already built:** `uv run ingest datasheets.zip` takes a zip of datasheets to a checked catalog and an agent that is
ready to answer: every file left out is listed with its reason, the build uses no AI, every value and tool is
checked, the agent is tested on questions generated from the new catalog, and it goes live only if all of that
passes ([run on a real, messy zip](https://datasheet-catalog-agent.vercel.app/automation/)).

**Where a person still spends the time for each new company, and the plan for each**

| Today a person… | Plan | The rule that stays |
|---|---|---|
| writes a reader for each new layout | sort PDFs by layout first; keep a small library of readers (spec table, side-by-side table…); unknown layouts go to a review queue | never crash: a file it cannot read is skipped and reported |
| maps new printed names to fields ("TDP" → power max) | an LLM suggests `fields.csv` rows once, offline; an engineer approves them | no AI between PDF and Excel |
| reads the Review sheet | a review queue: conflicts and gaps become tasks for the customer's engineers, and their answers become `corrections.csv` lines | every fix has a reason, a page and a name |
| checks accuracy by hand | golden values grow from approved corrections; every rebuild is scored, and a new PDF hash triggers a rebuild and a diff | a number on every run: "N of M correct" |

The code is shared across companies; each company gets a small config (`fields.csv`, `corrections.csv`, golden
values). Business data such as price, stock and lead time is joined by part number from their own systems. More:
[Catalog design & automation](docs/10-design-and-automation.md).

## Repo layout

```text
src/catalog/        THE PIPELINE (no AI): read_pdf → summary → fields + parse → link → checks → write_excel; build.py runs it
src/agent/          THE AGENT: tools.py (7 read-only tools), mcp_server.py, agent.py (loop), llm.py, prompt.py, demo.py
config/             fields.csv (field registry), corrections.csv (human fixes)
catalog/            nvidia_marketplace_catalog.xlsx (the output)
evals/              golden_values.csv (44 hand-checked values) + check_catalog.py
demo/               queries.json (the 5 demo queries) + answers.md (the agent's recorded answers)
docs/ + site/       the website (Demo Pack and how it works), built from these Markdown files
tests/              47 tests
```

## AI tools I used

I used Claude Code as a pair programmer for much of the code and the docs. The catalog design, the golden values
(checked by hand against the PDFs) and the review of every answer are mine.
