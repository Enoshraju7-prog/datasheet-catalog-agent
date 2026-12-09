# The pipeline: PDFs to Excel, no AI

> Six small steps, one file each, about 950 lines of plain Python. `uv run build-catalog` runs them all.
> The rule for every step: never guess. A value that can't be read cleanly is kept as printed and reported.

> **In plain words:** the pipeline works like a careful data-entry clerk. It copies each table row from the PDF, writes down exactly where it came from, and puts anything it isn't sure about on a "please check" list instead of guessing.

## The six steps

| Step | File | What it does | Never does |
|---|---|---|---|
| 1 · Read | [`read_pdf.py`](../src/catalog/read_pdf.py) | pdfplumber finds the ruled spec table on each page; takes the title (biggest words) and the summary sentence; records page and row for every cell; SHA-256 of the file | Read text it can't place in a row |
| 2 · Summary | [`summary.py`](../src/catalog/summary.py) | A few careful rules on the summary text: price, this product's own part number, "up to N W without dGPU", lifecycle year, FP16 GFLOPS → TFLOPS, sparse/dense; plus links like "pin-compatible with" | Override a table value |
| 3 · Fields + parse | [`fields.py`](../src/catalog/fields.py), [`parse.py`](../src/catalog/parse.py) | The field registry maps each printed name to a field, type and unit. Parsers turn "1,705", "-25 °C", "12–24 V", "Yes" into typed values | Accept a wrong unit (it refuses instead) |
| 4 · Link | [`link.py`](../src/catalog/link.py) | Box → the module it's built on; module → its family; resolves names to products | Link a name that matches nothing (it's reported with the closest match) |
| 5 · Check | [`checks.py`](../src/catalog/checks.py) | min ≤ max; Super ≥ base; sane ranges; required fields per kind; EOL; summary vs table; box vs its module; unknown names | "Fix" a conflict; both values are kept |
| 6 · Write | [`write_excel.py`](../src/catalog/write_excel.py) | Six sheets, hover notes with sources, colours, the content fingerprint | Write a cell without its source |

[`build.py`](../src/catalog/build.py) runs the steps in order and applies [`corrections.csv`](../config/corrections.csv) last.

## The rules that keep it honest

→ **The table wins.** The summary sentence only fills gaps. If both state a value and they differ, the Review sheet gets a conflict.
→ **Unknown attribute → kept, not dropped.** It's stored as text and listed on Review, so a new datasheet layout can't silently lose data.
→ **Parse error → kept as "unparsed".** Also listed on Review.
→ **Corrections are re-applied every run.** A person fixes a value once; rebuilding never loses the fix.
→ **Deterministic.** The same PDFs give the same catalog (a test checks the fingerprint).
→ **No AI.** `tests/test_no_ai_in_pipeline.py` reads every import in `src/catalog/` and fails if it finds openai, anthropic, mcp or the agent code.

## Why pdfplumber

| Option | Why / why not |
|---|---|
| **pdfplumber** (chosen) | MIT licence, rule-based, finds tables by their ruling lines: 466 of 466 rows read here |
| PyMuPDF | Fast, but AGPL licence: risky for a company to ship |
| Docling and similar | Use AI models for layout, which the brief rules out for the pipeline |

## An example, end to end

<!-- fig: one-value -->

The Orin Nano 8GB table prints `Max AI Performance, Super mode (TOPS) | 67 TOPS` on page 1, row 16.

1. **Read:** `{page: 1, row: 16, attribute: "Max AI Performance, Super mode (TOPS)", value: "67 TOPS"}`
2. **Registry:** that attribute → field `tops_super`, type number, unit TOPS
3. **Parse:** "67 TOPS" → `67` (the unit must match, or it's refused)
4. **Check:** Super (67) ≥ base (40)? Yes, no finding
5. **Write:** Catalog cell `67`, hover note with the file, page and row; Facts row with the printed text "67 TOPS"
