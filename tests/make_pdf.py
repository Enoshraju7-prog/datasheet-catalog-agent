"""A tiny PDF writer for tests: a title, some text lines and optional ruled tables. No extra library needed.

It lets the tests build PDFs in OTHER layouts (no spec table, a table without our header, a spec table without
a Device Type row) and prove the pipeline reports them instead of crashing.
"""
from __future__ import annotations

from pathlib import Path


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(path: Path, title: str, lines: list[str] = (), tables: list[list[list[str]]] = ()) -> Path:
    """One A4 page. The title is 18 pt, text lines 10 pt, then each table as a grid of 150 x 20 pt cells."""
    ops, y = [], 800
    ops.append(f"BT /F1 18 Tf 50 {y} Td ({_esc(title)}) Tj ET")
    for line in lines:
        y -= 16
        ops.append(f"BT /F1 10 Tf 50 {y} Td ({_esc(line)}) Tj ET")
    for table in tables:
        y -= 30
        cols, w, h = len(table[0]), 150, 20
        top, left = y, 50
        for r in range(len(table) + 1):  # horizontal rules
            ops.append(f"{left} {top - r * h} m {left + cols * w} {top - r * h} l S")
        for c in range(cols + 1):  # vertical rules
            ops.append(f"{left + c * w} {top} m {left + c * w} {top - len(table) * h} l S")
        for r, row in enumerate(table):
            for c, cell in enumerate(row):
                ops.append(f"BT /F1 9 Tf {left + c * w + 4} {top - (r + 1) * h + 6} Td ({_esc(cell)}) Tj ET")
        y = top - len(table) * h
    stream = "\n".join(ops).encode("cp1252")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + obj + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    path.write_bytes(bytes(out))
    return path
