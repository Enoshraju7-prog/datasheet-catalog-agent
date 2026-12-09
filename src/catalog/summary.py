"""Step 2 · Facts that are printed only in the summary paragraph, read with a few careful text rules (regexes).

These rules are the most brittle part of the pipeline: a different sentence wording breaks them. That is why each
rule is small, has a test, and only fills a gap. The table always wins; when the summary and the table disagree,
the build puts a finding on the Review sheet instead of choosing silently.
"""
from __future__ import annotations

import re

from .model import Datasheet, Fact, Relation
from .parse import to_number

NUM = r"\d[\d,]*(?:\.\d+)?"


def _fact(sheet: Datasheet, field: str, value: object, unit: str, printed: str, qualifier: str = "") -> Fact:
    return Fact(sheet.product, field, value, unit, printed, sheet.file, 1, None, "summary", qualifier)


def summary_facts(sheet: Datasheet) -> list[Fact]:
    text, facts = sheet.summary, []
    if m := re.search(rf"\$({NUM})", text):
        facts.append(_fact(sheet, "price_usd", to_number(m[1]), "USD", m[0]))
    # The product's own part number is the first "(P/N ...)" that is not introduced by "from <other product>".
    for m in re.finditer(r"\(P/N ([\d-]+)\)", text):
        if not re.search(r"from [\w ]+$", text[: m.start()].rstrip()):
            facts.append(_fact(sheet, "part_number", m[1], "", m[0]))
            break
    if m := re.search(rf"up to ({NUM}) ?W without dGPU", text):
        facts.append(_fact(sheet, "max_power_w", to_number(m[1]), "W", m[0], qualifier="without dGPU"))
    if m := re.search(r"(\d+)-year lifecycle \(until (\d{4})\)", text):
        facts.append(_fact(sheet, "lifecycle_until", int(m[2]), "", m[0]))
    if m := re.search(rf"({NUM}) (GFLOPS|TFLOPS) FP16", text):
        tflops = to_number(m[1]) / (1000 if m[2] == "GFLOPS" else 1)
        facts.append(_fact(sheet, "fp16_tflops", round(tflops, 4), "TFLOPS", m[0],
                           qualifier="converted from GFLOPS" if m[2] == "GFLOPS" else ""))
    if m := re.search(rf"({NUM}) INT8 TOPS \((sparse|dense)\)", text):
        fact = _fact(sheet, "tops_basis", f"INT8 TOPS ({m[2]})", "", m[0])
        fact.note = f"applies to {m[1]} TOPS"
        facts.append(fact)
    return facts


def summary_relations(sheet: Datasheet) -> list[Relation]:
    text, out = sheet.summary, []

    def rel(kind: str, target: str, printed: str) -> None:
        out.append(Relation(sheet.product, kind, target.strip(), "", printed, sheet.file, 1, "summary"))

    if m := re.search(r"built on the ([\w ]+?) module", text):
        rel("built_on", m[1], m[0])
    other = re.search(r"from ((?:Jetson|IGX) [\w-]+) \(P/N ([\d-]+)\)", text)
    if other:
        rel("separate_sku_of", other[1], other[0])
    for m in re.finditer(r"pin-compatible with ([\w ]+?)(?=[.;,]|$)", text):
        target = other[1] if m[1] == "it" and other else m[1]
        if m[1] != "it" or other:
            rel("pin_compatible_with", target, m[0])
    if m := re.search(r"compatible with all ([\w/ ]+?) modules", text):
        for name in m[1].split("/"):
            rel("carrier_fits", name, m[0])
    return out


def summary_mentions(sheet: Datasheet) -> dict[str, list[tuple]]:
    """Numbers the summary repeats from the table. Used only to cross-check the table, never as catalog values."""
    text = sheet.summary
    return {
        "tops": [(to_number(m[1]), m[0]) for m in re.finditer(rf"({NUM}) (?:INT8 )?TOPS", text)],
        "power": [((to_number(m[1]), to_number(m[2])), m[0])
                  for m in re.finditer(rf"({NUM}) ?[–-] ?({NUM}) ?W\b", text)],
        "temp": [((-to_number(m[2]) if m[1] else to_number(m[2]), to_number(m[3])), m[0])
                 for m in re.finditer(rf"(-)?({NUM}) ?(?:to|~) ?\+?({NUM}) ?°? ?C\b", text)],
    }
