"""Step 5 · Verify. Rules that check the catalog and write every surprise to the Review sheet.

The catalog says what it does not know: conflicts between datasheets, gaps in key fields, conditions on numbers.
Nothing here changes a value. A person reads the Review sheet and decides (and can record a fix in corrections.csv).
"""
from __future__ import annotations

from collections import defaultdict

from .model import Fact, Finding, Relation
from .summary import summary_mentions

# Plausible limits. A value outside them is almost certainly a reading error (or a typo in the datasheet).
SANE = {"tops": (0, 5000), "tops_super": (0, 5000), "fp4_tflops": (0, 10000), "fp32_tflops": (0, 100),
        "memory_gb": (0, 1024), "power_min": (0, 1000), "power_max": (0, 1000), "max_power_w": (0, 2000),
        "input_v_min": (0, 60), "input_v_max": (0, 60), "temp_min_c": (-60, 40), "temp_max_c": (0, 125),
        "tj_max_c": (50, 150), "ttp_max_c": (40, 150), "weight_g": (1, 50000)}

# Fields every product of a kind should state; a missing one is a gap a customer will ask about.
REQUIRED = {
    "Module": ["memory_gb", "power_min", "form_factor", "gpu_arch"],
    "Partner system": ["input_v_min", "temp_min_c", "temp_max_c", "cooling", "eth_ports", "memory_gb"],
}
# A partner box should match the module it is built on for these fields.
SAME_AS_MODULE = ["tops", "tops_super", "fp32_tflops", "memory_gb"]


def _src(f: Fact) -> str:
    return f"{f.file} p.{f.page}" + (f" row {f.row}" if f.row else "")


def val_of(vals: dict, field: str):
    return vals[field].value if field in vals else None


def verify(facts: list[Fact], relations: list[Relation], sheets: dict, titles: dict[str, str]) -> list[Finding]:
    by = defaultdict(dict)  # product -> field -> fact (first value wins; duplicates are checked in build)
    for f in facts:
        by[f.product].setdefault(f.field, f)
    out: list[Finding] = []

    def add(sev, pid, field, msg, action, source=""):
        out.append(Finding(sev, titles.get(pid, pid), field, msg, action, source))

    for pid, vals in by.items():
        val = lambda k: vals[k].value if k in vals else None  # noqa: E731
        kind = val("kind")
        # 1. ranges: min <= max
        for base in ("power", "power_super", "input_v"):
            lo, hi = val(f"{base}_min"), val(f"{base}_max")
            if lo is not None and hi is not None and lo > hi:
                add("conflict", pid, base, f"min {lo} > max {hi}", "Check the datasheet; fix in corrections.csv",
                    _src(vals[f"{base}_min"]))
        # 2. Super mode is never below base
        for base, sup in (("tops", "tops_super"), ("fp32_tflops", "fp32_tflops_super"), ("mem_bw", "mem_bw_super"),
                          ("power_max", "power_super_max")):
            if val(base) is not None and val(sup) is not None and val(sup) < val(base):
                add("conflict", pid, sup, f"Super mode {val(sup)} is below base {val(base)}", "Check the datasheet",
                    _src(vals[sup]))
        # 3. sane limits
        for field, (lo, hi) in SANE.items():
            v = val(field)
            if isinstance(v, (int, float)) and not lo <= v <= hi:
                add("warning", pid, field, f"{v} is outside the plausible range {lo}..{hi}", "Check the reading",
                    _src(vals[field]))
        # 4. key fields per kind (no kind = no Device Type row: say so, and the kind-based checks are skipped)
        if kind is None:
            add("gap", pid, "kind", "Kind unknown: no Device Type or Manufacturer row, so the key-field checks "
                "for this product were skipped", "Add the kind in corrections.csv", vals["product"].file)
        for field in REQUIRED.get(kind, []):
            if field not in vals:
                add("gap", pid, field, "Not stated in the datasheet",
                    "Ask the manufacturer; the agent answers 'not stated'", vals["product"].file)
        # 5. lifecycle
        if val("lifecycle") == "EOL":
            add("warning", pid, "lifecycle", "End of life", "Show with a warning; do not recommend for new designs",
                _src(vals["lifecycle"]))
        # 7. a headline number that may need optional hardware
        summary = val("summary") or ""
        if val("tops") is not None and "dGPU" in summary:
            add("warning", pid, "tops", f"{val('tops')} TOPS on a product described '{_dgpu_phrase(summary)}'. "
                "The datasheet does not say whether this number needs the optional discrete GPU",
                "Ask the sales rep; until then the agent states the condition", _src(vals["tops"]))
    # 6. TOPS without a stated basis (sparse/dense) cannot be compared fairly: one finding listing them all
    no_basis = [titles[p] for p, v in by.items() if "tops" in v and "tops_basis" not in v]
    if no_basis:
        out.append(Finding("info", f"{len(no_basis)} products", "tops_basis",
                           "TOPS is printed but sparse/dense is not stated: " + ", ".join(no_basis),
                           "Compare TOPS with this caveat; ask the sales rep which basis customers should see"))
    # 8. a link to a name that is not a catalog title: suggest the closest title, never merge silently
    for r in relations:
        if not r.target_id and r.relation != "built_on":
            hints = [t for p, t in titles.items() if p != r.product and r.target.split()[-1] in t.split()]
            add("info", r.product, r.relation, f"'{r.target}' is not a product title in this catalog"
                + (f"; similar: {', '.join(hints)}" if hints else ""),
                "Confirm whether they are the same product before linking", f"{r.file} p.{r.page}")
    out += _summary_vs_table(by, sheets, titles)
    out += _system_vs_module(by, relations, titles)
    return out


def _dgpu_phrase(summary: str) -> str:
    return next((part.strip() for part in summary.replace(";", ",").split(",") if "dGPU" in part), "dGPU")


def _summary_vs_table(by, sheets, titles) -> list[Finding]:
    """The summary repeats some table numbers. If it repeats one differently, one of them is wrong."""
    out = []
    for pid, vals in by.items():
        mentions = summary_mentions(sheets[pid])
        checks = [("tops", [vals[k].value for k in ("tops", "tops_super") if k in vals]),
                  ("power", [(vals[f"{k}_min"].value, vals[f"{k}_max"].value)
                             for k in ("power", "power_super") if f"{k}_min" in vals]),
                  ("temp", [(vals["temp_min_c"].value, vals["temp_max_c"].value)] if "temp_min_c" in vals else [])]
        for key, table_values in checks:
            for value, printed in mentions[key]:
                if table_values and value not in table_values:
                    out.append(Finding("conflict", titles[pid], key,
                                       f"Summary says '{printed}' but the table says {table_values}",
                                       "Check which is right; fix in corrections.csv", f"{sheets[pid].file} p.1"))
    return out


def _system_vs_module(by, relations, titles) -> list[Finding]:
    """A box built on a module should report the module's numbers. Different numbers = two datasheets disagree."""
    out = []
    built_on = {r.product: r for r in relations if r.relation == "built_on"}
    family_members = defaultdict(list)
    for pid, vals in by.items():
        if vals.get("kind") and vals["kind"].value == "Module" and "module_family" in vals:
            family_members[vals["module_family"].value].append(pid)
    for pid, vals in by.items():
        if val_of(vals, "kind") != "Partner system":
            continue
        rel, via = built_on.get(pid), "built on"
        if rel and rel.target_id and not rel.target_id.startswith("family:"):
            module = rel.target_id
        elif rel:
            out.append(Finding("info", titles[pid], "module", f"Built on '{rel.target}', which is not in this catalog",
                               "Add its datasheet to compare numbers", f"{rel.file} p.{rel.page}"))
            continue
        elif "module_family" in vals and len(family_members[vals["module_family"].value]) == 1:
            module, via = family_members[vals["module_family"].value][0], "only module of its family"
        else:
            continue
        mod = by[module]
        for field in SAME_AS_MODULE:
            if field in vals and field in mod and vals[field].value != mod[field].value:
                basis = lambda d: d["tops_basis"].value if "tops_basis" in d else "basis not stated"  # noqa: E731
                extra = f" (box: {basis(vals)}; module: {basis(mod)})" if field.startswith("tops") else ""
                if via == "built on":
                    sev, action = "conflict", "Ask the sales rep which datasheet is right; the agent shows both"
                else:
                    sev, action = "warning", "The box states only the family; it may use a different module variant"
                out.append(Finding(sev, titles[pid], field,
                                   f"{titles[pid]} says {vals[field].value}, {titles[module]} ({via}) says "
                                   f"{mod[field].value}{extra}", action,
                                   f"{_src(vals[field])} vs {_src(mod[field])}"))
    return out
