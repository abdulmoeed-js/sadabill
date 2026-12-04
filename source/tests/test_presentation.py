from datetime import date

from sadabill.presentation import key_date_cards, nice_date, pkr

L1 = {"due_date": "2026-07-13", "bill_month": "2026-06", "issue_date": "2026-06-29", "reading_date": "2026-06-25",
      "units_consumed": 901, "payable_within_due_date": 45570, "payable_after_due_date": 47850}


def test_nice_date():
    assert nice_date("2026-07-03") == "3 Jul 2026"
    assert nice_date("2026-06") == "Jun 2026"
    assert nice_date(None) == "Not shown"
    assert nice_date("13th July") == "13th July"


def test_pkr():
    assert pkr(1234.5) == "PKR 1,234.50"
    assert pkr(-91877.02) == "-PKR 91,877.02"
    assert pkr(None) == "Not shown"


def test_key_dates_before_due():
    due, late, month, meter = key_date_cards(L1, today=date(2026, 7, 8))
    assert (due["date"], due["tone"]) == ("13 Jul 2026", "due")
    assert due["note"].startswith("5 days left")
    assert late["date"] == "14 Jul 2026" and "+PKR 2,280" in late["note"]
    assert month["date"] == "Jun 2026" and month["note"] == "Issued 29 Jun 2026"
    assert meter["note"] == "901 units this cycle"


def test_key_dates_today_tomorrow_and_passed():
    assert key_date_cards(L1, today=date(2026, 7, 13))[0]["note"].startswith("Today")
    assert key_date_cards(L1, today=date(2026, 7, 12))[0]["note"].startswith("Tomorrow")
    passed = key_date_cards(L1, today=date(2026, 7, 14))[0]
    assert passed["tone"] == "warn" and passed["note"] == "Passed 1 day ago"


def test_key_dates_missing_values():
    cards = key_date_cards({k: None for k in L1}, today=date(2026, 7, 1))
    assert cards[0]["date"] == "Not shown" and cards[1]["date"] == "Not shown"
    assert cards[1]["note"] is None and cards[2]["note"] is None and cards[3]["note"] is None
