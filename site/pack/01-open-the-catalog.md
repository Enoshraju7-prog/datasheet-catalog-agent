# Open the catalog

> One Excel file with one row per product. Hover over any number to see the page it came from.

[Download the catalog (Excel)](../../catalog/nvidia_marketplace_catalog.xlsx). It was built from the 20 datasheets in one run, with no AI.

## What is in it

| Sheet | What it shows |
|---|---|
| **Catalog** | One row per product: 20 rows. Units are in the column names, so you can filter numbers in Excel |
| **Facts** | Every value with its file, page, table row and the exact printed text. This is the proof |
| **Review** | 14 things the catalog doubts, with what to do about each |
| **Relations** | Which box is built on which module, and which modules are pin-compatible |
| **Fields** | What each column means and why it matters |
| **About** | When it was built, and a fingerprint of each PDF |

An empty cell means **not stated in the datasheet**. It never means "No".

## The traps it keeps apart

- **Modes.** The Jetson Orin Nano 8GB gives 40 TOPS at up to 15 W. Its 67 TOPS needs Super mode, up to 25 W. Both have their own columns.
- **Temperatures.** A box's temperature is the air around it. A module's limit is measured at its plate or chip. These are separate columns.
- **Disagreements.** The Neousys NRU-120S says 22 TOPS, but the Jetson AGX Xavier module inside it says 32. The Review sheet flags this.
- **End of life.** The Jetson TX2, NRU-120S and reComputer Industrial J2012 are marked EOL, and are never recommended for new designs.

## Show it on the call

1. Open the **Catalog** sheet and filter one column, for example TOPS of 100 or more.
2. Hover over a cell: the note shows the file, page and row.
3. Open **Review**: "it flags its own doubts before a customer does".
