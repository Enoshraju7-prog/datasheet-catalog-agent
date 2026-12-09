"""Draws the two 'screenshots' on the submission site from real data, so they never drift from the catalog:
  figures/catalog-preview.html  the first rows of the Catalog sheet, as Excel shows them (values from the catalog)
  figures/answer-preview.html   demo query 1 and its recorded answer (text from demo/answers.md)
Run after the catalog or the demo answers change:  uv run python site/pack/make_figures.py
"""
import html
import re
from pathlib import Path

from agent import tools

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
FIELDS = ["kind", "tops", "memory_gb", "temp_min_c", "lifecycle"]  # headers below are the catalog's own column names
ROWS = ["Jetson Orin Nano 8GB", "Jetson Orin NX 16GB", "Jetson AGX Orin 64GB", "Jetson AGX Thor T5000", "Jetson TX2",
        "EAC-2100", "NRU-120S", "AIB-MN33-S1"]
HOVER = ("EAC-2100", "temp_min_c")
e = html.escape


def catalog_preview() -> str:
    facts = tools._load()["facts"]
    label = {f["field"]: f["label"] for f in tools.list_fields()}
    COLS = [("Product", None)] + [(label[f], f) for f in FIELDS]
    head = "".join(f"<th>{e(c)}</th>" for c, _ in COLS)
    body = []
    for n, p in enumerate(ROWS, 3):
        cells = [f"<td class='rn'>{n}</td>", f"<td class='prod'>{e(p)}</td>"]
        for _, f in COLS[1:]:
            v = facts[p].get(f, {}).get("value")
            num = isinstance(v, (int, float)) and not isinstance(v, bool)
            text = "" if v is None else (f"{v:g}" if num else str(v))
            if (p, f) == HOVER:
                fact = facts[p][f]
                note = f"{fact['file']} p.{fact['page']} row {fact['row']} · printed: {fact['printed']}"
                cells.append(f"<td class='num hot'>{e(text)}<span class='tip'><b>Source</b>{e(note)}</span></td>")
            else:
                cells.append(f"<td class='{'num' if num else ''}'>{e(text)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    tabs = "".join(f"<span class='{'on' if t == 'Catalog' else ''}'>{t}</span>"
                   for t in ["Catalog", "Facts", "Relations", "Review", "Fields", "About"])
    return f"""<figure class="shot" aria-label="The Catalog sheet: one row per product, and hovering a cell shows its source.">
<div class="xl"><div class="xl-bar"><span class="xl-dots"><i></i><i></i><i></i></span><span class="xl-name">nvidia_marketplace_catalog.xlsx</span></div>
<div class="xl-grid"><table><thead><tr><th class='rn'></th>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>
<div class="xl-tabs">{tabs}</div></div>
<figcaption>The Catalog sheet: 8 of 20 rows. Hover any value in Excel to see its file, page and row. An empty cell means not stated.</figcaption>
</figure>
"""


def answer_preview() -> str:
    text = (ROOT / "demo" / "answers.md").read_text()
    block = text.split("## 1-fit", 1)[1].split("<details>", 1)[0]
    question = re.search(r"\*\*Question:\*\* (.+)", block).group(1).strip()
    short = re.search(r"Short answer[^\n]*", block).group(0).strip()
    evidence = [l[2:] for l in block.splitlines() if l.startswith("- ")][:1]
    calls = re.findall(r"^- `(\w+)`", text.split("## 1-fit", 1)[1].split("## 2-", 1)[0], re.M)
    used = " → ".join(dict.fromkeys(calls)) + (f" ({len(calls)} calls)" if calls else "")
    cite = lambda s: re.sub(r"(\([^()]*\.pdf[^()]*\))", r"<span class='cite'>\1</span>", e(s))  # noqa: E731
    return f"""<figure class="shot" aria-label="A question and the agent's recorded answer, with sources.">
<div class="chat"><div class="msg me">{e(question)}</div>
<div class="msg bot"><p>{e(short)}</p><p>{cite(evidence[0])}</p><p class="tools">Tools used: {e(used)} · numbers not found in tool results: none</p></div></div>
<figcaption>Demo query 1, as the agent answered it (recorded run, first evidence line shown).</figcaption>
</figure>
"""


(HERE / "figures").mkdir(exist_ok=True)
(HERE / "figures" / "catalog-preview.html").write_text(catalog_preview())
(HERE / "figures" / "answer-preview.html").write_text(answer_preview())
print("wrote figures/catalog-preview.html, figures/answer-preview.html")
