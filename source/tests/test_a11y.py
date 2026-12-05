from sadabill import a11y
from sadabill.ui_theme import usage_card
from sadabill.widgets import usage


def test_chart_label_lists_every_month():
    bars = [{"name": "May 2026", "units": 210, "current": False}, {"name": "June 2026", "units": 250, "current": True}]
    text = a11y.chart_label(bars)
    assert "May 2026: 210 units" in text and "June 2026 (this bill): 250 units" in text
    assert a11y.chart_label([]) == "No usage history"


def test_usage_card_chart_has_numbers_for_screen_readers():
    l1 = {"units_consumed": 250, "bill_month": "2026-06", "current_bill": 9000}
    history = [{"month": "2026-05", "units": 210}, {"month": "2026-04", "units": 190}]
    html = usage_card(usage(l1, history))
    assert 'role="img"' in html and "April 2026: 190 units" in html and "June 2026 (this bill): 250 units" in html


def test_spoken_summary_reads_money_as_rupees():
    amount = {"amount": "PKR 9,000", "due": "13 Jul 2026", "countdown": "3 days left", "late": None, "carry": None}
    text = a11y.spoken_summary(amount, {"units": "250", "compare": "20% above your average of 208 units"})
    assert text.startswith("Amount due: rupees 9,000. Pay by 13 Jul 2026, 3 days left.")
    assert "You used 250 units, 20% above" in text and "PKR" not in text


def test_spoken_summary_for_a_bill_covered_by_credit():
    import json
    from datetime import date
    from pathlib import Path
    from sadabill import widgets
    golden = json.loads((Path(__file__).parent / "golden" / "KESC_0004.json").read_text())
    text = a11y.spoken_summary(widgets.amount_due(golden, [], [], today=date(2026, 12, 5)))
    assert text.startswith("This month's bill: rupees 45,570.25. Nothing to pay. Due date 13 Jul 2026.")
    assert "PKR" not in text


def test_read_aloud_escapes_text():
    html = a11y.read_aloud_html('</script><b>"x"</b>', label="Read <aloud>")
    assert html.count("</script>") == 1 and "\\u003c/script\\u003e" in html
    assert "Read &lt;aloud&gt;" in html


def test_announce_is_hidden_alert():
    html = a11y.announce_html("Bill <read>")
    assert 'role="alert"' in html and "sb-sr-only" in html and "&lt;read&gt;" in html


def test_plain_message_replaces_field_names():
    msg = "current_bill + arrears is 10, but payable_within_due_date is 0"
    assert a11y.plain_message(msg) == ("This month's bill + earlier dues or credit is 10, but the amount payable by "
                                       "the due date is 0")
