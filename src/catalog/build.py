"""One command runs steps 1-6:  uv run build-catalog

PDFs -> facts -> normalised, corrected, linked, checked catalog -> Excel.
No AI model is used anywhere in src/catalog (a test checks the imports). Same PDFs + same config -> same catalog.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, field
from pathlib import Path

from .link import link, table_relations
from .fields import Field, load_fields
from .model import CONFIG, ROOT, Datasheet, Fact, Finding, Relation
from .parse import ParseError, parse, to_number
from .read_pdf import HEADER, read_pdf, recognised
from .summary import summary_facts, summary_relations
from .checks import verify

KIND = {"System-on-Module": "Module", "Developer Kit": "Developer kit", "Board Kit": "Board kit"}


@dataclass
class Catalog:
    fields: list[Field]
    sheets: dict[str, Datasheet]   # product id -> datasheet (in file-name order)
    facts: list[Fact]
    relations: list[Relation]
    findings: list[Finding]
    skipped: list[str] = field(default_factory=list)  # PDFs in a layout we cannot read (listed on Review)

    def titles(self) -> dict[str, str]:
        return {pid: s.title for pid, s in self.sheets.items()}

    def value(self, product: str, field: str) -> Fact | None:
        return next((f for f in self.facts if f.product == product and f.field == field), None)


def table_facts(sheet: Datasheet, by_attribute: dict[str, Field], findings: list[Finding]) -> list[Fact]:
    facts = []
    for r in sheet.rows:
        where = dict(file=sheet.file, page=r["page"], row=r["row"])
        field = by_attribute.get(r["attribute"])
        if field is None:  # never drop an unknown attribute: keep it as text and tell a person
            facts.append(Fact(sheet.product, f"unmapped: {r['attribute']}", r["value"], "", r["value"], **where,
                              note=f"spec type '{r['spec_type']}'"))
            findings.append(Finding("gap", sheet.title, r["attribute"], f"Attribute '{r['attribute']}' is not in "
                                    "config/fields.csv; kept as text in Facts", "Add a row to the field registry",
                                    f"{sheet.file} p.{r['page']}"))
            continue
        try:
            value = parse(field, r["value"])
        except ParseError as err:
            facts.append(Fact(sheet.product, field.field, None, field.unit, r["value"], **where, method="unparsed",
                              note=str(err)))
            findings.append(Finding("warning", sheet.title, field.field, f"Could not read '{r['value']}': {err}",
                                    "Fix the parser or add a correction", f"{sheet.file} p.{r['page']}"))
            continue
        if field.type == "range":
            facts += [Fact(sheet.product, f"{field.field}_min", value[0], field.unit, r["value"], **where),
                      Fact(sheet.product, f"{field.field}_max", value[1], field.unit, r["value"], **where)]
        else:
            facts.append(Fact(sheet.product, field.field, value, field.unit, r["value"], **where))
    return facts


def identity_facts(sheet: Datasheet, facts: list[Fact]) -> list[Fact]:
    """Title, summary, source file, and the derived Kind / Manufacturer when the table does not print them."""
    have = {f.field: f for f in facts}
    out = [Fact(sheet.product, "product", sheet.title, "", sheet.title, sheet.file, 1, None, "title"),
           Fact(sheet.product, "summary", sheet.summary, "", sheet.summary, sheet.file, 1, None, "summary"),
           Fact(sheet.product, "source_file", sheet.file, "", sheet.file, sheet.file, 1, None, "derived",
                note=f"{sheet.pages} page(s), sha256 {sheet.sha256[:12]}")]
    if "device_type" in have:
        d = have["device_type"]
        out.append(Fact(sheet.product, "kind", KIND.get(d.value, d.value), "", d.printed, d.file, d.page, d.row,
                        "derived", note="from Device Type"))
    elif "manufacturer" in have:
        m = have["manufacturer"]
        out.append(Fact(sheet.product, "kind", "Partner system", "", m.printed, m.file, m.page, m.row, "derived",
                        note="no Device Type row; a partner Manufacturer row is printed"))
    if "manufacturer" not in have and sheet.file.startswith("NVIDIA_"):
        out.append(Fact(sheet.product, "manufacturer", "NVIDIA", "", sheet.file, sheet.file, 1, None, "derived",
                        note="not printed in the PDF; taken from the file name"))
    return out


def same(a: object, b: object) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 0.005 * max(abs(a), abs(b), 1e-9)
    small, big = sorted((set(str(a).lower().replace("(", " ").replace(")", " ").replace(",", " ").split()),
                         set(str(b).lower().replace("(", " ").replace(")", " ").replace(",", " ").split())), key=len)
    return small <= big


def merge_summary(sheet: Datasheet, facts: list[Fact], findings: list[Finding]) -> list[Fact]:
    """Summary facts fill gaps only. The table wins; a disagreement goes to Review."""
    have = {f.field: f for f in facts}
    out = []
    for s in summary_facts(sheet):
        if s.field == "tops_basis":  # the basis belongs to one TOPS number; use it only if that number is the table's
            applies_to = to_number(s.note.removeprefix("applies to ").removesuffix(" TOPS"))
            if "tops" not in have or not same(have["tops"].value, applies_to):
                continue
        t = have.get(s.field)
        if t is None:
            out.append(s)
        elif not same(t.value, s.value):
            findings.append(Finding("conflict", sheet.title, s.field, f"Table says '{t.printed}', summary says "
                                    f"'{s.printed}'", "Check which is right; fix in corrections.csv",
                                    f"{sheet.file} p.{t.page}"))
    return out


def apply_corrections(facts: list[Fact], fields: list[Field], titles: dict[str, str],
                      path: Path = CONFIG / "corrections.csv") -> list[Fact]:
    """A person's fix is applied on every run, so it is never lost when the pipeline re-runs."""
    if not path.exists():
        return facts
    types = {}
    for f in fields:
        for col, _ in f.columns():
            types[col] = "number" if f.type == "range" else f.type
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    for c in csv.DictReader(lines):
        if c["product"] not in titles or c["field"] not in types:
            raise ValueError(f"corrections.csv: unknown product or field: {c['product']} / {c['field']}")
        kind, raw = types[c["field"]], c["value"]
        value = (to_number(raw) if kind in ("number", "int") else True if kind == "bool" else raw) if raw else None
        old = next((f for f in facts if f.product == c["product"] and f.field == c["field"]), None)
        if old:
            facts.remove(old)
        file, _, page = c["source"].partition(" p.")
        facts.append(Fact(c["product"], c["field"], value, old.unit if old else "", old.printed if old else "",
                          file or (old.file if old else ""), int(page or (old.page if old else 1)),
                          old.row if old else None, "corrected",
                          note=f"was {old.value!r}; {c['reason']} (by {c['by']})" if old else c["reason"]))
    return facts


def build(pdf_dir: Path) -> Catalog:
    fields = load_fields()
    by_attribute = {f.attribute: f for f in fields if f.attribute}
    findings: list[Finding] = []
    sheets, facts, relations, skipped = {}, [], [], []
    paths = sorted(pdf_dir.glob("*.pdf"))
    if not paths:
        raise FileNotFoundError(f"No PDFs in {pdf_dir}")
    for path in paths:
        sheet = read_pdf(path)
        if not recognised(sheet):  # a different layout: report it and go on; one odd file never stops the run
            skipped.append(sheet.file)
            findings.append(Finding("warning", sheet.title or sheet.file, "",
                                    f"Layout not recognised: no '{' | '.join(HEADER)}' table on any of its "
                                    f"{sheet.pages} page(s). Skipped; this file is NOT in the catalog.",
                                    "Read it by hand, or add a reader for this layout", sheet.file))
            continue
        sheets[sheet.product] = sheet
        findings += [Finding("warning", sheet.title or sheet.file, "", p, "Check this page by hand", sheet.file)
                     for p in sheet.problems]
        own = table_facts(sheet, by_attribute, findings)
        own += identity_facts(sheet, own)
        own += merge_summary(sheet, own, findings)
        facts += own
        relations += summary_relations(sheet)
    titles = {pid: s.title for pid, s in sheets.items()}
    facts = apply_corrections(facts, fields, titles)
    families = {f.value for f in facts if f.field == "module_family"}
    relations = link(table_relations(facts) + relations, titles, families)
    findings += verify(facts, relations, sheets, titles)
    order = {"conflict": 0, "warning": 1, "gap": 2, "info": 3}
    findings.sort(key=lambda f: (order[f.severity], f.product, f.field))
    return Catalog(fields, sheets, facts, relations, findings, skipped)


def main() -> None:
    ap = argparse.ArgumentParser(prog="build-catalog", description="Datasheet PDFs -> one Excel catalog (no AI model)")
    ap.add_argument("--pdfs", type=Path, default=ROOT / "data" / "datasheets")
    ap.add_argument("--out", type=Path, default=ROOT / "catalog" / "nvidia_marketplace_catalog.xlsx")
    args = ap.parse_args()
    from .write_excel import fingerprint, write

    catalog = build(args.pdfs)
    write(catalog, args.out)
    sev: dict[str, int] = {}
    for f in catalog.findings:
        sev[f.severity] = sev.get(f.severity, 0) + 1
    skipped = f" ({len(catalog.skipped)} skipped: layout not recognised)" if catalog.skipped else ""
    print(f"Read {len(catalog.sheets) + len(catalog.skipped)} PDFs -> {len(catalog.sheets)} products{skipped}, "
          f"{sum(f.value is not None for f in catalog.facts)} values (each with file + page), "
          f"{len(catalog.relations)} relations")
    print("Review findings:", ", ".join(f"{n} {s}" for s, n in sev.items()) or "none")
    print(f"Wrote {args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}")
    print("Fingerprint:", fingerprint(catalog)[:16])


if __name__ == "__main__":
    main()
