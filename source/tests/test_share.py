"""Send to family (pick 4): the shared summary is short, correct, and never carries personal data."""

import json
from pathlib import Path
from urllib.parse import unquote

from sadabill import share

GOLDEN = Path(__file__).parent / "golden"


def _bill(name):
    return json.loads((GOLDEN / f"{name}.json").read_text())


def test_due_bill_leads_with_what_to_pay_and_when():
    text = share.summary_en(_bill("IESCO_0004"))
    lines = text.splitlines()
    assert lines[0] == "IESCO bill Sep 2026"
    assert lines[1] == "Pay Rs 3,535 by 8 Oct 2026 (Rs 3,812 after that)"
    assert "Units used: 158" in text


def test_credit_bill_says_nothing_to_pay():
    text = share.family_message(_bill("LESCO_0005"))
    assert "Nothing to pay" in text and "Pay Rs" not in text
    assert "اس ماہ کچھ ادا نہیں کرنا" in text


def test_arrears_are_named_in_both_languages():
    text = share.family_message(_bill("LESCO_0006"))
    assert "unpaid from earlier bills" in text
    assert "پچھلے بقایا" in text


def test_urdu_uses_digits_and_urdu_month():
    ur = share.summary_ur(_bill("IESCO_0004"))
    assert "3,535 روپے" in ur and "8 اکتوبر 2026" in ur


def test_no_personal_or_account_data(monkeypatch):
    bill = dict(_bill("IESCO_0004"), reference_number="12 34567 8901234", name="Ali Khan",
                address="House 1, Street 2", meter_number="X99")
    text = share.family_message(bill)
    for secret in ("12 34567", "Ali Khan", "House 1", "X99", bill["tariff"]):
        assert secret not in text


def test_link_points_home_and_can_be_overridden(monkeypatch):
    monkeypatch.delenv("SADABILL_SHARE_URL", raising=False)
    assert share.family_message(_bill("IESCO_0004")).endswith("https://sadabill.vercel.app")
    monkeypatch.setenv("SADABILL_SHARE_URL", "https://example.org/")
    assert share.family_message(_bill("IESCO_0004")).endswith("https://example.org")
    assert "example.org" not in share.family_message(_bill("IESCO_0004"), with_link=False)


def test_whatsapp_link_round_trips_the_text():
    text = share.family_message(_bill("IESCO_0004"))
    link = share.whatsapp_link(text)
    assert link.startswith("https://wa.me/?text=")
    assert unquote(link.removeprefix("https://wa.me/?text=")) == text


def test_missing_facts_are_left_out_not_guessed():
    text = share.summary_en({"provider": "KE"})
    assert text == "KE bill"
