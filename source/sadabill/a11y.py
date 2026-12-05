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
    "makes everything about 20% bigger. Known gaps: the menus are English only (line explanations are also in "
    "Urdu), and read-aloud depends on the voices your phone or browser has installed. To report a problem, "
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


def read_aloud_html(text: str, lang: str = "en-PK", label: str = "Read aloud") -> str:
    """A small self-contained button (for st.components.v1.html) that speaks `text` with the browser's voice."""
    payload = _js(json.dumps({"text": text, "lang": lang}))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
body{{margin:0;font-family:Inter,system-ui,sans-serif}}
button{{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px;border-radius:999px;
border:1.5px solid #1D3208;background:#fff;color:#1D3208;font:600 16px Inter,system-ui,sans-serif;cursor:pointer}}
button:focus-visible{{outline:3px solid #0E0F0C;outline-offset:2px}}
button[aria-pressed="true"]{{background:#AEE57E}}
@media (forced-colors: active){{button{{border:1px solid ButtonText}}}}
</style></head><body>
<button type="button" aria-pressed="false" id="b"><svg width="18" height="18" viewBox="0 0 24 24" fill="none"
stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5z"/>
<path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg><span id="t">{escape(label)}</span></button>
<script>
const d = {payload};
const b = document.getElementById('b'), t = document.getElementById('t');
if (!('speechSynthesis' in window)) {{ b.disabled = true; t.textContent = 'Read aloud is not available here'; }}
b.addEventListener('click', () => {{
  const s = window.speechSynthesis;
  if (s.speaking) {{ s.cancel(); return; }}
  const u = new SpeechSynthesisUtterance(d.text); u.lang = d.lang; u.rate = 0.95;
  const v = s.getVoices().find(v => v.lang && v.lang.startsWith(d.lang.slice(0, 2)));
  if (v) u.voice = v;
  u.onstart = () => {{ b.setAttribute('aria-pressed', 'true'); t.textContent = 'Stop reading'; }};
  u.onend = u.onerror = () => {{ b.setAttribute('aria-pressed', 'false'); t.textContent = {_js(json.dumps(label))}; }};
  s.speak(u);
}});
</script></body></html>"""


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
