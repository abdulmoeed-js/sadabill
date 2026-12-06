"""The websocket uploader: decoding the component value safely."""
import base64
from pathlib import Path

from sadabill import upload


def test_decode_round_trip():
    raw = b"\x89PNG fake bytes"
    got = upload.decode({"name": "LESCO_0006.png", "b64": base64.b64encode(raw).decode(), "size": len(raw)})
    assert got.name == "LESCO_0006.png" and got.getvalue() == raw


def test_decode_rejects_bad_values():
    assert upload.decode(None) is None
    assert upload.decode({"name": "x"}) is None
    assert upload.decode({"b64": "not base64!!"}) is None
    assert upload.decode({"b64": ""}) is None
    big = base64.b64encode(b"0" * (upload.MAX_BYTES + 1)).decode()
    assert upload.decode({"b64": big}) is None


def test_app_has_no_http_uploads():
    """st.file_uploader 400s on multi-instance hosts (Invalid session_id), so the app must not use it."""
    app = (Path(__file__).resolve().parents[1] / "app.py").read_text()
    assert "st.file_uploader(" not in app
    html = (upload.FRONTEND / "index.html").read_text()
    assert "streamlit:setComponentValue" in html and "Upload Bill" in html
