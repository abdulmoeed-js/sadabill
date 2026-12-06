"""Facts engine: every number a Level 2 answer might need, computed in Python from the extracted bill.

The answer model only selects and words these facts (and can call a calculator for anything else),
so arithmetic is never done "in the model's head".
"""

from __future__ import annotations

import ast
import operator
from datetime import date
from typing import Any

THRESHOLDS = [100, 200, 300, 400, 500, 700]

CHARGE_LABELS = {
    "energy": "Energy charges", "fixed": "Fixed charges", "fpa": "Fuel price adjustment",
    "quarterly_adjustment": "Quarterly tariff adjustment", "surcharge": "Surcharge",
    "meter_rent": "Meter / service rent", "subsidy": "Subsidy", "other": "Other charge",
}
TAX_LABELS = {
    "gst": "Sales tax (GST)", "electricity_duty": "Electricity duty", "income_tax": "Income tax",
    "municipal_tax": "Municipal tax", "other_tax": "Other tax",
}


def r2(x: float | None) -> float | None:
    return None if x is None else round(float(x), 2)


def pct(part: float | None, whole: float | None) -> float | None:
    if part is None or not whole:
        return None
    return round(100.0 * part / whole, 2)


def _days(a: str | None, b: str | None) -> int | None:
    if not a or not b:
        return None
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _month_name(ym: str | None) -> str | None:
    if not ym:
        return None
    return date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y")


def _prev_month(ym: str, back: int = 1) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    idx = y * 12 + (m - 1) - back
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def _line_facts(lines: list[dict], labels: dict[str, str], current_bill: float | None, group_total: float | None):
    out = []
    for line in lines:
        out.append({
            "type": line["type"],
            "label": labels.get(line["type"], line["type"]),
            "amount": line["amount"],
            "pct_of_current_bill": pct(line["amount"], current_bill),
            "pct_of_group_total": pct(line["amount"], group_total),
        })
    return out


def _sum_by_type(lines: list[dict]) -> dict[str, float]:
    sums: dict[str, float] = {}
    for line in lines:
        sums[line["type"]] = r2(sums.get(line["type"], 0) + line["amount"])
    return sums


def _history_facts(history: list[dict], bill_month: str | None, units_now: float | None) -> dict[str, Any]:
    rows = [h for h in history if h.get("units") is not None]
    if not rows:
        return {"available": False, "note": "The bill does not show a usage history table, or it could not be read."}

    # Some bills include the current month in the history table; keep "previous months" separate.
    previous = [h for h in rows if h.get("month") != bill_month] if bill_month else rows
    includes_current = len(previous) != len(rows)
    units = [h["units"] for h in previous]
    by_month = {h["month"]: h for h in rows if h.get("month")}

    facts: dict[str, Any] = {
        "available": True,
        "months_listed": len(previous),
        "history_table_includes_current_month": includes_current,
        "previous_months": [
            {"month": h.get("month"), "month_name": _month_name(h.get("month")) or h.get("month_printed"),
             "units": h["units"], "bill_amount": h.get("bill_amount"), "payment": h.get("payment")}
            for h in previous
        ],
        "average_units_previous_months": r2(sum(units) / len(units)) if units else None,
        "total_units_previous_months": r2(sum(units)) if units else None,
    }
    if previous:
        hi = max(previous, key=lambda h: h["units"])
        lo = min(previous, key=lambda h: h["units"])
        facts["highest_month"] = {"month_name": _month_name(hi.get("month")) or hi.get("month_printed"), "units": hi["units"]}
        facts["lowest_month"] = {"month_name": _month_name(lo.get("month")) or lo.get("month_printed"), "units": lo["units"]}

    if units_now is not None:
        all_units = units + [units_now]
        facts["average_units_including_current"] = r2(sum(all_units) / len(all_units))
        avg = facts["average_units_previous_months"]
        facts["current_vs_average_units"] = r2(units_now - avg) if avg is not None else None
        facts["current_vs_average_pct"] = pct(units_now - avg, avg) if avg else None
        rank = sorted(all_units, reverse=True).index(units_now) + 1
        facts["current_month_rank_highest_first"] = f"{rank} of {len(all_units)}"

    thresholds = {}
    for t in THRESHOLDS:
        above = [h for h in previous if h["units"] > t]
        thresholds[f"above_{t}"] = {
            "count_previous_months": len(above),
            "months": [f"{_month_name(h.get('month')) or h.get('month_printed')} ({h['units']})" for h in above],
            "current_month_above": (units_now > t) if units_now is not None else None,
        }
    facts["months_above_thresholds"] = thresholds

    if bill_month:
        last = by_month.get(_prev_month(bill_month, 1))
        if last and units_now is not None:
            facts["vs_last_month"] = {
                "month_name": _month_name(last["month"]), "units": last["units"],
                "change_units": r2(units_now - last["units"]), "change_pct": pct(units_now - last["units"], last["units"]),
            }
        year_ago = by_month.get(_prev_month(bill_month, 12))
        if year_ago and units_now is not None:
            facts["vs_same_month_last_year"] = {
                "month_name": _month_name(year_ago["month"]), "units": year_ago["units"],
                "change_units": r2(units_now - year_ago["units"]),
                "change_pct": pct(units_now - year_ago["units"], year_ago["units"]),
            }
    amounts = [h["bill_amount"] for h in previous if h.get("bill_amount") is not None]
    if amounts:
        facts["average_bill_amount_previous_months"] = r2(sum(amounts) / len(amounts))
    return facts


def _late_payment_steps(other_facts: list[dict] | None, within: float | None, after: float | None) -> list[dict] | None:
    """Two-step late surcharge (LESCO/IESCO print a smaller and a larger L.P. surcharge).

    Each step is added to the amount payable within the due date; the larger one must equal the
    printed after-due amount, otherwise we don't claim a schedule.
    """
    if within is None or after is None:
        return None
    found: list[tuple[float, str]] = []
    for fact in other_facts or []:
        label = str(fact.get("label", ""))
        if "surcharge" not in label.lower():
            continue
        try:
            value = float(str(fact.get("value", "")).replace(",", "").strip())
        except ValueError:
            continue
        if value > 0 and all(abs(value - v) > 0.005 for v, _ in found):
            found.append((value, label))
    if len(found) != 2:
        return None
    found.sort()
    (small, small_label), (large, large_label) = found
    if abs(within + large - after) > 1:
        return None
    return [
        {"step": "first, from the day after the due date", "surcharge": r2(small),
         "amount_payable": r2(within + small), "printed_label": small_label},
        {"step": "second, after the first step ends", "surcharge": r2(large),
         "amount_payable": r2(after), "printed_label": large_label},
    ]


def compute_facts(level1: dict[str, Any], history: list[dict], other_facts: list[dict] | None = None) -> dict[str, Any]:
    cb = level1.get("current_bill")
    units = level1.get("units_consumed")
    charges, taxes = level1.get("charges") or [], level1.get("taxes") or []
    tc, tt = level1.get("total_charges"), level1.get("total_taxes")
    tax_lines_sum = r2(sum(t["amount"] for t in taxes)) if taxes else None
    charge_lines_sum = r2(sum(c["amount"] for c in charges)) if charges else None
    taxes_total = tt if tt is not None else tax_lines_sum
    charges_total = tc if tc is not None else charge_lines_sum
    by_charge, by_tax = _sum_by_type(charges), _sum_by_type(taxes)
    within, after = level1.get("payable_within_due_date"), level1.get("payable_after_due_date")

    money = {
        "current_bill": cb,
        "total_charges_printed": tc,
        "charge_lines_sum": charge_lines_sum,
        "total_taxes_printed": tt,
        "tax_lines_sum": tax_lines_sum,
        "taxes_total_used": taxes_total,
        "taxes_total_source": "printed tax subtotal" if tt is not None else ("sum of tax lines" if taxes else "not available"),
        "taxes_pct_of_current_bill": pct(taxes_total, cb),
        "charges_pct_of_current_bill": pct(charges_total, cb),
        "taxes_pct_of_charges_plus_taxes": pct(taxes_total, (charges_total or 0) + (taxes_total or 0)) if taxes_total is not None and charges_total is not None else None,
        "charge_lines": _line_facts(charges, CHARGE_LABELS, cb, charges_total),
        "tax_lines": _line_facts(taxes, TAX_LABELS, cb, taxes_total),
        "charges_by_type": by_charge,
        "taxes_by_type": by_tax,
        "arrears": level1.get("arrears"),
        "arrears_status": (
            "no arrears printed" if level1.get("arrears") in (None, 0)
            else "credit carried forward (negative arrears reduce what you pay)" if level1["arrears"] < 0
            else "unpaid previous dues carried forward"
        ),
        "payable_within_due_date": within,
        "payable_after_due_date": after,
        "late_payment_extra": r2(after - within) if within is not None and after is not None else None,
        "late_payment_extra_pct": pct(after - within, within) if within is not None and after is not None else None,
        "late_payment_steps": _late_payment_steps(other_facts, within, after),
    }
    energy = by_charge.get("energy")
    per_unit = {
        "current_bill_per_unit": r2(cb / units) if cb is not None and units else None,
        "energy_charge_per_unit": r2(energy / units) if energy is not None and units else None,
        "charges_per_unit": r2(charges_total / units) if charges_total is not None and units else None,
        "note": "Average cost per unit = amount / units consumed. This is an average, not the tariff slab rate.",
    }
    usage = {
        "units_consumed": units,
        "previous_reading": level1.get("previous_reading"),
        "current_reading": level1.get("current_reading"),
        "reading_difference": r2(level1["current_reading"] - level1["previous_reading"])
        if level1.get("current_reading") is not None and level1.get("previous_reading") is not None else None,
        "sanctioned_load_kw": level1.get("sanctioned_load_kw"),
    }
    dates = {
        "bill_month": level1.get("bill_month"),
        "bill_month_name": _month_name(level1.get("bill_month")),
        "reading_date": level1.get("reading_date"),
        "issue_date": level1.get("issue_date"),
        "due_date": level1.get("due_date"),
        "days_issue_to_due": _days(level1.get("issue_date"), level1.get("due_date")),
        "days_reading_to_due": _days(level1.get("reading_date"), level1.get("due_date")),
    }
    missing = [k for k, v in level1.items() if v is None]
    return {
        "provider": level1.get("provider"),
        "tariff": level1.get("tariff"),
        "money": money,
        "per_unit": per_unit,
        "usage": usage,
        "dates": dates,
        "history": _history_facts(history, level1.get("bill_month"), units),
        "other_printed_facts": other_facts or [],
        "fields_not_available_on_bill": missing,
    }


# ---- Safe calculator exposed to the answer model as a tool -------------------------------------------

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}
_FUNCS = {"round": round, "abs": abs, "min": min, "max": max, "sum": sum, "len": len}


def safe_eval(expression: str) -> float:
    """Evaluate an arithmetic expression (numbers, + - * / ** %, round/abs/min/max/sum/len, lists)."""
    tree = ast.parse(expression.strip(), mode="eval")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("exponent too large")
            return _OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        if isinstance(node, (ast.List, ast.Tuple)):
            return [ev(e) for e in node.elts]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS and not node.keywords:
            return _FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise ValueError("Only arithmetic is allowed")

    result = ev(tree)
    if isinstance(result, list):
        raise ValueError("Expression must produce a single number")
    return result
