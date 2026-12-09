# Automation, with a real example

> One command takes a zip of datasheets to an agent that is ready to answer. Here is every step, run on a deliberately messy zip, with the real output.

> **In plain words:** someone drops a zip of PDFs. The command keeps only the real datasheets, builds the Excel catalog without AI, checks it, asks the agent test questions about it, and switches the agent to the new catalog only if everything passes. A short report says what happened and what a person should look at.

```bash
uv run ingest datasheets.zip     # receive → build → check → agent check → go live → READY.md
uv run ingest --reset            # go back to the committed catalog
```

<!-- fig: automation-example -->

## The messy zip

To test it properly, I made a zip that looks like a real customer upload, not a clean folder. It has 28 entries:

- the 20 datasheets, inside a folder called `datasheets 2026/`
- a copy of one of them, named `Vecow_EAC_2100_datasheet (1).pdf`
- a **new product**, *Acme Edge X1*, with two attribute names the registry has never seen: "Radar Interface" and "Operating Temperature"
- NVIDIA's real 21-page technical brief: a PDF, but not a datasheet table
- junk: a `README.txt`, a fake `broken.pdf`, a macOS `__MACOSX` file, a zip inside the zip
- a dangerous name, `../../escape_datasheet.pdf`, that tries to write outside the folder

## What happened, step by step

This is the real terminal output:

```text
1/5 receive  messy.zip
    22 PDFs kept, 5 left out
2/5 build    21 products, 1 skipped layouts, fingerprint 474aad2e2cc52d24
3/5 check    all passed
4/5 agent    7/7 passed ($0.036)
5/5 activate no
Ready: YES — checks passed; not activated (--no-activate)
Report: data/batches/batch-94763d6c9bc4/READY.md
```

### 1. Receive (no AI)

22 PDFs were kept: the 20, the new product and the technical brief. 5 files were left out, each with its reason in the report:

| Left out | Why |
|---|---|
| `copy/Vecow_EAC_2100_datasheet (1).pdf` | duplicate of Vecow_EAC_2100_datasheet.pdf (same bytes); the original name is kept |
| `../../escape_datasheet.pdf` | unsafe path (points outside the zip's folder); not opened |
| `broken.pdf` | not a real PDF (no %PDF header) |
| `README.txt` | not a PDF |
| `more.zip` | a zip inside the zip is not opened |

The `__MACOSX` file is skipped quietly; it is never a datasheet. Files that are encrypted, over 100 MB, or suspiciously compressed are also refused.

### 2. Build (no AI)

The same pipeline as `uv run build-catalog`. Result: **21 products and 601 values**, each with file and page, plus CSV copies of the main sheets.

- The technical brief has no spec table, so it was **skipped and listed**, not half-read.
- The two new attribute names were **kept as text** on the Facts sheet and listed in the report, so a person can add them to `config/fields.csv` with one line each.

### 3. Check (no AI)

Every value has a source, every PDF is either a product or reported, and all 7 agent tools ran on every product without an error or a too-large reply. If any of these fails, the agent does not switch.

### 4. Agent check (AI, about half a cent per question)

The command writes test questions **from the new catalog itself**, so it needs no hand-written answers: one value for each of six products, and one value that is not stated (the right answer is "not stated").

| Question | Expected | Passed |
|---|---|---|
| CPU cores of the Jetson Orin Nano 8GB | 6 | yes |
| Device operating temp min of the reComputer Industrial J2012 | -20 | yes |
| Digital I/O channels of the Blox MX1010-1 | 12 | yes |
| CUDA cores of the IGX Orin 700 | 2048 | yes |
| AI performance (TOPS) of the Jetson Xavier NX 16GB | 21 | yes |
| CUDA cores of the Jetson Orin Nano Super Developer Kit | 1024 | yes |
| Lifecycle of the Jetson Orin Nano 8GB | not stated | yes |

7 of 7 passed; 80% is needed. Cost: $0.036.

### 5. Go live

If everything passes, one small pointer file switches the terminal agent and the MCP server to the new catalog, with no restart. Here I used `--no-activate`, so it only reported. `uv run ingest --reset` goes back.

### 6. The report

`READY.md` in the batch folder says: ready yes or no, every file left out and why, the skipped layouts, the new attribute names, the Review findings, and the agent check table.

## Then: a question about the new product

I asked the agent about the product that came in the zip:

> **Question:** What is the radar interface and operating temperature of the Acme Edge X1? Show the source.
>
> **Answer** (shortened; the full answer also quotes the printed text): Radar interface: 2x CAN-FD (Acme_Edge_X1_datasheet.pdf p.1 row 5). Operating temperature: -25 °C to 70 °C (Acme_Edge_X1_datasheet.pdf p.1 row 3). These attributes are stored as free text (not in the field registry); what to do: "Add a row to the field registry" (catalog Review sheet).
>
> *Tools used: get_product, get_source × 2 · numbers not found in tool results: none · cost $0.006*

**An honest note.** The first time I asked this, the agent said "not stated" for both values. They were printed in the PDF, but `get_source` only looked up names that are in the registry. That is the kind of wrong answer this project exists to prevent. I fixed `get_source` to find printed names that are not catalog columns yet (and to say so), added a test, and asked again: the answer above.

## Safe by design

- **Nothing goes live on a failed check.** The agent stays on the old catalog.
- **Nothing is silently dropped.** Every file left out, every skipped layout and every new attribute name is in the report.
- **Same zip, same result.** The batch folder is named after the zip's SHA-256. The 20 clean PDFs as a zip give the same fingerprint as `build-catalog` (`6fe24ec09ec55dae`).
- **Customer PDFs stay out of the repo.** Batches live in `data/batches/`, which git ignores.

## What it does not do yet

- **Read a new layout.** It reports the PDF instead. A new layout needs a new reader.
- **Decide what a new attribute name means.** A person adds one line to `config/fields.csv`, for example `Radar Interface → radar_interface`. Then it becomes a filterable column on the next run.

More on the design behind this: [Catalog design & automation](10-design-and-automation.md).
