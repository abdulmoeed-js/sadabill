"""Compare two bills: key fields side by side, the change between them, and what drove it.

Pure Python on two Level 1 dicts, so every number is computed, never generated.
"""

from __future__ import annotations

from typing import Any

from sadabill.facts import CHARGE_LABELS, TAX_LABELS, pct, r2


def _sum_by_type(lines: list[dict] | None) -> dict[str, float]:
    sums: dict[str, float] = {}
    for line in lines or []:
        if line.get("amount") is not None:
            sums[line["type"]] = r2(sums.get(line["type"], 0) + line["amount"])
    return sums


def _per_unit(l1: dict) -> float | None:
    bill, units = l1.get("current_bill"), l1.get("units_consumed")
    return r2(bill / units) if bill is not None and units else None


def order_bills(a: dict, b: dict) -> tuple[dict, dict, bool]:
    """Return (older, newer, swapped). Bills are ordered by bill_month when both have one."""
    ma, mb = a.get("bill_month"), b.get("bill_month")
    if ma and mb and ma > mb:
        return b, a, True
    return a, b, False


def _row(label: str, kind: str, old, new) -> dict[str, Any]:
    change = r2(new - old) if isinstance(old, (int, float)) and isinstance(new, (int, float)) else None
    return {"label": label, "kind": kind, "old": old, "new": new, "change": change,
            # A percentage only means something against a positive starting value (not a credit or zero).
            "change_pct": pct(change, old) if change is not None and isinstance(old, (int, float)) and old > 0
            else None}


def compare_bills(a: dict, b: dict) -> dict[str, Any]:
    """Side-by-side comparison of two Level 1 dicts (older first) plus a one-line summary of the change."""
    old, new, swapped = order_bills(a, b)
    rows = [
        _row("Provider", "text", old.get("provider"), new.get("provider")),
        _row("Tariff", "text", old.get("tariff"), new.get("tariff")),
        _row("Units used", "units", old.get("units_consumed"), new.get("units_consumed")),
        _row("Average cost per unit", "money", _per_unit(old), _per_unit(new)),
    ]
    lines = []
    for kind, field, labels in (("charge", "charges", CHARGE_LABELS), ("tax", "taxes", TAX_LABELS)):
        so, sn = _sum_by_type(old.get(field)), _sum_by_type(new.get(field))
        for t in list(labels) + sorted((set(so) | set(sn)) - set(labels)):
            if t in so or t in sn:
                row = _row(labels.get(t, t), "money", so.get(t, 0), sn.get(t, 0))
                row["line"] = kind
                lines.append(row)
    rows += lines
    rows += [
        _row("Total charges", "money", old.get("total_charges"), new.get("total_charges")),
        _row("Total taxes", "money", old.get("total_taxes"), new.get("total_taxes")),
        _row("This month's bill", "money", old.get("current_bill"), new.get("current_bill")),
        _row("Arrears", "money", old.get("arrears"), new.get("arrears")),
        _row("Payable by due date", "money", old.get("payable_within_due_date"), new.get("payable_within_due_date")),
    ]
    bill = next(r for r in rows if r["label"] == "This month's bill")
    units = next(r for r in rows if r["label"] == "Units used")
    movers = sorted((r for r in lines if r["change"]), key=lambda r: abs(r["change"]), reverse=True)
    return {"rows": rows, "swapped": swapped, "months": (old.get("bill_month"), new.get("bill_month")), "bill_change": bill["change"], "bill_change_pct": bill["change_pct"],
            "units_change": units["change"], "top_movers": movers[:3]}


def summary_sentence(result: dict[str, Any], money) -> str:
    """Plain-English headline, e.g. 'This month's bill went up by PKR 4,200 (+12%), mostly energy charges'."""
    change, change_pct = result["bill_change"], result["bill_change_pct"]
    if change is None:
        return "One of the bills has no readable total, so the overall change can't be worked out."
    if change == 0:
        head = "This month's bill is the same on both bills"
    else:
        word = "up" if change > 0 else "down"
        head = f"This month's bill went {word} by {money(abs(change))}"
        if change_pct is not None:
            head += f" ({'+' if change > 0 else '-'}{abs(change_pct):,.1f}%)"
    movers = [r for r in result["top_movers"] if (r["change"] > 0) == (change > 0)] if change else []
    if movers:
        m = movers[0]
        head += f", mostly from {m['label'].lower()} ({'+' if m['change'] > 0 else '-'}{money(abs(m['change']))})"
    units = result["units_change"]
    if units:
        head += f". Units used went {'up' if units > 0 else 'down'} by {abs(units):g}"
    return head + "."
