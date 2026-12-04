"""Design tokens for the Streamlit UI. Swap these for the SadaBill design system; nothing else changes."""

TOKENS = {
    "primary": "#0F766E",
    "primary_soft": "#CCFBF1",
    "surface": "#FFFFFF",
    "surface_alt": "#F1F5F4",
    "text": "#0F172A",
    "text_muted": "#475569",
    "success": "#15803D",
    "warning": "#B45309",
    "danger": "#B91C1C",
    "radius": "12px",
    "font_family": "'Inter', 'Segoe UI', system-ui, sans-serif",
}


def css() -> str:
    t = TOKENS
    return f"""
<style>
  html, body, [class*="css"] {{ font-family: {t['font_family']}; }}
  .sb-hero h1 {{ color: {t['primary']}; margin-bottom: 0; }}
  .sb-hero p {{ color: {t['text_muted']}; margin-top: 0.25rem; }}
  .sb-card {{ background: {t['surface_alt']}; border-radius: {t['radius']}; padding: 1rem 1.25rem; }}
  .sb-muted {{ color: {t['text_muted']}; font-size: 0.85rem; }}
  .sb-answer {{ background: {t['primary_soft']}; border-radius: {t['radius']}; padding: 1rem 1.25rem;
               color: {t['text']}; }}
  div[data-testid="stMetric"] {{ background: {t['surface_alt']}; border-radius: {t['radius']};
                                 padding: 0.75rem 1rem; }}
  div[data-testid="stMetricValue"] {{ font-size: 1.5rem; }}
</style>
"""
