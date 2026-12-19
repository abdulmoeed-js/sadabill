"""ASGI entrypoint for hosting SadaBill on Vercel (Python runtime, Fluid compute, WebSockets).

Vercel finds `app` here and serves it. Locally you can run the same thing with:
    uvicorn index:app --port 8501
The Streamlit app itself is unchanged: source/app.py.
"""

from __future__ import annotations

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
from starlette.responses import FileResponse, PlainTextResponse  # noqa: E402
from starlette.routing import Route  # noqa: E402

UPLOAD_PAGE = SOURCE / "sadabill" / "upload_component" / "index.html"
CLIPS_DIR = SOURCE / "sadabill" / "speech" / "clips"
MIC_PAGE = SOURCE / "sadabill" / "speech" / "mic_component" / "index.html"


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


app = st.App(str(SOURCE / "app.py"), routes=[Route("/sb-upload/index.html", upload_page),
                                              Route("/sb-mic/index.html", mic_page),
                                              Route("/sb-clips/{name}", clip_file)])
