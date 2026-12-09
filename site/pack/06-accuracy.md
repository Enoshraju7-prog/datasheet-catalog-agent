# How accurate is it?

> Two checks, both repeatable: the catalog against the PDFs, and the agent against questions with known answers.

## The catalog: 44 of 44 correct

44 values were checked by hand against the PDFs. They were chosen to hit the traps: Super mode, sparse and dense TOPS, plate and air temperatures, page-2 tables, and values that are **not** stated (the catalog must stay empty for those). All 44 match.

The same 20 PDFs always give the same catalog. A fingerprint proves it.

## The agent: 39 of 39 runs passed

13 questions, in the six kinds that matter for selling hardware: which fits, list all, compare, look up with source, not in the datasheet, and questions that need two steps. Each was asked 3 times. Code, not another AI, checks every answer:

- the right products, with none missing;
- the right numbers, taken from the catalog;
- the caveat that matters (for example Super mode);
- a source;
- no number that the catalog did not return.

The first run passed 62%. The misses showed one real bug and some checks that were too strict. After the fixes: 39 of 39.

## What it never does

- Answer a spec from memory or from the web.
- Say "No" when a datasheet is silent. It says "not stated".
- Recommend an end-of-life product for a new design.
