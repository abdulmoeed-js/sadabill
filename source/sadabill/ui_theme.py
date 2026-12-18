"""SadaBill design system v1 for the Streamlit UI: tokens, global CSS and small HTML components.

Token values mirror source/.streamlit/config.toml. Component names follow the design system doc
(icon ring, settings/transaction row, surface card, balance header, dashed action card, tag chip...).
Icons are simple line icons drawn in the Lucide style (24px grid, 1.75 stroke, round caps).
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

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
    "zoom": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/><path d="M11 8v6"/><path d="M8 11h6"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/>',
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


def hero_compact(motto: str = "Explaining Utility Bills", compact: bool = False) -> str:
    """Centred brand block: a receipt mark, the SadaBill name, and the motto in smaller type below.

    The app shows it compact, so the upload starts higher on the page."""
    return (f'<header class="sb-top{" sb-top-compact" if compact else ""}">'
            f'<span class="sb-top-mark" aria-hidden="true">{icon("receipt", 44, TOKENS["forest_900"])}</span>'
            '<div class="sb-top-name" role="heading" aria-level="1">SadaBill</div>'
            f'<p class="sb-top-sub">{escape(motto)}</p></header>')


def footer_note() -> str:
    """One quiet line at the foot of every page: the two trust facts a visitor needs, without a sidebar."""
    return ('<p class="sb-footer">Independent: not affiliated with K-Electric, LESCO or IESCO. '
            'Your bill photo is read, never stored, and we skip names and account numbers.</p>')


def bill_photo(pil_image, alt: str, caption: str | None = None, max_width: int = 1200) -> str:
    """The bill photo as an inline image (data URI). st.image serves pictures from an in-memory media store
    on one server; on hosts with several instances (Vercel) the browser's request can land on another and
    the picture breaks. Inlining it travels with the page, so it always shows."""
    import base64
    import io

    img = pil_image.convert("RGB")
    if img.width > max_width:
        img = img.resize((max_width, round(img.height * max_width / img.width)))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80, optimize=True)
    src = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    cap = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    cells = '<span class="sb-zc"></span>' * (ZOOM_GRID * ZOOM_GRID)
    return photo_frame(f'<figure class="sb-photo"><div class="sb-zoom"><img src="{src}" alt="{escape(alt)}">'
                       f'<div class="sb-zgrid" aria-hidden="true">{cells}</div></div>{cap}</figure>')


def photo_frame(body: str = "", state: str = "ready") -> str:
    """The box the zoomable bill photo lives in. state: "empty" (before upload), "loading" or "ready"."""
    if state == "empty":
        body = (f'<div class="sb-pf-empty">{icon("image", 34, TOKENS["forest_700"])}'
                '<span>Your bill photo will appear here</span></div>')
    elif state == "loading":
        body = ('<div class="sb-pf-loading" role="status"><span class="sb-pf-spin" aria-hidden="true"></span>'
                '<span>Loading your bill photo…</span></div>')
    return (f'<section class="sb-pf sb-pf--{state}" aria-label="Bill photo">'
            f'<div class="sb-pf-head"><span class="sb-pf-chip">{icon("zoom", 18)}Tap or Zoom Bill</span></div>'
            f'{body}</section>')


ZOOM_GRID = 5  # the photo is split into 5 x 5 invisible hover cells; each zooms in around its own centre


def _zoom_css() -> str:
    """One rule per hover cell: zoom the photo around that cell's centre (pure CSS, no JavaScript)."""
    out = []
    for i in range(ZOOM_GRID * ZOOM_GRID):
        x = (i % ZOOM_GRID + 0.5) * 100 / ZOOM_GRID
        y = (i // ZOOM_GRID + 0.5) * 100 / ZOOM_GRID
        out.append(f".sb-zoom:has(.sb-zc:nth-child({i + 1}):hover) img {{ transform: scale(2.2); "
                   f"transform-origin: {x:g}% {y:g}%; }}")
    return "\n".join(out)


def _count_up(text: str) -> str:
    """The amount as plain text for everyone, plus a CSS count-up copy shown where the browser supports it.

    The count-up starts at the amount's leading power of ten (10,000 for 45,570) so the comma groups never
    show half-formed values, and it is hidden from screen readers, which read the plain text."""
    m = re.fullmatch(r"PKR ([\d,]+)(\.\d+)?", text or "")
    if not m:
        return escape(text)
    n = int(m.group(1).replace(",", ""))
    dec = m.group(2) or ""
    size = "m" if n >= 1_000_000 else ("k" if n >= 1000 else "s")
    start = 10 ** (len(str(n)) - 1) if n >= 1000 else 0
    return (f'<span class="sb-amt-txt">{escape(text)}</span>'
            f'<span class="sb-count sb-count-{size}" aria-hidden="true" style="--to:{n};--from:{start}">'
            f'PKR <span class="sb-count-n"></span>{escape(dec)}</span>')


def _checks(trust: dict) -> str:
    """The maths-check chip. Tapping it opens the list of checks in place (a native details element)."""
    cls = "sb-w1-chip" + ("" if trust["ok"] else " sb-w1-chip-warn")
    chip = f'{icon("check" if trust["ok"] else "alert", 16)}{escape(trust["text"])}'
    items = trust.get("items") or []
    if not items:
        return f'<span class="{cls}">{chip}</span>'
    lis = "".join(f'<li class="{"sb-ck-ok" if c["ok"] else "sb-ck-bad"}">'
                  f'{icon("check" if c["ok"] else "alert", 18)}<span>{escape(c["label"])}'
                  f'{"" if c["ok"] else " (check the paper bill)"}</span></li>' for c in items)
    passed = sum(c["ok"] for c in items)
    head = (f"All {len(items)} checks passed" if passed == len(items)
            else f"{passed} of {len(items)} checks passed")
    return (f'<details class="sb-checks"><summary class="{cls}">{chip}'
            f'<span class="sb-chev-s">{icon("chevron", 14)}</span></summary>'
            f'<div class="sb-checks-pop"><div class="sb-checks-head">{head}</div>'
            f'<p>Every number below was worked out in Python from the bill as printed.</p>'
            f'<ul>{lis}</ul></div></details>')


def reading_card(title: str = "Reading your bill", estimate: str = "about 20 to 60 seconds") -> str:
    """Shown while the bill is read: steps that tick off over time and a skeleton of the results.

    The step timings are typical, not live progress; the last step keeps spinning until the result lands."""
    steps = [("Reading the photo", 0, 4), ("Finding the amount and due date", 4, 12),
             ("Checking the maths", 12, 20), ("Getting your results ready", 20, None)]
    lis = []
    for label, on, off in steps:
        style = f"--on:{on}s;" + (f"--off:{off}s" if off is not None else "--off:9999s")
        lis.append(f'<li style="{style}"><span class="sb-st-ico"><i class="sb-st-spin"></i>'
                   f'<i class="sb-st-done">{icon("check", 14, TOKENS["forest_900"])}</i></span>'
                   f'<span>{escape(label)}</span></li>')
    sk = ('<div class="sb-sk sb-sk-hero"></div>'
          '<div class="sb-wcard"><div class="sb-sk" style="width:55%"></div><div class="sb-sk sb-sk-bar"></div>'
          '<div class="sb-sk" style="width:80%"></div><div class="sb-sk" style="width:65%"></div></div>')
    lines = "".join(f'<i style="--i:{i};width:{w}%"></i>' for i, w in enumerate((70, 45, 85, 60, 90, 40, 75)))
    scanner = (f'<div class="sb-scan" aria-hidden="true"><div class="sb-scan-paper">'
               f'<b class="sb-scan-amt"></b>{lines}</div><span class="sb-scan-beam"></span>'
               f'<span class="sb-scan-glow"></span></div>')
    dots = '<span class="sb-dots" aria-hidden="true"><i></i><i></i><i></i></span>'
    return (f'<section class="sb-reading" aria-label="{escape(title)}">'
            f'<div class="sb-wcard sb-rcard"><div class="sb-rcard-top">{scanner}<div class="sb-rcard-main">'
            f'<div class="sb-wcard-head"><span>{escape(title)}{dots}</span>'
            f'<span class="sb-wcard-aside">{escape(estimate)}</span></div>'
            f'<div class="sb-sr-only" role="status">{escape(title)}, {escape(estimate)}.</div>'
            f'<div class="sb-rprog" aria-hidden="true"><i></i></div>'
            f'<ol class="sb-steps" aria-hidden="true">{"".join(lis)}</ol></div></div></div>'
            f'<div class="sb-skel" aria-hidden="true">{sk}</div></section>')


def amount_card(w: dict, show_late: bool = True, facts: dict | None = None) -> str:
    """Widget 1: amount due, due date with countdown, late price, carry-over, and the maths-check chip.

    With facts (widgets.key_facts) the due date and the late amount become their own two tiles under the
    amount, so the three facts that decide action (amount, due date, amount after it) each get a widget."""
    from .urdu import LABEL_WITHIN
    tone = {"soon": " sb-w1-soon", "past": " sb-w1-past", "covered": " sb-w1-past"}.get(w["tone"], "")
    prefix = w.get("due_prefix", "Pay by")
    due_icon = "alert" if w["tone"] == "soon" else "clock"
    due = (f'<div class="sb-w1-due">{icon(due_icon, 18)}<span>{escape(prefix)} <strong>{escape(w["due"])}</strong>'
           f'{" · " + escape(w["countdown"]) if w["countdown"] else ""}</span></div>') if w["due"] else ""
    label = w.get("label", "Amount due")
    status = (f'<span class="sb-w1-chip sb-w1-status">{icon("check", 16)}{escape(w["status"])}</span>'
              if w.get("status") else "")
    late_line = None if facts else (w["late"] if show_late else None)
    lines = "".join(f'<div class="sb-w1-line">{escape(x)}</div>' for x in (late_line, w["carry"]) if x)
    chip = _checks(w["trust"]) if w["trust"] else ""
    ctx = f'<span class="sb-w1-ctx">{escape(w["context"])}</span>' if w["context"] else ""
    aria = f'{label}: {w["amount"]}' + (f'. {w["status"]}' if w.get("status") else "")
    deco = f'<span class="sb-w1-deco" aria-hidden="true">{icon("receipt", 180)}</span>'
    ur = (f'<span class="sb-w1-ur" lang="ur" dir="rtl">{escape(LABEL_WITHIN)}</span>'
          if facts and w["tone"] != "covered" else "")
    return (f'<section class="sb-w1{tone}" aria-label="{escape(aria)}">{deco}'
            f'<div class="sb-w1-head"><span class="sb-w1-label">{escape(label)}{ur}</span>{ctx}</div>'
            f'<div class="sb-w1-amount" role="heading" aria-level="2">{_count_up(w["amount"])}</div>'
            f'{status}{key_fact_tiles(facts) if facts else due}{lines}<div class="sb-w1-foot">{chip}</div></section>')


def key_fact_tiles(f: dict) -> str:
    """Two tiles inside the amount card: the due date, and what the bill becomes after it."""
    from .urdu import LABEL_AFTER, LABEL_DUE
    tone = {"soon": " sb-kf-soon", "past": " sb-kf-past", "covered": " sb-kf-past"}.get(f.get("tone") or "", "")
    due = (f'<div class="sb-kf-tile sb-kf-due{tone}" role="group" aria-label="Due date: {escape(f["due"] or "not shown")}">'
           f'<div class="sb-kf-k">{icon("calendar", 18)}<span>Due date</span></div>'
           f'<div class="sb-kf-ur" lang="ur" dir="rtl">{escape(LABEL_DUE)}</div>'
           f'<div class="sb-kf-v">{escape(f["due"] or "Not shown")}</div>'
           + (f'<div class="sb-kf-sub">{escape(f["countdown"])}</div>' if f.get("countdown") else "") + '</div>')
    bar = (f'<div class="sb-kf-bar" aria-hidden="true"><i style="flex:{f["pct"]}"></i>'
           f'<b style="flex:{100 - f["pct"]:.1f}"></b></div>') if f.get("pct") else ""
    after = (f'<div class="sb-kf-tile sb-kf-after" role="group" aria-label="After the due date: '
             f'{escape(f["after"] or "not shown")}">'
             f'<div class="sb-kf-k">{icon("alert", 18)}<span>After due date</span></div>'
             f'<div class="sb-kf-ur" lang="ur" dir="rtl">{escape(LABEL_AFTER)}</div>'
             f'<div class="sb-kf-v">{escape(f["after"] or "Not shown")}</div>'
             + (f'<div class="sb-kf-sub">{escape(f["extra"])}</div>' if f.get("extra") else "") + f'{bar}</div>')
    return f'<div class="sb-kf">{due}{after}</div>'


BRIDGE_FILL = {"energy": TOKENS["forest_900"], "other": TOKENS["lime_700"], "tax": TOKENS["warning_700"],
               "credit": TOKENS["lime_500"], "adjust": TOKENS["ink_400"]}


def _axis_label(text: str, cx: float, y: float, size: int, room: float, fill: str, weight: int) -> str:
    """An axis label under a bar. Wraps onto a second line when it would run into the next bar's label."""
    words, lines = text.split(), []
    if len(text) * size * 0.56 > room and len(words) > 1:
        cut = max(range(1, len(words)), key=lambda i: -abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        lines = [" ".join(words[:cut]), " ".join(words[cut:])]
    else:
        lines = [text]
    spans = "".join(f'<tspan x="{cx:.1f}" dy="{0 if i == 0 else size + 2}">{escape(t)}</tspan>' for i, t in enumerate(lines))
    return (f'<text x="{cx:.1f}" y="{y:.1f}" text-anchor="middle" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}">{spans}</text>')


def _bridge_svg(w: dict, width: int, height: int, font: int, cls: str) -> str:
    steps = w["steps"]
    n = len(steps) + 1
    pad, gap = 6, (16 if width > 400 else 8)
    bw = (width - 2 * pad - gap * (n - 1)) / n
    base = height - 44
    running, peak = 0.0, 0.0
    for s in steps:
        running += s["value"]
        peak = max(peak, running)
    peak = max(peak, w["total"], 1)
    sc = (base - 30) / peak
    y = lambda v: base - max(v, 0) * sc  # noqa: E731
    out, x, run = [], pad, 0.0
    for i, s in enumerate(steps):
        a, b = run, run + s["value"]
        top, bot = max(a, b), min(a, b)
        h = max(3.0, (top - bot) * sc)
        fill = BRIDGE_FILL.get(s["kind"], TOKENS["ink_400"])
        stroke = f' stroke="{TOKENS["forest_900"]}" stroke-width="1.5"' if s["kind"] == "credit" else ""
        origin = "top" if s["value"] < 0 else "bottom"
        out.append(f'<rect class="sb-bb" style="--i:{i};transform-origin:center {origin}" x="{x:.1f}" y="{y(top):.1f}" '
                   f'width="{bw:.1f}" height="{h:.1f}" rx="5" fill="{fill}"{stroke}/>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{y(top) - 7:.1f}" text-anchor="middle" font-size="{font}" '
                   f'font-weight="700" fill="{TOKENS["ink_900"]}">{escape(s["text"])}</text>')
        out.append(_axis_label(s["label"], x + bw / 2, base + font + 7, font - 1, bw, TOKENS["ink_600"], 400))
        run = b
        nx = x + bw + gap
        out.append(f'<line x1="{x + bw:.1f}" x2="{nx:.1f}" y1="{y(run):.1f}" y2="{y(run):.1f}" '
                   f'stroke="{TOKENS["border_strong"]}" stroke-dasharray="3 3"/>')
        x = nx
    out.append(f'<rect class="sb-bb" style="--i:{len(steps)}" x="{x:.1f}" y="{y(w["total"]):.1f}" width="{bw:.1f}" '
               f'height="{max(3.0, w["total"] * sc):.1f}" rx="5" fill="{TOKENS["lime_500"]}" '
               f'stroke="{TOKENS["forest_900"]}" stroke-width="2"/>')
    out.append(f'<text x="{x + bw / 2:.1f}" y="{y(w["total"]) - 7:.1f}" text-anchor="middle" font-size="{font + 1}" '
               f'font-weight="800" fill="{TOKENS["forest_900"]}">{escape(w["total_text"])}</text>')
    out.append(_axis_label("This month" if width < 400 else w["total_label"], x + bw / 2, base + font + 7, font - 1, bw,
                           TOKENS["ink_900"], 700))
    out.append(f'<line x1="0" x2="{width}" y1="{base}" y2="{base}" stroke="{TOKENS["ring"]}"/>')
    return (f'<svg class="{cls}" viewBox="0 0 {width} {height}" width="100%" aria-hidden="true" '
            f'focusable="false">{"".join(out)}</svg>')


def bridge_card(w: dict) -> str:
    """How the bill adds up: one bridge chart. Two drawings (wide and narrow) so labels stay readable."""
    if not w["steps"]:
        return ""
    words = ", ".join(f'{s["label"]} {s["text"]}' for s in w["steps"])
    alt = f'How your bill adds up: {words}, making {w["total_label"].lower()} PKR {w["total_text"]}.'
    return (f'<section class="sb-wcard sb-wc-split" aria-label="How your bill adds up">'
            f'<div class="sb-wcard-head"><span role="heading" aria-level="3">How your bill adds up</span>'
            f'<span class="sb-wcard-aside">PKR</span></div>'
            f'<div role="img" aria-label="{escape(alt)}">'
            f'{_bridge_svg(w, 560, 250, 13, "sb-br-wide")}{_bridge_svg(w, 340, 240, 11, "sb-br-narrow")}</div>'
            '</section>')


def gauge_card(usage_w: dict, g: dict | None) -> str:
    """Units this month and a speedometer against the home's own average (needle at 100% = your normal)."""
    import math
    cmp_cls = {"up": " sb-cmp-up", "down": " sb-cmp-down"}.get(usage_w.get("direction") or "", "")
    arrow = {"up": "arrow_up", "down": "arrow_down"}.get(usage_w.get("direction") or "", "")
    text = (g or {}).get("short") or usage_w.get("compare")
    pill = f'<span class="sb-cmp{cmp_cls}">{icon(arrow, 16) if arrow else ""}{escape(text)}</span>' if text else ""
    dial = ""
    if g:
        r, cx, cy = 100, 130, 122
        pt = lambda p: (cx + r * math.cos(math.pi * (1 - p / 200)), cy - r * math.sin(math.pi * (1 - p / 200)))  # noqa: E731
        (x1, y1), (xm, ym), (x2, y2) = pt(0), pt(100), pt(200)
        angle = g["pct"] / 200 * 180
        dial = (f'<div class="sb-gauge" role="img" aria-label="{escape(g["label"] or "Usage against your normal")}">'
                f'<svg viewBox="0 -4 260 158" width="100%" aria-hidden="true" focusable="false">'
                f'<path d="M{x1:.0f} {y1:.0f} A{r} {r} 0 0 1 {xm:.0f} {ym:.0f}" stroke="{TOKENS["lime_500"]}" '
                f'stroke-width="18" fill="none"/>'
                f'<path d="M{xm:.0f} {ym:.0f} A{r} {r} 0 0 1 {x2:.0f} {y2:.0f}" stroke="#F2C6C2" stroke-width="18" fill="none"/>'
                f'<line x1="{xm:.0f}" y1="{ym - 12:.0f}" x2="{xm:.0f}" y2="{ym + 11:.0f}" stroke="{TOKENS["ink_600"]}" stroke-width="2"/>'
                f'<text x="{xm:.0f}" y="{ym + 26:.0f}" text-anchor="middle" font-size="11" fill="{TOKENS["ink_600"]}">your normal</text>'
                f'<g class="sb-needle" style="--a:{angle:.1f}deg;transform-origin:{cx}px {cy}px">'
                f'<line x1="{cx}" y1="{cy}" x2="{cx - r + 14}" y2="{cy}" stroke="{TOKENS["ink_900"]}" stroke-width="4" '
                f'stroke-linecap="round"/></g><circle cx="{cx}" cy="{cy}" r="8" fill="{TOKENS["ink_900"]}"/>'
                f'<text x="22" y="150" font-size="11" fill="{TOKENS["ink_600"]}">Less</text>'
                f'<text x="238" y="150" text-anchor="end" font-size="11" fill="{TOKENS["ink_600"]}">More</text></svg></div>')
    return (f'<section class="sb-wcard sb-wc-gauge" aria-label="Your usage: {escape(usage_w["units"])} units">'
            f'<div class="sb-wcard-head"><span role="heading" aria-level="3">{escape(usage_w["units"])} units</span>'
            f'</div>{pill}{dial}</section>')


def late_card(w: dict | None) -> str:
    """One bar: what you pay on time, and the extra slice for paying late."""
    if not w:
        return ""
    return (f'<section class="sb-wcard sb-wc-late" aria-label="Late fee: {escape(w["extra"])} more after the due date">'
            f'<div class="sb-wcard-head"><span role="heading" aria-level="3">Late fee</span>'
            f'<span class="sb-cmp sb-cmp-warn">{icon("alert", 16)}+{escape(w["extra"])}</span></div>'
            f'<div class="sb-late" aria-hidden="true"><i style="flex:{w["pct"]}"></i><b style="flex:{100 - w["pct"]:.1f}"></b></div>'
            f'<div class="sb-late-lbl"><span>On time {escape(w["on_time"])}</span><span>Late {escape(w["late"])}</span></div>'
            '</section>')


def meter_rows(lines: list[dict], max_abs: float, kind: str = "charge") -> str:
    """Tap-to-explain rows: icon, name, amount and a bar sized by rupees. Tapping opens one line of text.

    lines: {"icon", "label", "amount" (number), "amount_text", "en", "ur", "say_html" (optional listen buttons)}. Both languages are in the page;
    lang_toggle() switches which one shows, in the browser, without a rerun (a rerun would fold the section)."""
    out = []
    for ln in lines:
        amt = ln["amount"] or 0
        credit = amt < 0
        width = max(2.0, 100 * abs(amt) / max_abs) if max_abs else 0
        text = (f'<p class="sb-mr-en" lang="en">{escape(ln["en"])}</p>'
                f'<p class="sb-mr-ur" lang="ur" dir="rtl">{escape(ln["ur"])}</p>')
        # Listen buttons (speech.html.say_button), already built and escaped by the caller.
        say = f'<div class="sb-mr-say">{ln["say_html"]}</div>' if ln.get("say_html") else ""
        out.append(f'<details class="sb-mr{" sb-mr-credit" if credit else ""}"><summary>'
                   f'{ring(ln["icon"])}<span class="sb-mr-name">{escape(ln["label"])}</span>'
                   f'<span class="sb-mr-amt">{escape(ln["amount_text"])}</span>'
                   f'<span class="sb-mr-track" aria-hidden="true"><i style="width:{width:.0f}%"></i></span>'
                   f'</summary>{text}{say}</details>')
    return f'<div class="sb-mrows sb-mrows-{kind}">{"".join(out)}</div>'


def lang_toggle() -> str:
    """English / Urdu switch for the tap-to-explain rows. A native <details> + CSS :has(), so no rerun."""
    return ('<details class="sb-lang" id="sb-lang-ur"><summary>'
            '<span class="sb-lang-k">Explanations in</span>'
            '<span class="sb-lang-pill sb-lang-en-pill">English</span>'
            '<span class="sb-lang-pill sb-lang-ur-pill" lang="ur">اردو</span>'
            '<span class="sb-sr">Switch explanation language</span></summary></details>')


def split_card(w: dict) -> str:
    """Widget 2: where the money goes. One stacked bar and a three-row legend; credits on their own line."""
    if not w["segments"]:
        return ""
    bar = "".join(f'<span class="sb-seg sb-seg-{s["kind"]}" style="width:{s["pct"]}%;--i:{i}"></span>'
                  for i, s in enumerate(w["segments"]))
    legend = "".join(
        f'<div class="sb-leg" role="listitem"><span class="sb-key sb-seg-{s["kind"]}"></span>'
        f'<span class="sb-leg-name">{escape(s["label"])}</span><span class="sb-leg-amt">{escape(s["amount"])}</span>'
        f'<span class="sb-leg-pct">{s["pct"]}%</span></div>' for s in w["segments"])
    credit = (f'<div class="sb-leg sb-leg-credit" role="listitem"><span class="sb-key sb-key-credit"></span>'
              f'<span class="sb-leg-name">Credits and adjustments</span><span class="sb-leg-amt">'
              f'-{escape(w["credit"])}</span><span class="sb-leg-pct"></span></div>') if w["credit"] else ""
    return (f'<section class="sb-wcard sb-wc-split" aria-label="Where your money goes">'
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
                       f'<span style="height:calc(78px * {b["pct"]} / 100);--i:{i}"></span>'
                       f'<em>{escape(b["label"])}</em></div>' for i, b in enumerate(w["bars"]))
        chart = (f'<div class="sb-mini" role="img" aria-label="{escape(chart_label(w["bars"]))}">'
                 f'<i class="sb-avg" style="bottom:calc(78px * {w["avg_pct"]} / 100 + 18px)">'
                 f'</i>{bars}</div>')
    per = f'<div class="sb-w3-per">{escape(w["per_unit"])}</div>' if w["per_unit"] else ""
    return (f'<section class="sb-wcard sb-wc-usage" aria-label="Your usage: {escape(w["units"])} units">'
            f'<div class="sb-wcard-head"><span role="heading" aria-level="3">Your usage</span></div>'
            f'<div class="sb-w3-units">{escape(w["units"])} <small>units</small></div>{compare}{chart}{per}'
            '</section>')


def compare_tiles(tiles: list[dict], old_label: str, new_label: str) -> str:
    """Compare view headline: three tiles (bill, units, cost per unit), each old -> new with the change."""
    items = []
    for t in tiles:
        cls = {"up": " sb-cmp-up", "down": " sb-cmp-down"}.get(t["direction"] or "", "")
        arrow = icon({"up": "arrow_up", "down": "arrow_down"}[t["direction"]], 16) if t["direction"] else ""
        items.append(
            f'<div class="sb-wcard sb-ct" role="listitem"><div class="sb-wcard-head"><span role="heading" '
            f'aria-level="3">{escape(t["title"])}</span></div><div class="sb-ct-new">{escape(t["new"])}</div>'
            f'<div class="sb-ct-old">{escape(old_label)}: {escape(t["old"])}</div>'
            f'<span class="sb-cmp{cls}">{arrow}{escape(t["change"])}</span></div>')
    return (f'<section class="sb-ctgrid" role="list" aria-label="Headline changes, {escape(old_label)} to '
            f'{escape(new_label)}">{"".join(items)}</section>')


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


_MOTION_CSS = (Path(__file__).with_name("motion.css")).read_text(encoding="utf-8")


def _motion_css(t: dict) -> str:
    """Motion and polish layer. Kept in motion.css (plain CSS, @token@ placeholders) for readability."""
    out = _MOTION_CSS.replace("@ZOOM@", _zoom_css())
    for k, v in t.items():
        out = out.replace(f"@{k}@", v)
    return out


def _af_css() -> str:
    from .answer_first import css as af_css  # imported here: answer_first imports this module
    return af_css()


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

  /* ---- touch targets: 44px minimum on everything tappable (WCAG 2.5.5, Apple HIG) ---- */
  .stTabs [role="tab"] {{ min-height: 48px; }}
  [data-testid="stExpander"] summary {{ min-height: 48px; display: flex; align-items: center; }}
  [data-testid="stTextInputRootElement"] {{ min-height: 48px; }}
  [data-testid="stTextInputField"] {{ min-height: 46px; }}
  .sb-why summary {{ min-height: 44px; display: flex; align-items: center; gap: 6px; cursor: pointer; }}
  [data-testid="stToolbar"] button, [data-testid="stFileChipDeleteBtn"] button,
  [data-testid="stFileChips"] button, [data-testid="stElementToolbar"] button,
  [data-testid="stSidebarCollapseButton"] button, [data-testid="stCode"] button {{ min-width: 44px; min-height: 44px; }}
  /* ---- simplified results: four widgets ---- */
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
  .sb-w1-status {{ background: {t['lime_500']}; color: {t['forest_900']}; margin: 0 8px 10px 0; }}
  .sb-photo {{ margin: 0 0 8px; }}
  .sb-footer {{ font-size: 13px; line-height: 20px; color: {t['ink_600']}; margin: 32px 0 8px; text-align: center; }}
  [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display: none; }}
  .sb-photo img {{ width: 100%; height: auto; border-radius: 12px; display: block; }}
  .sb-photo figcaption {{ text-align: center; font-size: 14px; color: {t['ink_600']}; margin-top: 6px; }}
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
  .sb-seg-tax {{ background: {t['warning_700']}; }}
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
  .sb-mb span {{ display: block; width: 100%; max-width: 22px; border-radius: 6px 6px 2px 2px; background: {t['lime_700']}; }}
  .sb-mb-now span {{ background: {t['forest_900']}; }}
  .sb-mb-now em {{ color: {t['ink_900']}; font-weight: 700; }}
  .sb-mb em {{ font-style: normal; font-size: 13px; color: {t['ink_600']}; height: 18px; line-height: 18px; }}
  .sb-avg {{ position: absolute; left: 0; right: 0; border-top: 1.5px dashed {t['ink_400']}; }}
  .sb-w3-per {{ font-size: 15px; color: {t['ink_600']}; margin-top: 6px; }}
  .sb-ctgrid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 12px 0; }}
  .sb-ct {{ margin: 0; }}
  .sb-ct-new {{ font-size: 24px; font-weight: 700; letter-spacing: -0.01em; white-space: nowrap; }}
  .sb-ct-old {{ font-size: 14px; color: {t['ink_600']}; margin: 2px 0 6px; }}
  @media (max-width: 640px) {{ .sb-ctgrid {{ grid-template-columns: 1fr; gap: 8px; }}
    .sb-ct {{ padding: 14px 16px; border-radius: {t['radius_action']}; }}
    .sb-ct .sb-wcard-head {{ margin-bottom: 2px; font-size: 15px; }}
    .sb-ct-new {{ font-size: 20px; }} .sb-ct .sb-cmp {{ margin: 0; }} }}
  @media (min-width: 900px) {{ .sb-wgrid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }} }}
{_motion_css(t)}
  @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ transition: none !important;
    animation: none !important; }}
    .sb-zoom img {{ transition: none !important; }} .sb-rprog {{ display: none; }} }}
  @media (forced-colors: active) {{ .sb-wcard, .sb-w1, .sb-answer, .sb-cmp, .sb-w1-chip, .sb-w1-due {{ border: 1px solid CanvasText; }}
    button {{ border: 1px solid ButtonText !important; }} }}
  /* ---- mobile first: phones up to 640px ---- */
  @media (max-width: 640px) {{
    .block-container {{ padding: 3.75rem 1rem 3rem; }}
    .sb-row {{ gap: 12px; min-height: 64px; }}
    .sb-row-title, .sb-amt {{ font-size: 16px; }}
    .sb-ring {{ width: 44px; height: 44px; }}
    .stTabs [role="tablist"] {{ width: 100%; }}
    .stTabs [role="tab"] {{ flex: 1; padding: 10px 12px; justify-content: center; }}
    .stTabs [role="tab"] p {{ font-size: 14px; }}
  }}
{_af_css()}
</style>
"""
    return "\n".join(line for line in block.splitlines() if line.strip())
