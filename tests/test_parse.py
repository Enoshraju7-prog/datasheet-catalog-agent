import pytest

from catalog.fields import Field
from catalog.parse import ParseError, parse, parse_bool, parse_number, parse_range


def field(type_, printed_unit=""):
    return Field("x", "x", "x", "g", type_, printed_unit, printed_unit, True, "")


def test_numbers_with_commas_units_and_signs():
    assert parse_number("1,705 TOPS", "TOPS") == 1705
    assert parse_number("-25 °C", "°C") == -25
    assert parse_number("0.236 TFLOPS", "TFLOPS") == 0.236
    assert parse_number("204.8") == 204.8


def test_wrong_unit_is_refused_not_guessed():
    with pytest.raises(ParseError):
        parse_number("12 V", "W")
    with pytest.raises(ParseError):
        parse_number("10–20 W", "W")  # a range is not a single number


def test_ranges_split_into_min_and_max():
    assert parse_range("12–24 V", "V") == (12, 24)
    assert parse_range("7.5–15 W", "W") == (7.5, 15)
    assert parse_range("-20~60") == (-20, 60)


def test_only_yes_is_a_boolean():
    assert parse_bool("Yes") is True
    with pytest.raises(ParseError):
        parse_bool("No")  # the datasheets never print "No"; if one did, we want to know


def test_int_fields_reject_decimals():
    assert parse(field("int"), "2,048") == 2048
    with pytest.raises(ParseError):
        parse(field("int"), "1.5")


def test_text_with_printed_unit_keeps_the_numbers():
    assert parse(field("text", "mm"), "115 × 41 × 227.2 mm") == "115 × 41 × 227.2"
