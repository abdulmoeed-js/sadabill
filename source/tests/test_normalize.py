import pytest

from sadabill.normalize import parse_amount, parse_date, parse_month, parse_number


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Rs. 19,964", 19964),
        ("38209CR", -38209),
        ("38,209 Cr", -38209),
        ("(1,234)", -1234),
        ("-1,234", -1234),
        ("1,234-", -1234),
        ("1,234.50", 1234.5),
        ("PKR 3,430.24", 3430.24),
        ("569.62", 569.62),
        ("0", 0),
        ("39411 / 2", 39411),
        ("54770CR", -54770),
        ("", None),
        ("-", None),
        (None, None),
        ("abc", None),
        ("۱۲۳", 123),
        (151, 151),
        (20.0, 20),
    ],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [("3", 3), ("5 kW", 5), ("1.5KW", 1.5), ("12,345", 12345), ("151 Units", 151), (None, None), ("", None)],
)
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("2026-09-22", "2026-09-22"),
        ("22nd Sep 2026", "2026-09-22"),
        ("22-SEP-26", "2026-09-22"),
        ("22/09/2026", "2026-09-22"),
        ("22.09.26", "2026-09-22"),
        ("Sep 22, 2026", "2026-09-22"),
        ("31-02-2026", None),
        ("", None),
    ],
)
def test_parse_date(raw, expected):
    assert parse_date(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [("MAR 2026", "2026-03"), ("Mar-26", "2026-03"), ("2026-03", "2026-03"), ("03/2026", "2026-03"),
     ("September 2025", "2025-09"), ("2026-13", None), (None, None)],
)
def test_parse_month(raw, expected):
    assert parse_month(raw) == expected
