# Code tour

> Where everything lives, and the commands. One folder per job, one file per step, every file starts with a line
> saying what it does.

## Folders

```text
src/catalog/          THE PIPELINE (no AI)
  read_pdf.py           1  read title, summary, spec table + page/row
  summary.py            2  careful rules on the summary sentence
  fields.py, parse.py   3  field registry + typed parsers
  link.py               4  box → module → family
  checks.py             5  the rules that fill the Review sheet
  write_excel.py        6  the six sheets
  build.py                 runs 1–6, applies corrections; `uv run build-catalog`
  model.py                 data shapes: Fact, Relation, Finding, Datasheet
src/agent/            THE AGENT
  tools.py                 7 read-only tools over the Excel
  prompt.py                the rules the model gets
  agent.py                 our loop: bounded, grounding check; `uv run ask`
  llm.py                   the only file that calls a model; cost log + cap
  mcp_server.py            the same tools for Claude Desktop; `uv run catalog-mcp`
  demo.py                  build → 5 questions → demo/answers.md; `uv run demo`
config/
  fields.csv               field registry (printed name → field, type, unit, why)
  corrections.csv          human fixes, re-applied every run
catalog/                 the output Excel
evals/                   golden_values.csv + check_catalog.py
demo/                    queries.json + answers.md
tests/                   46 tests
docs/, site/             this website, built from the Markdown on every push
```

## Commands

```bash
uv run build-catalog        # PDFs -> Excel
uv run check-catalog        # score against the 44 golden values
uv run pytest               # 46 tests
uv run ask "question"       # one question (needs a key in .env)
uv run demo                 # everything, end to end
uv run catalog-mcp          # the tool server for Claude Desktop
```

## Where to change things

| I want to… | Change |
|---|---|
| Add a new printed attribute | A row in `config/fields.csv` |
| Fix one wrong value for good | A row in `config/corrections.csv` |
| Add a check | A function in `src/catalog/checks.py` + a test in `tests/test_rules.py` |
| Change what the agent may say | `src/agent/prompt.py` |
| Give the agent a new ability | A function in `src/agent/tools.py`, its schema in `agent.py`, register it in `mcp_server.py` |
| Add a demo query | `demo/queries.json`, then `uv run demo` |
