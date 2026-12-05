"""Data for the four post-extraction widgets every bill gets. Pure Python, no Streamlit, so it is testable.

1. Amount due: what to pay, by when, and what happens if late (merges the old balance + date cards).
2. Where your money goes: one bar split into energy, other charges and taxes, with credits shown apart.
3. Your usage: units this month against your own normal, a 12-month mini chart and cost per unit.
4. Ask about this bill: three starter questions (rendered by the app).

Everything else on the bill (each line, meter readings, issue and reading dates, JSON) sits in one
"Full bill details" section, folded by default.
"""

from __future__ import annotations

from datetime import date

from sadabill.facts import compute_facts
from sadabill.presentation import nice_date, pkr

STARTER_QUESTIONS = [
    "Why is my bill this amount?",
    "How much extra if I pay late?",
    "How much of my bill is taxes?",
]

# Plain-English names for the maths checks, shown when someone taps "Maths checked".
CHECK_LABELS = {
    "readings_match_units": "Meter readings match the units billed",
    "charges_add_up": "Charge lines add up to the charges total",
    "taxes_add_up": "Tax lines add up to the tax total",
    "subtotals_make_current_bill": "Charges plus taxes make this month's bill",
    "payable_matches_bill_plus_arrears": "This month's bill plus carry-over makes the amount due",
    "late_amount_not_lower": "The late amount is not lower than the on-time amount",
    "due_after_issue": "The due date comes after the issue date",
    "month_matches_reading_date": "The bill month matches the meter reading date",
    "payable_present": "The amount due was found on the bill",
}

# "Ask about this part" chips under the money split: segment kind -> question template.
PART_QUESTIONS = {
    "energy": "Why is my energy charge {amount}?",
    "other": "What are the other charges of {amount}?",
    "tax": "Why are my taxes {amount}?",
    "credit": "Where does my credit of {amount} come from?",
}


# Short chips for the Ask section: label shown -> full question sent.
STARTER_CHIPS = {
    "Why so high?": "Why is my bill this amount?",
    "Late fee?": "How much extra if I pay late?",
    "Taxes?": "How much of my bill is taxes?",
}


def bridge(l1: dict) -> dict:
    """The bill as a bridge (waterfall): energy + other charges + taxes - credits = this month's bill.

    Uses the same split as money_split. If the parts don't reach the printed bill (within PKR 2), an
    "Other adjustments" step closes the gap, so the picture always adds up to what the bill says."""
    charges, taxes = l1.get("charges") or [], l1.get("taxes") or []
    energy = sum(c["amount"] for c in charges if c["type"] == "energy" and c["amount"] is not None)
    other = sum(c["amount"] for c in charges if c["type"] != "energy" and (c["amount"] or 0) > 0)
    credits = -sum(c["amount"] for c in charges if (c["amount"] or 0) < 0)
    tax = l1.get("total_taxes")
    if tax is None and taxes:
        tax = sum(t["amount"] for t in taxes if t["amount"] is not None)
    if not charges and l1.get("total_charges") is not None:
        energy, other = 0, l1["total_charges"]
    steps = [("energy", "Power used", energy), ("other", "Fixed + other", other), ("tax", "Taxes", tax or 0),
             ("credit", "Credit", -credits)]
    steps = [(k, n, round(v, 2)) for k, n, v in steps if v and abs(v) > 0.005]
    built = round(sum(v for _, _, v in steps), 2)
    total = l1.get("current_bill")
    if total is None:
        total = built
    gap = round(total - built, 2)
    if abs(gap) > 2:
        steps.append(("adjust", "Other adjustments", gap))
    out = [{"kind": k, "label": n, "value": v, "text": ("+" if v > 0 else "\u2212") + f"{abs(v):,.0f}"}
           for k, n, v in steps]
    return {"steps": out, "total": total, "total_text": f"{total:,.0f}",
            "total_label": "This month's bill"}


def gauge(usage_w: dict) -> dict | None:
    """Speedometer data: this month's units as a share of the home's own average (0 to 200%)."""
    ratio = usage_w.get("ratio")
    if ratio is None:
        return None
    pct = ratio * 100
    if abs(pct - 100) < 5:
        short = "About your normal"
    else:
        short = f"{abs(pct - 100):.0f}% {'above' if pct > 100 else 'below'} your normal"
    return {"pct": max(0.0, min(200.0, pct)), "label": usage_w.get("compare") or "", "short": short,
            "direction": usage_w.get("direction")}


def late_bar(l1: dict) -> dict | None:
    """On-time versus late amount, for the late-fee bar. None when there is no extra for paying late."""
    within, after = l1.get("payable_within_due_date"), l1.get("payable_after_due_date")
    if within is None or after is None or after <= within or within <= 0:
        return None
    return {"on_time": pkr(within), "late": pkr(after), "extra": pkr(round(after - within, 2)),
            "pct": round(100 * within / after, 1)}


def key_facts(l1: dict, w: dict) -> dict:
    """The two tiles under the amount: due date (with countdown) and the amount after the due date.

    w is amount_due()'s result, so the countdown and tone match the amount card."""
    within, after = l1.get("payable_within_due_date"), l1.get("payable_after_due_date")
    extra = round(after - within, 2) if within is not None and after is not None and after > within else None
    late = late_bar(l1)
    return {"due": w.get("due"), "countdown": w.get("countdown"), "tone": w.get("tone"),
            "after": pkr(after) if after is not None else None,
            "extra": f"+{pkr(extra)} if paid late" if extra else None,
            "pct": late["pct"] if late else None}


def check_list(checks: list[dict]) -> list[dict]:
    """Each maths check as a plain sentence with its result, passed ones first kept in run order."""
    out = []
    for c in checks:
        name = c.get("name") or ""
        out.append({"label": CHECK_LABELS.get(name, name.replace("_", " ").capitalize() or "Check"),
                    "ok": bool(c.get("ok"))})
    return out


def part_questions(split: dict) -> list[dict]:
    """One question per part of the money split, worded with the part's amount."""
    names = {"energy": "Power used", "other": "Fixed + other", "tax": "Taxes"}  # same names as the bridge chart
    qs = [{"label": names.get(s["kind"], s["label"]), "question": PART_QUESTIONS[s["kind"]].format(amount=s["amount"])}
          for s in split.get("segments", []) if s["kind"] in PART_QUESTIONS]
    if split.get("credit"):
        qs.append({"label": "Credit", "question": PART_QUESTIONS["credit"].format(amount=split["credit"])})
    return qs


def amount_due(l1: dict, checks: list[dict], flagged: list[dict], today: date | None = None) -> dict:
    """Widget 1. Leads with what the bill prints as payable; when a credit wipes that to zero, leads with
    this month's charges instead and says plainly that nothing is owed, so the hero never shows a bare PKR 0
    for a bill that had real charges. Old bills (due date passed) say "was due", not "pay by"."""
    today = today or date.today()
    within, after = l1.get("payable_within_due_date"), l1.get("payable_after_due_date")
    current, arrears = l1.get("current_bill"), l1.get("arrears")
    due_text = nice_date(l1.get("due_date")) if l1.get("due_date") else None
    try:
        due = date.fromisoformat(l1["due_date"]) if l1.get("due_date") and len(l1["due_date"]) == 10 else None
    except ValueError:
        due = None

    covered = (within is not None and within <= 0.005 and current is not None and current > 0
               and arrears is not None and arrears < 0)
    label, amount, carry, status = "Amount due", pkr(within), None, None
    if covered:
        label, amount = "This month's bill", pkr(current)
        status = "Nothing to pay"
        carry = f"Your credit of {pkr(-arrears)} from earlier bills covers it"
        left = round(-(current + arrears), 2)
        if left > 0.005:
            carry += f", leaving {pkr(left)} credit"
    elif arrears and arrears < 0:
        carry = f"Includes a credit of {pkr(-arrears)} from earlier bills"
    elif arrears and arrears > 0:
        carry = f"Includes {pkr(arrears)} unpaid from earlier bills"

    countdown, tone, due_prefix = None, "ok", "Pay by"
    if covered:
        due_prefix, tone = "Due date", "covered"
    elif due:
        days = (due - today).days
        if days > 1:
            countdown = f"{days} days left"
            tone = "soon" if days <= 3 else "ok"
        elif days in (0, 1):
            countdown, tone = ("Due today" if days == 0 else "Due tomorrow"), "soon"
        else:
            due_prefix, countdown, tone = "Was due", "past bill", "past"

    late = None
    if not covered and within is not None and after is not None and after > within:
        late = f"After the due date: {pkr(after)} (+{pkr(after - within)})"

    if flagged:
        trust = {"text": f"{len(flagged)} number{'s' if len(flagged) != 1 else ''} to check", "ok": False,
                 "items": check_list(checks)}
    elif checks:
        trust = {"text": f"Maths checked {sum(c['ok'] for c in checks)}/{len(checks)}", "ok": True,
                 "items": check_list(checks)}
    else:
        trust = None

    month = nice_date(l1["bill_month"]) if l1.get("bill_month") else None
    context = " · ".join(str(v) for v in (l1.get("provider"), month) if v)
    nb = (lambda t: t.replace("PKR ", "PKR\u00a0") if t else t)
    late, carry = nb(late), nb(carry)
    return {"label": label, "amount": amount, "status": status, "due_prefix": due_prefix, "due": due_text,
            "countdown": countdown, "tone": tone, "late": late, "carry": carry, "trust": trust,
            "context": context}


def money_split(l1: dict) -> dict:
    """Split this month's bill (not arrears) into energy, other charges and taxes; credits listed apart."""
    charges, taxes = l1.get("charges") or [], l1.get("taxes") or []
    energy = sum(c["amount"] for c in charges if c["type"] == "energy" and c["amount"] is not None)
    other_pos = sum(c["amount"] for c in charges if c["type"] != "energy" and (c["amount"] or 0) > 0)
    credits = -sum(c["amount"] for c in charges if (c["amount"] or 0) < 0)
    tax_total = l1.get("total_taxes")
    if tax_total is None and taxes:
        tax_total = sum(t["amount"] for t in taxes if t["amount"] is not None)
    if not charges and l1.get("total_charges") is not None:
        energy, other_pos = 0, l1["total_charges"]  # no line items: one "charges" block
    parts = [("Energy used", energy, "energy"), ("Other charges", other_pos, "other"),
             ("Taxes", tax_total or 0, "tax")]
    if not charges and l1.get("total_charges") is not None:
        parts[1] = ("Charges", other_pos, "other")
    parts = [p for p in parts if p[1] and p[1] > 0]
    gross = sum(p[1] for p in parts)
    segments = [{"label": lbl, "amount": pkr(round(v, 2)), "pct": round(100 * v / gross) if gross else 0,
                 "kind": kind} for lbl, v, kind in parts]
    return {"total": pkr(l1.get("current_bill")), "segments": segments,
            "credit": pkr(round(credits, 2)) if credits > 0.005 else None}


def usage(l1: dict, history: list[dict]) -> dict:
    facts = compute_facts(l1, history)
    units = l1.get("units_consumed")
    h = facts["history"]
    per_unit = facts["per_unit"]["current_bill_per_unit"]
    out = {"units": "Not shown" if units is None else f"{units:,.0f}".replace(".0", ""),
           "per_unit": f"PKR {per_unit:,.2f} per unit, on average" if per_unit else None,
           "compare": None, "direction": None, "bars": []}
    if h.get("available") and units is not None and h.get("current_vs_average_pct") is not None:
        p = h["current_vs_average_pct"]
        avg = h["average_units_previous_months"]
        out["ratio"] = (units / avg) if avg else None
        if abs(p) < 5:
            out["compare"], out["direction"] = f"About your usual (average {avg:,.0f} units)", "same"
        else:
            word = "above" if p > 0 else "below"
            out["compare"] = f"{abs(p):.0f}% {word} your average of {avg:,.0f} units"
            out["direction"] = "up" if p > 0 else "down"
        prev = h["previous_months"][-11:] if h["previous_months"] else []
        months = [(m.get("month") or "", m["units"], False) for m in prev]
        months.sort(key=lambda m: m[0])
        months.append((l1.get("bill_month") or "", units, True))
        top = max(m[1] for m in months) or 1
        out["bars"] = [{"label": "Now" if m[2] else _short(m[0]), "name": _long(m[0]), "units": m[1],
                        "pct": max(4, round(100 * m[1] / top)),
                        "current": m[2]} for m in months]
        out["avg_pct"] = round(100 * avg / top)
    elif units is not None:
        out["compare"] = "This bill has no usage history to compare with"
    return out


def _short(ym: str) -> str:
    try:
        return date.fromisoformat(ym + "-01").strftime("%b")[:1] if len(ym) == 7 else ""
    except ValueError:
        return ""


def _long(ym: str) -> str:
    try:
        return date.fromisoformat(ym + "-01").strftime("%B %Y") if len(ym) == 7 else "Month not shown"
    except ValueError:
        return "Month not shown"


def compare_tiles(result: dict) -> list[dict]:
    """Three headline changes for the compare view: this month's bill, units used, average cost per unit."""
    tiles = []
    for label, title, kind in (("This month's bill", "This month's bill", "money"), ("Units used", "Units used", "units"),
                               ("Average cost per unit", "Cost per unit", "money")):
        row = next((r for r in result["rows"] if r["label"] == label), None)
        if row is None:
            continue
        fmt = (lambda v: pkr(v)) if kind == "money" else (lambda v: "Not shown" if v is None else f"{v:,g}")
        ch = row["change"]
        if ch is None:
            change, direction = "Can't compare", None
        elif ch == 0:
            change, direction = "No change", None
        else:
            sign = "+" if ch > 0 else "-"
            change = f"{sign}{fmt(abs(ch))}"
            if row["change_pct"] is not None:
                change += f" ({sign}{abs(row['change_pct']):,.0f}%)"
            direction = "up" if ch > 0 else "down"
        tiles.append({"title": title, "old": fmt(row["old"]), "new": fmt(row["new"]), "change": change,
                      "direction": direction})
    return tiles
