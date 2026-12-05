"""Urdu words for the three facts SadaBill reads aloud: amount within the due date, the due date, amount after it.

Every number is worded here in Python (never by the model), with hazar, lakh and crore as people say them.
"""

from __future__ import annotations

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

# Labels shown on the three widgets and spoken before each fact.
LABEL_WITHIN = "مقررہ تاریخ تک رقم"
LABEL_DUE = "آخری تاریخ"
LABEL_AFTER = "تاریخ گزرنے کے بعد رقم"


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


def key_facts_ur(l1: dict) -> str:
    """Three short Urdu sentences, in decision order: what to pay, by when, what waiting costs.

    A missing fact is skipped, never guessed. A zero or credit amount says nothing is due."""
    out = []
    within, after = l1.get("payable_within_due_date"), l1.get("payable_after_due_date")
    if within is not None:
        out.append(f"{LABEL_WITHIN}: " + (rupees(within) if within > 0.5 else "کوئی رقم واجب الادا نہیں") + "۔")
    due = date_words(l1.get("due_date") or "")
    if due:
        out.append(f"{LABEL_DUE}: {due}۔")
    if after is not None:
        out.append(f"{LABEL_AFTER}: " + (rupees(after) if after > 0.5 else "کوئی رقم واجب الادا نہیں") + "۔")
    return "\n".join(out)
