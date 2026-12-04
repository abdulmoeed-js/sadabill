"""SadaBill design system v1 for the Streamlit UI: tokens, global CSS and small HTML components.

Token values mirror source/.streamlit/config.toml. Component names follow the design system doc
(icon ring, settings/transaction row, surface card, balance header, dashed action card, tag chip...).
Icons are simple line icons drawn in the Lucide style (24px grid, 1.75 stroke, round caps).
"""

from __future__ import annotations

from html import escape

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
    "ring": "#CECFCE",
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

CHART_BAR = TOKENS["lime_500"]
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
    alert = '<span class="sb-dot"></span>' if dot else ""
    return f'<span class="sb-ring">{icon(name)}{badge}{alert}</span>'


def row(icon_name: str, title: str, subtitle: str | None = None, *, value: str | None = None,
        value_sub: str | None = None, positive: bool = False, chevron: bool = False, dot: bool = False) -> str:
    """Settings row / transaction row: icon ring, title + muted subtitle, optional amount or chevron."""
    sub = f'<div class="sb-row-sub">{escape(subtitle)}</div>' if subtitle else ""
    right = ""
    if value is not None:
        cls = "sb-amt sb-pos" if positive else "sb-amt"
        vs = f'<div class="sb-row-sub">{escape(value_sub)}</div>' if value_sub else ""
        right = f'<div class="sb-row-right"><div class="{cls}">{escape(value)}</div>{vs}</div>'
    elif chevron:
        right = f'<div class="sb-chev">{icon("chevron", 18)}</div>'
    return (f'<div class="sb-row">{ring(icon_name, dot=dot)}<div class="sb-row-main">'
            f'<div class="sb-row-title">{escape(title)}</div>{sub}</div>{right}</div>')


def rows(items: list[str]) -> str:
    return f'<div class="sb-rows">{"".join(items)}</div>'


def section_label(text: str, aside: str | None = None) -> str:
    """Muted section label with optional right-hand text (the 'Transactions ... See all' pattern)."""
    right = f'<span class="sb-sechead-aside">{escape(aside)}</span>' if aside else ""
    return f'<div class="sb-sechead"><span>{escape(text)}</span>{right}</div>'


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
    return (f'<div class="sb-balance"><div class="sb-balance-label">{escape(label)}</div>'
            f'<div class="sb-balance-amount">{escape(amount)}</div>{chip_html}</div>')


def summary_card(title: str, summary: str, grid: list[tuple[str, str, str]]) -> str:
    """Surface card with title, muted summary and a 2-column mini grid of (icon, label, value)."""
    cells = "".join(
        f'<div class="sb-grid-cell">{icon(ic, 22)}<div><div class="sb-grid-label">{escape(lbl)}</div>'
        f'<div class="sb-grid-value">{escape(val)}</div></div></div>' for ic, lbl, val in grid)
    return (f'<div class="sb-card"><div class="sb-card-title">{escape(title)}</div>'
            f'<div class="sb-card-sub">{escape(summary)}</div><div class="sb-grid">{cells}</div></div>')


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
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@800;900&display=swap" rel="stylesheet">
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
  button[data-testid="stBaseButton-primary"] {{ background: {t['lime_500']}; color: {t['forest_900']}; }}
  button[data-testid="stBaseButton-primary"]:hover {{ background: {t['lime_600']}; color: {t['forest_900']}; }}
  button[data-testid="stBaseButton-primary"] p {{ color: {t['forest_900']}; font-weight: 600; }}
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
  .sb-muted {{ color: {t['ink_600']}; font-size: 13px; }}
</style>
"""
    return "\n".join(line for line in block.splitlines() if line.strip())
