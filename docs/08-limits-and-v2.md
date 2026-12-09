# Limits, and the plan for v2

> Where v1 falls short, what would break on real datasheets, where an LLM would help, and what I'd build next,
> both for this customer and for many customers.

## The plan in one picture

<!-- fig: v2-map -->

> **In plain words:** v1 works on 20 tidy sample PDFs. Real datasheets are longer and messier, and a real product would serve many customers. This page lists what breaks, and what I'd build next.

## Where extraction fell short

→ **Summary rules are brittle.** Price, part number, "without dGPU" power, lifecycle year and sparse/dense come from a few regular expressions. A reworded sentence becomes a gap (honest, but a gap).
→ **The dGPU warning is only a keyword.** It's right here, but it doesn't understand the sentence.
→ **Some names don't resolve** ("Jetson T5000", "Jetson Orin NX 8GB"): listed on Review with the closest match.
→ **Family-only boxes** (Vecow EAC-2100 → "Xavier NX") are compared with the only module of that family, which may be a different variant.
→ **TOPS basis is printed for 3 of 15 products**, so most TOPS numbers can't be compared exactly.

## What would break with a different layout

| Real-world layout | What happens in v1 | What it needs |
|---|---|---|
| 50–100 page datasheets, many tables | The reader expects one ruled spec table per page | Find spec tables by their headings; skip the rest |
| One column per SKU | Read as one product | Split columns into variants (rows) |
| Footnotes ("¹ measured at 25 °C") | The marker stays in the text | Attach footnotes as conditions |
| A table split over two pages | Read as two tables | Join by matching header |
| Scanned PDFs | No text to read | OCR (itself a model, so outside the "no AI" pipeline) |
| New names and units ("TDP", "15W-25W") | Kept as text and listed on Review, not lost | A person maps them in `fields.csv` |

**Tested on one real NVIDIA datasheet** (the public *Jetson AGX Orin Series Technical Brief*, 21 pages):

- Its specs are a **side-by-side table** (32GB | 64GB, e.g. 200 vs 275 TOPS) plus a dev-kit table: one PDF, several products, columns = products.
- **v1 crashed the whole run**, and read one paragraph on page 13 as a spec row ("CPU, and GPU. | With | VPI algorithm").
- **v2:** only tables under the "Spec type | Attribute | Value" header count, and an unknown layout is **skipped and listed on Review**. The other 20 still build, with the same fingerprint.
- **Not done, on purpose:** a reader for side-by-side tables. That is per-layout work, the main cost when onboarding a new company.

## Where an LLM would help (behind the same checks)

1. **Suggest registry rows** for unknown attributes ("TDP" → `power_max`); a person approves the line in `fields.csv`.
2. **Read free text:** summary sentences, footnotes and conditions, where regex rules are weakest.
3. **Draft golden values** from a page image, for a person to confirm.

The rule stays: the LLM proposes, the parsers and checks verify, a person approves. No value enters the catalog that
no rule or person accepted.

## v2: the agent

| Change | Fixes | Status |
|---|---|---|
| `find_products` flags values exactly at the limit ("no margin") and hedges ("Fan/Fanless") | Edge fits called plain "fits" | ✅ |
| `find_products` returns related values (Ethernet ports, PoE budget) | Reasoning that depends on luck | ✅ |
| Every value comes with a ready `cite` string | Missing citations in other clients | ✅ |
| The "≈138 dense" rule of thumb removed from our caveats | Our estimate passed off as data | ✅ |
| `compare_products` defaults to key fields; `review_findings(product=…)` | 22 KB replies | ✅ |
| `get_source` for "where / show me"; unknown fields answered with the valid list | Vague "p.1"; 8 wasted calls | ✅ |
| Review findings come as "(catalog Review sheet)" with "what to do" | Findings mistaken for datasheet text | ✅ |
| Power and heat stated together in comparisons | "Higher power" read as only a plus | ⬜ |
| A small eval set of real questions, scored automatically each run | Catching regressions without a person | ⬜ |

## v2: the pipeline, and many customers

→ **Per-customer config, shared code.** Each customer gets a `fields.csv`, `corrections.csv` and golden values. The six steps stay the same.
→ **A review queue instead of a spreadsheet.** New attributes, conflicts and gaps become tasks for the customer's engineers; their answers become corrections.
→ **Store facts in a database** (SQLite or DuckDB) once a catalog has thousands of products. The Excel becomes an export.
→ **Rebuild on change.** A new or changed PDF (new SHA-256) triggers a rebuild, a re-score, and a diff of what changed.
→ **Join business data** (price, stock, lead time) by part number from the customer's store or ERP.
