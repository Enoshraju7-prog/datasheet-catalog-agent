# Demo queries

> Five questions, one for each [use case](03-use-cases.md), each a different type, with a short version of the answer the agent gave. The agent writes every source in full; they are shortened here.

All answers come from the agent (GPT-5 mini) on this catalog. Every number has a source, and no answer contains a number the catalog did not return. Full recorded answers, with the tools each one used: [answers.md](../../demo/answers.md).

## 1. Which product fits?

*Use case: which product fits my spec? · Type: selection, five requirements at once*

**Question:** I need a fanless edge box for an outdoor camera site: it must work at -20 °C or colder, run from a 24 V supply and power at least 2 PoE cameras. What fits?

**Answer:** The **Vecow EAC-2100** fits: −20 °C, 9–50 V input, 2 PoE ports, fanless (Vecow p.1 rows 24, 19, 14, 22). Temperature and PoE meet the limits exactly, with no margin. The **Neousys NRU-120S** also matches, but it is end of life, so it is not a recommendation. The **Aetina AIB-MN33-S1** (cooling not stated) and the **AI Blox MX1010-1** (PoE ports not stated) are possible: check with the vendor.

**Why it matters:** it lists near-misses and says exactly what is missing.

## 2. How do two compare?

*Use case: how do two products compare? · Type: comparison with a recommendation*

**Question:** Compare the Jetson AGX Orin 64GB and the Jetson AGX Orin Industrial for a factory robot. Which should I pick and why?

**Answer:** **Pick the Industrial.** It has a higher power limit (75 W against 60 W) and a higher plate (TTP) temperature limit (85 °C against 80 °C), with the same 64 GB of memory and the same 699-pin connector and 100 × 87 mm size (p.1 rows 1, 10, 2, 12 of each datasheet). The 64GB prints more AI performance, 275 TOPS against 248, but its 275 is stated as sparse and the Industrial's basis is not stated, so compare TOPS with caution.

**Why it matters:** a clear pick with reasons, and a warning where the numbers are not comparable.

## 3. Where does the datasheet say that?

*Use case: where does the datasheet say that? · Type: spec lookup with source*

**Question:** Does the Jetson Orin Nano 8GB really give 67 TOPS at 15 W? Show me where the datasheet says it.

**Answer:** **No.** 67 TOPS is Super mode (p.1 row 16), with power up to 25 W (row 2). At up to 15 W (row 1) the datasheet lists 40 TOPS (row 15).

**Why it matters:** the most common mistake on a spec sheet, caught with the exact rows.

## 4. When datasheets disagree

*Use case: spot the traps · Type: multi-step, a box and the module inside it*

**Question:** How many TOPS does the Neousys NRU-120S have, and is that the same as the Jetson AGX Xavier module inside it?

**Answer:** **No.** The NRU-120S states 22 TOPS, INT8 dense (Neousys p.2 rows 12–13). It is built on the Jetson AGX Xavier 32GB (Neousys p.2 row 17), whose datasheet states 32 TOPS (Xavier p.1 row 13). The catalog flags the conflict and shows both instead of picking one; which is right is a question for NVIDIA ([question 5](../../docs/02-questions-and-assumptions.md)).

**Why it matters:** it shows both values with sources instead of picking one.

## 5. When the answer is not in the datasheets

*Use case: know what is not there · Type: absence*

**Question:** What is the price and the lead time of the IGX Orin 700?

**Answer:** Neither is stated in the datasheet. For both, contact NVIDIA Sales or an authorised distributor.

**Why it matters:** it does not guess, and it says who can answer.
