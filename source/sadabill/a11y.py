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


NO_URDU_VOICE = "اس فون پر اردو آواز موجود نہیں۔ یہ رہی تحریر:"


def listen_buttons_html(en_text: str, ur_text: str) -> str:
    """Two read-aloud buttons in one frame: the English summary, and the three key facts in Urdu.

    The Urdu button only speaks if the device has an Urdu voice (feeding Urdu text to an English voice reads
    gibberish). Without one, it shows the Urdu text in large type instead, and grows the frame to fit."""
    payload = _js(json.dumps({"en": en_text, "ur": ur_text, "none": NO_URDU_VOICE}))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600&display=swap" rel="stylesheet">
<style>
body{{margin:0;font-family:Inter,system-ui,sans-serif}}
.row{{display:flex;flex-wrap:wrap;gap:8px}}
button{{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px;border-radius:999px;
border:1.5px solid #1D3208;background:#fff;color:#1D3208;font:600 16px Inter,system-ui,sans-serif;cursor:pointer}}
button.ur{{background:#1D3208;color:#fff}}
button.ur .u{{font-family:'Noto Nastaliq Urdu',serif;font-weight:600;line-height:1}}
button:focus-visible{{outline:3px solid #0E0F0C;outline-offset:2px}}
button[aria-pressed="true"]{{background:#AEE57E;color:#1D3208}}
#fb{{display:none;white-space:pre-line;margin-top:10px;padding:12px 16px;border-radius:16px;background:#E6F5D8;color:#1D3208;
font-family:'Noto Nastaliq Urdu',serif;font-size:20px;line-height:2.1;text-align:right}}
#fb small{{display:block;font-size:15px;color:#454745}}
@media (forced-colors: active){{button{{border:1px solid ButtonText}}}}
@media (prefers-reduced-motion: no-preference){{button{{transition:background .15s ease, transform .1s ease}}
button:active{{transform:scale(.97)}}}}
</style></head><body>
<div class="row">
<button type="button" aria-pressed="false" id="be"><svg width="18" height="18" viewBox="0 0 24 24" fill="none"
stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5z"/>
<path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg><span id="te">Read aloud</span></button>
<button type="button" class="ur" aria-pressed="false" id="bu" aria-label="Listen in Urdu: amount, due date, amount after due date">
<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg>
<span class="u" lang="ur" id="tu">اردو میں سنیں</span></button>
</div>
<div id="fb" lang="ur" dir="rtl" role="status"></div>
<script>
const d = {payload};
const S = window.speechSynthesis;
const be = document.getElementById('be'), bu = document.getElementById('bu');
const te = document.getElementById('te'), tu = document.getElementById('tu'), fb = document.getElementById('fb');
function fit() {{ try {{ const h = document.body.scrollHeight + 'px', f = window.frameElement;
  f.style.height = h; f.setAttribute('height', document.body.scrollHeight);
  if (f.parentElement) f.parentElement.style.height = h; }} catch (e) {{}} }}
function reset() {{ be.setAttribute('aria-pressed','false'); bu.setAttribute('aria-pressed','false');
  te.textContent = 'Read aloud'; tu.textContent = 'اردو میں سنیں'; }}
function voices() {{ return new Promise(r => {{ const v = S.getVoices(); if (v.length) return r(v);
  const t = setTimeout(() => r(S.getVoices()), 1500);
  S.addEventListener('voiceschanged', () => {{ clearTimeout(t); r(S.getVoices()); }}, {{once: true}}); }}); }}
function say(text, lang, voice, btn, label, stopLabel) {{
  const u = new SpeechSynthesisUtterance(text); u.lang = lang; u.rate = lang.startsWith('ur') ? 0.85 : 0.95;
  if (voice) u.voice = voice;
  u.onstart = () => {{ btn.setAttribute('aria-pressed','true'); label.textContent = stopLabel; }};
  u.onend = u.onerror = reset; S.speak(u); }}
if (!S) {{ be.disabled = bu.disabled = true; te.textContent = 'Read aloud is not available here'; }}
be.addEventListener('click', async () => {{ const was = S.speaking; S.cancel(); reset(); if (was) return;
  const v = (await voices()).find(v => (v.lang || '').toLowerCase().startsWith('en'));
  say(d.en, 'en-PK', v, be, te, 'Stop reading'); }});
bu.addEventListener('click', async () => {{ const was = S.speaking; S.cancel(); reset(); if (was) return;
  const v = (await voices()).find(v => (v.lang || '').toLowerCase().startsWith('ur'));
  if (!v) {{ fb.innerHTML = ''; const s = document.createElement('small'); s.textContent = d.none;
    fb.append(s, document.createTextNode(d.ur)); fb.style.display = 'block'; fit(); return; }}
  say(d.ur, v.lang || 'ur-PK', v, bu, tu, 'روکیں'); }});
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
