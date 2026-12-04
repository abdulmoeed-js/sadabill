"""Turn values as printed on the bill into the numbers and dates the Level 1 schema needs.

Rules (challenge section 5.2): no recalculation or rounding; "Rs. 19,964" -> 19964;
"38209CR" -> -38209; dates to YYYY-MM-DD and months to YYYY-MM; unreadable -> None.
"""

from __future__ import annotations

import re
from datetime import date, datetime

_DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_NULL_TOKENS = {"", "-", "--", "—", "n/a", "na", "nil", "null", "none", "unreadable", "illegible"}

_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def _clean_number(value: float) -> int | float:
    return int(value) if float(value).is_integer() else value


def parse_amount(raw: object) -> int | float | None:
    """Parse a printed amount. Returns None when it cannot be read.

    Handles: "Rs. 19,964", "PKR 1,234.50", "38209CR", "38,209 Cr", "(1,234)", "-1,234",
    "1,234-" (trailing minus), Urdu/Arabic-Indic digits.
    """
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return _clean_number(raw)
    text = str(raw).translate(_DIGIT_MAP).strip()
    if text.lower() in _NULL_TOKENS:
        return None

    # Arrears are sometimes printed with their age in months, e.g. "39411 / 2": keep the amount only.
    aged = re.fullmatch(r"(.*\d)\s*/\s*\d{1,2}", text)
    if aged:
        text = aged.group(1)

    negative = False
    upper = text.upper()
    if re.search(r"\bCR\b|CR\.?$|\dCR", upper):
        negative = True
        text = re.sub(r"(?i)cr\.?", "", text)
    if re.search(r"\bDR\b|DR\.?$|\dDR", upper):
        text = re.sub(r"(?i)dr\.?", "", text)
    text = re.sub(r"(?i)\b(rs|pkr|rupees)\.?", "", text)
    text = text.replace(",", "").replace(" ", "").replace("/=", "").replace("=", "")
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    if text.endswith("-") and len(text) > 1:
        negative = True
        text = text[:-1]
    if text.startswith("-"):
        negative = not negative if text.count("-") == 1 else negative
        text = text.lstrip("-")
    if text.startswith("+"):
        text = text[1:]

    if not re.fullmatch(r"\d+(\.\d+)?|\.\d+", text):
        return None
    value = float(text)
    if negative:
        value = -value
    return _clean_number(value)


def parse_number(raw: object) -> int | float | None:
    """Parse a plain number such as a meter reading, units or sanctioned load ("3 kW")."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return _clean_number(raw)
    text = str(raw).translate(_DIGIT_MAP).strip()
    if text.lower() in _NULL_TOKENS:
        return None
    text = re.sub(r"(?i)\s*(kw|kwh|units?)\b\.?", "", text).replace(",", "").strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?", text):
        return None
    return _clean_number(float(text))


def _year4(year: int) -> int:
    return year + 2000 if year < 100 else year


def parse_date(raw: object) -> str | None:
    """Return YYYY-MM-DD or None. Accepts ISO, 22-SEP-26, 22 Sep 2026, 22nd Sep 2026, 22/09/2026, 22.09.26."""
    if raw is None:
        return None
    if isinstance(raw, (date, datetime)):
        return raw.strftime("%Y-%m-%d")
    text = str(raw).translate(_DIGIT_MAP).strip()
    if text.lower() in _NULL_TOKENS:
        return None
    text = re.sub(r"(?i)(\d)(st|nd|rd|th)\b", r"\1", text)

    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if m:
        return _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.fullmatch(r"(\d{1,2})[\s\-/.,]+([A-Za-z]{3,9})[\s\-/.,]+(\d{2,4})", text)
    if m and m.group(2).lower() in _MONTHS:
        return _safe_date(_year4(int(m.group(3))), _MONTHS[m.group(2).lower()], int(m.group(1)))
    m = re.fullmatch(r"([A-Za-z]{3,9})[\s\-/.,]+(\d{1,2})[\s\-/.,]+(\d{2,4})", text)
    if m and m.group(1).lower() in _MONTHS:
        return _safe_date(_year4(int(m.group(3))), _MONTHS[m.group(1).lower()], int(m.group(2)))
    m = re.fullmatch(r"(\d{1,2})[\-/.](\d{1,2})[\-/.](\d{2,4})", text)
    if m:  # Pakistani bills print day first
        return _safe_date(_year4(int(m.group(3))), int(m.group(2)), int(m.group(1)))
    return None


def parse_month(raw: object) -> str | None:
    """Return YYYY-MM or None. Accepts 2026-03, MAR 2026, Mar-26, March 2026, 03/2026."""
    if raw is None:
        return None
    text = str(raw).translate(_DIGIT_MAP).strip()
    if text.lower() in _NULL_TOKENS:
        return None
    m = re.fullmatch(r"(\d{4})-(\d{1,2})(?:-\d{1,2})?", text)
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    m = re.fullmatch(r"([A-Za-z]{3,9})[\s\-/.,']*(\d{2,4})", text)
    if m and m.group(1).lower() in _MONTHS:
        return f"{_year4(int(m.group(2))):04d}-{_MONTHS[m.group(1).lower()]:02d}"
    m = re.fullmatch(r"(\d{1,2})[\-/.](\d{4})", text)
    if m and 1 <= int(m.group(1)) <= 12:
        return f"{int(m.group(2)):04d}-{int(m.group(1)):02d}"
    return None


def _safe_date(year: int, month: int, day: int) -> str | None:
    try:
        return date(year, month, day).strftime("%Y-%m-%d")
    except ValueError:
        return None
