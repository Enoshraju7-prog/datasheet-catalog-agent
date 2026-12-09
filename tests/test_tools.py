"""The agent's tools, on the built catalog (skipped if catalog/catalog.xlsx has not been built)."""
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
    assert all(v["source"].endswith(tuple("0123456789")) for v in out["values"].values())
    assert any(r["Severity"] == "conflict" for r in out["review"])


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
