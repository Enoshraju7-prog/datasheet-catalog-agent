# Catalog design, and automating it for many companies

> Two of the things this work is judged on, answered in short points: how I designed the catalog,
> and what I would automate if I had to do this for many companies.

> **In plain words:** the catalog is one row per product, with real numbers you can filter on, and a source behind every value. To do this for many companies, the code stays the same and only a small config changes per company. AI helps write that config, a person approves it, and the pipeline itself never uses AI.

## 1. How I designed the catalog

**The idea:** one row per product. Every number is a real number you can filter on, and every value can be traced back to its source.

**Six sheets, each with one job**

| Sheet | What it holds | Why |
|---|---|---|
| **Catalog** | 20 rows × 79 columns, in 13 groups (Identity, Performance, Power, Thermal, I/O, …) | The sheet a person or the agent filters and compares |
| **Facts** | 590 rows: one per value, with file, page, table row, the printed text and the method | The proof behind every cell |
| **Relations** | 28 links, e.g. "built on module X", "pin-compatible with Y" | Lets the agent check a box against the module inside it |
| **Review** | 14 findings: conflicts, EOL, gaps | Honest about what is wrong or missing |
| **Fields** | 86 fields, with unit, type and a "why it matters" line | The design decisions, written down |
| **About** | Version, run time, SHA-256 of each PDF | Proves which PDFs made this file |

**Five design decisions**

1. **Unit in the column name, number in the cell.** "Power envelope max (W)" holds `60`, not "60 W", so Excel can sort and filter it.
2. **Ranges split in two.** "15–60 W" becomes a min column and a max column, so "fits in 25 W?" is a simple filter.
3. **Conditions get their own columns.** Base vs Super-mode TOPS, sparse vs dense, device air temperature vs module chip temperature (TJ). Mixing them would give wrong comparisons, and it is the main trap in these datasheets.
4. **Empty means "not stated".** Never "no", never zero. A Yes/No field only holds "Yes" when the datasheet prints it.
5. **Not everything goes on the main sheet.** Marketing rows such as "Partner programs" stay in Facts only, so the Catalog stays readable.

**What I would change after reviewing my own catalog**

- 79 columns is wide, and 1,069 of the 1,580 cells (about 68%) are empty, because modules and boxes have different specs.
- Better: two tabs, **Modules** and **Systems**, each showing only the columns that apply to it.

## 2. A realistic plan to automate this for many companies

**What already scales** (more in [Limits & v2](08-limits-and-v2.md)):

- **Shared code, a small config per customer:** `fields.csv`, `corrections.csv` and golden values.
- **A review queue instead of a spreadsheet:** conflicts and gaps become tasks for the customer's engineers.
- **A database** once a catalog has thousands of products; the Excel becomes an export.
- **Rebuild on change:** a new PDF hash triggers a rebuild, a re-score and a diff.
- **Join business data** (price, stock, lead time) by part number.

**Where a person still spends the time for each new company, and how to automate it**

| Today it takes a person | How to automate it | The rule that stays |
|---|---|---|
| **Writing a reader for each new layout.** A real NVIDIA technical brief has products side by side in one table and pages of prose, so v1 cannot read it. | Sort PDFs by layout first. Keep a small library of readers (spec table, comparison table, …). Unknown layouts go to the review queue. | Never crash: one bad file is skipped and reported |
| **Mapping printed names to fields**, e.g. "TDP" → power max | An LLM *suggests* the `fields.csv` rows once, offline. An engineer approves them. | The pipeline stays rule-based: no AI between PDF and Excel |
| **Checking accuracy** | Create golden values automatically from approved corrections, and score every rebuild | A number on every run: "N of M correct" |

## 3. Built: one command from a zip of datasheets to an agent ready to answer

A new customer (or a new batch of PDFs) should not need an engineer at a terminal running five steps. So the steps
are one command, and the agent is switched to the new catalog **only if every check passes**:

```bash
uv run ingest datasheets.zip        # receive -> build -> check -> agent check -> activate -> READY.md
uv run ingest --reset               # back to the committed catalog
```

| Stage | What it does | How it can fail safely |
|---|---|---|
| 1 Receive (no AI) | Opens the zip, keeps real PDFs only | Each file left out is listed with its reason: not a PDF, no `%PDF` header, duplicate (the original name wins over "X (1).pdf"), a path that points outside the folder (`../../x.pdf`), encrypted, too large, a zip inside the zip |
| 2 Build (no AI) | The same pipeline as `build-catalog`; Excel plus CSV copies of the main sheets | An unknown layout is skipped and listed; new attribute names stay as text and are listed for `fields.csv` |
| 3 Check (no AI) | Every value has file + page; every PDF is a product or reported; all 7 tools run on every product | Any crash, missing source or too-large reply stops activation |
| 4 Agent check (AI, about 1 cent per question) | Asks questions **generated from the new catalog** (one value per product, one value that is not stated) and scores them in code | Below 80% the agent stays on the old catalog |
| 5 Activate | The terminal agent and the MCP server switch to the new catalog; Claude Desktop picks it up on its next call, without a restart | The switch is one small pointer file, written in one step; `--reset` undoes it |
| 6 Report | `READY.md`: Ready yes/no, what was left out and why, what a person should review | — |

**Tested on a deliberately messy zip:** the 20 datasheets inside a folder, a duplicate copy, a text file, a fake PDF,
macOS junk, a `../../` name, a zip inside the zip, NVIDIA's real 21-page technical brief and a new product with two
attribute names the registry has never seen. Result: 22 PDFs kept, 5 files left out (each with its reason), the brief
skipped as an unknown layout, 21 products, all checks passed, agent check 7/7, then live. The agent answered a
question about the new product, including its two unregistered attributes, with a source on every line. The 20 clean
PDFs as a zip give the same fingerprint as `build-catalog` (`6fe24ec09ec55dae`). Batches live in `data/batches/`
(git-ignored), so customer PDFs never enter the repo.

**What it does not do yet:** read a new layout (it reports it), or decide whether a new attribute name is a new
column (a person adds one line to `fields.csv`). Those are the two automation steps in the table above.

**In one line:** code is shared across companies, and setup is config for each company. AI helps *write the config*, people approve it, and the pipeline stays rule-based, so every value is still traceable.
