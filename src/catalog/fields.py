"""Step 3a · The field registry: printed attribute name -> our column, unit, type and why it matters.

The registry is configuration (config/fields.csv), not code. A new layout or a new company means new rows there.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .model import CONFIG


@dataclass(frozen=True)
class Field:
    attribute: str          # printed attribute name in the PDF table ("" for fields from summary or derived)
    field: str
    label: str
    group: str
    type: str               # text | number | int | bool | range
    unit: str
    printed_unit: str       # unit text expected after the number in the PDF ("" if none is printed)
    in_catalog: bool
    why: str

    def columns(self) -> list[tuple[str, str]]:
        """(field id, column header) pairs in the Catalog sheet. A range becomes two columns."""
        if self.type == "range":
            unit = f" ({self.unit})" if self.unit else ""
            base = self.label.replace(f" ({self.unit})", "")
            return [(f"{self.field}_min", f"{base} min{unit}"), (f"{self.field}_max", f"{base} max{unit}")]
        return [(self.field, self.label)]


def load_fields(path: Path = CONFIG / "fields.csv") -> list[Field]:
    with path.open(newline="", encoding="utf-8") as f:
        return [Field(r["attribute"], r["field"], r["label"], r["group"], r["type"], r["unit"],
                      r["printed_unit"], r["in_catalog"] == "yes", r["why"]) for r in csv.DictReader(f)]
