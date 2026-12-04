"""Arithmetic sanity checks on an extracted bill.

A failed *hard* check triggers one re-read by the model with the problem described. Values are never
"fixed" in code: if the bill still doesn't add up after the retry, the bill is flagged instead.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

TOLERANCE = 2.0  # PKR; bills round line items to whole rupees


@dataclass
class CheckResult:
    name: str
    ok: bool
    severity: str  # "hard" triggers a retry, "soft" is shown as a warning only
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _close(a: float, b: float, tol: float = TOLERANCE) -> bool:
    return abs(a - b) <= tol


def _fmt(x: float) -> str:
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def run_checks(level1: dict[str, Any]) -> list[CheckResult]:
    results: list[CheckResult] = []
    prev, cur, units = level1.get("previous_reading"), level1.get("current_reading"), level1.get("units_consumed")

    if prev is not None and cur is not None and units is not None:
        diff = cur - prev
        ok = _close(diff, units, 0.5) or (diff > 0 and units > 0 and units % diff == 0)  # allows a meter multiplier
        results.append(CheckResult(
            "readings_match_units", ok, "hard",
            "Current reading minus previous reading equals units consumed" if ok else
            f"current_reading ({_fmt(cur)}) minus previous_reading ({_fmt(prev)}) is {_fmt(diff)}, "
            f"but units_consumed is {_fmt(units)}",
        ))

    charges, total_charges = level1.get("charges") or [], level1.get("total_charges")
    if charges and total_charges is not None:
        s = sum(c["amount"] for c in charges)
        # Summary-style LESCO/IESCO bills print FPA beside, not inside, the net charges subtotal.
        s_without_fpa = sum(c["amount"] for c in charges if c["type"] != "fpa")
        ok = _close(s, total_charges) or _close(s_without_fpa, total_charges)
        results.append(CheckResult(
            "charges_add_up", ok, "hard",
            "Charge lines add up to total_charges" if ok else
            f"charge lines add up to {_fmt(s)}, but total_charges is {_fmt(total_charges)} "
            "(a line may be misread, missing, or belong to the tax section)",
        ))

    taxes, total_taxes = level1.get("taxes") or [], level1.get("total_taxes")
    if taxes and total_taxes is not None:
        s = sum(t["amount"] for t in taxes)
        ok = _close(s, total_taxes)
        results.append(CheckResult(
            "taxes_add_up", ok, "hard",
            "Tax lines add up to total_taxes" if ok else
            f"tax lines add up to {_fmt(s)}, but total_taxes is {_fmt(total_taxes)} "
            "(a line may be misread, missing, or belong to the charges section)",
        ))

    current_bill = level1.get("current_bill")
    if total_charges is not None and total_taxes is not None and current_bill is not None:
        s = total_charges + total_taxes
        ok = _close(s, current_bill)
        results.append(CheckResult(
            "subtotals_make_current_bill", ok, "soft",
            "total_charges plus total_taxes equals current_bill" if ok else
            f"total_charges + total_taxes is {_fmt(s)}, but current_bill is {_fmt(current_bill)} "
            "(can be normal if the bill adds other items)",
        ))

    within, arrears = level1.get("payable_within_due_date"), level1.get("arrears")
    if current_bill is not None and within is not None:
        s = current_bill + (arrears or 0)
        # A net credit (bill + arrears below zero) is printed as "Amount Due 0", not a negative payable.
        credit_covers_bill = s < 0 and abs(within) < 0.005
        ok = _close(s, within, 5.0) or credit_covers_bill
        results.append(CheckResult(
            "payable_matches_bill_plus_arrears", ok, "soft",
            ("credit balance covers the bill, so nothing is payable" if credit_covers_bill else
             "current_bill plus arrears equals payable_within_due_date") if ok else
            f"current_bill + arrears is {_fmt(s)}, but payable_within_due_date is {_fmt(within)} "
            "(can be normal with deferred amounts or installments)",
        ))

    after = level1.get("payable_after_due_date")
    if within is not None and after is not None:
        ok = after >= within
        results.append(CheckResult(
            "late_amount_not_lower", ok, "hard",
            "payable_after_due_date is not lower than payable_within_due_date" if ok else
            f"payable_after_due_date ({_fmt(after)}) is lower than payable_within_due_date ({_fmt(within)})",
        ))

    issue, due = level1.get("issue_date"), level1.get("due_date")
    if issue and due:
        ok = due >= issue
        results.append(CheckResult(
            "due_after_issue", ok, "hard",
            "due_date is on or after issue_date" if ok else f"due_date ({due}) is before issue_date ({issue})",
        ))

    month, reading = level1.get("bill_month"), level1.get("reading_date")
    if month and reading:
        y, m = int(month[:4]), int(month[5:7])
        ry, rm = int(reading[:4]), int(reading[5:7])
        gap = (ry * 12 + rm) - (y * 12 + m)
        ok = -1 <= gap <= 1
        results.append(CheckResult(
            "month_matches_reading_date", ok, "hard",
            "bill_month is consistent with reading_date" if ok else
            f"bill_month ({month}) is {abs(gap)} months away from reading_date ({reading})",
        ))

    if level1.get("payable_within_due_date") is None and current_bill is None:
        results.append(CheckResult(
            "payable_present", False, "hard",
            "neither current_bill nor payable_within_due_date was read; both are usually printed prominently",
        ))
    return results


def hard_failures(results: list[CheckResult]) -> list[CheckResult]:
    return [r for r in results if not r.ok and r.severity == "hard"]
