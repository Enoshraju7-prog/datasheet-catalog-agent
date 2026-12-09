"""The agent's tools: read-only functions over catalog.xlsx. Code filters, compares and finds sources;
the AI model only chooses which tool to call and writes the answer.

Every value returned carries a ready citation, "cite": "(file p.N row R)", to write right after the number.
A missing value is reported as "not stated" (with no citation), never dropped silently and never turned into "No".
"""
from __future__ import annotations

import os
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from openpyxl import load_workbook

from catalog.model import ROOT

CATALOG = ROOT / "catalog" / "nvidia_marketplace_catalog.xlsx"

# Things a careful applications engineer would say before comparing these fields.
CAVEATS = {
    "tops": "TOPS: base mode (Super mode is the separate field tops_super). Sparse/dense is stated only for a few "
            "products (see tops_basis), so TOPS of different bases are not directly comparable. Thor-class modules "
            "also state FP4 TFLOPS, which is a different measure.",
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


def _cite(r: dict) -> str:
    return f"({_src(r)})"


REVIEW_CITE = "(catalog Review sheet)"

# Values an applications engineer looks at next to a filtered one, because they can rule a product in or out.
RELATED = {
    "poe_ports": ["eth_ports", "poe", "poe_budget_w"],
    "poe": ["eth_ports", "poe_ports", "poe_budget_w"],
    "eth_ports": ["poe_ports", "eth_speed_gbps"],
    "cooling": ["temp_max_c", "max_power_w"],
    "temp_min_c": ["temp_max_c", "temp_condition"],
    "temp_max_c": ["temp_min_c", "temp_condition", "cooling"],
    "tops": ["tops_basis", "tops_super", "power_max"],
    "input_v_min": ["input_v_max"],
    "input_v_max": ["input_v_min"],
}

# compare_products shows these by default (the ones engineers compare first); others on request via fields=.
KEY_FIELDS = ["kind", "lifecycle", "tops", "tops_basis", "tops_super", "fp32_tflops", "gpu_arch", "cuda_cores",
              "tensor_cores", "cpu_cores", "memory_gb", "mem_bw", "power_min", "power_max", "power_super_max",
              "input_v_min", "input_v_max", "temp_min_c", "temp_max_c", "tj_max_c", "ttp_max_c", "cooling",
              "eth_ports", "poe_ports", "form_factor", "module", "module_family", "price_usd"]


ACTIVE = ROOT / "data" / "active_catalog.txt"   # written by `uv run ingest` once a new batch passes its checks


def catalog_path() -> Path:
    """Which catalog the tools read: $CATALOG_PATH, else the batch `uv run ingest` activated, else the committed one."""
    if os.getenv("CATALOG_PATH"):
        return Path(os.environ["CATALOG_PATH"])
    if ACTIVE.exists():
        active = Path(ACTIVE.read_text().strip())
        if active.exists():
            return active
    return CATALOG


def _load() -> dict:
    """The catalog in memory. Re-read when the active file changes, so a running MCP server serves a new batch."""
    path = catalog_path()
    return _read(str(path), path.stat().st_mtime_ns)


@lru_cache(maxsize=2)
def _read(path: str, _mtime: int) -> dict:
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


def _value(f: dict, printed: bool = False) -> dict:
    out = {"value": f["value"]}
    if f["unit"]:
        out["unit"] = f["unit"]
    out["cite"] = _cite(f)
    if printed:
        out["printed"] = f["printed"]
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


def list_fields(field: str | None = None) -> list[dict]:
    """ALL catalog fields (always the complete list): id, label, unit, type, how many products state it.
    Pass field="..." to get one field's full description ("why it matters")."""
    rows = [r for r in _load()["fields"] if r["Field id"] not in ("summary", "source_file")]
    if field:
        return [{"field": r["Field id"], "label": r["Column"], "unit": r["Unit"] or "", "type": r["Type"],
                 "products_with_value": r["Products with a value"], "why": r["Why it matters"]}
                for r in rows if r["Field id"] == field] or [{"error": f"no field '{field}'"}]
    return [{"field": r["Field id"], "label": r["Column"], "unit": r["Unit"] or "", "type": r["Type"],
             "stated_by": r["Products with a value"]} for r in rows]


_YES, _NO = {"yes", "true", "1", "y"}, {"no", "false", "0", "n"}


def _equals(a, b) -> bool:
    """'=' for text and yes/no fields: "Yes" (as printed) == True == "true"; case does not matter."""
    x, y = str(a).strip().lower(), str(b).strip().lower()
    if x in _YES | _NO and y in _YES | _NO:
        return (x in _YES) == (y in _YES)
    return x == y if isinstance(a, str) or isinstance(b, str) else a == b


def _contains(text, word) -> bool:
    """'contains' starts at a word start: "DDR5" must NOT match "LPDDR5" (a different memory standard), while
    "Fanless" still matches "Fan/Fanless" and "802.3" still matches "802.3at"."""
    return re.search(r"(?<![a-z0-9])" + re.escape(str(word).lower()), str(text).lower()) is not None


def find_products(filters: list[dict], kind: str | None = None) -> dict:
    """Which products meet a spec. filters: [{"field": "tops", "op": ">=", "value": 100}, ...];
    op is one of >=, <=, >, <, =, contains; field ids come from list_fields.
    kind: Module, Developer kit, Board kit or Partner system (optional).
    Returns the matches, and separately the possible fits where a filtered field is NOT STATED. Each product also
    carries "at_edge" (a value exactly at the asked limit: a fit with no margin; or a hedge such as
    "Fan/Fanless": not a confirmed fit) and "related" values that can rule it
    in or out (e.g. Ethernet ports next to PoE). Write each value's "cite" right after it.
    To look up ONE product you already know, call get_product instead."""
    ops = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b,
           "=": _equals,
           "contains": _contains}
    known = [f["field"] for f in list_fields()]
    for flt in filters:
        if flt.get("field") not in known or flt.get("op") not in ops:
            return {"error": f"unknown field or op in {flt}. Valid ops: {', '.join(ops)}. "
                             f"Valid field ids: {', '.join(known)}. To look up one product by name, use get_product."}
    matches, not_stated, silent = [], [], []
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
        if not stated and len(filters) > 1:  # states none of several asked values (a bare module for a box question)
            silent.append(product)
            continue
        extra = _extras(vals, filters, stated)
        if missing:         # every stated value passes, but some are missing: a possible fit to check
            not_stated.append({"product": product, "not_stated": missing,
                               "stated": {flt["field"]: _value(vals[flt["field"]]) for flt in stated}, **extra})
            continue
        if ok:
            matches.append({"product": product, "kind": vals["kind"]["value"],
                            "lifecycle": vals["lifecycle"]["value"] if "lifecycle" in vals else "not stated",
                            "values": {flt["field"]: _value(vals[flt["field"]]) for flt in filters}, **extra})
    out = {"matches": matches, "not_stated": not_stated,
           "caveats": sorted({CAVEATS[f["field"]] for f in filters if f["field"] in CAVEATS})}
    if silent:
        out["state_none_of_these"] = (f"{len(silent)} products state none of the asked values, so they are not "
                                      f"candidates; mention them only as a count: {', '.join(silent)}")
    near = _near_misses(filters, kind)
    if near:
        out["note"] = near
    return out


def _near_misses(filters: list[dict], kind: str | None) -> str:
    """A 'contains' word that matches only INSIDE another word (DDR5 inside LPDDR5): say so, so a 'none' answer
    can tell the user what the catalog does state instead of looking empty."""
    notes = []
    for flt in filters:
        if flt.get("op") != "contains":
            continue
        word = str(flt["value"]).lower()
        inside = sorted({str(v[flt["field"]]["value"]) for v in _load()["facts"].values()
                         if flt["field"] in v and (not kind or v["kind"]["value"] == kind)
                         and word in str(v[flt["field"]]["value"]).lower() and not _contains(v[flt["field"]]["value"], word)})
        if inside:
            n = sum(1 for v in _load()["facts"].values() if flt["field"] in v and str(v[flt["field"]]["value"]) in inside
                    and (not kind or v["kind"]["value"] == kind))
            notes.append(f"'{flt['value']}' was matched as a whole word only. {n} products state {', '.join(inside)}, "
                         f"which is a different value; mention this.")
    return " ".join(notes)


def _extras(vals: dict, filters: list[dict], stated: list[dict]) -> dict:
    """Values exactly at the asked limit, and related values that can rule a product in or out."""
    edge = [f"{flt['field']} = {vals[flt['field']]['value']} meets the limit asked ({flt['op']} {flt['value']}) "
            "exactly, with no margin: still a fit, but say so" for flt in stated
            if flt["op"] in (">=", "<=") and vals[flt["field"]]["value"] == flt["value"]]
    edge += [f"{flt['field']} = '{vals[flt['field']]['value']}' is a hedge (it names both options): not a confirmed "
             "fit, check with the vendor" for flt in stated
             if flt["op"] in ("contains", "=") and "/" in str(vals[flt["field"]]["value"])]
    asked = {flt["field"] for flt in filters}
    related = {}
    for flt in filters:
        for r in RELATED.get(flt["field"], []):
            if r not in asked and r not in related:
                related[r] = _value(vals[r]) if r in vals and vals[r]["value"] is not None else "not stated"
    out = {}
    if edge:
        out["at_edge"] = edge
    if related:
        out["related"] = related
    return out


def _review(r: dict) -> dict:
    """A Review-sheet row as the agent should pass it on: what, what to do, and that it is OUR catalog's finding.
    A finding that compares a box with the module it is built on also carries that link with its own source,
    so the answer can say WHY the two datasheets are compared."""
    out = {"severity": r["Severity"], "product": r["Product"], "field": r["Field"] or "", "finding": r["Finding"],
           "what_to_do": r["What to do"], "where_to_look": r["Where to look"] or "", "cite": REVIEW_CITE}
    for rel in _load()["relations"]:
        target = rel["Target in this catalog"] or ""
        if rel["Product"] == r["Product"] and rel["Relation"] == "built_on" and target and target in (r["Finding"] or ""):
            out["link"] = f"{r['Product']} is built on the {target} ({rel['File']} p.{rel['Page']})"
    return out


def get_product(name: str) -> dict:
    """Every stated value of one product, each with its "cite", plus its links (built on, pin-compatible...) and
    any Review findings. If you know the product name, call this directly; no need to search first."""
    product, candidates = _resolve(name)
    if not product:
        return {"error": f"no unique product for '{name}'", "candidates": candidates}
    vals = _load()["facts"][product]
    return {"product": product,
            "values": {k: _value(f) for k, f in vals.items() if k != "summary" and f["value"] is not None},
            "summary": _value(vals["summary"], printed=True),
            "relations": [_relation(r) for r in _load()["relations"] if r["Product"] == product],
            "review": _reviews_for([product])}


def _relation(r: dict) -> dict:
    return {"relation": r["Relation"], "target": r["Target (as printed)"],
            "target_in_catalog": r["Target in this catalog"] or "not in this catalog",
            "cite": f"({r['File']} p.{r['Page']})"}


def _reviews_for(products: list[str]) -> list[dict]:
    return [_review(r) for r in _load()["review"]
            if any(p == r["Product"] or p in (r["Finding"] or "") for p in products)]


def compare_products(names: list[str], fields: list[str] | None = None) -> dict:
    """Side by side, each value with its "cite"; "not stated" where a datasheet is silent. Adds caveats (TOPS basis,
    Super mode, temps), relations and Review findings. Without fields it shows the key fields engineers compare
    first; pass fields=[...] (ids from list_fields) for others."""
    products, errors = [], []
    for n in names:
        p, cands = _resolve(n)
        (products.append(p) if p else errors.append({"name": n, "candidates": cands}))
    if errors:
        return {"error": "could not identify every product", "details": errors}
    data = _load()["facts"]
    if not fields:
        fields = [k for k in KEY_FIELDS if any(k in data[p] and data[p][k]["value"] is not None for p in products)]
    table = {f: {p: (_value(data[p][f]) if f in data[p] and data[p][f]["value"] is not None else "not stated")
                 for p in products} for f in fields}
    caveats = sorted({CAVEATS[f] for f in fields if f in CAVEATS})
    bases = {p: data[p]["tops_basis"]["value"] if "tops_basis" in data[p] else "not stated" for p in products}
    if "tops" in fields and len(set(bases.values())) > 1:
        caveats.append(f"TOPS bases differ: {bases}. Do not compare these TOPS numbers directly.")
    relations = [{"product": p, **_relation(r)} for r in _load()["relations"] for p in products if r["Product"] == p]
    return {"products": products, "fields": table, "caveats": caveats, "relations": relations,
            "review": _reviews_for(products)}


def get_source(product: str, field: str) -> dict:
    """Where exactly a value is printed: file, page, table row and the exact printed text.
    Use this whenever the user asks WHERE a value is, or to "show me" / "prove it": quote the printed text with
    its page and row."""
    p, cands = _resolve(product)
    if not p:
        return {"error": f"no unique product for '{product}'", "candidates": cands}
    facts = _load()["facts"][p]
    key = field.strip().lower().removeprefix("unmapped: ")
    # a field id, or a printed attribute name that is not a catalog column yet ("unmapped: Radar Interface"),
    # or a column's label: a value that IS printed must never come back as "not stated"
    f = facts.get(field) or next((v for k, v in facts.items()
                                  if key in (k.lower().removeprefix("unmapped: "), str(v["label"]).lower().removeprefix("unmapped: "))), None)
    if not f or f["value"] is None:
        return {"product": p, "field": field, "result": "not stated in this product's datasheet"}
    out = {"product": p, "field": f["field"], **_value(f, printed=True), "file": f["file"], "page": f["page"],
           "table_row": f["row"] or "not a table row (from the summary text above the table)"}
    if f["field"].startswith("unmapped: "):
        out["note"] = ("printed in the datasheet, but not a catalog column yet (not in config/fields.csv): "
                       "this is the printed text, not parsed or checked")
    return out


SEARCH_PAGE = 40


def search_text(query: str, offset: int = 0) -> dict:
    """Search the printed text of every value and summary for words that are not a field
    (e.g. 'railway', 'MIL-STD', 'humanoid'). Returns "total" and one page of hits; if "next_offset" is set,
    call again with that offset to get the rest. Products whose NAME matches are listed separately
    (use get_product for those). To look up a product you can name, use get_product instead."""
    words = [w for w in query.lower().replace("'", " ").replace('"', " ").split() if len(w) > 1]
    if not words:
        return {"total": 0, "hits": [], "note": "give at least one word"}
    named = [p for p in _load()["facts"] if all(w in p.lower() for w in words)]
    hits = []
    for p, vals in _load()["facts"].items():
        for k, f in vals.items():
            printed = str(f["printed"]).lower()
            # a hit needs at least one word in the printed text itself; the product name may supply the rest
            if k != "source_file" and any(w in printed for w in words) and all(w in f"{p.lower()} {printed}" for w in words):
                hits.append({"product": p, "field": k, **_value(f, printed=True)})
    page = hits[offset:offset + SEARCH_PAGE]
    out = {"total": len(hits), "shown": f"{offset + 1}-{offset + len(page)}" if page else "0", "hits": page}
    if offset + SEARCH_PAGE < len(hits):
        out["next_offset"] = offset + SEARCH_PAGE
        out["note"] = f"{len(hits) - offset - len(page)} more hits: call again with offset={offset + SEARCH_PAGE}"
    if named:
        out["products_matching_name"] = named
    if not hits and not named:
        out["note"] = "no match; try fewer words, or get_product / find_products"
    return out


def review_findings(severity: str | None = None, product: str | None = None) -> list[dict]:
    """The catalog's own list of conflicts, warnings, gaps and notes (the Review sheet), each with "what_to_do".
    These are OUR checks across datasheets, so cite them as (catalog Review sheet), not as a datasheet.
    Filter by severity (conflict, warning, gap, info) and/or product name."""
    rows = _load()["review"]
    if product:
        p, _ = _resolve(product)
        rows = [r for r in rows if (p or product) == r["Product"] or (p or product) in (r["Finding"] or "")]
    return [_review(r) for r in rows if not severity or r["Severity"] == severity]
