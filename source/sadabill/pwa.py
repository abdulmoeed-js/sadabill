"""Installable web app bits (pick 4, Dec 2026): manifest, icons, service worker, and the home page with links to them.

Streamlit's own index.html has no manifest, so index.py serves "/" itself: the same file with a few tags added
to <head>. Pure functions here, so they are testable without a server.
"""

from __future__ import annotations

from pathlib import Path

PWA_DIR = Path(__file__).parent / "pwa"
FILES = {"manifest.webmanifest": "application/manifest+json", "icon-192.png": "image/png",
         "icon-512.png": "image/png", "apple-touch-icon.png": "image/png"}

HEAD_TAGS = (
    '<link rel="manifest" href="/sb-pwa/manifest.webmanifest" />'
    '<meta name="theme-color" content="#1D3208" />'
    '<link rel="apple-touch-icon" href="/sb-pwa/apple-touch-icon.png" />'
    '<meta name="apple-mobile-web-app-title" content="SadaBill" />'
    '<meta name="mobile-web-app-capable" content="yes" />'
    '<meta name="description" content="Snap your electricity bill. See what to pay, by when, and why, '
    'in English and Urdu." />'
    "<script>if('serviceWorker' in navigator){window.addEventListener('load',function(){"
    "navigator.serviceWorker.register('/sw.js',{scope:'/'}).catch(function(){});});}</script>"
)


def inject(index_html: str) -> str:
    """Streamlit's index.html with the manifest, icons, service worker registration and usage counts in <head>."""
    from .analytics import HEAD_SCRIPT
    if "sb-pwa/manifest.webmanifest" in index_html:
        return index_html
    return index_html.replace("</head>", HEAD_TAGS + HEAD_SCRIPT + "</head>", 1)


def file_path(name: str) -> Path | None:
    """A PWA file by its served name, or None for anything not on the list (no path tricks)."""
    return PWA_DIR / name if name in FILES and (PWA_DIR / name).is_file() else None
