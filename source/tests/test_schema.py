import json

from sadabill.schema import LEVEL1_FIELDS, build_history, build_level1, validate_level1


def _raw(**overrides):
    base = {
        "is_electricity_bill": True,
        "image_quality": "good",
        "provider": "KE",
        "tariff": "A1-R",
        "sanctioned_load": "3",
        "bill_month": {"printed": "MAR 2026", "iso": "2026-03"},
        "reading_date": {"printed": "20-Mar-26", "iso": "2026-03-20"},
        "issue_date": {"printed": "22nd Mar 2026", "iso": None},
        "due_date": {"printed": None, "iso": None},
        "previous_reading": "12,000",
        "current_reading": "12,151",
        "units_consumed": "151",
        "charges": [
            {"label": "Energy", "section": "Charges", "type": "energy", "printed_amount": "2,860.62"},
            {"label": "Meter rent", "section": "Charges", "type": "meter_rent", "printed_amount": "0"},
            {"label": "Relief", "section": "Charges", "type": "subsidy", "printed_amount": "500"},
        ],
        "total_charges": "2,860.62",
        "taxes": [
            {"label": "Sales tax", "section": "Govt", "type": "gst", "printed_amount": "520.21"},
            {"label": "KMC", "section": "Govt", "type": "municipal_tax", "printed_amount": "20"},
        ],
        "total_taxes": None,
        "current_bill": "Rs. 3,430.24",
        "arrears": "38209CR",
        "payable_within_due_date": "3,430",
        "payable_after_due_date": ["3,600", "3,770"],
        "usage_history": [
            {"month": "AUG 25", "units": "203", "bill_amount": None, "payment": None},
            {"month": "JUL 25", "units": "239", "bill_amount": None, "payment": None},
        ],
        "other_printed_facts": [],
        "notes": "",
    }
    base.update(overrides)
    return base


def test_build_level1_shape_and_rules():
    l1 = build_level1(_raw())
    assert list(l1.keys()) == LEVEL1_FIELDS
    assert validate_level1(l1) == []
    assert l1["sanctioned_load_kw"] == 3
    assert l1["bill_month"] == "2026-03"
    assert l1["issue_date"] == "2026-03-22"  # falls back to printed text
    assert l1["due_date"] is None
    # zero line skipped, subsidy made negative
    assert l1["charges"] == [{"type": "energy", "amount": 2860.62}, {"type": "subsidy", "amount": -500}]
    assert l1["total_taxes"] is None  # not printed -> null, never summed
    assert l1["arrears"] == -38209
    assert l1["payable_after_due_date"] == 3770  # highest late amount
    assert json.dumps(l1)  # serialisable


def test_history_sorted_oldest_first():
    hist = build_history(_raw())
    assert [h["month"] for h in hist] == ["2025-07", "2025-08"]
    assert hist[0]["units"] == 239


def test_unknown_provider_becomes_null():
    assert build_level1(_raw(provider="WAPDA"))["provider"] is None
