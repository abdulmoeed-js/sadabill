"""Server voice (L1): one switch between the phone's own voice and a server voice, for speech out and speech in.

Today SadaBill speaks with the browser's voice (speechSynthesis) and listens with the browser's speech
recognition (ur-PK). Both are free, but many Android phones have no Urdu voice installed. A server voice
fixes that, and plugs in here without touching the rest of the app:

1. Add a module sadabill/speech/plugins/<name>.py that defines a class with
       name: str                                       # e.g. "elevenlabs"
       voice_id: str                                   # anything that changes the sound; part of the cache key
       def synthesize(self, text: str, lang: str) -> bytes        # audio bytes, mp3
       def transcribe(self, audio: bytes, lang: str) -> str       # optional: speech to text (wav in)
   and a function `provider() -> that object`, reading its own key from the environment.
2. Set VOICE_PROVIDER=<name> (and the provider's key) in source/.env or on the host.

With VOICE_PROVIDER unset, "browser" or failing, every function here returns None and the page falls back to the
browser voice, then to showing the text. Spoken text is always worded first (urdu.speakable_ur), so a server voice
never reads digits, and nothing about the bill is invented by the voice.
"""

from __future__ import annotations

import base64
import hashlib
import importlib
import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol


log = logging.getLogger(__name__)

BROWSER = "browser"
CLIPS_DIR = Path(__file__).parent / "clips"
PLUGIN_PACKAGE = "sadabill.speech.plugins"
_cache_dir: Path | None = None


def configure(*, cache_dir: Path | str | None = None, clips_dir: Path | str | None = None,
              plugin_package: str | None = None) -> None:
    """Point the speech package at another app's folders. SadaBill uses the defaults."""
    global _cache_dir, CLIPS_DIR, PLUGIN_PACKAGE
    if cache_dir is not None:
        _cache_dir = Path(cache_dir)
    if clips_dir is not None:
        CLIPS_DIR = Path(clips_dir)
    if plugin_package is not None:
        PLUGIN_PACKAGE = plugin_package
    _load.cache_clear()


def cache_dir() -> Path:
    if _cache_dir is not None:
        return _cache_dir
    from ..config import get_settings  # SadaBill's cache folder, unless configure() named another
    return get_settings().cache_dir


class VoiceProvider(Protocol):
    name: str
    voice_id: str

    def synthesize(self, text: str, lang: str) -> bytes: ...


@dataclass(frozen=True)
class Clip:
    data: bytes
    mime: str = "audio/mpeg"

    @property
    def data_url(self) -> str:
        return f"data:{self.mime};base64," + base64.b64encode(self.data).decode("ascii")


def provider_name() -> str:
    return (os.getenv("VOICE_PROVIDER") or BROWSER).strip().lower()


@lru_cache(maxsize=4)
def _load(name: str) -> Any | None:
    if name in ("", BROWSER, "none"):
        return None
    try:
        return importlib.import_module(f"{PLUGIN_PACKAGE}.{name}").provider()
    except Exception as exc:  # noqa: BLE001 - a broken plugin must never break the page; the browser voice takes over
        log.warning("Voice provider %r could not load: %s", name, exc)
        return None


def get_provider() -> Any | None:
    """The configured server voice, or None to use the browser's."""
    return _load(provider_name())


def server_voice_on() -> bool:
    return get_provider() is not None


def can_transcribe() -> bool:
    return callable(getattr(get_provider(), "transcribe", None))


def _cache_file(p: Any, text: str, lang: str) -> Path:
    key = hashlib.sha256("\n".join([p.name, str(getattr(p, "voice_id", "")), lang, text]).encode()).hexdigest()[:32]
    return cache_dir() / "voice" / f"{key}.mp3"


def speak(text: str, lang: str = "ur-PK") -> Clip | None:
    """Audio for `text` from the server voice, cached on disk so the same words are voiced once. None = use browser."""
    p, text = get_provider(), (text or "").strip()
    if p is None or not text:
        return None
    path = _cache_file(p, text, lang)
    if path.exists():
        return Clip(path.read_bytes())
    try:
        data = p.synthesize(text, lang)
    except Exception as exc:  # noqa: BLE001 - quota, network, bad key: fall back to the browser voice
        log.warning("Voice provider %s failed: %s", p.name, exc)
        return None
    if not data:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return Clip(data)


def transcribe(audio: bytes, lang: str = "ur-PK") -> str | None:
    """Words heard in a recording, from the server speech-to-text. None when there is none or it failed."""
    p = get_provider()
    if not audio or not callable(getattr(p, "transcribe", None)):
        return None
    try:
        return (p.transcribe(audio, lang) or "").strip() or None
    except Exception as exc:  # noqa: BLE001
        log.warning("Speech-to-text via %s failed: %s", p.name, exc)
        return None


# ---------- L3: ready-made clips for the fixed charge explanations (made once by tools/make_voice_clips.py)
# Named by a key and a language, so any fixed text can have one (SadaBill uses charge types). ----------

def clip_name(key: str, lang: str, credit: bool = False) -> str:
    return f"{key}{'-credit' if credit else ''}-{lang[:2]}.mp3"


def clip_url(key: str, lang: str, credit: bool = False) -> str | None:
    """A data URL for a shipped clip, or None (the browser voice reads the same text instead)."""
    path = CLIPS_DIR / clip_name(key, lang, credit)
    return Clip(path.read_bytes()).data_url if path.is_file() else None
