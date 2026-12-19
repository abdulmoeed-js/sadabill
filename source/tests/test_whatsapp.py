"""SadaBill on WhatsApp (pick 5): replies, privacy, caps, webhook security, and the Graph client over HTTP."""

import hashlib
import hmac
import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from sadabill.extract import Extraction, NotABillError
from sadabill.imaging import ImageError
from sadabill.llm import ModelError
from sadabill.whatsapp import bot as botmod, webhook
from sadabill.whatsapp.bot import Bot, DailyCap, Reply
from sadabill.whatsapp.graph import Graph, WhatsAppConfig

GOLDEN = Path(__file__).parent / "golden"
CFG = WhatsAppConfig("tok", "123", "app-secret", "verify-me")


def _ext(name="IESCO_0004", **kw):
    return Extraction(level1=json.loads((GOLDEN / f"{name}.json").read_text()), history=[], other_facts=[],
                      notes="", image_quality=kw.get("quality", "good"), raw={}, checks=kw.get("checks", []))


def _bot(read=None, speak=lambda t: b"ID3mp3", limit=5):
    return Bot(read or (lambda data: _ext()), speak, DailyCap(limit))


def _fetch(media_id):
    return b"jpeg-bytes", "image/jpeg"


def img(mid="m1"):
    return {"type": "image", "id": "wamid.1", "image": {"id": mid, "mime_type": "image/jpeg"}}


# ---------- bot replies ----------

def test_photo_gets_answer_then_urdu_voice():
    out = _bot().handle(img(), "923001234567", _fetch)
    assert [r.kind for r in out] == ["text", "audio"]
    assert "Pay Rs 3,535 by 8 Oct 2026" in out[0].text and "ادا کریں" in out[0].text
    assert "https://sadabill.vercel.app" in out[0].text
    assert out[1].audio == b"ID3mp3"


def test_voice_story_drops_the_apps_ask_line():
    text = botmod.voice_text(_ext())
    assert "مزید جاننے" not in text and "تین ہزار پانچ سو پینتیس" in text


def test_no_voice_note_when_voice_is_off_or_fails():
    assert [r.kind for r in _bot(speak=lambda t: None).handle(img(), "92300", _fetch)] == ["text"]

    def boom(t):
        raise RuntimeError("quota")
    assert [r.kind for r in _bot(speak=boom).handle(img(), "92300", _fetch)] == ["text"]


def test_flagged_and_blurry_bills_say_so():
    ext = _ext(quality="poor", checks=[{"ok": False, "name": "x"}])
    text = _bot(read=lambda d: ext).handle(img(), "92300", _fetch)[0].text
    assert "didn't add up" in text and "hard to read" in text


@pytest.mark.parametrize("exc, expected", [(NotABillError("x"), botmod.NOT_A_BILL), (ImageError("x"), botmod.BAD_PHOTO),
                                           (ModelError("x"), botmod.BUSY), (OSError("net"), botmod.BUSY)])
def test_failures_get_a_friendly_text(exc, expected):
    def read(data):
        raise exc
    assert _bot(read=read).handle(img(), "92300", _fetch) == [Reply("text", expected)]


def test_text_gets_welcome_and_stop_gets_privacy():
    b = _bot()
    assert b.handle({"type": "text", "text": {"body": "hi"}}, "1", _fetch)[0].text == botmod.WELCOME
    assert b.handle({"type": "text", "text": {"body": " STOP "}}, "1", _fetch)[0].text == botmod.PRIVACY
    assert b.handle({"type": "sticker"}, "1", _fetch)[0].text == botmod.WELCOME


def test_pdf_says_coming_soon_and_image_documents_are_read():
    b = _bot()
    pdf = {"type": "document", "document": {"id": "d", "mime_type": "application/pdf"}}
    assert b.handle(pdf, "1", _fetch)[0].text == botmod.PDF
    doc = {"type": "document", "document": {"id": "d", "mime_type": "image/png"}}
    assert b.handle(doc, "1", _fetch)[0].kind == "text" and len(b.handle(doc, "2", _fetch)) == 2


def test_daily_cap_per_number_and_reset_next_day():
    day = [date(2026, 12, 20)]
    cap = DailyCap(2, today=lambda: day[0])
    b = Bot(lambda d: _ext(), lambda t: None, cap)
    for _ in range(2):
        assert "Pay Rs" in b.handle(img(), "A", _fetch)[0].text
    assert "today's limit of 2" in b.handle(img(), "A", _fetch)[0].text
    assert "Pay Rs" in b.handle(img(), "B", _fetch)[0].text  # another number is not affected
    day[0] = date(2026, 12, 21)
    assert "Pay Rs" in b.handle(img(), "A", _fetch)[0].text


def test_cap_does_not_keep_raw_numbers():
    cap = DailyCap(3)
    cap.take("923001234567")
    assert "923001234567" not in repr(cap._seen)


# ---------- webhook ----------

def test_verify_handshake():
    good = {"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "42"}
    assert webhook.verify(good, CFG) == (200, "42")
    assert webhook.verify(dict(good, **{"hub.verify_token": "nope"}), CFG)[0] == 403
    assert webhook.verify(good, None)[0] == 403


def test_signature_check():
    raw = b'{"entry":[]}'
    sig = "sha256=" + hmac.new(b"app-secret", raw, hashlib.sha256).hexdigest()
    assert webhook.signature_ok(raw, sig, "app-secret")
    assert not webhook.signature_ok(raw + b" ", sig, "app-secret")
    assert not webhook.signature_ok(raw, None, "app-secret")
    assert not webhook.signature_ok(raw, sig.replace("sha256=", "sha1="), "app-secret")


def _payload(*msgs, statuses=False):
    value = {"messaging_product": "whatsapp", "messages": list(msgs)}
    if statuses:
        value = {"statuses": [{"id": "s", "status": "delivered"}]}
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"field": "messages", "value": value}]}]}


class FakeGraph:
    def __init__(self):
        self.sent = []

    def mark_read(self, mid):
        self.sent.append(("read", mid))

    def download_media(self, media_id):
        return b"x", "image/jpeg"

    def send_text(self, to, text, reply_to=None):
        self.sent.append(("text", to, text[:20]))

    def upload_audio(self, data):
        return "aud1"

    def send_audio(self, to, media_id):
        self.sent.append(("audio", to, media_id))


def test_process_answers_each_new_message_once():
    g = FakeGraph()
    msg = dict(img(), **{"from": "923001112222", "id": "wamid.unique-1"})
    assert webhook.process(_payload(msg), CFG, graph=g, bot=_bot()) == 1
    kinds = [s[0] for s in g.sent]
    assert kinds == ["read", "text", "audio"]
    assert webhook.process(_payload(msg), CFG, graph=g, bot=_bot()) == 0  # Meta retry: ignored
    assert webhook.process(_payload(statuses=True), CFG, graph=g, bot=_bot()) == 0


def test_bot_is_off_without_config(monkeypatch):
    from sadabill.whatsapp.graph import load_config
    for k in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN"):
        monkeypatch.setenv(k, "x")
    assert load_config() is not None
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "")
    assert load_config() is None


# ---------- Graph client over real HTTP (a local fake of Meta's API) ----------

class _Meta(BaseHTTPRequestHandler):
    calls = []

    def log_message(self, *a):
        pass

    def _reply(self, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        _Meta.calls.append(("GET", self.path, self.headers.get("Authorization")))
        if self.path == "/v24.0/media42":
            host = f"http://127.0.0.1:{self.server.server_port}"
            self._reply({"url": f"{host}/file/media42", "mime_type": "image/jpeg", "file_size": 5})
        else:
            self._reply(b"JPEG!", "image/jpeg")

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        _Meta.calls.append(("POST", self.path, self.headers.get("Content-Type"), body))
        self._reply({"id": "uploaded-1"} if self.path.endswith("/media") else {"messages": [{"id": "out"}]})


@pytest.fixture()
def meta():
    srv = HTTPServer(("127.0.0.1", 0), _Meta)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _Meta.calls = []
    yield WhatsAppConfig("tok", "123", "s", "v", api_host=f"http://127.0.0.1:{srv.server_port}")
    srv.shutdown()


def test_graph_client_round_trip(meta):
    g = Graph(meta)
    assert g.download_media("media42") == (b"JPEG!", "image/jpeg")
    assert all(c[2] == "Bearer tok" for c in _Meta.calls if c[0] == "GET")
    g.send_text("923001112222", "hello", reply_to="wamid.1")
    body = json.loads(_Meta.calls[-1][3])
    assert _Meta.calls[-1][1] == "/v24.0/123/messages"
    assert body["to"] == "923001112222" and body["text"]["body"] == "hello" and body["context"]["message_id"] == "wamid.1"
    assert g.upload_audio(b"ID3") == "uploaded-1"
    assert b'name="messaging_product"' in _Meta.calls[-1][3] and b"ID3" in _Meta.calls[-1][3]
    g.send_audio("923001112222", "uploaded-1")
    assert json.loads(_Meta.calls[-1][3])["audio"] == {"id": "uploaded-1"}
    g.mark_read("wamid.1")
    assert json.loads(_Meta.calls[-1][3])["status"] == "read"
