"""Display helpers shared by the UI: money and date formatting."""

from __future__ import annotations

from datetime import date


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
