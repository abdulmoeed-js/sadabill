import pytest

from sadabill.facts import compute_facts, safe_eval

LEVEL1 = {
    "provider": "KE", "tariff": "A1-R", "sanctioned_load_kw": 3, "bill_month": "2025-10",
    "reading_date": "2025-10-20", "issue_date": "2025-10-22", "due_date": "2025-11-05",
    "previous_reading": 1000, "current_reading": 1151, "units_consumed": 151,
    "charges": [{"type": "energy", "amount": 2860.62}],
    "total_charges": 2860.62,
    "taxes": [{"type": "gst", "amount": 520.21}, {"type": "electricity_duty", "amount": 29.41},
              {"type": "municipal_tax", "amount": 20}],
    "total_taxes": None, "current_bill": 3430.24, "arrears": 0,
    "payable_within_due_date": 3430, "payable_after_due_date": 3600,
}
UNITS = [120, 130, 150, 160, 180, 190, 239, 203, 170, 150, 140, 130]  # Nov 2024 .. Oct 2025? no: oldest first
MONTHS = ["2024-10", "2024-11", "2024-12", "2025-01", "2025-02", "2025-03", "2025-07", "2025-08",
          "2025-04", "2025-05", "2025-06", "2025-09"]
HISTORY = sorted(
    [{"month": m, "month_printed": m, "units": u, "bill_amount": None, "payment": None} for m, u in zip(MONTHS, UNITS)],
    key=lambda h: h["month"],
)


def test_tax_share_matches_sample_answer():
    f = compute_facts(LEVEL1, HISTORY)
    assert f["money"]["tax_lines_sum"] == 569.62
    assert f["money"]["taxes_total_source"] == "sum of tax lines"
    assert f["money"]["taxes_pct_of_current_bill"] == 16.61


def test_months_above_200_matches_sample_answer():
    f = compute_facts(LEVEL1, HISTORY)
    above = f["history"]["months_above_thresholds"]["above_200"]
    assert above["count_previous_months"] == 2
    assert above["months"] == ["July 2025 (239)", "August 2025 (203)"]
    assert above["current_month_above"] is False


def test_history_stats_and_comparisons():
    f = compute_facts(LEVEL1, HISTORY)
    h = f["history"]
    assert h["months_listed"] == 12
    assert h["average_units_previous_months"] == round(sum(UNITS) / 12, 2)
    assert h["vs_last_month"]["units"] == 130  # 2025-09
    assert h["vs_same_month_last_year"]["units"] == 120  # 2024-10
    assert f["money"]["late_payment_extra"] == 170
    assert f["per_unit"]["current_bill_per_unit"] == round(3430.24 / 151, 2)
    assert f["dates"]["days_issue_to_due"] == 14


def test_no_history():
    f = compute_facts(LEVEL1, [])
    assert f["history"]["available"] is False


@pytest.mark.parametrize("expr,val", [("1+2*3", 7), ("round(569.62/3430.24*100, 2)", 16.61),
                                      ("sum([1,2,3])/len([1,2,3])", 2), ("max(239, 203)", 239)])
def test_safe_eval(expr, val):
    assert safe_eval(expr) == val


@pytest.mark.parametrize("expr", ["__import__('os')", "open('x')", "2**1000", "[1,2]", "x+1"])
def test_safe_eval_rejects(expr):
    with pytest.raises(Exception):
        safe_eval(expr)
