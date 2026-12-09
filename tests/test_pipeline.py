"""End-to-end checks on the real 20 PDFs (skipped if data/datasheets is missing, e.g. on a fresh clone)."""
import pytest

from catalog.build import build
from catalog.write_excel import fingerprint
from catalog.fields import load_fields
from catalog.model import ROOT

PDFS = ROOT / "data" / "datasheets"
pytestmark = pytest.mark.skipif(not any(PDFS.glob("*.pdf")), reason="datasheet PDFs not present")


@pytest.fixture(scope="module")
def catalog():
    return build(PDFS)


def test_every_table_row_is_read_and_has_a_source(catalog):
    assert len(catalog.sheets) == 20
    assert all(not s.problems for s in catalog.sheets.values())
    rows = {(f.file, f.page, f.row) for f in catalog.facts if f.row}
    assert len(rows) == sum(len(s.rows) for s in catalog.sheets.values()) == 466
    assert all(f.file and f.page >= 1 for f in catalog.facts)


def test_every_attribute_is_mapped_and_parsed(catalog):
    assert not [f for f in catalog.facts if f.field.startswith("unmapped") or f.method == "unparsed"]


def test_flags_left_out_of_the_catalog_are_covered_by_a_count(catalog):
    """We hide 'CAN Bus: Yes' only because 'CAN ports' says the same. Prove it for every hidden flag."""
    covers = {"can": "can_ports", "serial": "serial_ports", "dio": "dio_channels", "mpcie": "mpcie_slots"}
    hidden = [f.field for f in load_fields() if f.type == "bool" and not f.in_catalog]
    assert sorted(hidden) == sorted(covers)
    for flag, count in covers.items():
        for fact in [f for f in catalog.facts if f.field == flag]:
            assert catalog.value(fact.product, count) is not None, (fact.product, flag)


def test_traps_are_caught(catalog):
    review = [(f.severity, f.product, f.field) for f in catalog.findings]
    assert ("conflict", "NRU-120S", "tops") in review              # 22 vs 32 TOPS
    assert ("warning", "IGX Orin 700", "tops") in review           # 1,705 TOPS and the optional dGPU
    assert ("gap", "AIB-MN33-S1", "cooling") in review             # not stated is not "fanless"
    assert sum(1 for f in catalog.findings if f.field == "lifecycle") == 3  # TX2, NRU-120S, J2012
    nano = "NVIDIA_Jetson_Orin_Nano_8GB"
    assert catalog.value(nano, "tops").value == 40 and catalog.value(nano, "tops_super").value == 67
    assert catalog.value(nano, "power_max").value == 15 and catalog.value(nano, "power_super_max").value == 25
    assert catalog.value("NVIDIA_Jetson_AGX_Orin_64GB", "tops_basis").method == "summary"


def test_same_pdfs_give_the_same_catalog(catalog):
    assert fingerprint(build(PDFS)) == fingerprint(catalog)
