"""v2: a PDF in another layout must be reported, never crash the run or sneak prose into the catalog.
These tests make their own small PDFs (tests/make_pdf.py), so they run on a fresh clone without the datasheets.
"""
from catalog.build import build
from catalog.read_pdf import read_pdf, recognised

from make_pdf import make_pdf

HEADER = ["Spec type", "Attribute", "Value"]
GOOD = [HEADER, ["General", "Device Type", "System-on-Module"], ["Power", "Power Envelope", "10–20 W"]]


def test_a_table_without_our_header_is_ignored(tmp_path):
    """Like page 13 of NVIDIA's real AGX Orin brief: a paragraph that pdfplumber sees as a 3-column table."""
    pdf = make_pdf(tmp_path / "brochure.pdf", "Some Brochure", ["A marketing paragraph."],
                   tables=[[["CPU, and GPU.", "With", "VPI algorithm"], ["more", "prose", "here"]]])
    sheet = read_pdf(pdf)
    assert sheet.rows == [] and not recognised(sheet)
    assert any("ignored 1 table" in p for p in sheet.problems)


def test_an_unknown_layout_is_skipped_and_reported_not_a_crash(tmp_path):
    make_pdf(tmp_path / "Good_Module_datasheet.pdf", "Good Module", ["A small module."], tables=[GOOD])
    make_pdf(tmp_path / "tech_brief.pdf", "A Technical Brief", ["Only prose, no spec table."])
    catalog = build(tmp_path)
    assert list(catalog.sheets) == ["Good_Module"]
    assert catalog.skipped == ["tech_brief.pdf"]
    skipped = [f for f in catalog.findings if f.source == "tech_brief.pdf"]
    assert len(skipped) == 1 and skipped[0].severity == "warning" and "Layout not recognised" in skipped[0].message
    assert catalog.value("Good_Module", "power_max").value == 20


def test_a_spec_table_without_device_type_gets_a_gap_not_a_crash(tmp_path):
    make_pdf(tmp_path / "Odd_Box_datasheet.pdf", "Odd Box", ["A box."],
             tables=[[HEADER, ["Power", "Power Envelope", "10–20 W"]]])
    catalog = build(tmp_path)
    assert any(f.field == "kind" and f.severity == "gap" for f in catalog.findings)
