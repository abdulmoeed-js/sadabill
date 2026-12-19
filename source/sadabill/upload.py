"""Bill photo uploader that sends the photo over Streamlit's websocket instead of its HTTP upload endpoint.

st.file_uploader PUTs the file to /_stcore/upload_file/<session>. On hosts that run several instances
(Vercel Fluid compute) that request can land on an instance that doesn't hold the session, and Streamlit
answers 400 "Invalid session_id" (shown to the user as "AxiosError: Request failed with status code 400").
A component value travels on the session's own websocket, so it always reaches the right process.
"""

from __future__ import annotations

import base64
import binascii
import os
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

FRONTEND = Path(__file__).parent / "upload_component"
MAX_BYTES = 20 * 1024 * 1024
# Hosted (index.py): the page is served by our own route, so any instance can answer, even one that has not
# run the script yet and so has no component registered. Local `streamlit run`: Streamlit serves the folder.
_URL = os.getenv("SADABILL_UPLOAD_URL")
_component = (components.declare_component("sb_bill_upload", url=_URL) if _URL
              else components.declare_component("sb_bill_upload", path=str(FRONTEND)))


@dataclass(frozen=True)
class UploadedBill:
    name: str
    data: bytes

    def getvalue(self) -> bytes:  # same name as Streamlit's UploadedFile, so callers read it the same way
        return self.data


def decode(value) -> UploadedBill | None:
    """Turn the component's JSON value into bytes; anything malformed or oversized counts as no upload."""
    if not isinstance(value, dict) or not isinstance(value.get("b64"), str):
        return None
    try:
        data = base64.b64decode(value["b64"], validate=True)
    except (binascii.Error, ValueError):
        return None
    if not data or len(data) > MAX_BYTES:
        return None
    return UploadedBill(name=str(value.get("name") or "bill")[:120], data=data)


def bill_upload(key: str, label: str = "Upload Bill", on_dark: bool = False,
                accept_shared: bool = False) -> UploadedBill | None:
    """Show the upload button (or the chosen file's chip) and return the chosen photo, if any.

    accept_shared: also take a photo shared into SadaBill from another app (Android share sheet, see pwa/sw.js).
    Only the main uploader sets it, so the photo lands in one place."""
    held = st.session_state.get(key)
    current = {"name": held.get("name"), "size": held.get("size")} if isinstance(held, dict) else None
    value = _component(key=key, label=label, on_dark=on_dark, current=current, accept_shared=accept_shared,
                       default=None)
    return decode(value)
