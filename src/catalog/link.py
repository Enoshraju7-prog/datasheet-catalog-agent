"""Step 4 · Link. Which box is built on which module, which family each product belongs to, what is pin-compatible.

A link is made only when a datasheet states it. Names are matched exactly (ignoring case and the word "NVIDIA");
"Jetson T5000" is NOT matched to "Jetson AGX Thor T5000", because the datasheets never say they are the same.
"""
from __future__ import annotations

from .model import Fact, Relation


def _norm(name: str) -> str:
    return " ".join(name.lower().replace("nvidia", "").split())


def resolve(target: str, titles: dict[str, str], families: set[str], family_first: bool = False) -> str:
    """Catalog product id for an exact title match, 'family: X' for a family, else '' (not in the catalog)."""
    key = _norm(target)
    product = next((pid for pid, title in titles.items() if _norm(title) == key), "")
    family = next((f"family: {f}" for f in sorted(families)
                   if _norm(f) == key or _norm(f).endswith(" " + key)), "")
    return (family or product) if family_first else (product or family)


def table_relations(facts: list[Fact]) -> list[Relation]:
    kinds = {"module": "built_on", "module_family": "member_of_family"}
    return [Relation(f.product, kinds[f.field], str(f.value), "", f.printed, f.file, f.page, "table")
            for f in facts if f.field in kinds]


def link(relations: list[Relation], titles: dict[str, str], families: set[str]) -> list[Relation]:
    for r in relations:
        r.target_id = resolve(r.target, titles, families, family_first=r.relation == "member_of_family")
    return sorted(relations, key=lambda r: (r.product, r.relation, r.target))
