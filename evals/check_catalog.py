"""Score the catalog:  uv run check-catalog

Accuracy check: compare the catalog with values a person read from the PDFs by hand (evals/golden.csv).

'not stated' (or an empty 'expected') means the person checked the PDF and the value is NOT stated: the catalog must be empty too.
"""
from __future__ import annotations

import csv
from pathlib import Path

from catalog.build import Catalog, build
from catalog.model import ROOT
from catalog.parse import to_number


NOT_STATED = {"", "not stated", "not_stated", "n/a", "-"}


def _match(expected: str, got: object) -> bool:
    if expected.strip().lower() in NOT_STATED:
        return got is None
    if got is None:
        return False
    if isinstance(got, bool):
        return expected.lower() == "yes" and got
    if isinstance(got, (int, float)):
        try:
            return abs(to_number(expected) - got) < 1e-9
        except ValueError:
            return False
    # text: what the person wrote must appear in the catalog value (ignoring case and extra spaces)
    return " ".join(expected.lower().split()) in " ".join(str(got).lower().split())


def score(catalog: Catalog, path: Path) -> tuple[int, int, list[str]]:
    rows = [r for r in csv.DictReader(path.read_text(encoding="utf-8").splitlines()) if r["product"].strip()]
    rows = [r for r in rows if r.get("checked_by", "").strip()]  # only rows a person has actually checked
    misses = []
    for r in rows:
        fact = catalog.value(r["product"], r["field"])
        got = fact.value if fact else None
        if not _match(r["expected"], got):
            misses.append(f"{r['product']} · {r['field']}: expected {r['expected'] or '(not stated)'!r}, "
                          f"catalog has {got!r}")
    return len(rows) - len(misses), len(rows), misses


class _Saved:
    """The committed Excel, read back, for a fresh clone that has no PDFs (they are not in the repo)."""
    def __init__(self) -> None:
        from types import SimpleNamespace
        from agent import tools
        self.facts = tools._load()["facts"]
        self._fact = SimpleNamespace

    def value(self, product: str, field: str):
        from agent import tools
        name = product if product in self.facts else (tools._resolve(product)[0] or product)
        f = self.facts.get(name, {}).get(field)
        return self._fact(value=f["value"]) if f else None


def main() -> None:
    pdfs = ROOT / "data" / "datasheets"
    if any(pdfs.glob("*.pdf")):
        catalog, what = build(pdfs), "built now from the PDFs"
    else:
        catalog, what = _Saved(), "the committed Excel; put the 20 PDFs in data/datasheets/ to rebuild and check the build"
    right, total, misses = score(catalog, ROOT / "evals" / "golden_values.csv")
    print(f"Catalog: {what}")
    print(f"{right}/{total} hand-checked values correct" + (f" ({100 * right / total:.0f}%)" if total else
          " (fill evals/golden_values.csv first; see evals/README.md)"))
    for m in misses:
        print("  MISS", m)


if __name__ == "__main__":
    main()
