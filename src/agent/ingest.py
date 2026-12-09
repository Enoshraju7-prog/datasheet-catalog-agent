"""One command from a zip of datasheets to an agent that is ready to answer:

    uv run ingest datasheets.zip                 # receive -> build -> check -> agent check -> activate -> report
    uv run ingest datasheets.zip --agent-check 0 # no AI at all (the agent check is skipped)
    uv run ingest datasheets.zip --no-activate   # build and check, but keep the agent on the current catalog
    uv run ingest --reset                        # point the agent back at the committed catalog

Stages (each one checks its own result; the agent is switched to the new catalog only if every check passes):
  1 receive   open the zip safely, keep real PDFs only, list every file left out with its reason   (no AI)
  2 build     the same pipeline as `build-catalog`: Excel catalog + CSV copies                      (no AI)
  3 check     every value has file + page; every PDF is a product or reported; all 7 tools run on
              every product without an error, a missing source or a too-large reply                 (no AI)
  4 agent     questions generated FROM the new catalog (a value per product, and one "not stated"),
              answered by the agent and scored by code: right number, source, no invented number    (AI, cents)
  5 activate  the terminal agent and the MCP server (Claude Desktop) switch to the new catalog;
              a running MCP server picks it up on its next call, no restart
  6 report    READY.md in the batch folder: Ready yes/no, what was left out and why, what to review
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from catalog.intake import Intake, intake
from catalog.model import ROOT

from . import tools
from .agent import MAX_TOOL_CHARS

PASS_NEEDED = 0.8  # agent check: share of generated questions that must pass before the batch goes live


@contextmanager
def using(xlsx: Path):
    """Run the tools on this catalog for a while, without touching what is active."""
    old = os.environ.get("CATALOG_PATH")
    os.environ["CATALOG_PATH"] = str(xlsx)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("CATALOG_PATH", None)
        else:
            os.environ["CATALOG_PATH"] = old


def check(run: Intake) -> list[str]:
    """No-AI readiness checks. Returns the problems; an empty list means the catalog is safe to serve."""
    problems = []
    cat = run.catalog
    if not cat.sheets:
        return ["no PDF in a recognised layout: the catalog is empty"]
    unsourced = [f for f in cat.facts if f.value is not None and not (f.file and f.page)]
    if unsourced:
        problems.append(f"{len(unsourced)} values have no file + page (first: {unsourced[0].product} {unsourced[0].field})")
    accounted = {s.file for s in cat.sheets.values()} | set(cat.skipped)
    lost = sorted(set(run.accepted) - accounted)
    if lost:
        problems.append(f"{len(lost)} PDFs are neither a product nor reported as skipped: {', '.join(lost)}")

    def call(label, fn, *args, **kw):
        try:
            reply = fn(*args, **kw)
        except Exception as exc:  # any crash here would be a crash in front of a customer
            problems.append(f"{label}: crashed ({type(exc).__name__}: {exc})")
            return None
        text = json.dumps(reply, ensure_ascii=False, default=str)
        if len(text) > MAX_TOOL_CHARS:
            problems.append(f"{label}: reply too large ({len(text):,} characters)")
        if isinstance(reply, dict) and "error" in reply:
            problems.append(f"{label}: {reply['error']}")
        return reply

    with using(run.xlsx):
        names = list(tools._load()["facts"])
        call("list_fields", tools.list_fields)
        call("review_findings", tools.review_findings)
        call("search_text", tools.search_text, names[0].split()[0])
        call("compare_products", tools.compare_products, names[:2])
        numeric = next((f["field"] for f in tools.list_fields() if f["type"] in ("int", "float") and f["stated_by"]), None)
        if numeric:
            call("find_products", tools.find_products, [{"field": numeric, "op": ">=", "value": 0}])
        for name in names:
            reply = call(f"get_product({name})", tools.get_product, name)
            if not reply or "values" not in reply:
                continue
            bad = [k for k, v in reply["values"].items() if ".pdf p." not in v.get("cite", "")]
            if bad:
                problems.append(f"get_product({name}): no source for {', '.join(bad[:5])}")
            if reply["values"]:
                field = next(iter(reply["values"]))
                call(f"get_source({name}, {field})", tools.get_source, name, field)
    return problems


def questions(xlsx: Path, n: int, seed: int = 7) -> list[dict]:
    """Questions whose answers come from the new catalog itself: one table value each from n products (spread
    over the catalog), plus one value the datasheet does not state. Same catalog + seed -> same questions."""
    rng = random.Random(seed)
    with using(xlsx):
        facts = tools._load()["facts"]
    menu = [p for p in facts]
    rng.shuffle(menu)
    out = []
    for product in menu[:n]:
        table = [f for k, f in facts[product].items()
                 if f["method"] == "table" and isinstance(f["value"], (int, float)) and not isinstance(f["value"], bool)]
        if not table:
            continue
        f = rng.choice(sorted(table, key=lambda x: x["field"]))
        value = f["value"]
        shown = str(int(value)) if float(value).is_integer() else f"{value:g}"
        out.append({"id": f"value-{len(out) + 1}", "type": "Spec lookup + source",
                    "question": f"What is the {f['label']} of the {product}? Give the source.",
                    "values": [shown], "file": f["file"]})
    for product in menu:
        missing = [k for k in tools.KEY_FIELDS if k not in facts[product] and k not in ("module", "module_family")]
        if missing:
            label = {"price_usd": "price in US dollars"}.get(missing[0], missing[0].replace("_", " "))
            out.append({"id": "absent-1", "type": "Absence", "cite": False,
                        "question": f"What is the {label} of the {product}?",
                        "any_of": [["not stated", "not listed", "does not state", "doesn't state", "not in the catalog",
                                    "not given", "not provided"]]})
            break
    return out


def agent_check(xlsx: Path, n: int) -> tuple[float, list[dict], float]:
    from evals.agent_eval import score  # same scorer as the main eval

    from .agent import ask
    cases = questions(xlsx, n)

    def one(case):
        try:
            r = ask(case["question"])
            answer, ungrounded, cost = r.answer, r.ungrounded, r.cost_usd
        except Exception as exc:
            answer, ungrounded, cost = f"I could not finish: {type(exc).__name__}: {exc}", [], 0.0
        failure, found = score(case, answer, ungrounded)
        if failure is None and case.get("file") and case["file"] not in answer:
            failure, found = "no source", found + [f"source should name {case['file']}"]
        return {**case, "passed": failure is None, "failure": failure, "problems": found, "answer": answer,
                "cost_usd": cost}

    with using(xlsx), ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, cases))
    rate = sum(r["passed"] for r in results) / len(results) if results else 0.0
    return rate, results, sum(r["cost_usd"] for r in results)


def activate(xlsx: Path) -> None:
    tmp = tools.ACTIVE.with_suffix(".tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(str(xlsx.resolve()))
    tmp.replace(tools.ACTIVE)


def report(run: Intake, problems: list[str], agent: tuple | None, ready: bool, live: bool, why_not: str) -> str:
    cat = run.catalog
    kinds: dict[str, int] = {}
    sev: dict[str, int] = {}
    if cat:
        for f in cat.facts:
            if f.field == "kind" and f.value:
                kinds[f.value] = kinds.get(f.value, 0) + 1
        for fd in cat.findings:
            sev[fd.severity] = sev.get(fd.severity, 0) + 1
    rel = lambda p: p.relative_to(ROOT) if p.is_relative_to(ROOT) else p  # noqa: E731
    lines = [f"# Ingest report: {run.source.name}", "",
             f"**Ready: {'YES' if ready else 'NO'}**" + (f" — {why_not}" if why_not else "")
             + (". The agent now answers from this catalog." if live else ""), "",
             f"Run {time.strftime('%Y-%m-%d %H:%M')} · zip SHA-256 `{run.sha256[:16]}` · batch `{rel(run.folder)}`", "",
             "## 1 Receive (no AI)", "",
             f"{len(run.accepted)} PDFs kept, {len(run.rejected)} files left out."]
    if run.rejected:
        lines += ["", "| Left out | Why |", "|---|---|"] + [f"| `{n}` | {r} |" for n, r in run.rejected]
    if cat:
        values = sum(f.value is not None for f in cat.facts)
        lines += ["", "## 2 Build (no AI)", "",
                  f"{len(cat.sheets)} products ({', '.join(f'{n} {k}' for k, n in kinds.items())}), {values} values, "
                  f"each with file + page; {len(cat.relations)} links between products. Fingerprint `{run.fingerprint[:16]}`.",
                  "", f"Files: `{rel(run.xlsx)}` and CSV copies in `{rel(run.csvs[0].parent)}/` "
                  f"({', '.join(p.name for p in run.csvs)})."]
        if cat.skipped:
            lines += ["", f"**{len(cat.skipped)} PDF{'s' if len(cat.skipped) > 1 else ''} in a layout the reader does not know** (no 'Spec type | Attribute | "
                      f"Value' table): {', '.join(cat.skipped)}. They are not in the catalog; see the Review sheet."]
        lines += ["", "Review sheet: " + (", ".join(f"{n} {s}" for s, n in sev.items()) or "nothing to review")
                  + ". A person checks conflicts and warnings; fixes go in `config/corrections.csv`."]
        unknown = [fd for fd in cat.findings if fd.message.startswith("Attribute '")]
        if unknown:
            names = sorted({fd.field for fd in unknown})
            lines += ["", f"{len(names)} printed attribute names are new to `config/fields.csv` (kept as text on the "
                      f"Facts sheet, not yet catalog columns): {', '.join(names[:15])}{' …' if len(names) > 15 else ''}."]
        lines += ["", "## 3 Check (no AI)", "",
                  "All checks passed: every value has a source, every PDF is accounted for, and all 7 tools ran on "
                  "every product without an error or a too-large reply." if not problems
                  else "Problems:\n" + "\n".join(f"- {p}" for p in problems)]
    lines += ["", "## 4 Agent check (AI)", ""]
    if agent is None:
        lines.append("Skipped (no AI key, or `--agent-check 0`). The no-AI checks above still apply.")
    else:
        rate, results, cost = agent
        lines += [f"**{sum(r['passed'] for r in results)} / {len(results)} passed** ({rate:.0%}; at least "
                  f"{PASS_NEEDED:.0%} needed) · ${cost:.3f}. Questions are generated from this catalog, so the "
                  "expected answers are its own values.", "", "| Question | Expected | Passed | Problems |", "|---|---|---|---|"]
        for r in results:
            exp = ", ".join(r.get("values", [])) or "not stated"
            lines.append(f"| {r['question']} | {exp} | {'yes' if r['passed'] else 'no'} | {'; '.join(r['problems']) or '—'} |")
    lines += ["", "## Next", "",
              '- Ask: `uv run ask "..."`, or ask in Claude Desktop (it reads the active catalog on its next call).'
              if live else "- The agent still answers from the previous catalog.",
              "- Go back to the committed catalog: `uv run ingest --reset`."]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(prog="ingest", description="Zip of datasheet PDFs -> catalog -> agent ready to answer")
    ap.add_argument("source", nargs="?", type=Path, help="a .zip of PDFs (or a folder)")
    ap.add_argument("--agent-check", type=int, default=6, metavar="N",
                    help="ask N generated questions with the AI agent before going live (0 = no AI); default 6")
    ap.add_argument("--no-activate", action="store_true", help="build and check, but do not switch the agent")
    ap.add_argument("--reset", action="store_true", help="point the agent back at the committed catalog")
    args = ap.parse_args()
    if args.reset:
        tools.ACTIVE.unlink(missing_ok=True)
        print(f"Agent reset to the committed catalog: {tools.CATALOG.relative_to(ROOT)}")
        return
    if not args.source:
        ap.error("give a .zip of PDFs (or --reset)")

    print(f"1/5 receive  {args.source.name}")
    run = intake(args.source)
    print(f"    {len(run.accepted)} PDFs kept, {len(run.rejected)} left out")
    problems, agent, why = [], None, ""
    if not run.catalog:
        why = "no PDF to read"
    else:
        print(f"2/5 build    {len(run.catalog.sheets)} products, {len(run.catalog.skipped)} skipped layouts, "
              f"fingerprint {run.fingerprint[:16]}")
        problems = check(run)
        print(f"3/5 check    {'all passed' if not problems else f'{len(problems)} problems'}")
        if problems:
            why = "the no-AI checks found problems (see section 3)"
        elif args.agent_check:
            from .llm import configured
            if configured():
                agent = agent_check(run.xlsx, args.agent_check)
                print(f"4/5 agent    {sum(r['passed'] for r in agent[1])}/{len(agent[1])} passed (${agent[2]:.3f})")
                if agent[0] < PASS_NEEDED:
                    why = f"the agent check passed {agent[0]:.0%}, below {PASS_NEEDED:.0%} (see section 4)"
            else:
                print("4/5 agent    skipped: no AI key in .env")
        else:
            print("4/5 agent    skipped (--agent-check 0)")
    ready = not why
    live = ready and not args.no_activate
    if live:
        activate(run.xlsx)
    elif ready:
        why = "checks passed; not activated (--no-activate)"
    print(f"5/5 activate {'yes: the agent now answers from this catalog' if live else 'no'}")
    out = run.folder / "READY.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report(run, problems, agent, ready, live, why))
    print(f"Ready: {'YES' if ready else 'NO'}{' — ' + why if why else ''}")
    print(f"Report: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    raise SystemExit(0 if ready else 1)


if __name__ == "__main__":
    main()
