"""The agent's tools, on the built catalog (skipped if catalog/catalog.xlsx has not been built)."""
import json
import re

import pytest

from agent import tools

pytestmark = pytest.mark.skipif(not tools.CATALOG.exists(), reason="run `uv run catalog build` first")


def test_filter_reports_products_that_do_not_state_the_value():
    out = tools.find_products([{"field": "temp_min_c", "op": "<=", "value": -20}])
    assert {m["product"] for m in out["matches"]} >= {"NRU-120S", "AIB-MN33-S1"}
    assert any(n["product"] == "Jetson Orin Nano 8GB" for n in out["not_stated"])  # modules state chip temps only
    assert out["caveats"]  # device air temp vs module chip temp


def test_every_value_has_a_source():
    out = tools.get_product("NRU-120S")
    assert all(re.fullmatch(r"\(.+\.pdf p\.\d+( row \d+)?\)", v["cite"]) for v in out["values"].values())
    conflict = [r for r in out["review"] if r["severity"] == "conflict"]
    assert conflict and conflict[0]["cite"] == "(catalog Review sheet)" and conflict[0]["what_to_do"]


def test_missing_value_is_not_stated_and_ambiguous_name_is_not_guessed():
    assert "not stated" in tools.get_source("Jetson Nano", "price_usd")["result"]
    assert tools.get_product("Orin Nano")["candidates"]


def test_compare_warns_when_tops_bases_differ():
    out = tools.compare_products(["Jetson AGX Orin 64GB", "NRU-120S"], ["tops"])
    assert any("bases differ" in c for c in out["caveats"])


def test_not_stated_lists_only_possible_fits():
    """Found in a v1 test run: products that already FAIL a stated filter (modules for kind=Partner system)
    flooded the not-stated list and hid the two real near-misses."""
    out = tools.find_products([{"field": "kind", "op": "=", "value": "Partner system"},
                               {"field": "cooling", "op": "contains", "value": "Fanless"},
                               {"field": "poe_ports", "op": ">=", "value": 2}])
    assert {n["product"] for n in out["not_stated"]} == {"AIB-MN33-S1", "Blox - MX1010-1"}


def test_edge_values_and_related_values_come_back_without_a_second_call():
    """v1 Q1: 24 V on a 12-24 V input was called a fit, and AI Blox's single Ethernet port was used only
    sometimes. The tool now says both itself."""
    out = tools.find_products([{"field": "input_v_max", "op": ">=", "value": 24},
                               {"field": "poe_ports", "op": ">=", "value": 2}])
    rows = {r["product"]: r for r in out["matches"] + out["not_stated"]}
    assert any("no margin" in e for e in rows["AIB-MN33-S1"]["at_edge"])
    assert rows["Blox - MX1010-1"]["related"]["eth_ports"]["value"] == 1


def test_unknown_field_lists_the_valid_ones():
    """v1 Q5: the model invented fields 'name' / 'product' for 8 calls. The error now teaches it."""
    out = tools.find_products([{"field": "name", "op": "=", "value": "IGX Orin 700"}])
    assert "Valid field ids:" in out["error"] and "get_product" in out["error"]


def test_compare_is_small_by_default_and_has_no_made_up_estimate():
    out = tools.compare_products(["Jetson AGX Orin 64GB", "Jetson AGX Orin Industrial"])
    assert len(json.dumps(out)) < 8000
    assert "138" not in json.dumps(out)          # "275 sparse is about 138 dense" was our rule of thumb
    assert any(r["relation"] == "pin_compatible_with" for r in out["relations"])


def test_review_can_be_filtered_by_product():
    rows = tools.review_findings(product="NRU-120S")
    assert rows and all("NRU-120S" in (r["product"] + r["finding"]) for r in rows)


def test_products_that_state_none_of_the_values_are_not_possible_fits():
    """v2 run: without kind=Partner system, every bare module came back as a 'possible fit'."""
    out = tools.find_products([{"field": "poe_ports", "op": ">=", "value": 2},
                               {"field": "input_v_max", "op": ">=", "value": 24}])
    possible = {n["product"] for n in out["not_stated"]}
    assert "Jetson AGX Orin 64GB" not in possible and "Jetson AGX Orin 64GB" in out["state_none_of_these"]


def test_a_hedged_value_is_flagged():
    out = tools.find_products([{"field": "cooling", "op": "contains", "value": "Fanless"},
                               {"field": "poe_ports", "op": ">=", "value": 2}])
    nru = next(m for m in out["matches"] if m["product"] == "NRU-120S")
    assert any("hedge" in e for e in nru["at_edge"])


def test_ddr5_is_not_lpddr5():
    """A trap Rapidflare's own Rapidbench names: LPDDR5 is a separate standard from DDR5, not a kind of it."""
    assert tools.find_products([{"field": "memory_type", "op": "contains", "value": "DDR5"}])["matches"] == []
    lp = tools.find_products([{"field": "memory_type", "op": "contains", "value": "LPDDR5"}])["matches"]
    assert lp and all(m["values"]["memory_type"]["value"].startswith("LPDDR5") for m in lp)
    assert any(m["product"] == "NRU-120S" for m in
               tools.find_products([{"field": "cooling", "op": "contains", "value": "Fanless"}])["matches"])


# ---- v2 accuracy rule: a tool returns everything, or says clearly what it held back; never a silent cut ----

def test_field_menu_is_complete_and_small():
    """v2 found: the 13 KB menu was cut at 12,000 characters and the model never saw 'vibration' and 7 others."""
    menu = tools.list_fields()
    ids = {f["field"] for f in menu}
    assert {"vibration", "shock", "certifications", "mounting", "sdk"} <= ids
    assert len(ids) == len([r for r in tools._load()["fields"] if r["Field id"] not in ("summary", "source_file")])
    assert len(json.dumps(menu, ensure_ascii=False)) < 9000
    assert tools.list_fields("vibration")[0]["why"]


def test_search_says_how_many_and_pages_through_all():
    """v2 found: 'Orin' had many hits but 30 came back with no word about the rest."""
    first = tools.search_text("LPDDR5")
    got, offset = list(first["hits"]), first.get("next_offset")
    while offset is not None:
        page = tools.search_text("LPDDR5", offset)
        got += page["hits"]
        offset = page.get("next_offset")
    assert len(got) == first["total"] > 0
    named = tools.search_text("Orin")
    assert "Jetson Orin Nano 8GB" in named["products_matching_name"]


def test_no_tool_reply_is_ever_cut_on_the_worst_calls():
    from agent.agent import MAX_TOOL_CHARS, fit_result
    everyone = list(tools._load()["facts"])
    worst = [tools.list_fields(), tools.compare_products(everyone), tools.review_findings(),
             tools.find_products([{"field": "memory_gb", "op": ">=", "value": 0}]), tools.search_text("Yes")]
    worst += [tools.get_product(p) for p in everyone]
    for reply in worst:
        assert len(json.dumps(reply, ensure_ascii=False, default=str)) <= MAX_TOOL_CHARS
    too_big = fit_result("x" * (MAX_TOOL_CHARS + 1))
    assert "result too large" in too_big and "xxx" not in too_big   # an explicit error, never partial data


def test_yes_no_fields_match_true_and_yes():
    """Eval found: 'poe = true' matched nothing because the catalog stores the printed 'Yes'."""
    want = tools.find_products([{"field": "poe", "op": "=", "value": "Yes"}])["matches"]
    assert len(want) == 5
    for value in (True, "true", "yes", 1):
        assert tools.find_products([{"field": "poe", "op": "=", "value": value}])["matches"] == want


def test_ddr5_none_says_what_is_stated_instead():
    r = tools.find_products([{"field": "memory_type", "op": "contains", "value": "DDR5"}])
    assert r["matches"] == [] and "LPDDR5" in r["note"]


def test_a_box_vs_module_conflict_carries_the_built_on_link_with_its_source():
    conflict = [r for r in tools.review_findings(product="NRU-120S") if r["severity"] == "conflict"][0]
    assert conflict["link"] == "NRU-120S is built on the Jetson AGX Xavier 32GB (Neousys_NRU_120S_datasheet.pdf p.2)"
