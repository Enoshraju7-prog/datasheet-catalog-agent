"""Step 1 · Read. Turn one PDF into its title, summary and table rows, each with its page and row number.

Why pdfplumber's table finder: it uses the ruling lines drawn around the cells. Plain text extraction reads the
page-2 tables column by column (all labels first, then all values), so rows would be paired wrongly.
No AI model is involved: this is geometry and text only.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pdfplumber

from .model import Datasheet

HEADER = ["Spec type", "Attribute", "Value"]
FOOTER = re.compile(r"^Page \d+$")


def product_id(path: Path) -> str:
    return path.name.removesuffix(".pdf").removesuffix("_datasheet")


def clean(cell: str | None) -> str:
    """A cell that wraps over two lines comes back with a line break; join it with a space."""
    return re.sub(r"\s+", " ", cell or "").strip()


def read_pdf(path: Path) -> Datasheet:
    sheet = Datasheet(file=path.name, product=product_id(path), title="", summary="",
                      sha256=hashlib.sha256(path.read_bytes()).hexdigest(), pages=0)
    with pdfplumber.open(path) as pdf:
        sheet.pages = len(pdf.pages)
        for page_no, page in enumerate(pdf.pages, 1):
            found = page.find_tables()
            # Only a table that starts with our header is a spec table. Anything else (a revision history, a
            # paragraph that happens to look like 3 columns) is ignored, so prose never becomes a spec row.
            tables = [t for t in found if [clean(c) for c in (t.extract() or [[]])[0]] == HEADER]
            if len(found) > len(tables):
                sheet.problems.append(f"page {page_no}: ignored {len(found) - len(tables)} table(s) without the "
                                      f"'{' | '.join(HEADER)}' header")
            if len(tables) > 1:
                sheet.problems.append(f"page {page_no}: expected 1 spec table, found {len(tables)}")
            if page_no == 1:
                top = tables[0].bbox[1] if tables else page.height
                sheet.title, sheet.summary = _title_and_summary(page, top)
            row_no = 0
            for table in tables:
                for cells in table.extract():
                    cells = [clean(c) for c in cells]
                    if cells == HEADER:
                        continue
                    row_no += 1
                    if len(cells) != 3 or not all(cells):
                        sheet.problems.append(f"page {page_no} row {row_no}: unexpected cells {cells}")
                        continue
                    sheet.rows.append({"page": page_no, "row": row_no, "spec_type": cells[0],
                                       "attribute": cells[1], "value": cells[2]})
    if not sheet.title:
        sheet.problems.append("no title found")
    return sheet


def recognised(sheet: Datasheet) -> bool:
    """A file is in a layout we can read only if at least one spec table gave rows."""
    return bool(sheet.rows)


def _title_and_summary(page, table_top: float) -> tuple[str, str]:
    """The title is the line in the biggest font above the table. The summary is the text between it and the table."""
    above = page.crop((0, 0, page.width, table_top))
    words = above.extract_words(extra_attrs=["size"])
    if not words:
        return "", ""
    biggest = max(w["size"] for w in words)
    title = " ".join(w["text"] for w in words if abs(w["size"] - biggest) < 0.5)
    lines = [ln.strip() for ln in (above.extract_text() or "").splitlines()]
    body = [ln for ln in lines if ln and ln != title and ln != "Specifications" and not FOOTER.match(ln)]
    return title, " ".join(body)
