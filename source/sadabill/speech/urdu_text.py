"""Urdu words for numbers, dates and rupees, and turning any Urdu text into something a voice can say.

Not tied to bills: any screen that shows or speaks Urdu numbers can use it. Numbers are worded here in Python
(hazar, lakh and crore as people say them), never by a model or a voice reading digits.
"""

from __future__ import annotations

import re
from datetime import date

_ONES = ("صفر ایک دو تین چار پانچ چھ سات آٹھ نو دس گیارہ بارہ تیرہ چودہ پندرہ سولہ سترہ اٹھارہ انیس "
         "بیس اکیس بائیس تئیس چوبیس پچیس چھبیس ستائیس اٹھائیس انتیس تیس اکتیس بتیس تینتیس چونتیس پینتیس "
         "چھتیس سینتیس اڑتیس انتالیس چالیس اکتالیس بیالیس تینتالیس چوالیس پینتالیس چھیالیس سینتالیس اڑتالیس "
         "انچاس پچاس اکیاون باون ترپن چون پچپن چھپن ستاون اٹھاون انسٹھ ساٹھ اکسٹھ باسٹھ تریسٹھ چونسٹھ پینسٹھ "
         "چھیاسٹھ سڑسٹھ اڑسٹھ انہتر ستر اکہتر بہتر تہتر چوہتر پچھتر چھہتر ستتر اٹھہتر اناسی اسی اکیاسی "
         "بیاسی تراسی چوراسی پچاسی چھیاسی ستاسی اٹھاسی نواسی نوے اکانوے بانوے ترانوے چورانوے پچانوے "
         "چھیانوے ستانوے اٹھانوے ننانوے").split()
assert len(_ONES) == 100

MONTHS = ("جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر")


def number_words(n: int) -> str:
    """0..999,999,999 in Urdu words, South Asian grouping: 45,570 -> پینتالیس ہزار پانچ سو ستر."""
    if n < 0:
        raise ValueError("negative")
    if n < 100:
        return _ONES[n]
    parts = []
    for size, word in ((10_000_000, "کروڑ"), (100_000, "لاکھ"), (1000, "ہزار"), (100, "سو")):
        if n >= size:
            parts.append(f"{number_words(n // size)} {word}")
            n %= size
    if n:
        parts.append(_ONES[n])
    return " ".join(parts)


def rupees(amount: float) -> str:
    return f"{number_words(int(round(abs(amount))))} روپے"


def date_words(iso: str) -> str | None:
    """'2026-07-13' -> تیرہ جولائی دو ہزار چھبیس. None when the date isn't a full ISO date."""
    try:
        d = date.fromisoformat(iso)
    except (TypeError, ValueError):
        return None
    return f"{number_words(d.day)} {MONTHS[d.month - 1]} {number_words(d.year)}"


ARABIC_SCRIPT = re.compile(r"[\u0600-\u06FF]")


def is_urdu_script(text: str) -> bool:
    """True when most letters are Urdu/Arabic script (Roman Urdu and English return False)."""
    letters = [c for c in text or "" if c.isalpha()]
    return bool(letters) and sum(1 for c in letters if ARABIC_SCRIPT.match(c)) >= len(letters) / 2


# ---------- Text a voice can say: numbers become Urdu words in Python, never read digit by digit ----------

_NUM = re.compile(r"(?:(?:PKR|Rs\.?)\s*)?(\d[\d,]*(?:\.\d+)?)(\s*%)?(?:\s*(?:PKR|روپے))?")
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _num_words(raw: str) -> str:
    whole, _, frac = raw.replace(",", "").partition(".")
    if len(whole) > 9:  # too long to be an amount (a stray identifier): say it digit by digit
        return " ".join(_ONES[int(d)] for d in whole)
    words = number_words(int(whole))
    if frac.strip("0"):
        words += " اعشاریہ " + " ".join(_ONES[int(d)] for d in frac.rstrip("0"))
    return words


def speakable_ur(text: str) -> str:
    """Urdu text with every number, rupee amount and percentage worded, ready for a voice to read."""
    def sub(m: re.Match) -> str:
        whole = m.group(0)
        words = _num_words(m.group(1))
        if len(m.group(1).replace(",", "").partition(".")[0]) > 9:
            return words
        if m.group(2):
            return f"{words} فیصد"
        if "PKR" in whole or "Rs" in whole or "روپے" in whole:  # rupees are said whole, as on the widgets
            return rupees(float(m.group(1).replace(",", "")))
        return words
    return _NUM.sub(sub, (text or "").translate(_DIGITS))
