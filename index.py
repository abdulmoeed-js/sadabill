"""ASGI entrypoint for hosting SadaBill on Vercel (Python runtime, Fluid compute, WebSockets).

Vercel finds `app` here and serves it. Locally you can run the same thing with:
    uvicorn index:app --port 8501
The Streamlit app itself is unchanged: source/app.py.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
sys.path.insert(0, str(SOURCE))

# Vercel's filesystem is read-only except /tmp, so caches and logs go there.
os.environ.setdefault("SADABILL_CACHE_DIR", "/tmp/sadabill/cache")
os.environ.setdefault("SADABILL_LOG_DIR", "/tmp/sadabill/trajectory")

import streamlit as st  # noqa: E402

app = st.App(str(SOURCE / "app.py"))
