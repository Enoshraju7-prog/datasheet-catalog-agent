# Demo queries

> Five questions, each a different kind, with short versions of the answers the agent gave. Sources are shortened here; the agent writes each one in full.

All answers come from the agent (GPT-5 mini) on this catalog. Every number has a source, and no answer contains a number the catalog did not return. Full recorded answers: [answers.md](../../demo/answers.md).

## 1. Which product fits?

**Question:** I need a fanless edge box for an outdoor camera site. It must work at −20 °C or colder, run from a 24 V supply and power at least 2 PoE cameras. What fits?

**Answer:** The **Vecow EAC-2100** fits: −20 °C, 9–50 V input, 2 PoE ports, fanless (Vecow p.1 rows 24, 19, 14, 22). Temperature and PoE meet the limits exactly, with no margin. The **Neousys NRU-120S** also matches but is end of life, so it is not a recommendation. The **Aetina AIB-MN33-S1** and **AI Blox MX1010-1** are possible, but their datasheets do not state cooling or PoE ports: check with the vendor.

**Why it matters:** it lists near-misses and says exactly what is missing.

## 2. How do two compare?

**Question:** Compare the Jetson AGX Orin 64GB and the Jetson AGX Orin Industrial for a factory robot.

**Answer:** The 64GB has more AI performance: 275 TOPS against 248. The Industrial allows more power (up to 75 W against 60 W) and a higher plate temperature (85 °C against 80 °C). Both have 64 GB of memory, and the Industrial is pin-compatible with the AGX Orin family. Note: the 275 TOPS is stated as sparse; the Industrial's basis is not stated.

**Why it matters:** it compares the right numbers and warns where they are not comparable.

## 3. Where does the datasheet say that?

**Question:** Does the Jetson Orin Nano 8GB really give 67 TOPS at 15 W? Show me where.

**Answer:** **No.** 67 TOPS is Super mode (p.1 row 16), with power up to 25 W (row 2). At up to 15 W (row 1) the datasheet lists 40 TOPS (row 15).

**Why it matters:** the most common mistake on a spec sheet, caught with the exact rows.

## 4. When datasheets disagree

**Question:** How many TOPS does the Neousys NRU-120S have, and is that the same as the Jetson AGX Xavier module inside it?

**Answer:** **No.** The NRU-120S states 22 TOPS, INT8 dense (Neousys p.2 row 12). The AGX Xavier 32GB module states 32 TOPS (Xavier p.1 row 13). The catalog flags this; ask the vendor which is right.

**Why it matters:** it shows both values with sources instead of picking one.

## 5. When the answer is not in the datasheets

**Question:** What is the price and the lead time of the IGX Orin 700?

**Answer:** Neither is stated in the datasheet. For both, contact NVIDIA sales or an authorised distributor.

**Why it matters:** it does not guess, and it says who can answer.
