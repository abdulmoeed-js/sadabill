"""A small client for Meta's WhatsApp Cloud API (Graph API), standard library only.

Only what the bot needs: fetch an incoming photo, upload an audio clip, send text or audio, mark as read.
Docs: https://developers.facebook.com/docs/whatsapp/cloud-api
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass

TIMEOUT = 30
MAX_MEDIA_BYTES = 20 * 1024 * 1024


class GraphError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class WhatsAppConfig:
    token: str
    phone_number_id: str
    app_secret: str
    verify_token: str
    api_version: str = "v24.0"
    api_host: str = "https://graph.facebook.com"  # WHATSAPP_API_HOST, for a local fake in tests

    @property
    def base(self) -> str:
        return f"{self.api_host.rstrip('/')}/{self.api_version}"


def load_config() -> WhatsAppConfig | None:
    """The bot's settings from the environment, or None when any required one is missing (bot off)."""
    vals = {k: (os.getenv(k) or "").strip() for k in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID",
                                                      "WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN")}
    if not all(vals.values()):
        return None
    return WhatsAppConfig(vals["WHATSAPP_TOKEN"], vals["WHATSAPP_PHONE_NUMBER_ID"], vals["WHATSAPP_APP_SECRET"],
                          vals["WHATSAPP_VERIFY_TOKEN"], (os.getenv("WHATSAPP_API_VERSION") or "v24.0").strip(),
                          (os.getenv("WHATSAPP_API_HOST") or "https://graph.facebook.com").strip())


class Graph:
    def __init__(self, cfg: WhatsAppConfig):
        self.cfg = cfg

    def _send(self, req: urllib.request.Request, limit: int | None = None) -> bytes:
        req.add_header("Authorization", f"Bearer {self.cfg.token}")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                data = r.read(limit + 1 if limit else -1)
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode("utf-8", "replace")
            raise GraphError(f"WhatsApp API {exc.code}: {detail}", exc.code) from None
        except urllib.error.URLError as exc:
            raise GraphError(f"WhatsApp API unreachable: {exc.reason}") from None
        if limit and len(data) > limit:
            raise GraphError("media too large")
        return data

    def _post_json(self, path: str, body: dict) -> dict:
        req = urllib.request.Request(f"{self.cfg.base}/{path}", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        return json.loads(self._send(req) or b"{}")

    # incoming
    def download_media(self, media_id: str) -> tuple[bytes, str]:
        """A photo or file the user sent: look up its short-lived URL, then fetch it (both need the token)."""
        meta = json.loads(self._send(urllib.request.Request(f"{self.cfg.base}/{media_id}")))
        if int(meta.get("file_size") or 0) > MAX_MEDIA_BYTES:
            raise GraphError("media too large")
        data = self._send(urllib.request.Request(meta["url"]), limit=MAX_MEDIA_BYTES)
        return data, meta.get("mime_type") or ""

    # outgoing
    def _message(self, to: str, kind: str, payload: dict, reply_to: str | None = None) -> dict:
        body = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": to, "type": kind,
                kind: payload}
        if reply_to:
            body["context"] = {"message_id": reply_to}
        return self._post_json(f"{self.cfg.phone_number_id}/messages", body)

    def send_text(self, to: str, text: str, reply_to: str | None = None) -> dict:
        return self._message(to, "text", {"body": text[:4096], "preview_url": False}, reply_to)

    def upload_audio(self, data: bytes, mime: str = "audio/mpeg") -> str:
        boundary = uuid.uuid4().hex
        parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="messaging_product"\r\n\r\nwhatsapp\r\n'
                 .encode(),
                 f'--{boundary}\r\nContent-Disposition: form-data; name="type"\r\n\r\n{mime}\r\n'.encode(),
                 f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="sadabill.mp3"\r\n'
                 f"Content-Type: {mime}\r\n\r\n".encode() + data + b"\r\n",
                 f"--{boundary}--\r\n".encode()]
        req = urllib.request.Request(f"{self.cfg.base}/{self.cfg.phone_number_id}/media", data=b"".join(parts),
                                     method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return json.loads(self._send(req))["id"]

    def send_audio(self, to: str, media_id: str) -> dict:
        return self._message(to, "audio", {"id": media_id})

    def send_template(self, to: str, name: str, lang: str, params: list[str]) -> dict:
        """A pre-approved template (needed outside the 24-hour window, e.g. a due-date reminder)."""
        comps = [{"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}] if params else []
        return self._message(to, "template", {"name": name, "language": {"code": lang}, "components": comps})

    def mark_read(self, message_id: str) -> None:
        """Blue ticks plus the typing dots while the bill is read (Cloud API typing indicator)."""
        self._post_json(f"{self.cfg.phone_number_id}/messages",
                        {"messaging_product": "whatsapp", "status": "read", "message_id": message_id,
                         "typing_indicator": {"type": "text"}})
