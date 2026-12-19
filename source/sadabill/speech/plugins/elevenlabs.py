"""ElevenLabs server voice: Urdu (and English) speech out, and speech to text for browsers without recognition.

Turn on by setting, in source/.env or on the host (VOICE_PROVIDER=browser turns it off again):
    ELEVENLABS_API_KEY=...
Optional:
    ELEVENLABS_VOICE_ID   default vH5LP38dcYJ3CIbC2rKX (SadaBill's chosen Urdu voice)
    ELEVENLABS_MODEL      default eleven_v3 (lists Urdu among its languages)
    ELEVENLABS_STT_MODEL  default scribe_v2
    ELEVENLABS_FORMAT     default mp3_44100_64 (small files for phones)

Plain HTTPS with the standard library, so no new dependency. Any error raises; providers.py catches it and the
phone's own voice takes over.
API: https://elevenlabs.io/docs/api-reference/text-to-speech/convert and .../speech-to-text/convert
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid

API = "https://api.elevenlabs.io/v1"
DEFAULT_VOICE = "vH5LP38dcYJ3CIbC2rKX"
TIMEOUT = 45


class ElevenLabsError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ElevenLabs:
    name = "elevenlabs"

    def __init__(self, api_key: str, voice: str, model: str, stt_model: str, fmt: str):
        self._key, self.voice, self.model, self.stt_model, self.fmt = api_key, voice, model, stt_model, fmt
        self.voice_id = f"{voice}:{model}:{fmt}"  # part of the audio cache key: a new voice or model re-voices

    def _send(self, req: urllib.request.Request) -> bytes:
        req.add_header("xi-api-key", self._key)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode("utf-8", "replace")
            raise ElevenLabsError(f"ElevenLabs {exc.code}: {detail}", exc.code) from None

    def synthesize(self, text: str, lang: str) -> bytes:
        body = {"text": text, "model_id": self.model,
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "speed": 0.95}}
        if lang[:2] in ("ur", "en"):
            body["language_code"] = lang[:2]
        try:
            return self._tts(body)
        except ElevenLabsError as exc:
            if "language_code" in body and exc.status in (400, 422):  # a model that won't take language_code
                body.pop("language_code")
                return self._tts(body)
            raise

    def _tts(self, body: dict) -> bytes:
        url = f"{API}/text-to-speech/{self.voice}?output_format={self.fmt}"
        return self._send(urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                                 headers={"Content-Type": "application/json",
                                                          "Accept": "audio/mpeg"}))

    def transcribe(self, audio: bytes, lang: str) -> str:
        boundary = uuid.uuid4().hex
        parts = []
        for k, v in (("model_id", self.stt_model), ("language_code", lang[:2]), ("tag_audio_events", "false")):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="question.wav"\r\n'
                     f"Content-Type: audio/wav\r\n\r\n".encode() + audio + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        req = urllib.request.Request(f"{API}/speech-to-text", data=b"".join(parts), method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return (json.loads(self._send(req)).get("text") or "").strip()


def provider() -> ElevenLabs:
    key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise ElevenLabsError("ELEVENLABS_API_KEY is not set")
    return ElevenLabs(key, os.getenv("ELEVENLABS_VOICE_ID", DEFAULT_VOICE).strip() or DEFAULT_VOICE,
                      os.getenv("ELEVENLABS_MODEL", "eleven_v3").strip(),
                      os.getenv("ELEVENLABS_STT_MODEL", "scribe_v2").strip(),
                      os.getenv("ELEVENLABS_FORMAT", "mp3_44100_64").strip())
