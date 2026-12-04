"""Display helpers shared by the UI: money and date formatting, and the key-dates dashboard cards."""

from __future__ import annotations

from datetime import date, timedelta


def pkr(value) -> str:
    if value is None:
        return "Not shown"
    text = f"{abs(value):,.2f}".removesuffix(".00")
    return f"{'-' if value < 0 else ''}PKR {text}"


def nice_date(value: str | None) -> str:
    """'2026-07-13' -> '13 Jul 2026'; '2026-06' -> 'Jun 2026'; anything else as given."""
    if not value:
        return "Not shown"
    try:
        if len(value) == 7:
            return date.fromisoformat(value + "-01").strftime("%b %Y")
        d = date.fromisoformat(value)
        return f"{d.day} {d.strftime('%b %Y')}"
    except ValueError:
        return str(value)


def _parse(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value) if value and len(value) == 10 else None
    except ValueError:
        return None


def key_date_cards(l1: dict, today: date | None = None) -> list[dict]:
    """Key dates for the dashboard row: due date with countdown, late-fee start, bill month, meter reading."""
    today = today or date.today()
    due = _parse(l1.get("due_date"))
    within, after = l1.get("payable_within_due_date"), l1.get("payable_after_due_date")
    if due is None:
        countdown, due_tone = "Due date not shown on this bill", "due"
    else:
        days = (due - today).days
        if days > 1:
            countdown, due_tone = f"{days} days left · pay {pkr(within)}", "due"
        elif days == 1:
            countdown, due_tone = f"Tomorrow · pay {pkr(within)}", "due"
        elif days == 0:
            countdown, due_tone = f"Today · pay {pkr(within)}", "due"
        else:
            countdown, due_tone = f"Passed {-days} day{'s' if days != -1 else ''} ago", "warn"
    late_note, late_tone = None, ""
    if within is not None and after is not None:
        extra = after - within
        late_note = f"Bill becomes {pkr(after)}" + (f" (+{pkr(extra)})" if extra > 0 else "")
        late_tone = "warn" if extra > 0 else ""
    return [
        {"icon": "clock", "label": "Pay by", "date": nice_date(l1.get("due_date")), "note": countdown,
         "tone": due_tone},
        {"icon": "alert", "label": "Late fee from", "date": nice_date((due + timedelta(days=1)).isoformat())
         if due else "Not shown", "note": late_note, "tone": late_tone},
        {"icon": "calendar", "label": "Bill month", "date": nice_date(l1.get("bill_month")),
         "note": f"Issued {nice_date(l1.get('issue_date'))}" if l1.get("issue_date") else None, "tone": ""},
        {"icon": "gauge", "label": "Meter read on", "date": nice_date(l1.get("reading_date")),
         "note": f"{l1['units_consumed']} units this cycle" if l1.get("units_consumed") is not None else None,
         "tone": ""},
    ]
