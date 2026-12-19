"""ASGI entrypoint for hosting SadaBill on Vercel (Python runtime, Fluid compute, WebSockets).

Vercel finds `app` here and serves it. Locally you can run the same thing with:
    uvicorn index:app --port 8501
The Streamlit app itself is unchanged: source/app.py.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
sys.path.insert(0, str(SOURCE))

# Vercel's filesystem is read-only except /tmp, so caches and logs go there.
os.environ.setdefault("SADABILL_CACHE_DIR", "/tmp/sadabill/cache")
os.environ.setdefault("SADABILL_LOG_DIR", "/tmp/sadabill/trajectory")

os.environ.setdefault("SADABILL_UPLOAD_URL", "/sb-upload/index.html")
os.environ.setdefault("SADABILL_MIC_URL", "/sb-mic/index.html")
os.environ.setdefault("SADABILL_CLIPS_URL", "/sb-clips")

import streamlit as st  # noqa: E402
from starlette.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse  # noqa: E402
from starlette.background import BackgroundTask  # noqa: E402
from starlette.routing import Route  # noqa: E402

UPLOAD_PAGE = SOURCE / "sadabill" / "upload_component" / "index.html"
CLIPS_DIR = SOURCE / "sadabill" / "speech" / "clips"
MIC_PAGE = SOURCE / "sadabill" / "speech" / "mic_component" / "index.html"
STREAMLIT_INDEX = Path(st.__file__).parent / "static" / "index.html"

from sadabill import pwa  # noqa: E402
from sadabill.whatsapp import graph as wa_graph, webhook as wa  # noqa: E402

_home_html: str | None = None


async def upload_page(request):
    """The bill uploader's page. A plain file route, so it works on every instance (see sadabill/upload.py)."""
    return FileResponse(UPLOAD_PAGE, media_type="text/html; charset=utf-8",
                        headers={"Cache-Control": "public, max-age=300"})


async def mic_page(request):
    """The ask-by-voice button's page (sadabill/speech/st_widgets.py), served the same way as the uploader."""
    return FileResponse(MIC_PAGE, media_type="text/html; charset=utf-8",
                        headers={"Cache-Control": "public, max-age=300"})


async def clip_file(request):
    """A ready-made voice clip for a charge explanation (sadabill/speech/clips), fetched only when it plays."""
    name = request.path_params["name"]
    path = CLIPS_DIR / name
    if not re.fullmatch(r"[a-z_]+(-credit)?-(ur|en)\.mp3", name) or not path.is_file():
        return PlainTextResponse("Not found", status_code=404)
    return FileResponse(path, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400"})


async def home(request):
    """Streamlit's own page plus the install tags (manifest, icons, service worker): see sadabill/pwa.py."""
    global _home_html
    if _home_html is None:
        _home_html = pwa.inject(STREAMLIT_INDEX.read_text(encoding="utf-8"))
    return HTMLResponse(_home_html, headers={"Cache-Control": "no-cache"})


async def service_worker(request):
    """At the site root so it may control every page (installability and the share target)."""
    return FileResponse(pwa.PWA_DIR / "sw.js", media_type="text/javascript; charset=utf-8",
                        headers={"Cache-Control": "no-cache"})


async def pwa_file(request):
    path = pwa.file_path(request.path_params["name"])
    if path is None:
        return PlainTextResponse("Not found", status_code=404)
    return FileResponse(path, media_type=pwa.FILES[path.name], headers={"Cache-Control": "public, max-age=86400"})


async def share_target(request):
    """Only reached when the service worker isn't running yet: open the app; the user picks the photo again."""
    return RedirectResponse("/", status_code=303)


async def whatsapp_webhook(request):
    """SadaBill on WhatsApp (sadabill/whatsapp). Off, with 404, until the four WHATSAPP_* variables are set."""
    cfg = wa_graph.load_config()
    if cfg is None:
        return PlainTextResponse("Not found", status_code=404)
    if request.method == "GET":
        status, body = wa.verify(dict(request.query_params), cfg)
        return PlainTextResponse(body, status_code=status)
    raw = await request.body()
    if not wa.signature_ok(raw, request.headers.get("x-hub-signature-256"), cfg.app_secret):
        return PlainTextResponse("Bad signature", status_code=403)
    try:
        payload = json.loads(raw)
    except ValueError:
        return PlainTextResponse("Bad request", status_code=400)
    # Answer Meta now; read the bill after (a sync task runs in a worker thread, off the event loop).
    return PlainTextResponse("OK", background=BackgroundTask(wa.process, payload, cfg))


async def whatsapp_cron(request):
    """Daily due-date reminders (vercel.json crons). Vercel sends Authorization: Bearer $CRON_SECRET."""
    import hmac as _hmac
    from starlette.concurrency import run_in_threadpool
    from sadabill.whatsapp.store import load_store
    secret = os.getenv("CRON_SECRET") or ""
    given = request.headers.get("authorization") or ""
    if not secret or not _hmac.compare_digest(given, f"Bearer {secret}"):
        return PlainTextResponse("Forbidden", status_code=403)
    cfg = wa_graph.load_config()
    if cfg is None:
        return PlainTextResponse("WhatsApp off", status_code=200)
    result = await run_in_threadpool(wa.send_reminders, cfg, load_store(cfg.app_secret))
    return PlainTextResponse(json.dumps(result), media_type="application/json")


app = st.App(str(SOURCE / "app.py"), routes=[Route("/sb-upload/index.html", upload_page),
                                              Route("/sb-mic/index.html", mic_page),
                                              Route("/sb-clips/{name}", clip_file),
                                              Route("/", home),
                                              Route("/sw.js", service_worker),
                                              Route("/sb-pwa/{name}", pwa_file),
                                              Route("/share-target", share_target, methods=["POST"]),
                                              Route("/wa/webhook", whatsapp_webhook, methods=["GET", "POST"]),
                                              Route("/wa/cron", whatsapp_cron)])
