"""Accessibility helpers: spoken summaries, read-aloud, screen-reader announcements, larger text.

Pure functions that return text or HTML, so they can be unit-tested without Streamlit.
"""

from __future__ import annotations

import json
from html import escape

PHOTO_TIPS = [
    "Lay the bill flat on a table and take the photo from straight above.",
    "Use daylight or a bright room. Avoid the flash, which leaves a white glare.",
    "Fit the whole bill in the frame, edge to edge, with all four corners showing.",
    "Hold still for a second, or rest your elbows on the table, so the numbers stay sharp.",
    "A PDF or screenshot from the utility's website works too.",
]

BLURRY_MESSAGE = ("This photo looks blurry, so some numbers may come back as 'Not shown'. For the best result, "
                  "take it again from straight above in good light and hold still for a second.")

ACCESSIBILITY_NOTE = (
    "SadaBill aims to meet WCAG 2.2 level AA. It works with a keyboard, a screen reader and browser zoom, "
    "every chart also has its numbers in text, colours pass contrast checks, and the Larger text switch "
    "makes everything about 20% bigger. You can ask a question by speaking, in Urdu or English, and hear the "
    "whole bill, each charge and each answer in Urdu. Known gaps: the menus are English only (explanations and "
    "answers can be Urdu), and read-aloud and voice questions depend on the voices and speech recognition your "
    "phone or browser has. To report a problem, "
    "open an issue on the project's GitHub page."
)


def chart_label(bars: list[dict]) -> str:
    """Text alternative for the mini usage chart: every month's units, so the chart is never the only source."""
    if not bars:
        return "No usage history"
    parts = []
    for b in bars:
        name = b.get("name") or b.get("label") or "Month"
        units = f"{b['units']:,g}" if isinstance(b.get("units"), (int, float)) else "not shown"
        parts.append(f"{name}{' (this bill)' if b.get('current') else ''}: {units} units")
    return f"Units used, last {len(bars)} months. " + "; ".join(parts) + "."


def spoken_summary(amount: dict, usage: dict | None = None) -> str:
    """One short paragraph for read-aloud and for the screen-reader announcement after a bill is read."""
    out = [f"{amount.get('label') or 'Amount due'}: {amount.get('amount') or 'not shown'}."]
    if amount.get("status"):
        out.append(amount["status"] + ".")
    if amount.get("due"):
        due = f"{amount.get('due_prefix') or 'Pay by'} {amount['due']}"
        if amount.get("countdown"):
            due += f", {amount['countdown'].lower()}"
        out.append(due + ".")
    if amount.get("late"):
        out.append(amount["late"] + ".")
    if amount.get("carry"):
        out.append(amount["carry"] + ".")
    if usage and usage.get("units") and usage["units"] != "Not shown":
        line = f"You used {usage['units']} units"
        if usage.get("compare"):
            line += f", {usage['compare']}"
        out.append(line + ".")
    return " ".join(out).replace("PKR", "rupees")


def announce_html(text: str) -> str:
    """A visually hidden alert, inserted once, so screen readers say the result without moving focus."""
    return f'<div class="sb-sr-only" role="alert">{escape(text)}</div>'


# Listen buttons now live in sadabill/speech (reusable); these two keep SadaBill's existing calls working.
from .speech.html import NO_URDU_VOICE, NO_URDU_VOICE_SHORT, Listen, listen_buttons  # noqa: E402,F401


def read_aloud_html(text: str, lang: str = "en-PK", label: str = "Read aloud", *, speak_text: str | None = None,
                    audio_src: str | None = None) -> str:
    """One listen button. Urdu with no voice shows a one-line note, because the text is already on screen."""
    ur = lang.startswith("ur")
    return listen_buttons([Listen(speak_text or text, lang, label, src=audio_src, solid=ur,
                                  aria="Listen to the answer in Urdu" if ur else None,
                                  fallback="note" if ur else "disable")])


URDU_STORY_LABEL = "پورا بل اردو میں سنیں"


def listen_buttons_html(en_text: str, ur_text: str, *, ur_audio: str | None = None,
                        en_audio: str | None = None) -> str:
    """English summary + the Urdu bill story (urdu.bill_story_ur). With no Urdu voice, the story shows as text."""
    return listen_buttons([
        Listen(en_text, "en-PK", "Read aloud", src=en_audio, fallback="disable"),
        Listen(ur_text, "ur-PK", URDU_STORY_LABEL, src=ur_audio, solid=True, fallback="text",
               aria="Listen in Urdu: your whole bill in about 30 seconds"),
    ])


def _js(literal: str) -> str:
    """Make a JSON literal safe inside an inline <script> (no early </script>, no HTML comment tricks)."""
    return literal.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def larger_text_css(scale: float = 1.2) -> str:
    """Scale the main content and sidebar. `zoom` keeps the layout, unlike transform, and reflows text."""
    return (f"<style>[data-testid='stMainBlockContainer'], [data-testid='stSidebarContent'] "
            f"{{ zoom: {scale}; }}</style>")


# Field names in check messages (kept for the model's retry prompt) and the plain words people see instead.
PLAIN_FIELDS = {
    "payable_within_due_date": "the amount payable by the due date",
    "payable_after_due_date": "the amount payable after the due date",
    "current_reading": "the current meter reading", "previous_reading": "the previous meter reading",
    "units_consumed": "units used", "total_charges": "total charges", "total_taxes": "total taxes",
    "current_bill": "this month's bill", "arrears": "earlier dues or credit", "due_date": "the due date",
    "issue_date": "the issue date", "bill_month": "the bill month", "reading_date": "the reading date",
}


def plain_message(message: str) -> str:
    """A check message in plain words, first letter capitalised."""
    for field_name in sorted(PLAIN_FIELDS, key=len, reverse=True):
        message = message.replace(field_name, PLAIN_FIELDS[field_name])
    return message[:1].upper() + message[1:]
