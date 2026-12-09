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
