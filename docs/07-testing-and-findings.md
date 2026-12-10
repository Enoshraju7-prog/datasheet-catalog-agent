# Testing, and what I found

> How I know the catalog is right, and an honest list of what went wrong with the agent and what I did about it.

> **In plain words:** I tested two things. Is the spreadsheet right? I checked it against 44 values I read by hand from the PDFs. Does the agent answer well? I used the 5 demo questions plus my own, in the terminal and in Claude Desktop. The spreadsheet was right every time. The agent's mistakes were about judgement and wording, and each one is listed below with its fix.

## Three kinds of checking

| Check | What it proves | Result |
|---|---|---|
| **Golden values** ([`evals/golden_values.csv`](../evals/golden_values.csv)) | 44 values I read by hand from the PDFs, chosen to hit the traps (Super mode, sparse/dense, TTP vs air, "not stated", ranges, the 22 vs 32 conflict) | **44 / 44** (`uv run check-catalog`) |
| **Tests** ([`tests/`](../tests)) | Parsers refuse wrong units; summary never overrides the table; unknown attributes are kept; conflicts are caught; other layouts are skipped and reported, never a crash; same PDFs → same catalog; no AI import in the pipeline; tools return sources | **47 passing** (`uv run pytest`) |
| **Agent runs** ([`demo/answers.md`](../demo/answers.md)) | The 5 demo queries, end to end, with the grounding check | **5 / 5** correct, no ungrounded numbers |

**"Not stated" is a golden value too.** For example, the original Jetson Nano prints no TOPS. The catalog must stay
empty there, and the scorer fails if it guesses.

**The first score was 43/44.** The miss was my typing, not the pipeline: the PDF wraps "…Procedure I," and
"Category 4" over two lines, the pipeline joins them with one space, and my golden value missed that space.

## What went wrong with the agent, and what I changed

| Run | What went wrong | Why | Fix |
|---|---|---|---|
| 1 | Called an EOL box with "Fan/Fanless" cooling a fit | "Fits" wasn't defined | Rule 8: every requirement stated and met; hedges are "possible"; EOL never recommended |
| 1 | Missed that a box with one Ethernet port can't power two PoE cameras | No rule to use related values | Rule 9 |
| 2 | Stopped at the step limit with no answer | No forced final answer | Final call with tools off |
| 2 | Said the TTP meaning was unknown | The tool returned the number without its meaning | TTP/TJ values now carry their meaning |
| 2 | Flagged "1418" as an invented number | Read the citation "rows 14,18" as a number | Grounding check ignores citations |
| v1 test (Q1) | Hid the two near-miss boxes in a list of 15 modules | `find_products` listed any product with a missing value, even ones that already failed another filter | Only real "possible fits" are listed; test added |

## Open findings (going into v2)

<!-- fig: q2-trace -->

From testing on 9 Dec, in the terminal and in Claude Desktop:

| Finding | Seen in | Why it matters | v2 |
|---|---|---|---|
| 24 V on a 12–24 V input was treated as a plain fit | Terminal, Q1 | It's at the very edge: say "no margin" | ✅ |
| The single-Ethernet-port reasoning appears only sometimes | Terminal, Q1 | It depends on whether the model asks for the full product | ✅ |
| Answers had no (file p.N) citations | Claude Desktop, Q2 | The client's own writing style beat our rule | ✅ |
| "275 sparse ≈ 138 dense" appeared in an answer | Claude Desktop, Q2 | It's a rule of thumb in **our** caveat text, not a datasheet value | ✅ |
| About 22 KB of tool output for one comparison | Claude Desktop, Q2 | Fine for 20 products, slow and costly for 2,000 | ✅ |
| "Show me where" got only "p.1" | Terminal, Q3 | The question asked for the exact place | ✅ |
| 8 calls wasted on invented field names | Terminal, Q5 | Cost and speed | ✅ |
| Review findings called "datasheet entries", no next step | Terminal, Q4 | They are our own checks, and the sales rep needs the action | ✅ |
| Higher power (75 W) presented as a plus for a hot factory | Terminal, Q2 | More power also means more heat; the answer should say both | ⬜ |
| Q5 called the IGX dGPU warning a "TOPS basis" warning | Terminal, Q5 | Small, but a mislabelled caveat | ✅ (correct in later runs) |

Every number in every answer was still correct. These are about judgement and presentation. v2 fixed them in the
tools (so every client gets the fix) and in the rules; see [Limits & v2](08-limits-and-v2.md).

**Also found in a real NVIDIA datasheet:** the public AGX Orin Series technical brief crashed the v1 run and leaked one
paragraph in as a spec row. v2 skips unknown layouts and lists them on Review; three tests build PDFs in other layouts.

## Every agent issue from testing (full table)

This is the full list. The README shows one example of each kind.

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

## AI spend

All agent testing so far (v1 and v2), logged in `runs/llm-calls.jsonl`: about **$0.54**. The pipeline costs nothing to run.
