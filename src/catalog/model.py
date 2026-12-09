"""The shapes of the data. Everything the pipeline knows is a Fact, a Relation or a Finding.

A Fact is one value with its proof: which product, which field, the typed value and unit,
and exactly where it was printed (file, page, table row, printed text).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"


@dataclass
class Fact:
    product: str            # product id (the PDF file name without "_datasheet.pdf")
    field: str              # our field id from config/fields.csv, e.g. "tops" or "power_min"
    value: object           # float, int, bool or str
    unit: str               # canonical unit, e.g. "W", "°C", "" for none
    printed: str            # the exact text in the PDF (table value, or the summary words)
    file: str
    page: int
    row: int | None = None  # table row on that page (1 = first row under the header); None for summary facts
    method: str = "table"   # table | summary | derived | corrected
    qualifier: str = ""     # condition that changes the meaning, e.g. "without dGPU" or "INT8, sparse"
    note: str = ""


@dataclass
class Relation:
    product: str
    relation: str           # built_on | member_of_family | pin_compatible_with | carrier_fits | separate_sku_of
    target: str             # name as printed
    target_id: str          # catalog product id when the target is in the catalog, else ""
    printed: str
    file: str
    page: int
    method: str


@dataclass
class Finding:
    severity: str           # conflict | warning | gap | info
    product: str
    field: str
    message: str
    action: str             # what a person should do
    source: str = ""        # "file p.N" where to look


@dataclass
class Datasheet:
    file: str
    product: str            # product id
    title: str
    summary: str
    sha256: str
    pages: int
    rows: list[dict] = field(default_factory=list)  # {page, row, spec_type, attribute, value}
    problems: list[str] = field(default_factory=list)  # layout surprises found while reading
