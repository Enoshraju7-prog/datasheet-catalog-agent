"""Intake: a zip (or folder) of datasheet PDFs -> a checked batch folder with the Excel catalog and CSV copies.

No AI here (same rule as the rest of src/catalog). Each batch gets its own folder under data/batches/, named from the
zip's SHA-256, so the same zip always lands in the same place and a re-run rebuilds it the same way.

A zip from outside is not trusted. Only real PDFs are kept, and every file left out is listed with its reason:
not a PDF, no %PDF header, encrypted, too large, suspicious compression, a zip inside the zip, or a duplicate.
Folder paths inside the zip are ignored (a name such as ../../x.pdf is stored as x.pdf), so nothing is written outside
the batch folder.
"""
from __future__ import annotations

import csv
import hashlib
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from openpyxl import load_workbook

from .build import Catalog, build
from .model import ROOT
from .write_excel import fingerprint, write

BATCHES = ROOT / "data" / "batches"
MAX_FILE = 100 * 2**20        # 100 MB per PDF
MAX_TOTAL = 2 * 2**30         # 2 GB unpacked in all
MAX_RATIO = 100               # unpacked / packed: far above any real PDF, typical of a zip bomb
CSV_SHEETS = ("Catalog", "Facts", "Relations", "Review", "Fields")


@dataclass
class Intake:
    source: Path
    sha256: str
    folder: Path
    accepted: list[str] = field(default_factory=list)              # file names kept, in batch pdfs/
    rejected: list[tuple[str, str]] = field(default_factory=list)  # (name in the zip, reason)
    catalog: Catalog | None = None
    xlsx: Path | None = None
    csvs: list[Path] = field(default_factory=list)
    fingerprint: str = ""


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def _safe_name(name: str) -> str:
    base = PurePosixPath(name.replace("\\", "/")).name
    return re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._") or "file.pdf"


def _original_first(name: str) -> tuple:
    """Order files so that, among identical copies, the original name is kept: 'X.pdf' before 'X (1).pdf' or
    'Copy of X.pdf', and a shorter name before a longer one."""
    base = PurePosixPath(name.replace("\\", "/")).name.lower()
    return bool(re.search(r"\(\d+\)|\bcopy\b", base)), len(base), name


def _members(source: Path):
    """(name, size, packed_size, encrypted, read) for each file in a zip or a folder."""
    if source.is_dir():
        for p in sorted((x for x in source.rglob("*") if x.is_file()), key=lambda x: _original_first(str(x))):
            yield str(p.relative_to(source)), p.stat().st_size, p.stat().st_size, False, p.read_bytes
        return
    with zipfile.ZipFile(source) as zf:
        for info in sorted(zf.infolist(), key=lambda i: _original_first(i.filename)):
            if not info.is_dir():
                yield (info.filename, info.file_size, info.compress_size, bool(info.flag_bits & 0x1),
                       lambda i=info: zf.read(i))


def receive(source: Path, folder: Path) -> tuple[list[str], list[tuple[str, str]]]:
    """Copy every acceptable PDF into folder/pdfs. Returns (accepted file names, [(name, reason)] left out)."""
    pdfs = folder / "pdfs"
    if pdfs.exists():
        shutil.rmtree(pdfs)  # a re-run rebuilds the batch from the zip, never mixes old files in
    pdfs.mkdir(parents=True)
    accepted, rejected, seen, total = [], [], {}, 0
    for name, size, packed, encrypted, read in _members(source):
        parts = PurePosixPath(name.replace("\\", "/")).parts
        if ".." in parts or name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
            rejected.append((name, "unsafe path (points outside the zip's folder); not opened"))
            continue
        if any(p == "__MACOSX" or p.startswith(".") for p in parts):
            continue  # macOS / hidden helper files (._x, .DS_Store): not datasheets, not worth a line in the report
        suffix = PurePosixPath(name).suffix.lower()
        reason = ("a zip inside the zip is not opened; zip its PDFs directly" if suffix == ".zip"
                  else "not a PDF" if suffix != ".pdf"
                  else "encrypted (password-protected zip entry)" if encrypted
                  else f"too large ({size / 2**20:.0f} MB; limit {MAX_FILE // 2**20} MB)" if size > MAX_FILE
                  else "suspicious compression ratio (possible zip bomb)" if packed and size / packed > MAX_RATIO
                  else "the batch is over 2 GB unpacked" if total + size > MAX_TOTAL
                  else "")
        if reason:
            rejected.append((name, reason))
            continue
        data = read()
        if b"%PDF-" not in data[:1024]:
            rejected.append((name, "not a real PDF (no %PDF header)"))
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen:
            rejected.append((name, f"duplicate of {seen[digest]} (same bytes)"))
            continue
        safe = _safe_name(name)
        stem, n = safe[:-4], 2
        while (pdfs / safe).exists():  # same name, different content: keep both, never overwrite
            safe, n = f"{stem}_{n}.pdf", n + 1
        (pdfs / safe).write_bytes(data)
        seen[digest], total = safe, total + size
        accepted.append(safe)
    return accepted, rejected


def export_csv(xlsx: Path, out: Path) -> list[Path]:
    """CSV copies of the main sheets, read back from the Excel file so both always say the same."""
    out.mkdir(parents=True, exist_ok=True)
    wb = load_workbook(xlsx, read_only=True)
    paths = []
    for name in CSV_SHEETS:
        rows = list(wb[name].iter_rows(values_only=True))
        if name == "Catalog":
            rows = rows[1:]  # row 1 is the group band; row 2 holds the column names
        path = out / f"{name.lower()}.csv"
        with path.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel opens °C and – correctly
            csv.writer(f).writerows(["" if v is None else v for v in r] for r in rows)
        paths.append(path)
    return paths


def intake(source: Path, batches: Path = BATCHES) -> Intake:
    source = Path(source).expanduser().resolve()
    if not source.exists():
        raise FileNotFoundError(source)
    if source.is_file() and not zipfile.is_zipfile(source):
        raise ValueError(f"{source.name} is not a zip file")
    digest = _sha256(source) if source.is_file() else hashlib.sha256(source.name.encode()).hexdigest()
    run = Intake(source, digest, batches / f"batch-{digest[:12]}")
    run.accepted, run.rejected = receive(source, run.folder)
    if not run.accepted:
        return run
    run.catalog = build(run.folder / "pdfs")
    run.xlsx = run.folder / "catalog.xlsx"
    tmp = run.folder / "catalog.tmp.xlsx"
    write(run.catalog, tmp)
    tmp.replace(run.xlsx)  # a reader never sees a half-written file
    run.csvs = export_csv(run.xlsx, run.folder / "csv")
    run.fingerprint = fingerprint(run.catalog)
    return run
