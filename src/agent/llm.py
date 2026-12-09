"""Every AI model call goes through here: one client, a cost log (runs/llm-calls.jsonl) and a spending cap.

Provider from .env: Azure OpenAI when AZURE_OPENAI_ENDPOINT is set, otherwise OpenAI (OPENAI_API_KEY).
"""
from __future__ import annotations

import json
import os
import time

from dotenv import load_dotenv
from openai import AzureOpenAI, OpenAI

from catalog.model import ROOT

load_dotenv(ROOT / ".env")
LOG = ROOT / "runs" / "llm-calls.jsonl"
PRICE_PER_M = (float(os.getenv("PRICE_IN_PER_M", "0.25")), float(os.getenv("PRICE_OUT_PER_M", "2.00")))  # US$
CAP_USD = float(os.getenv("AI_SPEND_CAP_USD", "2.00"))


class NoKey(RuntimeError):
    pass


def configured() -> bool:
    return bool(os.getenv("AZURE_OPENAI_ENDPOINT") or os.getenv("OPENAI_API_KEY"))


def client() -> tuple[OpenAI, str]:
    if os.getenv("AZURE_OPENAI_ENDPOINT"):
        return AzureOpenAI(azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"],
                           api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2025-04-01-preview"),
                           timeout=90, max_retries=6), os.environ["AZURE_OPENAI_DEPLOYMENT"]
    if os.getenv("OPENAI_API_KEY"):
        return OpenAI(timeout=90, max_retries=6), os.getenv("OPENAI_MODEL", "gpt-5-mini")
    raise NoKey("No AI key: copy .env.example to .env and set AZURE_OPENAI_* or OPENAI_API_KEY")


def spent() -> float:
    if not LOG.exists():
        return 0.0
    return sum(json.loads(line)["usd"] for line in LOG.read_text().splitlines() if line.strip())


def chat(messages: list[dict], tools: list[dict], label: str, final: bool = False):
    """One model turn. Refuses to run once the logged spend reaches the cap."""
    if spent() >= CAP_USD:
        raise RuntimeError(f"AI spend cap reached (${spent():.2f} of ${CAP_USD:.2f}); see runs/llm-calls.jsonl")
    api, model = client()
    started = time.time()
    extra = {"tool_choice": "none"} if final else {}  # final=True: answer now, no more tool calls
    response = api.chat.completions.create(model=model, messages=messages, tools=tools, **extra)
    usage = response.usage
    cost = (usage.prompt_tokens * PRICE_PER_M[0] + usage.completion_tokens * PRICE_PER_M[1]) / 1_000_000
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as log:
        log.write(json.dumps({"at": round(started), "label": label, "model": model, "served_by": response.model,
                              "seconds": round(time.time() - started, 1), "in": usage.prompt_tokens,
                              "out": usage.completion_tokens, "usd": round(cost, 6)}) + "\n")
    return response.choices[0].message, cost
