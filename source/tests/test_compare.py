from sadabill.compare import compare_bills, order_bills, summary_sentence
from sadabill.presentation import pkr

MAY = {"bill_month": "2026-05", "provider": "LESCO", "tariff": "A1-R", "units_consumed": 300,
       "charges": [{"type": "energy", "amount": 9000}, {"type": "fixed", "amount": 400},
                   {"type": "fpa", "amount": -200}],
       "taxes": [{"type": "gst", "amount": 1500}], "total_charges": 9200, "total_taxes": 1500,
       "current_bill": 10700, "arrears": 0, "payable_within_due_date": 10700}
JUN = {"bill_month": "2026-06", "provider": "LESCO", "tariff": "A1-R", "units_consumed": 400,
       "charges": [{"type": "energy", "amount": 8000}, {"type": "energy", "amount": 4500},
                   {"type": "fixed", "amount": 400}, {"type": "surcharge", "amount": 300}],
       "taxes": [{"type": "gst", "amount": 2100}], "total_charges": 13200, "total_taxes": 2100,
       "current_bill": 15300, "arrears": None, "payable_within_due_date": 15300}


def rows_by_label(result):
    return {r["label"]: r for r in result["rows"]}


def test_orders_older_first_whatever_upload_order():
    assert order_bills(JUN, MAY)[2] is True
    assert compare_bills(JUN, MAY) == compare_bills(MAY, JUN) | {"swapped": True}


def test_changes_by_type_and_totals():
    res = compare_bills(MAY, JUN)
    r = rows_by_label(res)
    assert r["Energy charges"]["old"] == 9000 and r["Energy charges"]["new"] == 12500
    assert r["Energy charges"]["change"] == 3500
    assert r["Fuel price adjustment"]["new"] == 0 and r["Fuel price adjustment"]["change"] == 200
    assert r["Surcharge"]["old"] == 0 and r["Surcharge"]["change"] == 300
    assert r["This month's bill"]["change"] == 4600 and r["This month's bill"]["change_pct"] == 42.99
    assert r["Average cost per unit"]["old"] == 35.67 and r["Average cost per unit"]["new"] == 38.25
    assert r["Arrears"]["change"] is None  # missing on one bill: no made-up difference
    assert r["Fuel price adjustment"]["change_pct"] is None  # no % against a credit
    assert "Bill month" not in r  # the months are the column headers
    assert "Meter / service rent" not in r  # types absent from both bills are left out
    assert res["top_movers"][0]["label"] == "Energy charges"


def test_summary_sentence():
    text = summary_sentence(compare_bills(MAY, JUN), pkr)
    assert text == ("This month's bill went up by PKR 4,600 (+43.0%), mostly from energy charges "
                    "(+PKR 3,500). Units used went up by 100.")
    down = summary_sentence(compare_bills(JUN, MAY), pkr)
    assert down.startswith("This month's bill went up")  # ordering is by month, not upload order
    missing = summary_sentence(compare_bills(MAY, dict(JUN, current_bill=None)), pkr)
    assert "can't be worked out" in missing
