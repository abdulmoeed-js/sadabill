"""Urdu for bills: the three key facts and the 30-second bill story (L2), worded in Python from computed facts.

General Urdu wording (numbers, dates, rupees, speakable text) lives in sadabill/speech/urdu_text.py.
"""

from __future__ import annotations

from .speech.urdu_text import (  # noqa: F401 - re-exported for existing callers
    MONTHS, date_words, is_urdu_script, number_words, rupees, speakable_ur,
)

# Labels shown on the three widgets and spoken before each fact.
LABEL_WITHIN = "مقررہ تاریخ تک رقم"
LABEL_DUE = "آخری تاریخ"
LABEL_AFTER = "تاریخ گزرنے کے بعد رقم"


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


# ---------- L2: the whole bill as a short spoken story ----------

def _amount(x: float) -> str:
    return rupees(x)


def bill_story_ur(l1: dict, history: list[dict] | None = None) -> str:
    """About 30 seconds of Urdu: what to pay and by when, then why (usage, biggest charge, taxes, carry-over).

    Every number comes from the bill or from Python and is worded here. A missing fact is skipped, never guessed."""
    from .explain import EXPLANATIONS
    from .facts import compute_facts

    out = [s for s in key_facts_ur(l1).split("\n") if s]
    facts = compute_facts(l1, history or [])
    units, h = l1.get("units_consumed"), facts["history"]
    if units is not None:
        line = f"اس بل میں آپ نے {number_words(int(round(units)))} یونٹ بجلی استعمال کی"
        p, avg = h.get("current_vs_average_pct"), h.get("average_units_previous_months")
        if h.get("available") and p is not None and avg:
            avg_w = number_words(int(round(avg)))
            if abs(p) < 5:
                line += f"، جو تقریباً آپ کے معمول کے برابر ہے۔ آپ کی اوسط {avg_w} یونٹ ہے"
            else:
                word = "زیادہ" if p > 0 else "کم"
                line += f"، جو آپ کی اوسط {avg_w} یونٹ سے {number_words(int(round(abs(p))))} فیصد {word} ہے"
        out.append(line + "۔")
    lines = [ln for ln in (l1.get("charges") or []) + (l1.get("taxes") or []) if (ln.get("amount") or 0) > 0]
    if lines:
        top = max(lines, key=lambda ln: ln["amount"])
        label = EXPLANATIONS.get(top.get("type"), EXPLANATIONS["other"])[0]
        out.append(f"سب سے بڑا حصہ {label} کا ہے: {_amount(top['amount'])}۔")
    taxes, share = facts["money"]["taxes_total_used"], facts["money"]["taxes_pct_of_current_bill"]
    if taxes and taxes > 0:
        line = f"ٹیکس اور ڈیوٹیاں {_amount(taxes)} ہیں"
        if share:
            line += f"، یعنی اس ماہ کے بل کا تقریباً {number_words(int(round(share)))} فیصد"
        out.append(line + "۔")
    arrears = l1.get("arrears")
    if arrears and arrears > 0.5:
        out.append(f"اس بل میں پچھلے واجبات {_amount(arrears)} بھی شامل ہیں۔")
    elif arrears and arrears < -0.5:
        out.append(f"پچھلی زائد ادائیگی کے {_amount(arrears)} اس بل سے کم کر دیے گئے ہیں۔")
    out.append("مزید جاننے کے لیے نیچے سوال پوچھیں، اردو میں بول کر یا لکھ کر۔")
    return "\n".join(out)
