import json
from datetime import date
from pathlib import Path

from sadabill import ui_theme, widgets

GOLDEN = json.loads((Path(__file__).parent / "golden" / "KESC_0004.json").read_text())
L1 = {**GOLDEN, "payable_within_due_date": 45570, "payable_after_due_date": 47850, "arrears": 0}
HISTORY = [{"month": f"2025-{m:02d}", "units": u} for m, u in zip(range(7, 13), [700, 720, 650, 500, 400, 380])] + \
          [{"month": f"2026-{m:02d}", "units": u} for m, u in zip(range(1, 6), [390, 410, 450, 600, 780])]


def test_amount_due_countdown_and_late_price():
    w = widgets.amount_due(L1, [{"ok": True}] * 4, [], today=date(2026, 7, 8))
    assert w["amount"] == "PKR 45,570" and w["due"] == "13 Jul 2026"
    assert (w["countdown"], w["tone"]) == ("5 days left", "ok")
    assert w["late"] == "After the due date: PKR\u00a047,850 (+PKR\u00a02,280)"
    assert (w["trust"]["text"], w["trust"]["ok"]) == ("Maths checked 4/4", True)
    assert len(w["trust"]["items"]) == 4
    assert widgets.amount_due(L1, [], [], today=date(2026, 7, 12))["tone"] == "soon"
    past = widgets.amount_due(L1, [], [], today=date(2026, 7, 20))
    assert (past["due_prefix"], past["countdown"], past["tone"]) == ("Was due", "past bill", "past")
    assert past["label"] == "Amount due" and past["amount"] == "PKR 45,570"


def test_credit_covering_the_bill_leads_with_this_months_charges():
    # KESC_0004 prints PKR 0 payable: a PKR 91,877.02 credit covers this month's PKR 45,570.25.
    w = widgets.amount_due(GOLDEN, [], [], today=date(2026, 12, 5))
    assert w["label"] == "This month's bill" and w["amount"] == "PKR 45,570.25"
    assert w["status"] == "Nothing to pay"
    assert w["carry"] == ("Your credit of PKR\u00a091,877.02 from earlier bills covers it, "
                          "leaving PKR\u00a046,306.77 credit")
    assert (w["due_prefix"], w["countdown"], w["tone"], w["late"]) == ("Due date", None, "covered", None)


def test_amount_card_html_uses_label_status_and_prefix():
    from sadabill import ui_theme
    html = ui_theme.amount_card(widgets.amount_due(GOLDEN, [], [], today=date(2026, 12, 5)))
    assert "This month&#x27;s bill" in html and "Nothing to pay" in html and "Pay by" not in html
    assert "PKR 0" not in html
    old = ui_theme.amount_card(widgets.amount_due(L1, [], [], today=date(2026, 12, 5)))
    assert "Was due" in old and "Pay by" not in old and "has passed" not in old


def test_amount_due_credit_and_flags():
    w = widgets.amount_due(GOLDEN, [], [{"message": "x"}], today=date(2026, 7, 1))
    assert w["carry"].startswith("Your credit of PKR\u00a091,877.02 from earlier bills covers it")
    partial = widgets.amount_due({**GOLDEN, "arrears": -1000, "payable_within_due_date": 44570.25}, [], [])
    assert partial["carry"] == "Includes a credit of PKR\u00a01,000 from earlier bills"
    assert partial["label"] == "Amount due" and partial["status"] is None
    assert (w["trust"]["text"], w["trust"]["ok"]) == ("1 number to check", False)
    blank = widgets.amount_due({k: None for k in GOLDEN}, [], [])
    assert blank["amount"] == "Not shown" and blank["due"] is None and blank["late"] is None


def test_money_split_sums_and_credits():
    w = widgets.money_split(GOLDEN)
    labels = [s["label"] for s in w["segments"]]
    assert labels == ["Energy used", "Other charges", "Taxes"]
    assert w["segments"][0]["amount"] == "PKR 32,840.42"
    assert w["credit"] == "PKR 1,442.74"
    assert sum(s["pct"] for s in w["segments"]) in (99, 100, 101)


def test_money_split_without_lines():
    w = widgets.money_split({"charges": [], "taxes": [], "total_charges": 1000, "total_taxes": 200,
                             "current_bill": 1200})
    assert [s["label"] for s in w["segments"]] == ["Charges", "Taxes"]


def test_usage_against_average():
    w = widgets.usage(L1, HISTORY)
    assert w["units"] == "901" and w["direction"] == "up"
    assert w["compare"].endswith("above your average of 544 units")
    assert len(w["bars"]) == 12 and w["bars"][-1]["current"] and w["bars"][-1]["pct"] == 100
    assert w["per_unit"] == "PKR 50.58 per unit, on average"


def test_usage_without_history():
    w = widgets.usage(L1, [])
    assert w["bars"] == [] and "no usage history" in w["compare"]


def test_compare_tiles():
    from sadabill.compare import compare_bills
    older = {**L1, "bill_month": "2026-05", "units_consumed": 800, "current_bill": 40000}
    tiles = widgets.compare_tiles(compare_bills(older, L1))
    assert [t["title"] for t in tiles] == ["This month's bill", "Units used", "Cost per unit"]
    assert tiles[0]["new"] == "PKR 45,570.25" and tiles[0]["old"] == "PKR 40,000"
    assert tiles[0]["change"] == "+PKR 5,570.25 (+14%)" and tiles[0]["direction"] == "up"
    assert tiles[1]["change"] == "+101 (+13%)"


def test_amounts_do_not_split_across_lines():
    w = widgets.amount_due(L1, [], [], today=date(2026, 7, 8))
    assert "PKR 47,850" not in w["late"] and "PKR 47,850" in w["late"]


def test_check_list_and_part_questions():
    items = widgets.check_list([{"name": "taxes_add_up", "ok": True}, {"name": "new_check", "ok": False}])
    assert items == [{"label": "Tax lines add up to the tax total", "ok": True},
                     {"label": "New check", "ok": False}]
    split = widgets.money_split(GOLDEN)
    qs = widgets.part_questions(split)
    assert qs[0]["question"].startswith("Why is my energy charge PKR ")
    assert all(q["label"] for q in qs)


def test_amount_card_count_up_keeps_plain_text_and_checks_list():
    w = widgets.amount_due(L1, [{"name": "taxes_add_up", "ok": True}], [], today=date(2026, 7, 8))
    html = ui_theme.amount_card(w)
    assert '<span class="sb-amt-txt">PKR 45,570</span>' in html
    assert 'class="sb-count sb-count-k" aria-hidden="true" style="--to:45570;--from:10000"' in html
    assert "<details class=\"sb-checks\">" in html and "Tax lines add up to the tax total" in html
    assert ui_theme._count_up("Not shown") == "Not shown"
    assert "sb-count-m" in ui_theme._count_up("PKR 1,234,567.50")


def test_reading_card_is_announced_and_motion_respects_reduced_motion():
    html = ui_theme.reading_card()
    assert 'role="status"' in html and "about 20 to 60 seconds" in html
    css = ui_theme.css()
    assert css.index("@keyframes sb-rise") < css.index("prefers-reduced-motion: reduce")
