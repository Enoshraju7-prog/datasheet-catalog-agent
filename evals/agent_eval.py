"""Scored agent eval: every question in evals/agent_questions.json, run N times, checked by code (no AI judge).

Run:  uv run eval-agent            (3 runs per question, about $0.40 with GPT-5 mini)
      uv run eval-agent --runs 1   (a quick check)

The expected answers come from the catalog itself (products, values, required words). A run passes only if every
check passes. Each failure gets one main type, the same four Rapidflare's Rapidbench uses, plus "no source":
  no usable answer · missed products · named the wrong product · wrong spec value · no source
Writes evals/agent_eval_report.md (the summary to commit) and runs/eval-<time>.json (every answer, for debugging).
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from catalog.model import ROOT

QUESTIONS = ROOT / "evals" / "agent_questions.json"
REPORT = ROOT / "evals" / "agent_eval_report.md"
CITE = re.compile(r"\.pdf p\.\s?\d+|\(catalog Review sheet\)")  # a Review finding is a valid source


def norm(text: str) -> str:
    """Lower case, every dash the same, single spaces: 'AIB‑MN33‑S1' (non-breaking hyphens) == 'aib-mn33-s1'."""
    text = re.sub(r"[‐-―−]", "-", text.lower())
    return re.sub(r"\s+", " ", text)


def has_number(text: str, number: str) -> bool:
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)  # "2,070" is the number 2070
    return re.search(rf"(?<![\d.]){re.escape(number)}(?![\d])", text) is not None


def score(case: dict, answer: str, ungrounded: list[str]) -> tuple[str | None, list[str]]:
    """Returns (main failure type or None, every problem found)."""
    a = norm(answer)
    problems = []
    if a.startswith("i could not finish:") and ("ratelimit" in a or "timeout" in a or "connection" in a):
        return "no usable answer", ["the AI service refused or timed out (rate limit); no answer to score"]
    if len(a.strip()) < 20 or a.startswith("i could not finish"):
        return "no usable answer", ["empty or unfinished answer"]
    missed = [p for p in case.get("products", []) if norm(p) not in a]
    wrong = [w for w in case.get("forbid", []) if norm(w) in a]
    values = [v for v in case.get("values", []) if not has_number(a, v)]
    phrases = [g for g in case.get("any_of", []) if not any(norm(p) in a for p in g)]
    problems += [f"missed product: {p}" for p in missed] + [f"should not say: {w}" for w in wrong]
    problems += [f"missing value: {v}" for v in values] + [f"invented number: {n}" for n in ungrounded]
    problems += [f"missing one of: {' / '.join(g)}" for g in phrases]
    no_cite = case.get("cite", True) and not CITE.search(answer)
    if no_cite:
        problems.append("no source (file p.N, or catalog Review sheet)")
    if missed:
        return "missed products", problems
    if wrong:
        return "named the wrong product", problems
    if values or ungrounded or phrases:
        return "wrong spec value", problems
    if no_cite:
        return "no source", problems
    return None, problems


def run_one(case: dict, run: int) -> dict:
    from agent.agent import ask  # imported late so `--help` works without an AI key
    started = time.time()
    try:
        r = ask(case["question"])
        answer, ungrounded, cost, calls = r.answer, r.ungrounded, r.cost_usd, [{"tool": s["tool"], "args": s["args"]} for s in r.steps]
    except Exception as exc:  # a crash is scored as a failure, never hidden
        answer, ungrounded, cost, calls = f"I could not finish: {type(exc).__name__}: {exc}", [], 0.0, []
    failure, problems = score(case, answer, ungrounded)
    return {"id": case["id"], "type": case["type"], "run": run, "passed": failure is None, "failure": failure,
            "problems": problems, "tool_calls": len(calls), "calls": calls, "cost_usd": round(cost, 5),
            "seconds": round(time.time() - started, 1), "answer": answer}


def main() -> None:
    ap = argparse.ArgumentParser(prog="eval-agent", description="Scored agent eval (checked by code)")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", help="comma-separated question ids")
    args = ap.parse_args()
    cases = json.loads(QUESTIONS.read_text())
    if args.only:
        cases = [c for c in cases if c["id"] in args.only.split(",")]
    jobs = [(c, r) for r in range(1, args.runs + 1) for c in cases]
    with ThreadPoolExecutor(max_workers=3) as pool:  # 3 at a time stays under the Azure token-rate limit
        results = list(pool.map(lambda j: run_one(*j), jobs))

    per_run = [sum(x["passed"] for x in results if x["run"] == r) / len(cases) for r in range(1, args.runs + 1)]
    mean = statistics.mean(per_run)
    spread = statistics.pstdev(per_run) if len(per_run) > 1 else 0.0
    by_q, by_type = defaultdict(list), defaultdict(list)
    for x in results:
        by_q[x["id"]].append(x)
        by_type[x["type"]].append(x["passed"])
    failures = Counter(x["failure"] for x in results if x["failure"])
    cost = sum(x["cost_usd"] for x in results)

    stamp = time.strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Agent eval: scored by code, not by an AI judge", "",
        f"Run {stamp} · {len(cases)} questions × {args.runs} runs · model from `.env` (GPT-5 mini) · "
        f"AI cost ${cost:.3f}. Questions and expected answers: [`agent_questions.json`](agent_questions.json); "
        "expected values come from the catalog. Re-run with `uv run eval-agent`.", "",
        f"**Pass rate: {mean:.0%}** (mean of {args.runs} runs, ± {spread * 100:.1f} points). "
        "A run passes only if every check passes: the right products, the right values, the needed caveat, "
        "a (file p.N) source, and no number that no tool returned.", "",
        "| Type | Passed |", "|---|---|",
    ]
    lines += [f"| {t} | {sum(v)}/{len(v)} |" for t, v in by_type.items()]
    lines += ["", "**Failure types** (one main type per failed run): "
              + (", ".join(f"{k}: {v}" for k, v in failures.most_common()) or "none"), "",
              "| Question | Type | Runs passed | Problems seen |", "|---|---|---|---|"]
    for qid, xs in by_q.items():
        seen = sorted({p for x in xs for p in x["problems"]})
        lines.append(f"| `{qid}` | {xs[0]['type']} | {sum(x['passed'] for x in xs)}/{len(xs)} | "
                     f"{'; '.join(seen) or '—'} |")
    REPORT.write_text("\n".join(lines) + "\n")
    out = ROOT / "runs" / f"eval-{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1))
    print(f"pass rate {mean:.0%} ± {spread * 100:.1f} pts · {len(results)} runs · ${cost:.3f}")
    print("failures:", dict(failures) or "none")
    print(f"wrote {REPORT.relative_to(ROOT)} and {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
