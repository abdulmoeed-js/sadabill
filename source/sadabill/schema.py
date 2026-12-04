"""Level 1 schema, the structured-output schema the vision model fills, and the mapping between them.

Design: the model copies values *as printed* (strings); Python normalises them. That keeps the
"extract as printed, never recalculate" rule auditable and puts all number handling in code.
"""

from __future__ import annotations

from typing import Any

from .normalize import parse_amount, parse_date, parse_month, parse_number

PROVIDERS = ["KE", "LESCO", "IESCO"]
CHARGE_TYPES = ["energy", "fixed", "fpa", "quarterly_adjustment", "surcharge", "meter_rent", "subsidy", "other"]
TAX_TYPES = ["gst", "electricity_duty", "income_tax", "municipal_tax", "other_tax"]

# Exact key order of the Level 1 JSON (challenge section 5.1)
LEVEL1_FIELDS = [
    "provider", "tariff", "sanctioned_load_kw", "bill_month", "reading_date", "issue_date", "due_date",
    "previous_reading", "current_reading", "units_consumed", "charges", "total_charges", "taxes",
    "total_taxes", "current_bill", "arrears", "payable_within_due_date", "payable_after_due_date",
]


def empty_level1() -> dict[str, Any]:
    return {f: ([] if f in ("charges", "taxes") else None) for f in LEVEL1_FIELDS}


_STR = {"type": "string"}
# The API caps structured-output schemas at 16 union-typed (nullable) parameters, so "not printed"
# is an empty string here instead of null. The normalisers map "" to None.
_NSTR = _STR
_DATE = {
    "type": "object",
    "properties": {"printed": _NSTR, "iso": _NSTR},
    "required": ["printed", "iso"],
    "additionalProperties": False,
}


def _line(types: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {
            "label": _STR,
            "section": _STR,
            "type": {"type": "string", "enum": types},
            "printed_amount": _STR,
        },
        "required": ["label", "section", "type", "printed_amount"],
        "additionalProperties": False,
    }


# What the vision model returns (structured output). Not submitted; mapped to Level 1 by build_level1().
EXTRACTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "is_electricity_bill": {"type": "boolean"},
        "image_quality": {"type": "string", "enum": ["good", "fair", "poor"]},
        "provider": {"type": "string", "enum": PROVIDERS + [""]},
        "tariff": _NSTR,
        "sanctioned_load": _NSTR,
        "bill_month": _DATE,
        "reading_date": _DATE,
        "issue_date": _DATE,
        "due_date": _DATE,
        "previous_reading": _NSTR,
        "current_reading": _NSTR,
        "units_consumed": _NSTR,
        "charges": {"type": "array", "items": _line(CHARGE_TYPES)},
        "total_charges": _NSTR,
        "taxes": {"type": "array", "items": _line(TAX_TYPES)},
        "total_taxes": _NSTR,
        "current_bill": _NSTR,
        "arrears": _NSTR,
        "payable_within_due_date": _NSTR,
        "payable_after_due_date": {"type": "array", "items": _STR},
        "usage_history": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "month": _STR,
                    "units": _NSTR,
                    "bill_amount": _NSTR,
                    "payment": _NSTR,
                },
                "required": ["month", "units", "bill_amount", "payment"],
                "additionalProperties": False,
            },
        },
        "other_printed_facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"label": _STR, "value": _STR},
                "required": ["label", "value"],
                "additionalProperties": False,
            },
        },
        "notes": _STR,
    },
    "required": [
        "is_electricity_bill", "image_quality", "provider", "tariff", "sanctioned_load", "bill_month",
        "reading_date", "issue_date", "due_date", "previous_reading", "current_reading", "units_consumed",
        "charges", "total_charges", "taxes", "total_taxes", "current_bill", "arrears",
        "payable_within_due_date", "payable_after_due_date", "usage_history", "other_printed_facts", "notes",
    ],
    "additionalProperties": False,
}


def _date_value(obj: Any, parser) -> str | None:
    if not isinstance(obj, dict):
        return parser(obj)
    return parser(obj.get("iso")) or parser(obj.get("printed"))


def _lines(items: list[dict], allowed: list[str], fallback: str) -> list[dict]:
    out = []
    for item in items or []:
        amount = parse_amount(item.get("printed_amount"))
        if amount is None or amount == 0:  # rule: skip blank lines and lines printed as 0
            continue
        line_type = item.get("type") if item.get("type") in allowed else fallback
        if line_type == "subsidy" and amount > 0:  # rule: subsidies are recorded as negative
            amount = -amount
        out.append({"type": line_type, "amount": amount})
    return out


def build_level1(raw: dict[str, Any]) -> dict[str, Any]:
    """Map the model's as-printed extraction to the exact Level 1 JSON (key order preserved)."""
    level1 = empty_level1()
    provider = raw.get("provider")
    level1["provider"] = provider if provider in PROVIDERS else None
    tariff = (raw.get("tariff") or "").strip()
    level1["tariff"] = tariff or None
    level1["sanctioned_load_kw"] = parse_number(raw.get("sanctioned_load"))
    level1["bill_month"] = _date_value(raw.get("bill_month"), parse_month)
    level1["reading_date"] = _date_value(raw.get("reading_date"), parse_date)
    level1["issue_date"] = _date_value(raw.get("issue_date"), parse_date)
    level1["due_date"] = _date_value(raw.get("due_date"), parse_date)
    level1["previous_reading"] = parse_number(raw.get("previous_reading"))
    level1["current_reading"] = parse_number(raw.get("current_reading"))
    level1["units_consumed"] = parse_number(raw.get("units_consumed"))
    level1["charges"] = _lines(raw.get("charges", []), CHARGE_TYPES, "other")
    level1["total_charges"] = parse_amount(raw.get("total_charges"))
    level1["taxes"] = _lines(raw.get("taxes", []), TAX_TYPES, "other_tax")
    level1["total_taxes"] = parse_amount(raw.get("total_taxes"))
    level1["current_bill"] = parse_amount(raw.get("current_bill"))
    level1["arrears"] = parse_amount(raw.get("arrears"))
    level1["payable_within_due_date"] = parse_amount(raw.get("payable_within_due_date"))
    late = [a for a in (parse_amount(x) for x in raw.get("payable_after_due_date") or []) if a is not None]
    level1["payable_after_due_date"] = max(late) if late else None  # rule: highest late amount
    return level1


def build_history(raw: dict[str, Any]) -> list[dict[str, Any]]:
    """Internal extra for Level 2: the printed usage history, normalised and sorted oldest first."""
    rows = []
    for item in raw.get("usage_history") or []:
        month = parse_month(item.get("month"))
        units = parse_number(item.get("units"))
        if month is None and units is None:
            continue
        rows.append({
            "month": month,
            "month_printed": item.get("month"),
            "units": units,
            "bill_amount": parse_amount(item.get("bill_amount")),
            "payment": parse_amount(item.get("payment")),
        })
    dated = sorted((r for r in rows if r["month"]), key=lambda r: r["month"])
    undated = [r for r in rows if not r["month"]]
    return dated + undated


def validate_level1(level1: dict[str, Any]) -> list[str]:
    """Schema check: every field present, in order, with the right types. Returns a list of problems."""
    problems = []
    if list(level1.keys()) != LEVEL1_FIELDS:
        problems.append("Level 1 keys are missing or out of order")
    num_fields = [
        "sanctioned_load_kw", "previous_reading", "current_reading", "units_consumed", "total_charges",
        "total_taxes", "current_bill", "arrears", "payable_within_due_date", "payable_after_due_date",
    ]
    for f in num_fields:
        v = level1.get(f)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
            problems.append(f"{f} must be a number or null")
    for f in ("charges", "taxes"):
        if not isinstance(level1.get(f), list):
            problems.append(f"{f} must be a list")
    for line in level1.get("charges") or []:
        if line.get("type") not in CHARGE_TYPES:
            problems.append(f"unknown charge type {line.get('type')}")
    for line in level1.get("taxes") or []:
        if line.get("type") not in TAX_TYPES:
            problems.append(f"unknown tax type {line.get('type')}")
    if level1.get("provider") not in PROVIDERS + [None]:
        problems.append("provider must be KE, LESCO or IESCO")
    return problems
