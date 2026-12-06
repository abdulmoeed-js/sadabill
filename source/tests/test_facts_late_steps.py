from sadabill.facts import _late_payment_steps


def test_two_step_surcharge_matches_printed_after_amount():
    facts = [{"label": "L.P Surcharge till 27-Aug-26", "value": "1,491"},
             {"label": "L.P Surcharge after 27-Aug-26", "value": "2,981"}]
    steps = _late_payment_steps(facts, 69897, 72878)
    assert [s["amount_payable"] for s in steps] == [71388, 72878]


def test_no_schedule_when_larger_step_disagrees_with_bill():
    facts = [{"label": "L.P Surcharge", "value": "10"}, {"label": "L.P Surcharge after", "value": "20"}]
    assert _late_payment_steps(facts, 1000, 1500) is None


def test_no_schedule_without_two_surcharges():
    assert _late_payment_steps([{"label": "Late Payment Surcharge (5%)", "value": "317.96"}], 7621, 8257) is None
    assert _late_payment_steps(None, 7621, 8257) is None
