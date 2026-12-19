"""Answer-first layout (redesign, Dec 2026): HTML pieces and CSS for the start screen and the results screen.

The start screen promises three answers and puts the one action (snap or upload) in the thumb zone.
The results screen leads with what to pay and by when, then two bento tiles (usage, where it goes),
then the visuals, with Listen / Ask / New bill in a bar fixed to the bottom of the screen.
Pure HTML strings, no Streamlit, so it is testable.
"""

from __future__ import annotations

from html import escape

from .ui_theme import TOKENS, _count_up, icon

T = TOKENS

CAMERA = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
          'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/>'
          '<circle cx="12" cy="13" r="3.5"/></svg>')

PROMISES = [("receipt", "How much"), ("calendar", "By when"), ("chart", "Why")]


def brand_bar(context: str | None = None) -> str:
    """Small brand on the left (it is the page's h1 only on the results screen), optional context on the right."""
    ctx = f'<span class="sb-af-ctx">{escape(context)}</span>' if context else ""
    return (f'<header class="sb-af-bar"><span class="sb-af-brand">'
            f'<span class="sb-af-mark" aria-hidden="true">{icon("receipt", 18, T["forest_900"])}</span>'
            f'<span class="sb-af-name">SadaBill</span></span>{ctx}</header>')


def start_hero() -> str:
    """Headline, the three answers a photo gets you, and the trust line. About 15 words."""
    tiles = "".join(f'<li class="sb-af-promise"><span aria-hidden="true">{icon(name, 26, T["lime_500"])}</span>'
                    f'<span>{escape(label)}</span></li>' for name, label in PROMISES)
    return ('<section class="sb-af-start">'
            '<h1 class="sb-af-h1">Your bill,<br>in plain words.</h1>'
            '<p class="sb-af-lede">One photo. Three answers.</p>'
            f'<div class="sb-af-promises"><ul aria-label="What you will see">{tiles}</ul>'
            '<p>K-Electric · LESCO · IESCO</p></div>'
            f'<p class="sb-af-trust">{icon("shield", 18, T["lime_700"])}<span>Photo read, never stored</span></p>'
            '</section>')


def answer_card(w: dict, facts: dict, listen_html: str = "") -> str:
    """The hero: what to pay and by when, the late price as a chip, then the carry-over and maths check.

    A bill fully covered by credit leads with "Nothing to pay" instead of a big number nobody owes."""
    from .urdu import LABEL_AFTER, LABEL_DUE
    covered = w["tone"] == "covered"
    if covered:
        kicker = f'{escape(w["label"])}: {escape(w["amount"])}'
        big = '<span class="sb-af-amt-txt">Nothing to pay</span>'
        aria = f'Nothing to pay. {w["label"]} {w["amount"]} is covered by credit.'
    else:
        due = f'{escape(w["due_prefix"])} {escape(w["due"])}' if w.get("due") else escape(w["label"])
        kicker = f'{due}<span class="sb-af-ur" lang="ur" dir="rtl">{escape(LABEL_DUE)}</span>'
        big = _count_up(w["amount"])
        aria = f'{w["label"]}: {w["amount"]}' + (f', {w["due_prefix"].lower()} {w["due"]}' if w.get("due") else "")
    chips = []
    if w.get("countdown"):
        tone = {"soon": " sb-af-chip-warn", "past": " sb-af-chip-mute"}.get(w["tone"], "")
        chips.append(f'<span class="sb-af-chip{tone}">{icon("clock", 16)}{escape(w["countdown"])}</span>')
    if not covered and facts.get("after") and facts.get("extra"):
        chips.append(f'<span class="sb-af-chip sb-af-chip-late">{icon("alert", 16)}Late: {escape(facts["after"])}'
                     f'<span class="sb-af-ur" lang="ur" dir="rtl">{escape(LABEL_AFTER)}</span></span>')
    carry = f'<p class="sb-af-carry">{escape(w["carry"])}</p>' if w.get("carry") else ""
    listen = f'<div class="sb-af-listen">{listen_html}</div>' if listen_html else ""
    return (f'<section class="sb-af-hero{" sb-af-covered" if covered else ""}" aria-label="{escape(aria)}">'
            f'<div class="sb-af-top"><span class="sb-af-kicker">{kicker}</span>{listen}</div>'
            f'<div class="sb-af-amt" role="heading" aria-level="2">{big}</div>'
            f'<div class="sb-af-chips">{"".join(chips)}</div>{carry}</section>')


def _mini_gauge(pct: float | None) -> str:
    """A small half-dial: the arc fills to this month's share of 2x your normal; the tick marks your normal."""
    import math
    if pct is None:
        return ""
    p = max(0.0, min(200.0, pct)) / 200
    r, cx, cy = 52, 64, 60
    end = (cx - r * math.cos(math.pi * p), cy - r * math.sin(math.pi * p))
    large = 0
    fill = T["danger_500"] if pct >= 105 else T["lime_700"]
    return (f'<svg class="sb-af-gauge" viewBox="0 0 128 68" width="100%" aria-hidden="true" focusable="false">'
            f'<path d="M{cx - r} {cy} A{r} {r} 0 0 1 {cx + r} {cy}" stroke="{T["lime_100"]}" stroke-width="12" '
            f'fill="none" stroke-linecap="round"/>'
            f'<path d="M{cx - r} {cy} A{r} {r} 0 {large} 1 {end[0]:.1f} {end[1]:.1f}" stroke="{fill}" '
            f'stroke-width="12" fill="none" stroke-linecap="round"/>'
            f'<line x1="{cx}" y1="{cy - r - 9}" x2="{cx}" y2="{cy - r + 9}" stroke="{T["ink_900"]}" stroke-width="2.5"/>'
            '</svg>')


SPLIT_NAMES = {"energy": "power", "other": "fixed + other", "tax": "taxes"}
SPLIT_FILL = {"energy": T["forest_900"], "other": T["lime_700"], "tax": T["warning_700"]}


def bento(usage_w: dict, g: dict | None, split: dict) -> str:
    """Two tiles side by side, even on a phone: units against your normal, and where the money goes."""
    arrow = {"up": "↑ ", "down": "↓ "}.get(usage_w.get("direction") or "", "")
    cmp_cls = {"up": " sb-af-up", "down": " sb-af-down"}.get(usage_w.get("direction") or "", "")
    short = (g or {}).get("short") or ""
    usage_tile = "" if usage_w.get("units") in (None, "Not shown") and not g else (f'<section class="sb-af-tile" aria-label="Units used: {escape(usage_w["units"])}'
                  f'{". " + escape(g["label"]) if g and g.get("label") else ""}">'
                  f'<span class="sb-af-tk">Units used</span><span class="sb-af-tv">{escape(usage_w["units"])}</span>'
                  f'{_mini_gauge(g["pct"]) if g else ""}'
                  + (f'<span class="sb-af-cmp{cmp_cls}">{arrow}{escape(short.replace("your normal", "normal"))}</span>'
                     if short else "") + '</section>')
    segs = split.get("segments") or []
    if segs:
        bar = "".join(f'<i style="flex:{max(s["pct"], 2)};background:{SPLIT_FILL.get(s["kind"], T["ink_400"])}"></i>'
                      for s in segs)
        rows = "".join(f'<li><b style="background:{SPLIT_FILL.get(s["kind"], T["ink_400"])}"></b>'
                       f'<strong>{s["pct"]}%</strong> {escape(SPLIT_NAMES.get(s["kind"], s["label"].lower()))}</li>'
                       for s in segs)
        words = ", ".join(f'{s["pct"]}% {SPLIT_NAMES.get(s["kind"], s["label"])}' for s in segs)
        split_tile = (f'<section class="sb-af-tile" aria-label="Where it goes: {escape(words)}">'
                      f'<span class="sb-af-tk">Where it goes</span>'
                      f'<div class="sb-af-split" aria-hidden="true">{bar}</div><ul class="sb-af-legend">{rows}</ul>'
                      + (f'<span class="sb-af-cmp sb-af-down">Credit {escape(split["credit"])}</span>'
                         if split.get("credit") else "") + '</section>')
    else:
        split_tile = ""
    return f'<div class="sb-af-bento">{usage_tile}{split_tile}</div>'


def section_head(text: str, anchor: str | None = None) -> str:
    aid = f' id="{escape(anchor)}"' if anchor else ""
    return f'<h3 class="sb-af-sh"{aid}>{escape(text)}</h3>'


def chat_intro() -> str:
    """The chat's first bubble, in both languages: what to ask, and that it answers in the language asked."""
    return ('<div class="sb-chat-row"><div class="sb-bub">Ask me anything about this bill. I answer in the language '
            'you ask in.<span class="sb-bub-ur" lang="ur" dir="rtl">اردو یا انگریزی میں پوچھیں</span></div></div>')


def bubble(text: str, mine: bool = False) -> str:
    """A chat bubble: the person's question on the right (lime), SadaBill's answer on the left (white)."""
    from .urdu import is_urdu_script
    lang = ' lang="ur" dir="rtl"' if is_urdu_script(text) else ""
    who = "You asked" if mine else "SadaBill answered"
    role = "" if mine else ' role="status"'
    return (f'<div class="sb-chat-row{" sb-mine" if mine else ""}"><div class="sb-bub{" sb-bub-me" if mine else ""}"'
            f'{lang}{role}><span class="sb-sr-only">{who}: </span>{escape(text)}</div></div>')


def css() -> str:
    t = T
    return f"""
  /* ===== answer-first layout ===== */
  .sb-af-bar {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 48px; }}
  .sb-af-brand {{ display: inline-flex; align-items: center; gap: 8px; }}
  .sb-af-mark {{ width: 34px; height: 34px; border-radius: 50%; background: {t['lime_500']}; display: grid; place-items: center; }}
  .sb-af-name {{ font-family: {t['font_display']}; font-weight: 800; font-size: 21px; letter-spacing: -0.02em; color: {t['forest_900']}; }}
  .sb-af-ctx {{ font-size: 15px; font-weight: 600; color: {t['ink_600']}; }}
  .sb-af-start {{ display: flex; flex-direction: column; gap: 20px; margin: 8px 0 4px; }}
  .sb-af-h1 {{ font-family: {t['font_display']}; font-size: 40px !important; line-height: 1.08 !important; font-weight: 800 !important;
    letter-spacing: -0.03em; color: {t['ink_900']}; margin: 0 !important; padding: 0 !important; }}
  .sb-af-lede {{ margin: 0; font-size: 18px; color: {t['ink_600']}; }}
  .sb-af-promises {{ background: {t['forest_900']}; border-radius: 28px; padding: 18px; }}
  .sb-af-promises ul {{ list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }}
  .sb-af-promise {{ background: #2C4512; border-radius: 18px; padding: 14px 6px; display: flex; flex-direction: column;
    align-items: center; gap: 8px; color: #fff; font-weight: 600; font-size: 15px; margin: 0 !important; }}
  .sb-af-promises p {{ margin: 12px 0 0; text-align: center; font-size: 14px; color: {t['lime_150']}; }}
  .sb-af-trust {{ display: flex; align-items: center; gap: 8px; margin: 0; font-size: 15px; color: {t['ink_600']}; }}
  .st-key-sb_startcta {{ position: sticky; bottom: 0; z-index: 5; background: {t['white']}; border-radius: 28px 28px 0 0;
    box-shadow: 0 -6px 24px rgba(14,15,12,0.08); padding: 14px 12px 10px; margin: 0; }}
  .st-key-sb_startcta [data-testid="stPopover"] button p {{ font-weight: 600; font-size: 17px; color: {t['forest_900']}; }}
  .st-key-sb_startcta [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 10px; }}
  .st-key-sb_startcta [data-testid="stColumn"] {{ min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }}
  .st-key-sb_startcta [data-testid="stPopover"] button {{ min-height: 48px; border-radius: 999px; font-weight: 600; }}
  .st-key-sb_startcta .stButton button, .st-key-sb_startcta [data-testid="stPopover"] button {{ width: 100%; background: {t['white']}; border: 1px solid {t['border_strong']}; color: {t['forest_900']}; }}

  .sb-af-hero {{ position: relative; background: {t['forest_900']}; color: #fff; border-radius: 28px; padding: 20px 20px 16px;
    display: flex; flex-direction: column; gap: 8px; overflow: hidden; }}
  .sb-af-top {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
  .sb-af-kicker {{ font-size: 16px; color: {t['lime_150']}; display: inline-flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }}
  .sb-af-ur {{ font-family: 'Noto Nastaliq Urdu', serif; font-size: 13px; line-height: 1.9; opacity: .9; }}
  .sb-af-amt {{ font-family: {t['font_display']}; font-size: 46px; line-height: 1.05; font-weight: 800; letter-spacing: -0.03em; }}
  .sb-af-covered .sb-af-amt {{ color: {t['lime_500']}; }}
  .sb-af-chips {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .sb-af-chips:empty {{ display: none; }}
  .sb-af-chip {{ display: inline-flex; align-items: center; gap: 6px; min-height: 32px; padding: 4px 12px; border-radius: 999px;
    background: {t['lime_500']}; color: {t['forest_900']}; font-size: 15px; font-weight: 700; }}
  .sb-af-chip-warn {{ background: {t['warning_100']}; color: {t['warning_700']}; }}
  .sb-af-chip-mute {{ background: #2C4512; color: #fff; }}
  .sb-af-chip-late {{ background: {t['warning_100']}; color: {t['warning_700']}; }}
  .sb-af-chip-late .sb-af-ur {{ opacity: 1; }}
  .sb-af-carry {{ margin: 2px 0 0; font-size: 15px; line-height: 1.45; color: {t['lime_100']}; }}
  .sb-af-foot:empty {{ display: none; }}
  .sb-af-listen button.sb-say {{ color: {t['lime_500']}; min-height: 40px; }}

  .sb-af-bento {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-top: 22px; }}
  .sb-af-tile {{ background: #fff; border: 1px solid {t['line']}; border-radius: 22px; padding: 14px; display: flex;
    flex-direction: column; gap: 6px; min-width: 0; }}
  .sb-af-tk {{ font-size: 14px; font-weight: 600; color: {t['ink_600']}; }}
  .sb-af-tv {{ font-family: {t['font_display']}; font-size: 30px; font-weight: 800; line-height: 1; color: {t['ink_900']}; }}
  .sb-af-gauge {{ max-width: 150px; }}
  .sb-af-cmp {{ font-size: 14px; font-weight: 700; color: {t['ink_600']}; }}
  .sb-af-up {{ color: {t['danger_700']}; }}
  .sb-af-down {{ color: {t['lime_700']}; }}
  .sb-af-split {{ display: flex; gap: 2px; height: 14px; border-radius: 7px; overflow: hidden; margin: 6px 0 4px; }}
  .sb-af-legend {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }}
  .sb-af-legend li {{ display: flex; align-items: center; gap: 6px; font-size: 14px; margin: 0 !important; color: {t['ink_900']}; }}
  .sb-af-legend b {{ width: 10px; height: 10px; border-radius: 3px; flex: none; }}
  .sb-af-sh {{ font-size: 18px !important; font-weight: 700 !important; margin: 18px 0 4px !important; padding: 0 !important;
    color: {t['ink_900']}; scroll-margin-top: 16px; }}

  .st-key-sb_share {{ margin-top: 12px; }}
  .st-key-sb_events {{ display: none; }}
  .st-key-sb_share a {{ min-height: 48px; border-radius: 999px; border: 1.5px solid {t['lime_700']}; color: {t['forest_900']}; font-weight: 600; background: #fff; }}
  .st-key-sb_share a:hover, .st-key-sb_share a:focus-visible {{ background: {t['lime_100']}; }}
  .st-key-sb_bar {{ position: fixed; left: 50%; transform: translateX(-50%); bottom: 14px; z-index: 50;
    width: min(520px, calc(100vw - 24px)); background: {t['ink_900']}; border-radius: 32px; padding: 8px;
    box-shadow: 0 10px 30px rgba(14,15,12,0.25); }}
  .st-key-sb_bar [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: 6px; align-items: stretch; }}
  .st-key-sb_bar [data-testid="stColumn"] {{ min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }}
  .st-key-sb_bar [data-testid="stElementContainer"], .st-key-sb_bar [data-testid="stMarkdownContainer"],
  .st-key-sb_bar .stMarkdown {{ width: 100% !important; height: 100%; }}
  .st-key-sb_bar .stMarkdown p {{ margin: 0; }}
  .sb-af-barbtn, .st-key-sb_bar button.sb-say, .st-key-sb_bar .stButton button {{ width: 100%; min-height: 56px; height: 100%;
    border-radius: 26px !important; border: 0 !important; background: #2C2E2A !important; color: #fff !important;
    display: flex !important; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
    font: 700 14px {t['font_family']} !important; text-decoration: none !important; padding: 0 6px !important; }}
  .st-key-sb_bar .stButton button p {{ font-size: 14px !important; font-weight: 700; color: #fff; }}
  .st-key-sb_bar button.sb-say {{ flex-direction: row; gap: 8px; background: {t['lime_500']} !important; color: {t['forest_900']} !important; }}
  .st-key-sb_bar button.sb-say [lang="ur"] {{ font-size: 15px; line-height: 1.6; }}
  .st-key-sb_bar button.sb-say[aria-pressed="true"] {{ background: #fff !important; }}
  .st-key-sb_bar .sb-say-wrap {{ display: flex; width: 100%; height: 100%; position: relative; }}
  .st-key-sb_bar .sb-say-none {{ position: absolute; bottom: calc(100% + 16px); left: 0; width: max-content; max-width: 80vw;
    background: {t['ink_900']}; color: #fff; padding: 8px 12px; border-radius: 12px; }}
  .sb-af-barbtn:focus-visible, .st-key-sb_bar button:focus-visible {{ outline: 3px solid {t['lime_500']} !important; outline-offset: 2px; }}
  [class*="st-key-sb_askwrap_"] h3 {{ font-size: 20px !important; font-weight: 700 !important; padding: 32px 0 8px !important; scroll-margin-top: 12px; }}
  [class*="st-key-sb_askwrap_"] [data-testid="stHeaderActionElements"] {{ display: none; }}
  .sb-chat-row {{ display: flex; margin: 6px 0; }}
  .sb-chat-row.sb-mine {{ justify-content: flex-end; }}
  .sb-bub {{ max-width: 85%; background: {t['surface']}; color: {t['ink_900']}; border-radius: 6px 20px 20px 20px; padding: 12px 14px;
    font-size: 16px; line-height: 1.5; white-space: pre-wrap; }}
  .sb-bub-me {{ background: {t['lime_500']}; color: {t['forest_900']}; border-radius: 20px 6px 20px 20px; font-weight: 600; }}
  .sb-bub[lang="ur"] {{ font-family: 'Noto Nastaliq Urdu', serif; font-size: 18px; line-height: 2.1; }}
  .sb-bub-ur {{ display: block; font-family: 'Noto Nastaliq Urdu', serif; font-size: 16px; line-height: 2; color: {t['forest_900']}; margin-top: 4px; }}
  [data-testid="stDialog"] [role="dialog"] {{ border-radius: 28px !important; }}
  [class*="st-key-sb_composer_"] {{ position: sticky; bottom: 0; background: #fff; padding-top: 8px; z-index: 2; }}
  @media (max-width: 640px) {{
    [data-testid="stDialog"] [role="dialog"] {{ border-radius: 28px 28px 0 0 !important; margin-top: auto !important; margin-bottom: 0 !important; }}
  }}
  /* breathing room between sections (Abdul, 18 Dec) */
  .sb-af-bar {{ margin-bottom: 12px; }}
  [data-testid="stMain"] .sb-wc-split {{ margin-bottom: 8px; }}
  @media (max-width: 640px) {{ [data-testid="stMain"] .sb-wc-split {{ margin-top: 14px; }} }}
  [data-testid="stMain"] [data-testid="stExpander"] {{ margin-top: 18px; }}
  .st-key-sb_startcta {{ margin-top: 12px !important; }}
  .sb-af-pad {{ height: 96px; }}
  .sb-af-story {{ font-family: 'Noto Nastaliq Urdu', serif; font-size: 19px; line-height: 2.1; text-align: right; color: {t['ink_900']}; margin: 4px 0 12px; }}
  .st-key-sb_bar .stButton button > div {{ flex-direction: column; gap: 2px; }}
  .sb-af-bento > :only-child {{ grid-column: 1 / -1; }}
  @media (max-width: 640px) {{
    .block-container {{ padding-top: 1rem !important; }}
    .sb-af-h1 {{ font-size: 36px !important; }}
    .sb-af-amt {{ font-size: 42px; }}
  }}
  @media (min-width: 900px) {{
    .st-key-sb_startcta {{ position: static; margin: 0; padding: 28px; border-radius: 28px; box-shadow: 0 12px 40px rgba(14,15,12,0.10); }}
    .sb-af-start {{ padding-right: 12px; }}
    .sb-af-h1 {{ font-size: 56px !important; }}
  }}

  /* ===== one card language on every screen size (18 Dec): white, 1px line, 24px corners, same title style ===== */
  .sb-af-tile, [data-testid="stMain"] .sb-wc-split {{ background: {t['white']}; border: 1px solid {t['line']};
    border-radius: {t['radius_card']}; }}
  [data-testid="stMain"] .sb-wc-split {{ border-top: 1px solid {t['line']}; }}
  [data-testid="stMain"] [data-testid="stExpander"] details {{ border: 1px solid {t['line']}; border-radius: {t['radius_input']}; }}
  .sb-af-tk, .sb-wc-split .sb-wcard-head > span:first-child {{ font-size: 16px; font-weight: 700; color: {t['ink_900']}; }}
  .st-key-sb_startcta .stButton button p, .st-key-sb_startcta [data-testid="stPopover"] button p {{ font-size: 16px !important; font-weight: 600; }}

  /* settings is a quiet footer link on every screen */
  .st-key-sb_settings {{ margin-top: 24px; padding-top: 12px; border-top: 1px solid {t['line']}; }}
  .st-key-sb_settings [data-testid="stExpander"] {{ margin-top: 0 !important; }}
  .st-key-sb_settings [data-testid="stExpander"] details {{ border: none !important; background: none; }}
  .st-key-sb_settings summary p {{ font-size: 14px; font-weight: 600; color: {t['ink_600']}; }}

  /* ===== bigger screens (>= 900px): organised two-column dashboard ===== */
  @media (min-width: 900px) {{
    .block-container {{ max-width: 1200px !important; padding-left: 48px !important; padding-right: 48px !important; }}
    /* header row: brand + bill on the left, the three actions as a toolbar on the right */
    .st-key-sb_head {{ flex-direction: row !important; align-items: center; justify-content: space-between; gap: 24px;
      padding-bottom: 20px; margin-bottom: 8px; border-bottom: 1px solid {t['line']}; }}
    .st-key-sb_head > * {{ width: auto !important; }}
    .st-key-sb_head > [data-testid="stElementContainer"]:has(.sb-af-bar) {{ flex: 1 1 auto; }}
    .st-key-sb_head > :not(:first-child) {{ flex: 0 0 auto; margin-left: auto; }}
    [class*="st-key-sb_cmpcard_"] {{ background: {t['white']}; border: 1px solid {t['line']}; border-radius: {t['radius_card']};
      padding: 24px; gap: 16px; }}
    [class*="st-key-sb_cmpcard_"] strong {{ font-size: 16px; }}
    .st-key-sb_head .sb-af-ctx {{ white-space: nowrap; }}
    .st-key-sb_head [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
    .st-key-sb_head .sb-af-bar {{ margin: 0; min-height: 0; justify-content: flex-start; gap: 20px; }}
    .st-key-sb_head .sb-af-ctx {{ padding-left: 20px; border-left: 1px solid {t['line']}; }}
    .st-key-sb_head .st-key-sb_bar {{ position: static; transform: none; width: auto; flex: 0 0 auto; background: none;
      box-shadow: none; padding: 0; border-radius: 0; }}
    .st-key-sb_bar [data-testid="stColumn"] {{ flex: 0 0 auto !important; }}
    .st-key-sb_bar [data-testid="stHorizontalBlock"] {{ gap: 8px; }}
    .sb-af-barbtn, .st-key-sb_bar button.sb-say, .st-key-sb_bar .stButton button {{ min-height: 44px; height: 44px;
      flex-direction: row !important; gap: 8px; padding: 0 18px !important; border-radius: {t['radius_pill']} !important;
      background: {t['white']} !important; color: {t['forest_900']} !important; border: 1px solid {t['border_strong']} !important; }}
    .st-key-sb_bar .stButton button > div {{ flex-direction: row; gap: 6px; }}
    .st-key-sb_bar .stButton button p {{ color: {t['forest_900']} !important; font-size: 15px !important; }}
    .st-key-sb_bar button.sb-say {{ background: {t['lime_500']} !important; border-color: {t['lime_500']} !important; min-width: 110px; }}
    .st-key-sb_bar .stButton button:hover {{ background: {t['lime_100']} !important; }}
    .st-key-sb_bar .sb-say-none {{ bottom: auto; top: calc(100% + 8px); right: 0; left: auto; }}
    .sb-af-pad {{ display: none; }}

    /* results grid: answer + bento on the left, chart + Ask on the right, all the same card */
    .sb-af-hero {{ padding: 28px 28px 24px; gap: 12px; }}
    .sb-af-amt {{ font-size: 56px; }}
    .sb-af-bento {{ margin-top: 24px; gap: 24px; }}
    .sb-af-tile {{ padding: 24px; gap: 10px; }}
    [data-testid="stMain"] .sb-wc-split {{ margin: 0 0 24px; padding: 24px; }}
    [class*="st-key-sb_askwrap_"] {{ background: {t['white']}; border: 1px solid {t['line']}; border-radius: {t['radius_card']};
      padding: 24px; gap: 14px; }}
    [class*="st-key-sb_askwrap_"] h3 {{ font-size: 16px !important; padding: 0 0 4px !important; }}
    [class*="st-key-sb_askwrap_"] .stButton button {{ width: 100%; }}
    /* folded detail sits under the grid, full width; settings becomes a quiet footer link */
    [data-testid="stMain"] [data-testid="stExpander"] {{ margin-top: 32px; }}

    /* start screen: centred in the window, CTA card level with the headline */
    .st-key-sb_start {{ min-height: calc(100vh - 280px); justify-content: center; padding: 24px 0 40px; }}
    .st-key-sb_startcta {{ padding: 32px; gap: 18px; border: 1px solid {t['line']}; }}
  }}
"""
