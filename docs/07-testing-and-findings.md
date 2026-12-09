# Testing, and what I found

> How I know the catalog is right, and an honest list of what went wrong with the agent and what I did about it.

> **In plain words:** I tested two things. Is the spreadsheet right? I checked it against 44 values I read by hand from the PDFs. Does the agent answer well? I used the 5 demo questions plus my own, in the terminal and in Claude Desktop. The spreadsheet was right every time. The agent's mistakes were about judgement and wording, and each one is listed below with its fix.

## Three kinds of checking

| Check | What it proves | Result |
|---|---|---|
| **Golden values** ([`evals/golden_values.csv`](../evals/golden_values.csv)) | 44 values I read by hand from the PDFs, chosen to hit the traps (Super mode, sparse/dense, TTP vs air, "not stated", ranges, the 22 vs 32 conflict) | **44 / 44** (`uv run check-catalog`) |
| **Tests** ([`tests/`](../tests)) | Parsers refuse wrong units; summary never overrides the table; unknown attributes are kept; conflicts are caught; other layouts are skipped and reported, never a crash; same PDFs → same catalog; no AI import in the pipeline; tools return sources | **46 passing** (`uv run pytest`) |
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

## AI spend

All agent testing so far (v1 and v2), logged in `runs/llm-calls.jsonl`: about **$0.54**. The pipeline costs nothing to run.
