# The catalog format, and why

> One Excel file, six sheets. A sales person can filter it like a spreadsheet; an engineer can trace every value to
> its page; the agent reads the same file.

## The six sheets

| Sheet | Rows | For whom | What's in it |
|---|---|---|---|
| **Catalog** | 20 products × 79 columns | Sales, applications engineers | One row per product, grouped columns (identity, performance, compute, memory, power, thermal, I/O…), units in headers, ranges split into min/max, a hover note with the source on every cell |
| **Facts** | 591 values | Anyone checking a number | Product, field, value, unit, condition, the exact printed text, file, page, table row, method (table / summary / derived / corrected) |
| **Relations** | 29 links | Comparing and recommending | Built on, member of family, pin-compatible with, separate SKU of, carrier fits |
| **Review** | 14 findings | The person who owns the data | Severity, product, field, finding, what to do, where to look |
| **Fields** | 88 columns | Anyone new to the file | What each column means, its unit, how many products state it, which question it answers |
| **About** | — | Auditors | How to read it, version, fingerprint, SHA-256 of each PDF |

<!-- fig: sheets -->

> **In plain words:** same data, two shapes. The wide sheet (one product per row) is for people to filter. The long sheet (one value per row, with its page) is for checking, and it's what the agent reads.

## Why these choices

**One row per product.** Each PDF describes one product, and every customer question is about products. Variants
would become rows; the Facts sheet already stores one value per row, so nothing needs redesigning.

**One unit per column.** "TOPS ≥ 100" only works if every cell is a number in TOPS. Units live in the header, not the cell.

**Look-alike numbers are never mixed.** These are the traps in this product family:

| Looks like one number | Is actually | Columns |
|---|---|---|
| "AI performance" | Base mode vs Super mode | `tops`, `tops_super` |
| "TOPS" | Sparse vs dense (stated for only 3 products) | `tops_basis`, as printed |
| "Performance" on Thor | FP4 TFLOPS, not INT8 TOPS | `fp4_tflops` |
| "Max temperature" | Air around a box vs module chip (TJ) vs module plate (TTP) | `temp_max_c`, `tj_max_c`, `ttp_max_c` |
| "Power" | Module power modes vs a box's supply voltage | `power_min/max`, `input_v_min/max` |
| "Max power" on IGX | "up to 125 W **without dGPU**" | `max_power_w` + its condition |

**Empty means "not stated".** It never means "No". The agent says "not stated in the datasheet" and suggests who to ask.

**Facts sheet = nothing is lost.** Some fields are not shown on Catalog (they repeat another column, or only matter
rarely), but every value read is in Facts, with its source.

**Colours carry one meaning each.** Yellow: a condition or a summary value. Orange: a disagreement. Nothing else is coloured.

## The Review sheet in v1

| Severity | Product | What |
|---|---|---|
| conflict | NRU-120S | Prints 22 TOPS (dense); its AGX Xavier 32GB module prints 32 |
| warning | IGX Orin 700 | 1,705 TOPS on a "board kit with dGPU support": does it need the optional GPU? |
| warning | EAC-2100 | 8 GB vs 16 GB on the only Xavier NX module in the set (maybe a different variant) |
| warning | TX2, NRU-120S, reComputer J2012 | End of life |
| gap | AIB-MN33-S1 | Cooling not stated |
| gap | Blox MX1010-1 | Memory not stated |
| gap | AGX Thor T5000, T4000 | Form factor not stated |
| info | 12 products | TOPS printed without sparse/dense |
| info | AIB-MN33-S1, IGX T5000 | Name a module that isn't in this set |
