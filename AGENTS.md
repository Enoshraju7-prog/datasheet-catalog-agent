# Working rules for this repo (for people and AI coding tools)

## Layout: one folder per job, one file per step
- `src/catalog/` — THE PIPELINE. PDFs -> Excel. **No AI model, ever** (`tests/test_no_ai_in_pipeline.py` checks the imports).
  `read_pdf.py` (1) -> `summary.py` (2) -> `fields.py` + `parse.py` (3) -> `link.py` (4) -> `checks.py` (5) ->
  `write_excel.py` (6). `build.py` runs them all. `model.py` holds the data shapes.
- `src/agent/` — THE DEMO AGENT. Read-only tools over the Excel (`tools.py`), used two ways: served over MCP to Claude
  Desktop (`mcp_server.py`), or by a plain Python agent loop (`agent.py`, model calls only through `llm.py`).
- `config/` — the field registry (`fields.csv`) and human corrections (`corrections.csv`).
- `evals/` — hand-checked golden values and the scorer. `tests/` — small tests. `demo/` — Demo Pack sources.
- `data/datasheets/` — the PDFs. Git-ignored; never commit them.

## Commands
- `uv run build-catalog` builds `catalog/nvidia_marketplace_catalog.xlsx`
- `uv run check-catalog` scores it against `evals/golden_values.csv`
- `uv run pytest` runs the tests; `uv run catalog-mcp` starts the agent's tool server
- `uv run ask "question"` asks the agent once; `uv run demo` runs everything end to end (build → 5 questions → demo/answers.md)
- AI spend is logged in `runs/llm-calls.jsonl` and capped by AI_SPEND_CAP_USD (default $2)

## Rules
- Accuracy first: every value keeps its file and page. If a datasheet does not say it, the answer is "not stated",
  never a guess and never "No". Never invent part numbers, specs or prices.
- The table wins over the summary; disagreements go to the Review sheet, not silently resolved.
- Each file starts with a one-line docstring saying which step it is. Keep files short and plain.
- Never commit `.env`, keys or the PDFs.
