"""Step 6 · Write the Excel catalog: Catalog · Facts · Relations · Review · Fields · About.

Catalog = one row per product, typed columns for filtering and comparing.
Facts   = one row per value with its proof (file, page, table row, printed text). Every Catalog cell has a Facts row.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import __version__
from .build import Catalog
from .model import Fact

BOLD, WRAP = Font(bold=True), Alignment(wrap_text=True, vertical="top")
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
GROUP_FILL = PatternFill("solid", fgColor="D9E1F2")
NOTE_FILL = PatternFill("solid", fgColor="FFF2CC")      # value with a condition, or not from the table
CONFLICT_FILL = PatternFill("solid", fgColor="F8CBAD")  # another datasheet or the summary disagrees
KIND_ORDER = {"Module": 0, "Developer kit": 1, "Board kit": 2, "Partner system": 3}


def fingerprint(catalog: Catalog) -> str:
    """Same facts -> same fingerprint. Lets anyone check two runs produced the same catalog."""
    rows = sorted(json.dumps([f.product, f.field, f.value, f.unit, f.printed, f.file, f.page, f.row, f.method,
                              f.qualifier], default=str, ensure_ascii=False) for f in catalog.facts)
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def _display(value: object) -> object:
    return "Yes" if value is True else value


def _source_note(f: Fact) -> str:
    where = f"{f.file}, page {f.page}" + (f", table row {f.row}" if f.row else "")
    lines = [f"Source: {where}", f"Printed: {f.printed[:200]}"]
    if f.method != "table":
        lines.append(f"Method: {f.method}")
    if f.qualifier:
        lines.append(f"Condition: {f.qualifier}")
    if f.note:
        lines.append(f"Note: {f.note[:200]}")
    return "\n".join(lines)


def _header(ws, row: int, names: list[str]) -> None:
    for col, name in enumerate(names, 1):
        cell = ws.cell(row, col, name)
        cell.font, cell.fill, cell.alignment = Font(bold=True, color="FFFFFF"), HEAD_FILL, WRAP


def _widths(ws, max_width: int = 45) -> None:
    """Column width from the longest text, capped; longer text wraps down inside the cell instead of running over."""
    for col in ws.columns:
        longest = max((len(str(c.value)) for c in col if c.value is not None), default=8)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(longest + 2, 8), max_width)
        for cell in col:
            cell.alignment = WRAP


def _table(ws, names: list[str], rows: list[list]) -> None:
    _header(ws, 1, names)
    for r in rows:
        ws.append([_display(v) for v in r])
    ws.freeze_panes, ws.auto_filter.ref = "B2", ws.dimensions
    _widths(ws)


def write(catalog: Catalog, out: Path) -> None:
    wb = Workbook()
    titles = catalog.titles()
    facts = {(f.product, f.field): f for f in catalog.facts}
    conflicts = {(fd.product, fd.field) for fd in catalog.findings if fd.severity == "conflict"}
    warnings = {(fd.product, fd.field) for fd in catalog.findings if fd.severity == "warning"}
    kind = {p: facts[(p, "kind")].value if (p, "kind") in facts else "" for p in titles}
    products = sorted(titles, key=lambda p: (KIND_ORDER.get(kind[p], 9), titles[p].lower()))
    columns = [(col, label, fld) for fld in catalog.fields if fld.in_catalog for col, label in fld.columns()]

    # Catalog: row 1 = group band, row 2 = headers, then one row per product
    ws = wb.active
    ws.title = "Catalog"
    for i, (col, label, fld) in enumerate(columns, 1):
        group = ws.cell(1, i, fld.group if i == 1 or columns[i - 2][2].group != fld.group else None)
        group.font, group.fill = BOLD, GROUP_FILL
        head = ws.cell(2, i, label)
        head.font, head.fill, head.alignment = Font(bold=True, color="FFFFFF"), HEAD_FILL, WRAP
        head.comment = Comment(f"{fld.why}\nPrinted as: {fld.attribute or 'summary / derived'}", "catalog")
    for r, pid in enumerate(products, 3):
        for c, (col, _, _) in enumerate(columns, 1):
            f = facts.get((pid, col))
            if f is None or f.value is None:
                continue  # empty = not stated in the datasheet (never "No")
            cell = ws.cell(r, c, _display(f.value))
            cell.comment = Comment(_source_note(f), "catalog")
            if (titles[pid], col.removesuffix("_min").removesuffix("_max")) in conflicts or \
                    (titles[pid], col) in conflicts:
                cell.fill = CONFLICT_FILL
            elif f.qualifier or f.method not in ("table", "title", "derived") or (titles[pid], col) in warnings:
                cell.fill = NOTE_FILL
    ws.freeze_panes = "B3"
    ws.auto_filter.ref = f"A2:{get_column_letter(len(columns))}{len(products) + 2}"
    _widths(ws, 28)
    ws.row_dimensions[2].height = 45

    labels = {col: label for col, label, _ in columns}
    labels.update({col: label for fld in catalog.fields for col, label in fld.columns()})
    labels.update({"pin_compatible_with": "Pin-compatible with", "separate_sku_of": "Separate SKU of",
                   "built_on": "Built on module", "carrier_fits": "Carrier fits", "power": "Power envelope (W)",
                   "temp": "Device operating temp (°C)"})
    _table(wb.create_sheet("Facts"),
           ["Product", "Field id", "Field", "Value", "Unit", "Condition", "Printed text", "File", "Page",
            "Table row", "Method", "Note"],
           [[titles[f.product], f.field, labels.get(f.field, f.field), f.value, f.unit, f.qualifier, f.printed,
             f.file, f.page, f.row, f.method, f.note]
            for f in sorted(catalog.facts, key=lambda f: (products.index(f.product), f.page, f.row or 0, f.field))])
    _table(wb.create_sheet("Relations"),
           ["Product", "Relation", "Target (as printed)", "Target in this catalog", "Printed text", "File", "Page",
            "Method"],
           [[titles[r.product], r.relation, r.target,
             titles.get(r.target_id, r.target_id) or "not in catalog", r.printed, r.file, r.page, r.method]
            for r in catalog.relations])
    _table(wb.create_sheet("Review"), ["Severity", "Product", "Field", "Finding", "What to do", "Where to look"],
           [[f.severity, f.product, labels.get(f.field, f.field), f.message, f.action, f.source]
            for f in catalog.findings])
    counts = {}
    for f in catalog.facts:
        if f.value is not None:
            counts.setdefault(f.field, set()).add(f.product)
    _table(wb.create_sheet("Fields"),
           ["Column", "Field id", "Group", "Type", "Unit", "Printed attribute", "Products with a value",
            "In Catalog sheet", "Why it matters"],
           [[label, col, fld.group, fld.type, fld.unit, fld.attribute or "(summary / derived)",
             len(counts.get(col, ())), "yes" if fld.in_catalog else "no (Facts only)", fld.why]
            for fld in catalog.fields for col, label in fld.columns()])
    _about(wb.create_sheet("About"), catalog)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)


def _about(ws, catalog: Catalog) -> None:
    sev = {}
    for f in catalog.findings:
        sev[f.severity] = sev.get(f.severity, 0) + 1
    lines = [
        ("NVIDIA Marketplace product catalog", ""),
        ("Built from", f"{len(catalog.sheets)} datasheet PDFs by a rule-based Python pipeline (no AI model)"),
        ("Pipeline version", __version__),
        ("Catalog fingerprint", fingerprint(catalog)),
        ("Values", f"{sum(f.value is not None for f in catalog.facts)} facts, each with file + page"),
        ("Review findings", ", ".join(f"{n} {s}" for s, n in sev.items())),
        ("", ""),
        ("How to read it", ""),
        ("Catalog", "One row per product. Filter with the header arrows. Hover a cell to see its source."),
        ("Empty cell", "Not stated in the datasheet. It never means 'No'."),
        ("Yellow cell", "The value has a condition (e.g. 'without dGPU') or comes from the summary text, not the table."),
        ("Orange cell", "Another datasheet or the summary disagrees. See the Review sheet."),
        ("TOPS", "Compare only like with like: base vs Super mode, sparse vs dense, INT8 TOPS vs FP4 TFLOPS."),
        ("Temperatures", "Device temp = air around a box. TJ / TTP = limits on the module's chip / plate."),
        ("Facts", "Every value with its file, page, table row and the exact printed text."),
        ("Relations", "Which box is built on which module; families; pin-compatibility (only where stated)."),
        ("Review", "Conflicts, gaps and conditions found by the pipeline's checks."),
        ("Fields", "What each column means, its unit, and which customer question it answers."),
        ("", ""),
        ("Input file", "SHA-256"),
    ] + [(s.file, s.sha256) for s in catalog.sheets.values()]
    for row in lines:
        ws.append(list(row))
    for cell in ws["A"]:
        cell.font = BOLD
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 58, 100
