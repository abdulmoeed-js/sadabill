"""A short, shareable summary of a bill, for "Send to family" and the WhatsApp bot (pick 4 and 5, Dec 2026).

Pure Python, no Streamlit. Built only from computed facts, never from the model's free text, and it never
carries personal data: no name, address, reference or account number, meter number or tariff code. A family
member who gets it sees what to pay, by when, and why; the link invites them to read their own bill.
"""

from __future__ import annotations

import os
from urllib.parse import quote

from .explain import EXPLANATIONS
from .facts import CHARGE_LABELS, TAX_LABELS, compute_facts
from .presentation import nice_date
from .speech.urdu_text import MONTHS

DEFAULT_URL = "https://sadabill.vercel.app"


def app_url() -> str:
    """Where the shared link points. SADABILL_SHARE_URL overrides it (for previews or a custom domain)."""
    return (os.environ.get("SADABILL_SHARE_URL") or DEFAULT_URL).rstrip("/")


def rs(value: float) -> str:
    """Whole rupees for a chat message: 3534.6 -> 'Rs 3,535'. Paisa only add noise in a message."""
    return f"Rs {round(abs(value)):,}"


def _date_ur(iso: str | None) -> str | None:
    """'2026-10-08' -> '8 اکتوبر 2026' (digits read better than words in a written message)."""
    try:
        y, m, d = (int(x) for x in (iso or "").split("-"))
        return f"{d} {MONTHS[m - 1]} {y}"
    except (ValueError, IndexError):
        return None


def _covered(l1: dict) -> bool:
    within, current, arrears = (l1.get(k) for k in ("payable_within_due_date", "current_bill", "arrears"))
    return within is not None and within <= 0.005 and arrears is not None and arrears < 0 and (current or 0) > 0


def _usage_line(l1: dict, facts: dict) -> str | None:
    units, h = l1.get("units_consumed"), facts["history"]
    if units is None:
        return None
    line = f"Units used: {units:,.0f}"
    p, avg = h.get("current_vs_average_pct"), h.get("average_units_previous_months")
    if h.get("available") and p is not None and avg:
        if abs(p) < 5:
            line += f", about your usual ({avg:,.0f})"
        else:
            line += f", {abs(p):.0f}% {'above' if p > 0 else 'below'} your usual {avg:,.0f}"
    return line


def _biggest_line(l1: dict) -> str | None:
    labels = {**CHARGE_LABELS, **TAX_LABELS}
    lines = [ln for ln in (l1.get("charges") or []) + (l1.get("taxes") or []) if (ln.get("amount") or 0) > 0]
    if not lines:
        return None
    top = max(lines, key=lambda ln: ln["amount"])
    name = labels.get(top.get("type")) or "Other charge"
    return f"Biggest part: {name.lower()}, {rs(top['amount'])}"


def summary_en(l1: dict, history: list[dict] | None = None) -> str:
    """Four or five short lines in English. A missing fact is left out, never guessed."""
    facts = compute_facts(l1, history or [])
    within, after, current, arrears = (l1.get(k) for k in ("payable_within_due_date", "payable_after_due_date",
                                                          "current_bill", "arrears"))
    head = " ".join(v for v in ((l1.get("provider") or "Electricity") + " bill",
                                nice_date(l1["bill_month"]) if l1.get("bill_month") else "") if v)
    out = [head]
    if _covered(l1):
        out.append(f"Nothing to pay: earlier credit covers this month's {rs(current)}")
    elif within is not None:
        pay = f"Pay {rs(within)}"
        if l1.get("due_date"):
            pay += f" by {nice_date(l1['due_date'])}"
        if after is not None and after > within:
            pay += f" ({rs(after)} after that)"
        out.append(pay)
    for line in (_usage_line(l1, facts), _biggest_line(l1)):
        if line:
            out.append(line)
    taxes, share = facts["money"]["taxes_total_used"], facts["money"]["taxes_pct_of_current_bill"]
    if taxes and taxes > 0:
        out.append(f"Taxes: {rs(taxes)}" + (f", {share:.0f}% of this month's bill" if share else ""))
    if arrears and arrears > 0.5:
        out.append(f"Includes {rs(arrears)} unpaid from earlier bills")
    return "\n".join(out)


def summary_ur(l1: dict, history: list[dict] | None = None) -> str:
    """The same key facts in written Urdu, with digits: what to pay, by when, after the date, units."""
    within, after, current = (l1.get(k) for k in ("payable_within_due_date", "payable_after_due_date",
                                                 "current_bill"))
    out = []
    if _covered(l1):
        out.append(f"اس ماہ کچھ ادا نہیں کرنا۔ پچھلا کریڈٹ اس ماہ کے {round(current):,} روپے پورے کرتا ہے۔")
    elif within is not None:
        due = _date_ur(l1.get("due_date"))
        out.append(f"ادا کریں: {round(within):,} روپے" + (f"، {due} تک" if due else "") + "۔")
        if after is not None and after > within:
            out.append(f"تاریخ کے بعد: {round(after):,} روپے۔")
    units = l1.get("units_consumed")
    if units is not None:
        out.append(f"استعمال: {units:,.0f} یونٹ۔")
    arrears = l1.get("arrears")
    if arrears and arrears > 0.5 and not _covered(l1):
        out.append(f"اس میں پچھلے بقایا {round(arrears):,} روپے شامل ہیں۔")
    return "\n".join(out)


def family_message(l1: dict, history: list[dict] | None = None, *, with_link: bool = True) -> str:
    """The whole message: English, then the same key facts in Urdu, then a link to read your own bill."""
    parts = [summary_en(l1, history)]
    ur = summary_ur(l1, history)
    if ur:
        parts.append(ur)
    if with_link:
        parts.append(f"Explained by SadaBill. Read your own bill: {app_url()}")
    return "\n\n".join(parts)


def whatsapp_link(text: str) -> str:
    """A wa.me link that opens WhatsApp with the text ready, letting the user pick the chat. No account needed."""
    return "https://wa.me/?text=" + quote(text, safe="")


def explain_line(line_type: str) -> str:
    """The fixed English explanation for a charge type (used by the bot's 'why' follow-up)."""
    return EXPLANATIONS.get(line_type, EXPLANATIONS["other"])[1]
