# What changed in version 2

> Version 1 worked on the 20 datasheets. Version 2 makes it safer and easier to prove: the agent can no longer lose data without saying so, every answer is scored by code, and one command takes a zip of datasheets all the way to a ready agent.

## What did not work, in short

| Part | What did not work | What I did, or would do next |
|---|---|---|
| **Pipeline** | I tried a real NVIDIA technical brief. Version 1 crashed on it, because the layout was different. The summary rules are still written for these 20 PDFs. | Now an unknown layout is skipped and reported, never a crash. Next: a small library of readers, one per layout. |
| **Catalog** | 68% of the Catalog cells are empty, because modules and systems have different specs in one sheet (modules 75% empty, systems 45%). | Split modules and systems into two sheets, and make Super mode a value, not extra columns. |
| **Agent** | The first test run scored **62%**. Some misses were real bugs: for PoE the datasheet says "Yes", the model asked for "true", so it said nothing fits. Others were my scorer being too strict. | Fixed the bug and added a test; fixed the scorer. Now 39/39. Still open: the number check flags a made-up number but does not block it yet. Next: block it and retry. |

> **In plain words:** v1 answered well when I tested it by hand. In v2 I tested it on purpose, 39 times, with questions that have known answers. That found real bugs. Each one is fixed, and each fix has a test so it cannot come back.

<!-- fig: v2-changes -->

## 1. The agent never answers from half the data

In v1, the agent loop cut every tool reply at 12,000 characters. The list of fields was 13 KB, so `vibration` and 7 other fields were cut off, and the model never knew they existed. A text search showed 30 of 167 hits with no note.

**The v2 rule: a tool returns everything, or it says clearly what it held back.**

| Tool reply | v1 | v2 |
|---|---|---|
| List of fields | cut at 12,000 characters (8 fields lost) | complete and small: 8.5 KB, with how many products state each field |
| Text search | first 30 hits, no note | `total`, `shown`, pages of 40 and `next_offset` for the rest |
| Any reply that is too big | cut in the middle | a clear "result too large" error, so the model asks a narrower question |

The vibration question went from 7 tool calls and $0.021 to 4 calls and $0.011.

## 2. Every answer is scored by code

`uv run eval-agent` asks 13 questions, 3 times each (39 runs). The questions cover six kinds: which product fits, list all, compare, look up with a source, "not in the datasheet", and questions that need two steps. Code checks every answer: the right products, none missing, the right numbers, the caveat that matters, a source, and no number the catalog did not return.

| Run | Result | What the misses showed |
|---|---|---|
| First run | **62%** | A real bug, and some of my checks were too strict |
| After the fixes, 3 runs | 90% | One more real gap (LPDDR5) |
| Now, 3 runs | **39 / 39** | — |

Each run and its tool calls are saved in `runs/`, so any answer can be traced.

## 3. Bugs the eval found, and the fix for each

| What went wrong | Why | Fix |
|---|---|---|
| "Which boxes have PoE?" got "nothing fits" | Yes/no fields are stored as the printed "Yes", so `poe = true` matched nothing | Yes, true and 1 now match each other. Test added |
| A search for DDR5 returned 11 LPDDR5 products | LPDDR5 contains the letters "DDR5" but is a different standard | A word must match from its start; the answer also says what IS stated. Test added |
| The model added "PoE budget ≥ 30 W" by itself, and found no fit | Nothing forbade it | Prompt rule 6: only the requirements the user stated |
| A printed value of a new product came back as "not stated" | `get_source` only knew names in the registry. Found while writing [the automation example](12-automation-example.md) | `get_source` also finds printed names that are not catalog columns yet, and says so. Test added |
| A re-run scored 79%: 8 runs had no answer | Azure refused the requests (rate limit) or timed out; all 31 answered runs passed | Up to 6 retries with the wait Azure asks for; 3 questions at a time. Re-run: 39 / 39 |
| Demo query 4 sometimes did not say the module is *inside* the box | The "built on" link was in a different tool reply | The conflict finding now carries the link with its own source. Test added |

## 4. Smaller changes

- **Stricter reading.** Only a table under the exact spec header counts. A PDF in another layout is skipped and listed on the Review sheet, never half-read. The 20 PDFs give the same catalog as v1 (fingerprint `6fe24ec09ec55dae`).
- **A ready source on every value.** Each value comes with its `cite` text, for example *(Vecow_EAC_2100_datasheet.pdf p.1 row 24)*, so sources survive any chat client's writing style.
- **Edge and hedge flags.** A value exactly at the asked limit is marked "no margin". A hedge such as "Fan/Fanless" is a "possible, check with the vendor", not a fit.
- **A Claude Desktop Project** carries the rules for the demo ([setup](../demo/claude-desktop-project.md)).
- **A short site for the sales rep:** [datasheet-catalog-demo-pack.vercel.app](https://datasheet-catalog-demo-pack.vercel.app). This site stays the full engineering record.

## 5. Automation: one command from a zip to a ready agent

New in v2. The next page shows it step by step on a real, messy zip: [Automation, with a real example](12-automation-example.md).

## The numbers now

| Check | Result |
|---|---|
| Hand-checked values against the PDFs | 44 / 44 |
| Tests | 47 passing |
| Agent eval runs | 39 / 39 |
| Agent check inside the automation (messy zip) | 7 / 7 |
