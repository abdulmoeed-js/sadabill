"""Listen buttons as plain HTML: no Streamlit, no SadaBill, so any page can reuse them.

Three building blocks:
- listen_buttons(items): one or more pill buttons in a self-contained page (for an iframe such as
  st.components.v1.html). Each item says its own text, in its own language, with an optional server clip.
- say_button(...) + say_script(): a small inline button for content that is already on the page (a list row,
  a card). say_script() is one fixed click handler for all of them; add it once per page.
- The player behind both tries, in order: a server clip (providers.speak), the browser's voice for that language,
  then a fallback. An English voice is never used for Urdu script, because it reads it as gibberish.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape

NO_URDU_VOICE = "اس فون پر اردو آواز موجود نہیں۔ یہ رہی تحریر:"
NO_URDU_VOICE_SHORT = "اس فون پر اردو آواز موجود نہیں۔ تحریر اوپر موجود ہے۔"
STOP_UR = "روکیں"
STOP_EN = "Stop reading"
URDU_FONT = ('<link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600&display=swap" '
             'rel="stylesheet">')

PLAYER_JS = """
const SB = window.speechSynthesis;
let sbAudio = null;
function sbVoices() { return new Promise(r => { if (!SB) return r([]); const v = SB.getVoices(); if (v.length) return r(v);
  const t = setTimeout(() => r(SB.getVoices()), 1500);
  SB.addEventListener('voiceschanged', () => { clearTimeout(t); r(SB.getVoices()); }, {once: true}); }); }
function sbStop() { if (sbAudio) { sbAudio.pause(); sbAudio = null; } if (SB) SB.cancel(); }
function sbBusy() { return (sbAudio && !sbAudio.paused) || (SB && SB.speaking); }
async function sbPlay(text, lang, src, onstart, onend) {
  sbStop();
  if (src) { sbAudio = new Audio(src); sbAudio.onplay = onstart; sbAudio.onended = sbAudio.onerror = onend;
    sbAudio.play().catch(onend); return true; }
  if (!SB) return false;
  const v = (await sbVoices()).find(v => (v.lang || '').toLowerCase().startsWith(lang.slice(0, 2)));
  if (!v && lang.startsWith('ur')) return false;
  const u = new SpeechSynthesisUtterance(text); u.lang = (v && v.lang) || lang;
  u.rate = lang.startsWith('ur') ? 0.85 : 0.95; if (v) u.voice = v;
  u.onstart = onstart; u.onend = u.onerror = onend; SB.speak(u); return true; }
"""

FIT_JS = """
function fit() { try { const h = document.body.scrollHeight + 'px', f = window.frameElement;
  f.style.height = h; f.setAttribute('height', document.body.scrollHeight);
  if (f.parentElement) f.parentElement.style.height = h; } catch (e) {} }
"""

# Colours are SadaBill's design tokens by default; pass `theme` to listen_buttons() to use others.
THEME = {"ink": "#0E0F0C", "fg": "#1D3208", "bg": "#FFFFFF", "on": "#AEE57E", "note_bg": "#E6F5D8",
         "muted": "#454745", "font": "Inter,system-ui,sans-serif"}


def _css(t: dict) -> str:
    return f"""
body{{margin:0;font-family:{t['font']}}}
.row{{display:flex;flex-wrap:wrap;gap:8px}}
button{{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px;border-radius:999px;
border:1.5px solid {t['fg']};background:{t['bg']};color:{t['fg']};font:600 16px {t['font']};cursor:pointer}}
button.solid{{background:{t['fg']};color:{t['bg']}}}
.u{{font-family:'Noto Nastaliq Urdu',serif;font-weight:600;line-height:1}}
button:focus-visible{{outline:3px solid {t['ink']};outline-offset:2px}}
button[aria-pressed="true"]{{background:{t['on']};color:{t['fg']}}}
#fb{{display:none;white-space:pre-line;margin-top:10px;padding:12px 16px;border-radius:16px;background:{t['note_bg']};
color:{t['fg']};font-family:'Noto Nastaliq Urdu',serif;font-size:20px;line-height:2.1;text-align:right}}
#fb small{{display:block;font-size:15px;color:{t['muted']}}}
@media (forced-colors: active){{button{{border:1px solid ButtonText}}}}
@media (prefers-reduced-motion: no-preference){{button{{transition:background .15s ease, transform .1s ease}}
button:active{{transform:scale(.97)}}}}
"""


SPEAKER_SVG = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
               'aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 '
               '14"/></svg>')


@dataclass(frozen=True)
class Listen:
    """One listen button.

    text: what is said (already worded for speech, see urdu_text.speakable_ur).
    lang: BCP-47, e.g. "ur-PK" or "en-PK".
    label: the button's words; aria: a fuller name for screen readers (optional).
    src: a server clip (data: or https: URL), else the browser voice is used.
    fallback: what to do when nothing can speak: "text" shows `text` in large type, "note" shows one short line
              (use it when the words are already on screen), "disable" greys the button out.
    solid: the filled style, for the main button."""
    text: str
    lang: str = "ur-PK"
    label: str = "Listen"
    aria: str | None = None
    src: str | None = None
    fallback: str = "text"
    solid: bool = False


def js_literal(value) -> str:
    """JSON that is safe inside an inline <script> (no early </script>, no HTML comment tricks)."""
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def listen_buttons(items: list[Listen], theme: dict | None = None) -> str:
    """A self-contained page with one pill button per item, for an iframe. Only one plays at a time."""
    t = {**THEME, **(theme or {})}
    any_ur = any(i.lang.startswith("ur") for i in items)
    buttons = []
    for n, i in enumerate(items):
        ur = i.lang.startswith("ur")
        face = f'<span class="u" lang="ur">{escape(i.label)}</span>' if ur else escape(i.label)
        aria = f' aria-label="{escape(i.aria)}"' if i.aria else ""
        buttons.append(f'<button type="button" id="b{n}" aria-pressed="false"{" class=solid" if i.solid else ""}'
                       f'{aria}>{SPEAKER_SVG}<span id="t{n}">{face}</span></button>')
    data = [{"text": i.text, "lang": i.lang, "src": i.src, "fallback": i.fallback,
             "stop": STOP_UR if i.lang.startswith("ur") else STOP_EN} for i in items]
    payload = js_literal({"items": data, "none": NO_URDU_VOICE, "none_short": NO_URDU_VOICE_SHORT})
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">{URDU_FONT if any_ur else ''}
<style>{_css(t)}</style></head><body>
<div class="row">{''.join(buttons)}</div>
<div id="fb" lang="ur" dir="rtl" role="status"></div>
<script>
const d = {payload};
{PLAYER_JS}
{FIT_JS}
const fb = document.getElementById('fb');
const btns = d.items.map((it, n) => [document.getElementById('b' + n), document.getElementById('t' + n)]);
const faces = btns.map(([b, t]) => t.innerHTML);
function reset() {{ btns.forEach(([b, t], n) => {{ b.setAttribute('aria-pressed', 'false'); t.innerHTML = faces[n]; }}); }}
function noVoice(it) {{
  if (it.fallback === 'disable') return;
  fb.innerHTML = ''; const s = document.createElement('small');
  if (it.fallback === 'note') {{ s.textContent = d.none_short; fb.append(s); }}
  else {{ s.textContent = d.none; fb.append(s, document.createTextNode(it.text)); }}
  fb.style.display = 'block'; fit(); }}
d.items.forEach((it, n) => {{
  const [b, t] = btns[n];
  if (!SB && !it.src && it.fallback === 'disable') {{ b.disabled = true; t.textContent = 'Read aloud is not available here'; }}
  b.addEventListener('click', async () => {{
    const was = sbBusy() && b.getAttribute('aria-pressed') === 'true'; sbStop(); reset(); if (was) return;
    const ok = await sbPlay(it.text, it.lang, it.src, () => {{ b.setAttribute('aria-pressed', 'true'); t.textContent = it.stop; }}, reset);
    if (!ok) noVoice(it);
  }});
}});
</script></body></html>"""


def say_button(text: str, lang: str = "ur-PK", label: str = "سنیں", *, src: str | None = None,
               css_class: str = "") -> str:
    """A small inline listen button for words already on the page. Needs say_script() once on the page."""
    ur = lang.startswith("ur")
    face = f'<span lang="ur">{escape(label)}</span>' if ur else escape(label)
    src_attr = f' data-src="{escape(src)}"' if src else ""
    note = (f'<small class="sb-say-none" lang="ur" dir="rtl" hidden>{escape(NO_URDU_VOICE_SHORT)}</small>'
            if ur else "")
    name = f"{label} (Listen in Urdu)" if ur else label  # visible words first (WCAG 2.5.3)
    return (f'<span class="sb-say-wrap {escape(css_class)}"><button type="button" class="sb-say" aria-pressed="false" '
            f'aria-label="{name}" data-lang="{escape(lang)}" data-text="{escape(text)}"{src_attr}>{SPEAKER_SVG}{face}'
            f'</button>{note}</span>')


def say_script() -> str:
    """One click handler for every say_button() on the page. Fixed code, safe to add on every rerun (guarded)."""
    return f"""<script>
if (!window.__sbSay) {{ window.__sbSay = true;
{PLAYER_JS}
let sbBtn = null;
function sbReset() {{ if (sbBtn) {{ sbBtn.setAttribute('aria-pressed', 'false'); sbBtn = null; }} }}
document.addEventListener('click', async (e) => {{
  const b = e.target.closest && e.target.closest('button.sb-say'); if (!b) return;
  e.preventDefault();
  const again = b === sbBtn && sbBusy(); sbStop(); sbReset(); if (again) return;
  const ok = await sbPlay(b.dataset.text, b.dataset.lang, b.dataset.src || null,
    () => {{ sbBtn = b; b.setAttribute('aria-pressed', 'true'); }}, sbReset);
  if (!ok) {{ const n = b.parentElement.querySelector('.sb-say-none'); if (n) n.hidden = false; }}
}});
}}
</script>"""


SAY_CSS = """
.sb-say-wrap { display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap; }
button.sb-say { display: inline-flex; align-items: center; gap: 6px; min-height: 44px; min-width: 44px; padding: 0 14px;
  border-radius: 999px; border: 1.5px solid currentColor; background: transparent; color: inherit;
  font: 600 15px inherit; cursor: pointer; }
button.sb-say [lang="ur"] { font-family: 'Noto Nastaliq Urdu', serif; line-height: 1; }
button.sb-say[aria-pressed="true"] { background: #AEE57E; color: #1D3208; }
button.sb-say:focus-visible { outline: 3px solid #0E0F0C; outline-offset: 2px; }
.sb-say-none { font-family: 'Noto Nastaliq Urdu', serif; font-size: 14px; }
"""
