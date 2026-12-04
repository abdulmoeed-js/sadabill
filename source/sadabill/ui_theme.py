"""SadaBill design system v1 for the Streamlit UI: tokens, global CSS and small HTML components.

Token values mirror source/.streamlit/config.toml. Component names follow the design system doc
(icon ring, settings/transaction row, surface card, balance header, dashed action card, tag chip...).
Icons are simple line icons drawn in the Lucide style (24px grid, 1.75 stroke, round caps).
"""

from __future__ import annotations

from html import escape

from .a11y import chart_label

TOKENS = {
    # brand
    "lime_500": "#AEE57E",
    "lime_600": "#A3DC70",  # hover
    "lime_100": "#E6F5D8",
    "lime_150": "#D9EFC6",  # hover on lime_100
    "forest_900": "#1D3208",
    "forest_700": "#204B2B",
    # ink and surfaces
    "ink_900": "#0E0F0C",
    "ink_600": "#454745",
    "ink_400": "#6A6C6A",
    "white": "#FFFFFF",
    "canvas": "#FBFBFB",
    "surface": "#F3F4F3",
    "chip": "#F1F1EE",
    "pressed": "#EBEBEB",
    "line": "#E7E7E3",
    "ring": "#CECFCE",  # decorative only (icon rings)
    "border_strong": "#8E908E",  # 3.2:1 on white: borders of inputs and the uploader (WCAG 1.4.11)
    "lime_700": "#4F7F25",  # 4.8:1 on white: chart bars and other non-text marks
    # status
    "danger_500": "#BA3836",
    "danger_100": "#FCE8E6",
    "danger_700": "#93241F",
    "warning_100": "#FFF4DB",
    "warning_700": "#8A5A00",
    # shape
    "radius_card": "24px",
    "radius_action": "20px",
    "radius_input": "16px",
    "radius_pill": "9999px",
    "shadow_float": "0 4px 16px rgba(14,15,12,0.08), 0 1px 2px rgba(14,15,12,0.06)",
    "font_family": "'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif",
    "font_display": "'Inter Tight', 'Inter', system-ui, sans-serif",
}

# Kept for callers that used the old names.
TOKENS["primary"] = TOKENS["lime_500"]
TOKENS["text"] = TOKENS["ink_900"]
TOKENS["text_muted"] = TOKENS["ink_600"]

CHART_BAR = TOKENS["lime_700"]
CHART_HIGHLIGHT = TOKENS["forest_900"]

_ICON_PATHS = {
    "upload": '<path d="M12 15V4"/><path d="m7 9 5-5 5 5"/><path d="M5 15v3a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-3"/>',
    "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    "receipt": '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2z"/><path d="M9 7h6"/><path d="M9 11h6"/><path d="M9 15h4"/>',
    "percent": '<path d="M19 5 5 19"/><circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4"/><path d="M16 3v4"/><path d="M3 10h18"/>',
    "gauge": '<path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 18 4-6"/>',
    "arrow_up": '<path d="M12 19V5"/><path d="m6 11 6-6 6 6"/>',
    "arrow_down": '<path d="M12 5v14"/><path d="m6 13 6 6 6-6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9"/><path d="m17 6 3 3"/>',
    "shield": '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><path d="M12 7.5v.01"/>',
    "chevron": '<path d="m9 6 6 6-6 6"/>',
    "plus": '<path d="M12 5v14"/><path d="M5 12h14"/>',
    "eye_off": '<path d="M3 12c2.5-3 5.5-4.5 9-4.5s6.5 1.5 9 4.5"/><path d="m6 16 1.5-2"/><path d="m12 17v-2.5"/><path d="m18 16-1.5-2"/>',
    "chart": '<path d="M4 20h16"/><path d="M7 16v-4"/><path d="M12 16V8"/><path d="M17 16v-6"/>',
    "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>',
    "alert": '<path d="M12 4 2.5 20h19z"/><path d="M12 10v4"/><path d="M12 17v.01"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "sparkle": '<path d="M12 3v4"/><path d="M12 17v4"/><path d="M3 12h4"/><path d="M17 12h4"/><path d="m6 6 2.5 2.5"/><path d="m15.5 15.5 2.5 2.5"/><path d="m18 6-2.5 2.5"/><path d="M8.5 15.5 6 18"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "scale": '<path d="M12 3v18"/><path d="M5 21h14"/><path d="M4 7h16"/><path d="m4 7-2 6a3 3 0 0 0 4 0z"/><path d="m20 7-2 6a3 3 0 0 0 4 0z"/>',
}


def icon(name: str, size: int = 24, color: str = "currentColor") -> str:
    paths = _ICON_PATHS.get(name, _ICON_PATHS["info"])
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


def ring(name: str, *, plus: bool = False, dot: bool = False) -> str:
    badge = f'<span class="sb-badge">{icon("plus", 12, TOKENS["forest_900"])}</span>' if plus else ""
    alert = '<span class="sb-dot" role="img" aria-label="Needs attention"></span>' if dot else ""
    return f'<span class="sb-ring">{icon(name)}{badge}{alert}</span>'


def row(icon_name: str, title: str, subtitle: str | None = None, *, value: str | None = None,
        value_sub: str | None = None, positive: bool = False, chevron: bool = False, dot: bool = False,
        explanation: dict[str, str] | None = None) -> str:
    """Settings row / transaction row: icon ring, title + muted subtitle, optional amount or chevron.

    explanation: {"ur_label", "en", "ur"} adds a per-line "What is this?" toggle in English and Urdu.
    """
    sub = f'<div class="sb-row-sub">{escape(subtitle)}</div>' if subtitle else ""
    if explanation:
        sub += (f'<details class="sb-why"><summary>What is this? <span lang="ur" dir="rtl">یہ کیا ہے؟</span>'
                f'</summary><p>{escape(explanation["en"])}</p><p class="sb-ur" lang="ur" dir="rtl">'
                f'<strong>{escape(explanation["ur_label"])}:</strong> {escape(explanation["ur"])}</p></details>')
    right = ""
    if value is not None:
        cls = "sb-amt sb-pos" if positive else "sb-amt"
        vs = f'<div class="sb-row-sub">{escape(value_sub)}</div>' if value_sub else ""
        right = f'<div class="sb-row-right"><div class="{cls}">{escape(value)}</div>{vs}</div>'
    elif chevron:
        right = f'<div class="sb-chev">{icon("chevron", 18)}</div>'
    return (f'<div class="sb-row" role="listitem">{ring(icon_name, dot=dot)}<div class="sb-row-main">'
            f'<div class="sb-row-title">{escape(title)}</div>{sub}</div>{right}</div>')


def rows(items: list[str]) -> str:
    return f'<div class="sb-rows" role="list">{"".join(items)}</div>'


def section_label(text: str, aside: str | None = None) -> str:
    """Muted section label with optional right-hand text (the 'Transactions ... See all' pattern)."""
    right = f'<span class="sb-sechead-aside">{escape(aside)}</span>' if aside else ""
    return (f'<div class="sb-sechead"><span role="heading" aria-level="3">{escape(text)}</span>{right}</div>')


def tag(text: str, icon_name: str | None = None) -> str:
    ic = icon(icon_name, 16) if icon_name else ""
    return f'<span class="sb-tag">{ic}{escape(text)}</span>'


def hero() -> str:
    return ('<div class="sb-hero">'
            f'<div class="sb-hero-mark">{icon("bolt", 40, TOKENS["forest_900"])}</div>'
            '<div class="sb-hero-name">SadaBill</div>'
            '<div class="sb-hero-sub">Your electricity bill, explained</div>'
            f'<div>{tag("K-Electric · LESCO · IESCO", "bolt")}</div>'
            '</div>')


def balance(label: str, amount: str, chips: list[str] | None = None) -> str:
    """Balance header: muted label, big tabular amount, then a row of tag chips."""
    chip_html = f'<div class="sb-chiprow">{"".join(chips)}</div>' if chips else ""
    return (f'<section class="sb-balance" aria-label="{escape(label)}: {escape(amount)}">'
            f'<div class="sb-balance-label">{escape(label)}</div>'
            f'<div class="sb-balance-amount" role="heading" aria-level="2">{escape(amount)}</div>{chip_html}</section>')


def summary_card(title: str, summary: str, grid: list[tuple[str, str, str]]) -> str:
    """Surface card with title, muted summary and a 2-column mini grid of (icon, label, value)."""
    cells = "".join(
        f'<div class="sb-grid-cell" role="listitem">{icon(ic, 22)}<div><div class="sb-grid-label">{escape(lbl)}</div>'
        f'<div class="sb-grid-value">{escape(val)}</div></div></div>' for ic, lbl, val in grid)
    return (f'<section class="sb-card" aria-label="{escape(title)}"><div class="sb-card-title" role="heading" '
            f'aria-level="3">{escape(title)}</div><div class="sb-card-sub">{escape(summary)}</div>'
            f'<div class="sb-grid" role="list">{cells}</div></section>')


def date_widgets(cards: list[dict]) -> str:
    """Dashboard row of key-date widgets. Each card: icon, label, date (display text), note, tone.

    tone: "due" (lime highlight), "warn" (amber), or "" (neutral surface).
    """
    items = []
    for c in cards:
        tone = f" sb-date-{c['tone']}" if c.get("tone") else ""
        note = f'<div class="sb-date-note">{escape(c["note"])}</div>' if c.get("note") else ""
        items.append(
            f'<div class="sb-date{tone}" role="listitem" aria-label="{escape(c["label"])}: {escape(c["date"])}'
            f'{". " + escape(c["note"]) if c.get("note") else ""}">'
            f'<div class="sb-date-top">{icon(c["icon"], 20)}<span>{escape(c["label"])}</span></div>'
            f'<div class="sb-date-value">{escape(c["date"])}</div>{note}</div>')
    return (f'<section class="sb-dates" aria-label="Key dates"><div class="sb-sechead"><span role="heading" '
            f'aria-level="3">Key dates</span></div><div class="sb-dates-grid" role="list">{"".join(items)}</div>'
            '</section>')


def hero_compact() -> str:
    """One-line header: mark, name and tagline. Leaves the first screen for the upload."""
    return ('<header class="sb-top">'
            f'<span class="sb-top-mark">{icon("bolt", 22, TOKENS["forest_900"])}</span>'
            '<span class="sb-top-name">SadaBill</span>'
            '<span class="sb-top-sub">Your electricity bill, explained</span></header>')


def amount_card(w: dict) -> str:
    """Widget 1: amount due, due date with countdown, late price, carry-over, and the maths-check chip."""
    tone = {"soon": " sb-w1-soon", "past": " sb-w1-past"}.get(w["tone"], "")
    due = (f'<div class="sb-w1-due">{icon("clock", 18)}<span>Pay by <strong>{escape(w["due"])}</strong>'
           f'{" · " + escape(w["countdown"]) if w["countdown"] else ""}</span></div>') if w["due"] else ""
    lines = "".join(f'<div class="sb-w1-line">{escape(x)}</div>' for x in (w["late"], w["carry"]) if x)
    chip = ""
    if w["trust"]:
        cls = "sb-w1-chip" + ("" if w["trust"]["ok"] else " sb-w1-chip-warn")
        chip = (f'<span class="{cls}">{icon("check" if w["trust"]["ok"] else "alert", 16)}'
                f'{escape(w["trust"]["text"])}</span>')
    ctx = f'<span class="sb-w1-ctx">{escape(w["context"])}</span>' if w["context"] else ""
    return (f'<section class="sb-w1{tone}" aria-label="Amount due: {escape(w["amount"])}">'
            f'<div class="sb-w1-head"><span class="sb-w1-label">Amount due</span>{ctx}</div>'
            f'<div class="sb-w1-amount" role="heading" aria-level="2">{escape(w["amount"])}</div>'
            f'{due}{lines}<div class="sb-w1-foot">{chip}</div></section>')


def split_card(w: dict) -> str:
    """Widget 2: where the money goes. One stacked bar and a three-row legend; credits on their own line."""
    if not w["segments"]:
        return ""
    bar = "".join(f'<span class="sb-seg sb-seg-{s["kind"]}" style="width:{s["pct"]}%"></span>'
                  for s in w["segments"])
    legend = "".join(
        f'<div class="sb-leg" role="listitem"><span class="sb-key sb-seg-{s["kind"]}"></span>'
        f'<span class="sb-leg-name">{escape(s["label"])}</span><span class="sb-leg-amt">{escape(s["amount"])}</span>'
        f'<span class="sb-leg-pct">{s["pct"]}%</span></div>' for s in w["segments"])
    credit = (f'<div class="sb-leg sb-leg-credit" role="listitem"><span class="sb-key sb-key-credit"></span>'
              f'<span class="sb-leg-name">Credits and adjustments</span><span class="sb-leg-amt">'
              f'-{escape(w["credit"])}</span><span class="sb-leg-pct"></span></div>') if w["credit"] else ""
    return (f'<section class="sb-wcard" aria-label="Where your money goes">'
            f'<div class="sb-wcard-head"><span role="heading" aria-level="3">Where your money goes</span>'
            f'<span class="sb-wcard-aside">{escape(w["total"])}</span></div>'
            f'<div class="sb-bar" aria-hidden="true">{bar}</div><div role="list">{legend}{credit}</div></section>')


def usage_card(w: dict) -> str:
    """Widget 3: units against your own normal, a mini 12-month chart, and average cost per unit."""
    arrow = {"up": "arrow_up", "down": "arrow_down"}.get(w["direction"] or "", "")
    cmp_cls = {"up": " sb-cmp-up", "down": " sb-cmp-down"}.get(w["direction"] or "", "")
    compare = (f'<span class="sb-cmp{cmp_cls}">{icon(arrow, 16) if arrow else ""}{escape(w["compare"])}</span>'
               if w["compare"] else "")
    chart = ""
    if w["bars"]:
        bars = "".join(f'<div class="sb-mb{" sb-mb-now" if b["current"] else ""}" aria-hidden="true">'
                       f'<span style="height:calc(78px * {b["pct"]} / 100)"></span><em>{escape(b["label"])}</em></div>'
                       for b in w["bars"])
        chart = (f'<div class="sb-mini" role="img" aria-label="{escape(chart_label(w["bars"]))}">'
                 f'<i class="sb-avg" style="bottom:calc(78px * {w["avg_pct"]} / 100 + 18px)">'
                 f'</i>{bars}</div>')
    per = f'<div class="sb-w3-per">{escape(w["per_unit"])}</div>' if w["per_unit"] else ""
    return (f'<section class="sb-wcard" aria-label="Your usage: {escape(w["units"])} units">'
            f'<div class="sb-wcard-head"><span role="heading" aria-level="3">Your usage</span></div>'
            f'<div class="sb-w3-units">{escape(w["units"])} <small>units</small></div>{compare}{chart}{per}'
            '</section>')


def table(caption: str, headers: list[str], body: list[tuple[str, list[str]]]) -> str:
    """Accessible HTML table. body: (row class, cells); first cell is the row header.

    Row classes: "" normal, "sb-tr-group" group heading row, "sb-tr-sub" indented line, "sb-tr-total" bold.
    Cells are escaped here; a cell starting with "+" or "-" in the last column is coloured by direction.
    """
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    rows_html = []
    for cls, cells in body:
        if cls == "sb-tr-group":
            rows_html.append(f'<tr class="{cls}"><th scope="rowgroup" colspan="{len(headers)}">'
                             f'{escape(cells[0])}</th></tr>')
            continue
        tds = []
        for i, c in enumerate(cells[1:], start=1):
            tone = ""
            if i >= len(headers) - 2 and c[:1] in "+-" and c not in ("-", "+"):
                tone = ' class="sb-up"' if c.startswith("+") else ' class="sb-down"'
            tds.append(f"<td{tone}>{escape(c)}</td>")
        rows_html.append(f'<tr class="{cls}"><th scope="row">{escape(cells[0])}</th>{"".join(tds)}</tr>')
    return (f'<div class="sb-table-wrap" role="region" aria-label="{escape(caption)}" tabindex="0">'
            f'<table class="sb-table"><caption class="sb-sr-only">{escape(caption)}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>')


def action_card(icon_name: str, title: str, subtitle: str) -> str:
    """Dashed action card (empty state / start something)."""
    return (f'<div class="sb-dash">{ring(icon_name, plus=True)}<div class="sb-row-main">'
            f'<div class="sb-row-title">{escape(title)}</div><div class="sb-row-sub">{escape(subtitle)}</div>'
            f'</div><div class="sb-chev">{icon("chevron", 18)}</div></div>')


def css() -> str:
    """Global CSS. Blank lines are removed so Streamlit's markdown keeps it as one HTML block."""
    t = TOKENS
    block = f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@800;900&family=Noto+Nastaliq+Urdu:wght@400;600&display=swap" rel="stylesheet">
<style>
  html, body, [class*="css"] {{ font-family: {t['font_family']}; }}
  .block-container {{ max-width: 1120px; padding-top: 2rem; }}
  [data-testid="stAppViewContainer"] {{ font-variant-numeric: tabular-nums; }}
  h2, h3, h4 {{ letter-spacing: -0.01em; color: {t['ink_900']}; }}

  /* ---- buttons: pills ---- */
  .stButton button, .stDownloadButton button, .stFormSubmitButton button {{
    border-radius: {t['radius_pill']}; min-height: 48px; padding: 0 24px; font-weight: 600; font-size: 17px;
    border: none; transition: background .15s ease, transform .05s ease; }}
  .stButton button p, .stDownloadButton button p {{ font-size: 17px; font-weight: 600; }}
  .stButton button:active, .stDownloadButton button:active {{ transform: scale(0.98); }}
  button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {{
    background: {t['lime_500']}; color: {t['forest_900']}; }}
  button[data-testid="stBaseButton-primary"]:hover, button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
    background: {t['lime_600']}; color: {t['forest_900']}; }}
  button[data-testid="stBaseButton-primary"] p, button[data-testid="stBaseButton-primaryFormSubmit"] p {{
    color: {t['forest_900']}; font-weight: 600; }}
  button[data-testid="stBaseButton-secondary"] {{ background: {t['lime_100']}; color: {t['forest_900']}; }}
  button[data-testid="stBaseButton-secondary"]:hover {{ background: {t['lime_150']}; color: {t['forest_900']};
    border: none; }}
  button[data-testid="stBaseButton-secondary"] p {{ color: {t['forest_900']}; font-weight: 600; font-size: 15px; }}
  button:disabled {{ background: {t['chip']} !important; color: {t['ink_400']} !important; }}
  .stDownloadButton button {{ background: {t['chip']}; color: {t['ink_600']}; min-height: 40px; }}
  .stDownloadButton button:hover {{ background: {t['pressed']}; color: {t['ink_900']}; }}

  /* ---- tabs: segmented pill (floating tab bar) ---- */
  .stTabs [role="tablist"] {{ gap: 4px; background: {t['white']}; padding: 6px; border: 1px solid {t['line']};
    border-radius: {t['radius_pill']}; box-shadow: {t['shadow_float']}; width: fit-content; margin-bottom: 16px; }}
  .stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before,
  .stTabs [role="tablist"] > :not([role="tab"]), .stTabs .react-aria-SelectionIndicator {{ display: none; }}
  .stTabs [role="tab"] {{ border-radius: {t['radius_pill']}; padding: 10px 22px; height: auto; border: none;
    background: transparent; box-shadow: none; }}
  .stTabs [role="tab"] p {{ font-weight: 600; font-size: 15px; color: {t['ink_600']}; }}
  .stTabs [role="tab"][aria-selected="true"] {{ background: {t['pressed']}; }}
  .stTabs [role="tab"][aria-selected="true"] p {{ color: {t['ink_900']}; }}
  .stTabs [role="tab"]:hover {{ background: {t['chip']}; }}
  /* ---- inputs ---- */
  [data-testid="stFileUploaderDropzone"] {{ background: {t['canvas']}; border: 1.5px dashed {t['ring']};
    border-radius: {t['radius_action']}; padding: 20px; }}
  [data-testid="stFileUploaderDropzone"] button {{ border-radius: {t['radius_pill']}; background: {t['lime_100']};
    color: {t['forest_900']}; border: none; font-weight: 600; }}
  [data-baseweb="input"], [data-baseweb="select"] > div {{ border-radius: {t['radius_input']}; }}
  [data-testid="stProgress"] [role="progressbar"] > div > div > div {{ background: {t['lime_500']}; }}

  /* ---- alerts, expanders, tables ---- */
  [data-testid="stAlert"], [data-testid="stAlertContainer"] {{ border-radius: {t['radius_input']}; }}
  [data-testid="stExpander"] details {{ border-radius: {t['radius_input']}; border-color: {t['line']}; }}
  [data-testid="stDataFrame"] {{ border-radius: {t['radius_input']}; overflow: hidden; }}
  [data-testid="stImage"] img {{ border-radius: {t['radius_input']}; }}

  /* ---- sidebar ---- */
  [data-testid="stSidebar"] .sb-row {{ min-height: 60px; }}

  /* ---- components ---- */
  .sb-hero {{ display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px;
    padding: 8px 0 24px; }}
  .sb-hero-mark {{ width: 80px; height: 80px; border-radius: 50%; background: {t['lime_500']};
    display: flex; align-items: center; justify-content: center; margin-bottom: 4px; }}
  .sb-hero-name {{ font-family: {t['font_display']}; font-weight: 900; text-transform: uppercase;
    font-size: 44px; line-height: 1; letter-spacing: -0.02em; color: {t['ink_900']}; }}
  .sb-hero-sub {{ color: {t['forest_900']}; font-weight: 600; font-size: 17px; margin-bottom: 4px; }}

  .sb-tag {{ display: inline-flex; align-items: center; gap: 6px; background: {t['chip']}; color: {t['ink_600']};
    border-radius: {t['radius_pill']}; padding: 6px 14px; font-size: 15px; font-weight: 600; white-space: nowrap; }}
  .sb-tag.sb-ok {{ background: {t['lime_100']}; color: {t['forest_900']}; }}
  .sb-tag.sb-warn {{ background: {t['warning_100']}; color: {t['warning_700']}; }}
  .sb-chiprow {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}

  .sb-ring {{ position: relative; flex: none; width: 48px; height: 48px; border-radius: 50%;
    background: {t['white']}; border: 1px solid {t['ring']}; display: flex; align-items: center;
    justify-content: center; color: {t['ink_900']}; }}
  .sb-badge {{ position: absolute; right: -3px; bottom: -3px; width: 18px; height: 18px; border-radius: 50%;
    background: {t['lime_500']}; display: flex; align-items: center; justify-content: center; }}
  .sb-dot {{ position: absolute; right: -2px; top: -2px; width: 12px; height: 12px; border-radius: 50%;
    background: {t['danger_500']}; border: 2px solid {t['white']}; }}

  .sb-rows {{ display: flex; flex-direction: column; }}
  .sb-row {{ display: flex; align-items: center; gap: 16px; min-height: 72px; padding: 6px 0; }}
  .sb-row-main {{ flex: 1; min-width: 0; }}
  .sb-row-title {{ font-weight: 600; font-size: 17px; line-height: 24px; color: {t['ink_900']}; }}
  .sb-row-sub {{ font-size: 15px; line-height: 20px; color: {t['ink_600']}; }}
  .sb-row-right {{ text-align: right; }}
  .sb-amt {{ font-weight: 600; font-size: 17px; line-height: 24px; color: {t['ink_900']}; white-space: nowrap; }}
  .sb-amt.sb-pos {{ color: {t['forest_700']}; }}
  .sb-chev {{ color: {t['ink_600']}; display: flex; }}

  .sb-sechead {{ display: flex; justify-content: space-between; align-items: baseline; margin: 24px 0 4px;
    font-size: 15px; color: {t['ink_600']}; }}
  .sb-sechead-aside {{ color: {t['forest_900']}; font-weight: 600; }}

  .sb-balance {{ padding: 4px 0 8px; }}
  .sb-balance-label {{ font-size: 15px; color: {t['ink_600']}; }}
  .sb-balance-amount {{ font-size: 36px; line-height: 42px; font-weight: 700; letter-spacing: -0.015em;
    color: {t['ink_900']}; }}

  .sb-card {{ background: {t['surface']}; border-radius: {t['radius_card']}; padding: 24px; margin: 8px 0 16px; }}
  .sb-card-title {{ font-size: 22px; font-weight: 600; letter-spacing: -0.01em; color: {t['ink_900']}; }}
  .sb-card-sub {{ font-size: 16px; color: {t['ink_600']}; margin-top: 2px; }}
  .sb-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px 24px; margin-top: 20px; }}
  .sb-grid-cell {{ display: flex; align-items: center; gap: 12px; color: {t['ink_900']}; }}
  .sb-grid-label {{ font-size: 14px; color: {t['ink_600']}; }}
  .sb-grid-value {{ font-size: 17px; font-weight: 600; }}

  .sb-dash {{ display: flex; align-items: center; gap: 16px; background: {t['canvas']};
    border: 1.5px dashed {t['ring']}; border-radius: {t['radius_action']}; padding: 20px 24px; margin: 8px 0; }}

  .sb-answer {{ background: {t['lime_100']}; color: {t['forest_900']}; border-radius: {t['radius_card']};
    padding: 20px 24px; font-size: 16px; line-height: 24px; margin: 8px 0 12px; white-space: pre-line; }}
  .sb-q {{ font-weight: 600; font-size: 17px; margin-top: 16px; }}
  .sb-muted {{ color: {t['ink_600']}; font-size: 14px; }}
  /* ---- per-line explanations (English + Urdu) ---- */
  .sb-row {{ align-items: flex-start; }}
  .sb-row > .sb-ring, .sb-row > .sb-row-right, .sb-row > .sb-chev {{ margin-top: 6px; }}
  .sb-row-main {{ padding-top: 8px; }}
  .sb-why {{ margin-top: 4px; }}
  .sb-why summary {{ cursor: pointer; font-size: 14px; font-weight: 600; color: {t['forest_900']};
    text-decoration: underline; text-underline-offset: 3px; width: fit-content; min-height: 24px; }}
  .sb-why summary span {{ font-family: 'Noto Nastaliq Urdu', serif; font-weight: 400; margin-left: 6px; }}
  .sb-why p {{ margin: 6px 0 0; font-size: 15px; line-height: 22px; color: {t['ink_600']}; }}
  .sb-why .sb-ur {{ font-family: 'Noto Nastaliq Urdu', serif; font-size: 16px; line-height: 2.1; color: {t['ink_900']};
    text-align: right; }}
  /* ---- comparison table ---- */
  .sb-table-wrap {{ overflow-x: auto; border-radius: {t['radius_action']}; background: {t['surface']};
    padding: 8px 16px; margin: 8px 0 16px; }}
  .sb-table {{ width: 100%; border-collapse: collapse; font-size: 15px; }}
  .sb-table th, .sb-table td {{ padding: 10px 8px; text-align: right; border-bottom: 1px solid {t['line']};
    white-space: nowrap; color: {t['ink_900']}; font-weight: 400; }}
  .sb-table thead th {{ color: {t['ink_600']}; font-size: 14px; font-weight: 600; }}
  .sb-table th[scope="row"], .sb-table thead th:first-child {{ text-align: left; white-space: normal; }}
  .sb-table th[scope="row"] {{ font-weight: 600; }}
  .sb-table tr:last-child th, .sb-table tr:last-child td {{ border-bottom: none; }}
  .sb-table .sb-tr-group th {{ text-align: left; color: {t['ink_600']}; font-size: 14px; font-weight: 600;
    padding-top: 18px; }}
  .sb-table .sb-tr-sub th[scope="row"] {{ padding-left: 24px; font-weight: 400; }}
  .sb-table .sb-tr-total th, .sb-table .sb-tr-total td {{ font-weight: 700; }}
  .sb-table td.sb-up {{ color: {t['danger_700']}; }}
  .sb-table td.sb-down {{ color: {t['forest_700']}; }}
  /* ---- key date widgets ---- */
  .sb-dates-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 8px 0 16px; }}
  .sb-date {{ background: {t['surface']}; border-radius: {t['radius_action']}; padding: 16px 18px; min-height: 112px;
    display: flex; flex-direction: column; gap: 6px; border: 1px solid transparent; }}
  .sb-date-top {{ display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600;
    color: {t['ink_600']}; }}
  .sb-date-value {{ font-size: 24px; line-height: 30px; font-weight: 700; letter-spacing: -0.01em;
    color: {t['ink_900']}; }}
  .sb-date-note {{ font-size: 14px; line-height: 20px; color: {t['ink_600']}; }}
  .sb-date-due {{ background: {t['lime_100']}; border-color: {t['lime_500']}; }}
  .sb-date-due .sb-date-top, .sb-date-due .sb-date-note {{ color: {t['forest_900']}; }}
  .sb-date-due .sb-date-value {{ color: {t['forest_900']}; font-size: 28px; }}
  .sb-date-warn {{ background: {t['warning_100']}; }}
  .sb-date-warn .sb-date-top, .sb-date-warn .sb-date-note {{ color: {t['warning_700']}; }}
  /* ---- accessibility ---- */
  .sb-json {{ background: {t['surface']}; color: {t['ink_900']}; border-radius: 12px; padding: 14px 16px; font-size: 14px;
    line-height: 20px; max-height: 360px; overflow: auto; white-space: pre; }}
  .sb-sr-only {{ position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
    clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }}
  button:focus-visible, [role="tab"]:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible,
  [data-baseweb="select"]:focus-within, [data-testid="stFileUploaderDropzone"]:focus-within,
  summary:focus-visible, [data-testid="stCheckbox"] label:focus-within {{
    outline: 3px solid {t['forest_900']} !important; outline-offset: 2px; box-shadow: 0 0 0 5px {t['lime_500']}; }}
  [data-baseweb="input"], [data-baseweb="select"] > div {{ border-color: {t['border_strong']} !important; }}
  [data-testid="stFileUploaderDropzone"] {{ border-color: {t['border_strong']}; }}
  a {{ text-underline-offset: 3px; }}

  /* ---- simplified results: four widgets ---- */
  .sb-top {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 0 0 12px; }}
  .sb-top-mark {{ width: 36px; height: 36px; border-radius: 50%; background: {t['lime_500']}; display: inline-flex;
    align-items: center; justify-content: center; }}
  .sb-top-name {{ font-family: {t['font_display']}; font-weight: 900; font-size: 22px; text-transform: uppercase; }}
  .sb-top-sub {{ color: {t['ink_600']}; font-size: 15px; }}
  .sb-w1 {{ background: {t['forest_900']}; color: {t['white']}; border-radius: {t['radius_card']}; padding: 22px;
    margin: 8px 0 12px; }}
  .sb-w1-head {{ display: flex; justify-content: space-between; gap: 8px; font-size: 15px; color: #D9EFC6; }}
  .sb-w1-amount {{ font-size: 40px; line-height: 48px; font-weight: 700; letter-spacing: -0.02em; margin: 4px 0 10px;
    color: {t['white']}; }}
  .sb-w1-due {{ display: inline-flex; align-items: center; gap: 8px; background: {t['lime_500']}; color: {t['forest_900']};
    border-radius: {t['radius_pill']}; padding: 8px 14px; font-size: 15px; }}
  .sb-w1-soon .sb-w1-due {{ background: {t['warning_100']}; color: {t['warning_700']}; }}
  .sb-w1-past .sb-w1-due {{ background: {t['chip']}; color: {t['ink_600']}; }}
  .sb-w1-line {{ font-size: 15px; line-height: 22px; color: #E6F5D8; margin-top: 10px; }}
  .sb-w1-foot {{ margin-top: 12px; }}
  .sb-w1-chip {{ display: inline-flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 600;
    background: rgba(255,255,255,0.12); color: {t['white']}; border-radius: {t['radius_pill']}; padding: 6px 12px; }}
  .sb-w1-chip-warn {{ background: {t['warning_100']}; color: {t['warning_700']}; }}
  .sb-wcard {{ background: {t['surface']}; border-radius: {t['radius_card']}; padding: 20px; margin: 0 0 12px; }}
  .sb-wcard-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px;
    font-size: 17px; font-weight: 600; color: {t['ink_900']}; margin-bottom: 12px; }}
  .sb-wcard-aside {{ font-size: 14px; font-weight: 500; color: {t['ink_600']}; }}
  .sb-bar {{ display: flex; height: 14px; border-radius: {t['radius_pill']}; overflow: hidden; gap: 2px;
    margin-bottom: 12px; }}
  .sb-seg {{ display: block; height: 100%; }}
  .sb-seg-energy {{ background: {t['forest_900']}; }}
  .sb-seg-other {{ background: {t['lime_700']}; }}
  .sb-seg-tax {{ background: {t['lime_500']}; }}
  .sb-leg {{ display: grid; grid-template-columns: 14px 1fr auto 44px; align-items: center; gap: 10px;
    padding: 6px 0; font-size: 16px; }}
  .sb-key {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; }}
  .sb-key-credit {{ border: 2px solid {t['forest_700']}; background: {t['white']}; }}
  .sb-leg-amt {{ font-weight: 600; text-align: right; }}
  .sb-leg-pct {{ color: {t['ink_600']}; text-align: right; font-size: 14px; }}
  .sb-leg-credit .sb-leg-amt {{ color: {t['forest_700']}; }}
  .sb-w3-units {{ font-size: 32px; font-weight: 700; letter-spacing: -0.015em; }}
  .sb-w3-units small {{ font-size: 16px; font-weight: 500; color: {t['ink_600']}; }}
  .sb-cmp {{ display: inline-flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 600;
    border-radius: {t['radius_pill']}; padding: 6px 12px; margin: 6px 0 4px; background: {t['chip']}; color: {t['ink_600']}; }}
  .sb-cmp-up {{ background: {t['danger_100']}; color: {t['danger_700']}; }}
  .sb-cmp-down {{ background: {t['lime_100']}; color: {t['forest_700']}; }}
  .sb-mini {{ position: relative; display: flex; align-items: flex-end; gap: 4px; height: 96px; margin: 12px 0 4px; }}
  .sb-mb {{ flex: 1; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; }}
  .sb-mb span {{ display: block; width: 100%; max-width: 22px; border-radius: 6px 6px 2px 2px; background: {t['lime_500']}; }}
  .sb-mb-now span {{ background: {t['forest_900']}; }}
  .sb-mb em {{ font-style: normal; font-size: 13px; color: {t['ink_600']}; height: 18px; line-height: 18px; }}
  .sb-avg {{ position: absolute; left: 0; right: 0; border-top: 1.5px dashed {t['ink_400']}; }}
  .sb-w3-per {{ font-size: 15px; color: {t['ink_600']}; margin-top: 6px; }}
  @media (min-width: 900px) {{ .sb-wgrid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }} }}
  @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ transition: none !important;
    animation: none !important; }} }}
  @media (forced-colors: active) {{ .sb-card, .sb-date, .sb-answer, .sb-tag, .sb-dash {{ border: 1px solid CanvasText; }}
    button {{ border: 1px solid ButtonText !important; }} }}
  /* ---- mobile first: phones up to 640px ---- */
  @media (max-width: 640px) {{
    .block-container {{ padding: 3.75rem 1rem 3rem; }}
    .sb-hero-mark {{ width: 64px; height: 64px; }}
    .sb-hero-name {{ font-size: 34px; }}
    .sb-balance-amount {{ font-size: 30px; line-height: 36px; }}
    .sb-dates-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }}
    .sb-date {{ padding: 14px; min-height: 104px; }}
    .sb-date-value {{ font-size: 20px; line-height: 26px; }}
    .sb-date-due {{ grid-column: 1 / -1; }}
    .sb-date-due .sb-date-value {{ font-size: 26px; }}
    .sb-grid {{ grid-template-columns: 1fr; gap: 12px; }}
    .sb-card {{ padding: 18px; border-radius: {t['radius_action']}; }}
    .sb-row {{ gap: 12px; min-height: 64px; }}
    .sb-row-title, .sb-amt {{ font-size: 16px; }}
    .sb-ring {{ width: 44px; height: 44px; }}
    .stTabs [role="tablist"] {{ width: 100%; }}
    .stTabs [role="tab"] {{ flex: 1; padding: 10px 12px; justify-content: center; }}
    .stTabs [role="tab"] p {{ font-size: 14px; }}
  }}
  @media (min-width: 641px) and (max-width: 960px) {{
    .sb-dates-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}
</style>
"""
    return "\n".join(line for line in block.splitlines() if line.strip())
