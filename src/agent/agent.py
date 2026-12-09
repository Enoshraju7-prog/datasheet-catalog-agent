"""The agent loop: the model picks tools, Python runs them, the model writes the answer. Then we check it.

Run one question:  uv run ask "Which fanless boxes work at -20 °C?"
The tools are the same Python functions the MCP server gives Claude Desktop (src/agent/tools.py).
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field

from agent import tools
from agent.llm import NoKey, chat
from agent.prompt import INSTRUCTIONS

MAX_STEPS = 8          # a bounded loop: the agent cannot call tools forever
MAX_TOOL_CHARS = 80000  # about 20k tokens: a guard against a runaway reply, never a silent cut (see fit_result)

_FILTER = {"type": "object", "properties": {
    "field": {"type": "string", "description": "field id from list_fields"},
    "op": {"type": "string", "enum": [">=", "<=", ">", "<", "=", "contains"]},
    "value": {"type": ["number", "string"], "description": "number, or text for = / contains"}}, "required": ["field", "op", "value"]}


def _tool(fn, params: dict, required: list[str]) -> dict:
    return {"type": "function", "function": {"name": fn.__name__, "description": (fn.__doc__ or "").strip(),
                                             "parameters": {"type": "object", "properties": params,
                                                            "required": required}}}


TOOLS = [
    _tool(tools.list_fields, {"field": {"type": "string"}}, []),
    _tool(tools.find_products, {"filters": {"type": "array", "items": _FILTER},
                                "kind": {"type": "string", "enum": ["Module", "Developer kit", "Board kit",
                                                                   "Partner system"]}}, ["filters"]),
    _tool(tools.get_product, {"name": {"type": "string"}}, ["name"]),
    _tool(tools.compare_products, {"names": {"type": "array", "items": {"type": "string"}},
                                   "fields": {"type": "array", "items": {"type": "string"}}}, ["names"]),
    _tool(tools.get_source, {"product": {"type": "string"}, "field": {"type": "string"}}, ["product", "field"]),
    _tool(tools.search_text, {"query": {"type": "string"}, "offset": {"type": "integer"}}, ["query"]),
    _tool(tools.review_findings, {"severity": {"type": "string", "enum": ["conflict", "warning", "gap", "info"]},
                                  "product": {"type": "string"}}, []),
]
FUNCTIONS = {t["function"]["name"]: getattr(tools, t["function"]["name"]) for t in TOOLS}


@dataclass
class Run:
    question: str
    answer: str = ""
    steps: list[dict] = field(default_factory=list)   # {"tool", "args", "result_chars"}
    evidence: str = ""                                  # every tool result, joined: what the answer may rely on
    cost_usd: float = 0.0
    ungrounded: list[str] = field(default_factory=list)


def ask(question: str) -> Run:
    run = Run(question)
    messages = [{"role": "system", "content": INSTRUCTIONS}, {"role": "user", "content": question}]
    for step in range(MAX_STEPS):
        message, cost = chat(messages, TOOLS, label=f"agent step {step + 1}")
        run.cost_usd += cost
        if not message.tool_calls:
            run.answer = message.content or ""
            break
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
                result = FUNCTIONS[call.function.name](**args)
            except Exception as exc:  # a bad call is shown to the model so it can retry with better arguments
                args, result = call.function.arguments, {"error": f"{type(exc).__name__}: {exc}"}
            text = fit_result(json.dumps(result, ensure_ascii=False, default=str))
            run.steps.append({"tool": call.function.name, "args": args, "result_chars": len(text)})
            run.evidence += "\n" + text
            messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
    else:  # step limit reached: no more tools, answer from the evidence already gathered
        messages.append({"role": "user", "content": "Step limit reached. Answer now using only the tool results "
                                                    "above, following all the rules."})
        message, cost = chat(messages, TOOLS, label="agent final answer", final=True)
        run.cost_usd += cost
        run.answer = message.content or "I could not finish. Please ask a narrower question."
    run.ungrounded = ungrounded_numbers(run.answer, run.evidence)
    return run


def fit_result(text: str) -> str:
    """Accuracy rule: never hand the model a partial list it could mistake for the whole one. A reply over the guard
    is replaced by an explicit error that asks for a narrower call; it is never cut mid-data."""
    if len(text) <= MAX_TOOL_CHARS:
        return text
    return json.dumps({"error": f"result too large ({len(text):,} characters). Nothing was returned, so do not "
                                "answer from it: ask for fewer products, pass fields=[...], or narrow the filters."})


def ungrounded_numbers(answer: str, evidence: str) -> list[str]:
    """Numbers in the answer that no tool returned. Not proof of an error (a count like '3 products' is fine),
    but every one is shown so a person can look. Page numbers and years in citations are skipped."""
    clean = re.sub(r"\(([^()]*\.pdf[^()]*)\)", " ", answer)      # drop "(file.pdf p.1)" citations
    clean = re.sub(r"\bp\.\s?\d+|\brows?\s?\d+(?:\s?[,–&-]\s?\d+)*", " ", clean)
    have = {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", evidence)}
    found = [n.replace(",", "") for n in re.findall(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?", clean)]
    return sorted({n for n in found if n.lstrip("-") not in have and len(n.lstrip("-")) > 1})


def main() -> None:
    question = " ".join(sys.argv[1:]) or input("Question: ")
    try:
        run = ask(question)
    except NoKey as e:
        sys.exit(f"{e}\n(No key? Use the catalog from Claude Desktop instead: see the README, part 1.)")
    print(run.answer)
    print("\n— tools used:", ", ".join(f"{s['tool']}({json.dumps(s['args'], ensure_ascii=False)})"
                                       for s in run.steps) or "none")
    print(f"— numbers not found in tool results: {run.ungrounded or 'none'}")
    print(f"— cost: ${run.cost_usd:.4f}")


if __name__ == "__main__":
    main()
