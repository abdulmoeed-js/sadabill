"""What SadaBill says back on WhatsApp. Pure logic: Meta, the bill reader and the voice are passed in.

First version (Dec 2026), nothing stored: a bill photo in, the answer and an Urdu voice note out. Text gets
the welcome. Follow-up questions and reminders need a saved bill per number, which waits on Abdul's decision.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from dataclasses import dataclass
from datetime import date
from typing import Callable

from ..share import app_url, family_message

log = logging.getLogger(__name__)

WELCOME = (
    "Assalam o Alaikum! I'm SadaBill.\n"
    "Send a clear photo of your K-Electric, LESCO or IESCO electricity bill. I'll tell you what to pay, "
    "by when, and why, with an Urdu voice note.\n"
    "SadaBill reads your photo and doesn't keep it.\n\n"
    "السلام علیکم! میں سادہ بل ہوں۔\n"
    "اپنے بجلی کے بل کی صاف تصویر بھیجیں۔ میں بتاؤں گا کتنا دینا ہے، کب تک، اور کیوں، اردو وائس نوٹ کے ساتھ۔\n"
    "سادہ بل آپ کی تصویر پڑھتا ہے اور محفوظ نہیں کرتا۔"
)
PRIVACY = (
    "SadaBill doesn't keep your number, bills or photos, so there is nothing to delete. "
    "To stop, just don't send more photos.\n\n"
    "سادہ بل آپ کا نمبر، بل یا تصویر محفوظ نہیں کرتا، اس لیے حذف کرنے کو کچھ نہیں۔"
)
PDF = ("PDF bills are coming soon. For now, send a photo or a screenshot of the bill.\n\n"
       "پی ڈی ایف جلد آ رہا ہے۔ ابھی بل کی تصویر یا اسکرین شاٹ بھیجیں۔")
NOT_A_BILL = ("This doesn't look like a K-Electric, LESCO or IESCO electricity bill. Send a clear photo of the "
              "whole bill.\n\nیہ بجلی کا بل نہیں لگتا۔ پورے بل کی صاف تصویر بھیجیں۔")
BAD_PHOTO = ("I couldn't open that photo. Send it again as a photo (not a sticker or link).\n\n"
             "یہ تصویر نہیں کھل سکی۔ دوبارہ تصویر کی صورت میں بھیجیں۔")
BUSY = ("Sorry, I couldn't read the bill just now. Please try again in a few minutes.\n\n"
        "معذرت، ابھی بل نہیں پڑھ سکا۔ چند منٹ بعد دوبارہ کوشش کریں۔")
LIMIT = ("You've reached today's limit of {n} bills. Send more tomorrow, or use {url}\n\n"
         "آج کی حد پوری ہو گئی۔ کل دوبارہ بھیجیں۔")
STOP_WORDS = {"stop", "delete", "unsubscribe", "privacy", "بند", "ختم"}
IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}


@dataclass(frozen=True)
class Reply:
    kind: str  # "text" or "audio"
    text: str = ""
    audio: bytes = b""


class DailyCap:
    """Bills per number per day, in this server's memory only (a hashed number, reset each day).

    A cap that lives in memory resets when Vercel starts a new instance. That's fine for a first version:
    the Anthropic key also has a monthly spend limit. A shared store comes with the storage decision."""

    def __init__(self, limit: int, today: Callable[[], date] = date.today):
        self.limit, self.today, self._lock, self._seen = limit, today, threading.Lock(), {}

    def take(self, number: str) -> bool:
        key = hashlib.sha256(number.encode()).hexdigest()[:16]
        with self._lock:
            day = self.today()
            if any(d != day for d, _ in self._seen.values()):
                self._seen = {k: v for k, v in self._seen.items() if v[0] == day}
            used = self._seen.get(key, (day, 0))[1]
            if used >= self.limit:
                return False
            self._seen[key] = (day, used + 1)
            return True


def answer_text(ext) -> str:
    """The reply for a read bill: the same summary as "Send to family", a maths note if needed, the app link."""
    body = family_message(ext.level1, ext.history, with_link=False)
    notes = []
    if ext.flagged:
        n = len(ext.flagged)
        notes.append(f"Note: {n} number{'s' if n != 1 else ''} on this bill didn't add up when I checked. "
                     "Compare with the paper bill.")
    if ext.image_quality == "poor":
        notes.append("The photo was hard to read in places. A clearer photo gives a better answer.")
    tail = f"Full breakdown and questions: {app_url()}"
    return "\n\n".join([body, *notes, tail])


def voice_text(ext) -> str:
    """The Urdu story from the app, minus its last line, which points at the app's Ask box."""
    from ..urdu import bill_story_ur
    lines = [ln for ln in bill_story_ur(ext.level1, ext.history).split("\n") if ln]
    if lines and lines[-1].startswith("مزید جاننے"):
        lines = lines[:-1]
    return "\n".join(lines)


class Bot:
    def __init__(self, read_bill: Callable[[bytes], object], speak: Callable[[str], bytes | None],
                 cap: DailyCap):
        self.read_bill, self.speak, self.cap = read_bill, speak, cap

    def handle(self, msg: dict, sender: str, fetch_media: Callable[[str], tuple[bytes, str]]) -> list[Reply]:
        kind = msg.get("type")
        if kind == "text":
            words = (msg.get("text", {}).get("body") or "").strip().lower()
            return [Reply("text", PRIVACY if words in STOP_WORDS else WELCOME)]
        if kind == "document":
            mime = (msg.get("document", {}).get("mime_type") or "").lower()
            if mime == "application/pdf":
                return [Reply("text", PDF)]
            if mime not in IMAGE_MIMES:
                return [Reply("text", WELCOME)]
            media_id = msg["document"].get("id")
        elif kind == "image":
            media_id = msg.get("image", {}).get("id")
        else:  # audio, video, sticker, location...: say what works
            return [Reply("text", WELCOME)]
        if not media_id:
            return [Reply("text", BAD_PHOTO)]
        if not self.cap.take(sender):
            return [Reply("text", LIMIT.format(n=self.cap.limit, url=app_url()))]
        return self._read(media_id, fetch_media)

    def _read(self, media_id: str, fetch_media) -> list[Reply]:
        from ..config import ConfigError
        from ..extract import NotABillError
        from ..imaging import ImageError
        from ..llm import ModelError
        try:
            data, _mime = fetch_media(media_id)
            ext = self.read_bill(data)  # the photo stays in memory only; it is gone when this returns
        except NotABillError:
            return [Reply("text", NOT_A_BILL)]
        except ImageError:
            return [Reply("text", BAD_PHOTO)]
        except (ModelError, ConfigError) as exc:
            log.warning("WhatsApp bill read failed: %s", exc)
            return [Reply("text", BUSY)]
        except Exception as exc:  # noqa: BLE001 - Meta download errors and the like: tell the user, never crash
            log.warning("WhatsApp bill read failed: %s", type(exc).__name__)
            return [Reply("text", BUSY)]
        replies = [Reply("text", answer_text(ext))]
        try:
            audio = self.speak(voice_text(ext))
        except Exception:  # noqa: BLE001 - the answer is already useful without the voice
            audio = None
        if audio:
            replies.append(Reply("audio", audio=audio))
        return replies
