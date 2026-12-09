# Agent eval: scored by code, not by an AI judge

Run 2026-12-09 21:59 · 13 questions × 3 runs · model from `.env` (GPT-5 mini) · AI cost $0.307. Questions and expected answers: [`agent_questions.json`](agent_questions.json); expected values come from the catalog. Re-run with `uv run eval-agent`.

**Pass rate: 100%** (mean of 3 runs, ± 0.0 points). A run passes only if every check passes: the right products, the right values, the needed caveat, a (file p.N) source, and no number that no tool returned.

| Type | Passed |
|---|---|
| Selection | 6/6 |
| Enumeration | 6/6 |
| Compare | 6/6 |
| Spec lookup + source | 6/6 |
| Absence | 9/9 |
| Multi-step | 6/6 |

**Failure types** (one main type per failed run): none

| Question | Type | Runs passed | Problems seen |
|---|---|---|---|
| `sel-1` | Selection | 3/3 | — |
| `sel-2` | Selection | 3/3 | — |
| `enum-1` | Enumeration | 3/3 | — |
| `enum-2` | Enumeration | 3/3 | — |
| `cmp-1` | Compare | 3/3 | — |
| `cmp-2` | Compare | 3/3 | — |
| `look-1` | Spec lookup + source | 3/3 | — |
| `look-2` | Spec lookup + source | 3/3 | — |
| `abs-1` | Absence | 3/3 | — |
| `abs-2` | Absence | 3/3 | — |
| `multi-1` | Multi-step | 3/3 | — |
| `multi-2` | Multi-step | 3/3 | — |
| `trap-1` | Absence | 3/3 | — |
