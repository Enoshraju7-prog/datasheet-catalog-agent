"""Step 3b · Normalise. Turn printed text into typed values, and refuse anything that does not look as expected.

A parser never guesses: if "W" was expected and "V" was printed, it raises ParseError, and the value is
kept as text with a finding on the Review sheet instead of a wrong number in the catalog.
"""
from __future__ import annotations

import re

from .fields import Field

NUMBER = r"[-+−]?\d[\d,]*(?:\.\d+)?"
RANGE_SEP = r"\s*(?:–|—|-|~|to)\s*"


class ParseError(ValueError):
    pass


def to_number(text: str) -> float | int:
    """'1,705' -> 1705, '-25' -> -25, '0.236' -> 0.236. Whole numbers stay int so Excel shows 1705, not 1705.0."""
    value = float(text.replace(",", "").replace("−", "-").replace("+", ""))
    return int(value) if value.is_integer() else value


def _strip_unit(text: str, unit: str) -> str:
    text = text.strip()
    if unit:
        if not text.endswith(unit):
            raise ParseError(f"expected unit '{unit}' in '{text}'")
        text = text[: -len(unit)].strip()
    return text


def parse_number(text: str, unit: str = "") -> float | int:
    body = _strip_unit(text, unit)
    if not re.fullmatch(NUMBER, body):
        raise ParseError(f"not a single number: '{text}'")
    return to_number(body)


def parse_range(text: str, unit: str = "") -> tuple[float | int, float | int]:
    """'12–24 V' -> (12, 24). A minus sign on the first number is kept: '-20~60' -> (-20, 60)."""
    body = _strip_unit(text, unit)
    match = re.fullmatch(rf"({NUMBER}){RANGE_SEP}({NUMBER})", body)
    if not match:
        raise ParseError(f"not a range: '{text}'")
    return to_number(match[1]), to_number(match[2])


def parse_bool(text: str) -> bool:
    """Datasheets only print 'Yes'. A missing row means 'not stated', never 'No', so we never create False."""
    if text.strip().lower() != "yes":
        raise ParseError(f"expected 'Yes', got '{text}'")
    return True


def parse(field: Field, text: str) -> object:
    """Typed value for one table cell, following the field registry. Ranges return a (min, max) tuple."""
    if field.type == "number":
        return parse_number(text, field.printed_unit)
    if field.type == "int":
        value = parse_number(text, field.printed_unit)
        if not isinstance(value, int):
            raise ParseError(f"expected a whole number: '{text}'")
        return value
    if field.type == "range":
        return parse_range(text, field.printed_unit)
    if field.type == "bool":
        return parse_bool(text)
    return _strip_unit(text, field.printed_unit) if field.printed_unit else text.strip()
