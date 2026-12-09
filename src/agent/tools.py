"""The agent's tools: read-only functions over catalog.xlsx. Code filters, compares and finds sources;
the AI model only chooses which tool to call and writes the answer.

Every value returned carries its source ("file p.N row R") and printed text. A missing value is reported as
"not stated", never dropped silently and never turned into "No".
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from openpyxl import load_workbook

from catalog.model import ROOT

CATALOG = ROOT / "catalog" / "nvidia_marketplace_catalog.xlsx"

# Things a careful applications engineer would say before comparing these fields.
CAVEATS = {
    "tops": "TOPS: base mode (Super mode is the separate field tops_super). Sparse/dense is stated only for a few "
            "products (see tops_basis); 275 sparse is about 138 dense. Thor-class modules also state FP4 TFLOPS, "
            "which is a different measure.",
    "tops_super": "Super mode needs JetPack 6.2 and the higher Super-mode power envelope (power_super_*).",
    "fp4_tflops": "FP4 TFLOPS (Blackwell) is not comparable with INT8 TOPS.",
    "temp_min_c": "Device operating temperature = air around a box. Modules state chip limits instead "
                  "(tj_max_c, ttp_max_c), which are not air temperatures.",
    "temp_max_c": "Device operating temperature = air around a box. Modules state chip limits instead "
                  "(tj_max_c, ttp_max_c), which are not air temperatures.",
    "ttp_max_c": "TTP = the module's thermal transfer plate limit (a module temperature), not the air around a box.",
    "tj_max_c": "TJ = the module's chip junction limit (a module temperature), not the air around a box.",
    "power_min": "Power envelope = module power modes. A box's supply is power input (input_v_*).",
    "power_max": "Power envelope = module power modes. A box's supply is power input (input_v_*).",
    "memory_gb": "Some partner boxes state memory, others only their module family.",
}


def _src(r: dict) -> str:
    return f"{r['file']} p.{r['page']}" + (f" row {r['row']}" if r["row"] else "")


@lru_cache(maxsize=1)
def _load(path: str = str(CATALOG)) -> dict:
    wb = load_workbook(path, read_only=True)

    def rows(name):
        it = wb[name].iter_rows(values_only=True)
        head = next(it)
        return [dict(zip(head, r)) for r in it]

    facts = [{"product": r["Product"], "field": r["Field id"], "label": r["Field"], "value": r["Value"],
              "unit": r["Unit"] or "", "condition": r["Condition"] or "", "printed": r["Printed text"],
              "file": r["File"], "page": r["Page"], "row": r["Table row"], "method": r["Method"], "note": r["Note"] or ""}
             for r in rows("Facts")]
    by = defaultdict(dict)
    for f in facts:
        by[f["product"]][f["field"]] = f
    return {"facts": by, "fields": rows("Fields"), "relations": rows("Relations"), "review": rows("Review")}


def _value(f: dict) -> dict:
    out = {"value": f["value"], "unit": f["unit"], "source": _src(f), "printed": f["printed"]}
    if f["field"] in ("ttp_max_c", "tj_max_c"):
        out["meaning"] = CAVEATS[f["field"]]
    if f["condition"]:
        out["condition"] = f["condition"]
    if f["method"] != "table":
        out["method"] = f["method"] + (f" ({f['note']})" if f["note"] else "")
    return out


def _resolve(name: str) -> tuple[str | None, list[str]]:
    """Exact title first, then a unique match on all the words. Ambiguous -> candidates, never a guess."""
    titles = list(_load()["facts"])
    key = name.lower().replace("nvidia", "").split()
    for t in titles:
        if t.lower() == name.lower():
            return t, []
    hits = [t for t in titles if all(w in t.lower() or w in _load()["facts"][t]["source_file"]["value"].lower()
                                     for w in key)]
    return (hits[0], []) if len(hits) == 1 else (None, hits)


def list_fields() -> list[dict]:
    """All catalog fields: id, label, unit, type, how many products state it, and what it is for."""
    return [{"field": r["Field id"], "label": r["Column"], "unit": r["Unit"] or "", "type": r["Type"],
             "products_with_value": r["Products with a value"], "why": r["Why it matters"]}
            for r in _load()["fields"] if r["Field id"] not in ("summary", "source_file")]


def find_products(filters: list[dict], kind: str | None = None) -> dict:
    """filters: [{"field": "tops", "op": ">=", "value": 100}, ...]; op is one of >=, <=, >, <, =, contains.
    kind: Module, Developer kit, Board kit or Partner system (optional).
    Returns the matches with the values and sources, and separately the products where a filtered field is
    NOT STATED (so the answer can say so instead of hiding them)."""
    ops = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b,
           "=": lambda a, b: str(a).lower() == str(b).lower() if isinstance(a, str) else a == b,
           "contains": lambda a, b: str(b).lower() in str(a).lower()}
    known = {f["field"] for f in list_fields()}
    for flt in filters:
        if flt["field"] not in known or flt["op"] not in ops:
            return {"error": f"unknown field or op in {flt}; call list_fields for the field ids"}
    matches, not_stated = [], []
    for product, vals in _load()["facts"].items():
        if kind and vals["kind"]["value"] != kind:
            continue
        stated = [flt for flt in filters if flt["field"] in vals and vals[flt["field"]]["value"] is not None]
        missing = [flt["field"] for flt in filters if flt not in stated]
        try:
            ok = all(ops[flt["op"]](vals[flt["field"]]["value"], flt["value"]) for flt in stated)
        except TypeError:
            ok = False
        if not ok:          # a stated value already fails: not a match and not worth listing as "not stated"
            continue
        if missing:         # every stated value passes, but some are missing: a possible fit to check
            not_stated.append({"product": product, "not_stated": missing,
                               "stated": {flt["field"]: _value(vals[flt["field"]]) for flt in stated}})
            continue
        if ok:
            matches.append({"product": product, "kind": vals["kind"]["value"],
                            "lifecycle": vals["lifecycle"]["value"] if "lifecycle" in vals else "not stated",
                            "values": {flt["field"]: _value(vals[flt["field"]]) for flt in filters}})
    return {"matches": matches, "not_stated": not_stated,
            "caveats": sorted({CAVEATS[f["field"]] for f in filters if f["field"] in CAVEATS})}


def get_product(name: str) -> dict:
    """Every stated value of one product with its source, plus its links and any Review findings."""
    product, candidates = _resolve(name)
    if not product:
        return {"error": f"no unique product for '{name}'", "candidates": candidates}
    vals = _load()["facts"][product]
    return {"product": product,
            "values": {k: _value(f) for k, f in vals.items() if k != "summary" and f["value"] is not None},
            "summary": _value(vals["summary"]),
            "relations": [r for r in _load()["relations"] if r["Product"] == product],
            "review": [r for r in _load()["review"] if r["Product"] == product or product in (r["Finding"] or "")]}


def compare_products(names: list[str], fields: list[str] | None = None) -> dict:
    """Side by side. 'not stated' where a datasheet is silent. Adds caveats (TOPS basis, Super mode, temps)."""
    products, errors = [], []
    for n in names:
        p, cands = _resolve(n)
        (products.append(p) if p else errors.append({"name": n, "candidates": cands}))
    if errors:
        return {"error": "could not identify every product", "details": errors}
    data = _load()["facts"]
    if not fields:
        fields = sorted({k for p in products for k in data[p]} - {"summary", "source_file", "product"})
    table = {f: {p: (_value(data[p][f]) if f in data[p] and data[p][f]["value"] is not None else "not stated")
                 for p in products} for f in fields}
    caveats = sorted({CAVEATS[f] for f in fields if f in CAVEATS})
    bases = {p: data[p]["tops_basis"]["value"] if "tops_basis" in data[p] else "not stated" for p in products}
    if "tops" in fields and len(set(bases.values())) > 1:
        caveats.append(f"TOPS bases differ: {bases}. Do not compare these TOPS numbers directly.")
    review = [r for r in _load()["review"] if any(p == r["Product"] or p in (r["Finding"] or "") for p in products)]
    return {"products": products, "fields": table, "caveats": caveats, "review": review}


def get_source(product: str, field: str) -> dict:
    """Where exactly a value is printed: file, page, table row and the printed text."""
    p, cands = _resolve(product)
    if not p:
        return {"error": f"no unique product for '{product}'", "candidates": cands}
    f = _load()["facts"][p].get(field)
    if not f or f["value"] is None:
        return {"product": p, "field": field, "result": "not stated in this product's datasheet"}
    return {"product": p, "field": field, **_value(f), "file": f["file"], "page": f["page"], "table_row": f["row"]}


def search_text(query: str) -> list[dict]:
    """Search the printed text of every value and summary (e.g. 'railway', 'MIL-STD', 'humanoid')."""
    words = [w for w in query.lower().replace("'", " ").replace('"', " ").split() if len(w) > 1]
    hits = []
    for p, vals in _load()["facts"].items():
        for k, f in vals.items():
            text = f"{p} {f['printed']}".lower()
            if k != "source_file" and words and all(w in text for w in words):
                hits.append({"product": p, "field": k, **_value(f)})
    return hits[:30] or [{"result": "no match; try fewer words, or get_product / find_products"}]


def review_findings(severity: str | None = None) -> list[dict]:
    """The catalog's own list of conflicts, warnings, gaps and notes (the Review sheet)."""
    return [r for r in _load()["review"] if not severity or r["Severity"] == severity]
