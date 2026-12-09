# Golden values: the accuracy check

`golden_values.csv` lists 44 values chosen to hit the traps (Super mode, sparse/dense, conditions, page-2 tables,
values printed only in the summary, and values that are **not stated**).

How to fill it (by hand, from the PDFs — never from the catalog):
1. Open the PDF for `product` (file name = product + `_datasheet.pdf`) and find the value at `where_to_look`.
2. Write it in `expected`: the number only (no unit), or the text exactly as printed. Yes/no fields: `Yes`.
3. If the PDF does **not** state it, write `not stated` in `expected`. That is a real check: the catalog must be
   empty too (no guessing, e.g. no 4 GB copied from the Jetson Nano module datasheet).
4. Write your name in `checked_by`. Rows without a name are not scored.

Then run `uv run check-catalog`.

# Agent eval: does the agent answer correctly?

`agent_questions.json` holds 13 questions in Rapidflare's six query types (Selection, Enumeration, Compare, Spec lookup
with source, Absence, Multi-step). Each lists what a correct answer must contain: the products, the numbers (taken from
the catalog), the caveat words, and things it must never say. `uv run eval-agent` asks each question 3 times and checks
every answer **in code** (no AI judge). A run passes only if every check passes, there is a source, and no number in the
answer is missing from the tool results. Failures are sorted into: no usable answer, missed products, named the wrong
product, wrong spec value, no source. Result: [`agent_eval_report.md`](agent_eval_report.md); every answer and tool call
is saved in `runs/eval-*.json` for debugging.
