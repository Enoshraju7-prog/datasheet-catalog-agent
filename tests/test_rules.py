"""Summary rules and checks, on small made-up datasheets so each rule is tested on its own."""
from catalog.build import merge_summary, table_facts
from catalog.fields import load_fields
from catalog.model import Datasheet, Fact, Finding, Relation
from catalog.summary import summary_facts, summary_relations
from catalog.checks import verify


def sheet(summary, product="P", title="Product P"):
    return Datasheet(file=f"{product}_datasheet.pdf", product=product, title=title, summary=summary, sha256="0", pages=1)


def by_field(facts):
    return {f.field: f for f in facts}


def test_price_part_number_power_condition_and_lifecycle():
    s = sheet("IGX kit (P/N 900-1) with dGPU support; up to 125 W without dGPU, 10-year lifecycle (until 2033), $249.")
    f = by_field(summary_facts(s))
    assert f["price_usd"].value == 249
    assert f["part_number"].value == "900-1"
    assert f["max_power_w"].value == 125 and f["max_power_w"].qualifier == "without dGPU"
    assert f["lifecycle_until"].value == 2033
    assert all(x.method == "summary" and x.page == 1 for x in f.values())


def test_part_number_of_another_product_is_not_ours():
    s = sheet("a separate SKU from Jetson T5000 (P/N 900-13834) but form-factor and pin-compatible with it.")
    assert "part_number" not in by_field(summary_facts(s))
    rels = {(r.relation, r.target) for r in summary_relations(s)}
    assert ("separate_sku_of", "Jetson T5000") in rels
    assert ("pin_compatible_with", "Jetson T5000") in rels  # "it" resolved to the product named before


def test_fp16_gflops_converted_to_tflops():
    assert by_field(summary_facts(sheet("472 GFLOPS FP16, 128 CUDA cores")))["fp16_tflops"].value == 0.472


def test_summary_never_overrides_the_table():
    s = sheet("up to 999 W without dGPU")
    table = [Fact("P", "max_power_w", 125, "W", "125 W", s.file, 1, 3)]
    findings = []
    assert merge_summary(s, table, findings) == []
    assert findings and findings[0].severity == "conflict"


def test_unknown_attribute_is_kept_and_reported():
    s = sheet("")
    s.rows = [{"page": 1, "row": 1, "spec_type": "Mechanical", "attribute": "Shock Resistance", "value": "50 G"}]
    by_attr = {f.attribute: f for f in load_fields() if f.attribute}
    findings: list[Finding] = []
    facts = table_facts(s, by_attr, findings)
    assert facts[0].field == "unmapped: Shock Resistance" and facts[0].value == "50 G"
    assert findings[0].severity == "gap"


def _product(pid, kind, **values):
    base = [Fact(pid, "kind", kind, "", "", f"{pid}.pdf", 1), Fact(pid, "summary", "", "", "", f"{pid}.pdf", 1),
            Fact(pid, "product", pid, "", "", f"{pid}.pdf", 1)]
    return base + [Fact(pid, k, v, "", str(v), f"{pid}.pdf", 2, 1) for k, v in values.items()]


def test_box_and_its_module_disagreeing_is_a_conflict():
    facts = _product("BOX", "Partner system", tops=22) + _product("MOD", "Module", tops=32)
    rel = [Relation("BOX", "built_on", "MOD", "MOD", "", "BOX.pdf", 2, "table")]
    sheets = {p: sheet("", p) for p in ("BOX", "MOD")}
    found = verify(facts, rel, sheets, {"BOX": "BOX", "MOD": "MOD"})
    assert any(f.severity == "conflict" and f.field == "tops" and "22" in f.message and "32" in f.message
               for f in found)


def test_summary_repeating_a_table_number_differently_is_a_conflict():
    facts = _product("P", "Module", tops=40)
    found = verify(facts, [], {"P": sheet("up to 67 INT8 TOPS")}, {"P": "P"})
    assert any(f.severity == "conflict" and "67" in f.message for f in found)


def test_super_mode_below_base_is_flagged():
    facts = _product("P", "Module", tops=100, tops_super=50)
    found = verify(facts, [], {"P": sheet("")}, {"P": "P"})
    assert any(f.field == "tops_super" and f.severity == "conflict" for f in found)


def test_score_counts_only_checked_rows_and_not_stated(tmp_path):
    from catalog.build import Catalog
    from evals.check_catalog import score

    facts = [Fact("P", "tops", 40, "TOPS", "40 TOPS", "P.pdf", 1, 1), Fact("P", "cooling", "Fanless", "", "", "P.pdf", 1, 2)]
    cat = Catalog([], {}, facts, [], [])
    golden = tmp_path / "g.csv"
    golden.write_text("product,field,expected,checked_by\nP,tops,40,E\nP,memory_gb,,E\nP,cooling,fanless,E\n"
                      "P,cpu_cores,8,\n")
    assert score(cat, golden)[:2] == (3, 3)  # the unchecked row is ignored; empty expected = must be empty
    golden.write_text("product,field,expected,checked_by\nP,tops,67,E\nP,cooling,not stated,E\n")
    right, total, misses = score(cat, golden)
    assert (right, total) == (0, 2) and len(misses) == 2
