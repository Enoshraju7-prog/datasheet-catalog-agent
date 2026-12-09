# Datasheet → Catalog: NVIDIA Marketplace take-home

> Twenty product datasheets (PDF) go in. One Excel catalog comes out, in one run, with **no AI model in the pipeline**.
> Every value points to the file, page and table row it was printed on. A small agent then answers customer questions
> from that catalog only, with sources.

**Demo Pack for the sales rep:** https://datasheet-catalog-demo-pack.vercel.app  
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

| What went wrong | Why | Fix | Status |
|---|---|---|---|
| "Fits" included an EOL box with "Fan/Fanless" cooling | The prompt didn't define "fits" | Rule: every requirement stated and met; hedges go under "possible"; EOL never recommended | ✅ |
| Answer stopped at the step limit | No forced final answer | Final call with tools switched off | ✅ |
| A table row number was flagged as an invented number | Citation "rows 14,18" read as 1418 | Citation-aware grounding check | ✅ |
| Near-miss products were buried in a list of 15 modules | `find_products` listed every product with any missing value, even ones that already failed a stated filter | Only products whose stated values all pass are "not stated" candidates; test added | ✅ |
| 24 V on a 12–24 V input was called a fit without comment | The tool returns ranges, not "at the edge" | `find_products` flags values exactly at the limit ("no margin") and hedges like "Fan/Fanless" | ✅ v2 |
| AI Blox's single Ethernet port was used only sometimes | Depends on whether the model asks for the full product | `find_products` returns related values itself (Ethernet ports next to PoE) | ✅ v2 |
| Claude Desktop answers had no (file p.N) sources | The client's own style beat our instruction | Every value comes with a ready `cite` string, e.g. "(…TX2_datasheet.pdf p.1 row 1)" | ✅ v2 |
| "275 sparse ≈ 138 dense" appeared in an answer | It is a rule of thumb in **our** caveat text, not a datasheet value | Removed: the caveat now only says different bases are not comparable | ✅ v2 |
| Tool replies were large (about 22 KB for one comparison) | `compare_products` returns all ~40 fields; `review_findings` returns all 14 | Key fields by default (6 KB); `review_findings(product=…)` | ✅ v2 |
| "Show me where" was answered with "p.1" only | Nothing told the model to use `get_source` | Rule 12 + tool description: quote the printed text with page and row | ✅ v2 |
| 8 wasted calls on invented fields "name" / "product" | The error did not say what was valid | The error lists the valid field ids and says "use get_product" | ✅ v2 |
| Review findings were called "datasheet entries"; no next step | Nothing said they are our own checks | Each finding comes as "(catalog Review sheet)" with its "what to do" | ✅ v2 |
| Without the kind filter, every bare module came back as a "possible fit" | A module states none of a box's values | Products that state none of several asked values are only counted | ✅ v2 |
| A search for "DDR5" returned 11 LPDDR5 / LPDDR5X products | `contains` was a plain substring match; LPDDR5 is a different standard (a trap Rapidflare's Rapidbench also names) | `contains` must start at a word start; test added | ✅ v2 |
| Claude Desktop answers were right but had no sources, and offered web search | The client's style and the user's preferences beat an MCP server's instructions | Run the demo inside a Claude Desktop Project with the rules ([setup](demo/claude-desktop-project.md)) | ✅ v2 |
| The terminal agent silently lost data: the field menu (13 KB) was cut at 12,000 characters, so `vibration` and 7 other fields were invisible; search returned 30 of 167 hits with no note | A blind character cut in the agent loop, and a hidden cap in `search_text` | Accuracy rule: a tool returns everything or says what it held back. Slim complete menu (8.5 KB), paged search with `total` / `next_offset`, and an explicit "too large" error instead of a cut. Vibration question: 7 calls → 4, $0.021 → $0.011 | ✅ v2 |
| The scored eval: first run 62% (1 run), then 90% (3 runs), then 100% (3 runs) | Of the misses: a real tool bug (yes/no fields are stored as the printed "Yes", so `poe = true` matched nothing and the agent said "nothing fits"); a "none" answer that didn't say 11 products use LPDDR5; one compare that called stated values "not stated" (did not recur in 6 later runs). The rest were my checks being too strict (a "(catalog Review sheet)" source is valid; "do not match" means "differ") | `=` treats Yes / true / 1 alike; `find_products` notes a word found only inside another word (DDR5 inside LPDDR5); scorer accepts those phrasings. Each fix has a test. 39 runs is a small sample: it shows the known traps are handled, not that the agent never errs | ✅ v2 |
| The model added its own requirement ("PoE budget ≥ 30 W") and so found no fit | Nothing forbade it | Rule 6: only the requirements the user stated | ✅ v2 |
| Asked about a product that came in a new zip, the agent said its "Radar Interface" was "not stated", though the PDF prints "2x CAN-FD" | `get_source` only looked up names in the field registry; a new attribute name is kept as text, under another key | `get_source` also finds printed names that are not catalog columns yet, and says so. Test added; the same question now answers with page and row | ✅ v2 |
| A re-run of the eval scored 79%: 8 runs had no answer at all | Azure refused requests ("429: token rate limit exceeded") or timed out; the agent never got to answer, and all 31 answered runs passed | The client retries up to 6 times and waits as Azure asks; the eval runs 3 questions at a time, not 4, and labels a refused request as such. Re-run: 39 / 39 | ✅ v2 |
| In the recorded Q4 answer, the first line calls the Xavier module's 32 TOPS "(INT8)", but its datasheet prints only "32 TOPS" (the answer's own evidence line says the basis is not stated) | The grounding check verifies numbers, not the labels next to them; the model carried "INT8" over from the box | Open: extend the check to basis labels (INT8, sparse, dense) next to a number. The Demo Pack's short answer does not repeat the label | ⬜ |
| Q4 once skipped citing the "module inside the box" link | The answer depended on the model | A box-vs-module conflict finding now carries the "built on" link with its own source; the answer cites it. Test added | ✅ v2 |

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
