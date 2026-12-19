"""Usage counts (pick 1, Dec 2026) with Vercel Web Analytics, free on the Hobby plan.

Hobby has no custom events, only page views. So each step of the funnel is sent as a page view of a fixed,
made-up path under /e/ (for example /e/read/lesco). They show up in the Pages panel of Vercel Analytics.
Vercel's script is cookieless and keeps no personal identifiers. The paths are a fixed list, so no bill
data, name or number can ever end up in them.

Browser-side steps (Send to family tapped, app installed or opened from the home screen, a bill shared in)
are counted by HEAD_SCRIPT, which index.py adds to the page. App-side steps are queued in the Streamlit
session and sent at the end of each run by flush_html().
"""

from __future__ import annotations

import json
import re

PROVIDERS = {"KE": "ke", "LESCO": "lesco", "IESCO": "iesco"}
EVENTS = {
    "start", "read/ke", "read/lesco", "read/iesco", "read/other",
    "fail/not-a-bill", "fail/photo", "fail/error", "fail/limit",
    "ask", "compare", "share", "shared-in", "installed", "open-app",
}

# va() queue stub (Vercel's documented pattern), the script, and the browser-side steps.
HEAD_SCRIPT = (
    "<script>window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments)};"
    "window.sbEvent=function(n){window.va('pageview',{route:'/e/'+n,path:'/e/'+n})};"
    "(function(){var q=new URLSearchParams(location.search);"
    "if(q.get('shared')==='1')sbEvent('shared-in');"
    "if(matchMedia('(display-mode: standalone)').matches&&q.get('source')==='app')sbEvent('open-app');"
    "addEventListener('appinstalled',function(){sbEvent('installed')});"
    "document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('.st-key-sb_share a');"
    "if(a)sbEvent('share')},true);})();</script>"
    '<script defer src="/_vercel/insights/script.js"></script>'
)

_NAME = re.compile(r"^[a-z-]+(/[a-z-]+)?$")


def read_event(provider: str | None) -> str:
    return "read/" + PROVIDERS.get((provider or "").upper(), "other")


def queue(state, name: str) -> None:
    """Remember a step to send at the end of this run. Unknown names are dropped, never sent."""
    if name in EVENTS and _NAME.match(name):
        state.setdefault("sb_events", []).append(name)


def flush_html(state) -> str | None:
    """A tiny script that sends the queued steps through the page's own va(), then clears the queue."""
    names = [n for n in state.pop("sb_events", []) if n in EVENTS]
    if not names:
        return None
    return ("<script>(function(){var w=window.parent&&window.parent.sbEvent?window.parent:window;"
            f"if(!w.sbEvent)return;{json.dumps(names)}.forEach(function(n){{w.sbEvent(n)}});}})();</script>")
