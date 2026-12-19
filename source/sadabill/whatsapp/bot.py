"""What SadaBill says back on WhatsApp. Pure logic: Meta, the bill reader, the voice and storage are passed in.

- A bill photo: the answer (same summary as "Send to family") and an Urdu voice note.
- With storage on (Abdul's decision, 19 Dec 2026: minimal data, 30 days): the bill's facts are kept, so the
  user can ask follow-up questions by text or voice note, ask for a due-date reminder (REMIND), and erase
  everything at once (DELETE or STOP). Without storage the bot keeps nothing and only reads bills.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

from ..presentation import nice_date
from ..share import app_url, family_message

log = logging.getLogger(__name__)

WELCOME_STATELESS = (
    "Assalam o Alaikum! I'm SadaBill.\n"
    "Send a clear photo of your K-Electric, LESCO or IESCO electricity bill. I'll tell you what to pay, "
    "by when, and why, with an Urdu voice note.\n"
    "SadaBill reads your photo and doesn't keep it.\n\n"
    "السلام علیکم! میں سادہ بل ہوں۔\n"
    "اپنے بجلی کے بل کی صاف تصویر بھیجیں۔ میں بتاؤں گا کتنا دینا ہے، کب تک، اور کیوں، اردو وائس نوٹ کے ساتھ۔\n"
    "سادہ بل آپ کی تصویر پڑھتا ہے اور محفوظ نہیں کرتا۔"
)
WELCOME = (
    "Assalam o Alaikum! I'm SadaBill.\n"
    "Send a clear photo of your K-Electric, LESCO or IESCO electricity bill. I'll tell you what to pay, "
    "by when, and why, with an Urdu voice note. Then ask me anything about it, by text or voice note.\n"
    "Privacy: I keep your number and the bill's figures (never the photo) for 30 days, so you can ask "
    "follow-up questions. Reply DELETE any time to erase them.\n\n"
    "السلام علیکم! میں سادہ بل ہوں۔\n"
    "اپنے بجلی کے بل کی صاف تصویر بھیجیں۔ میں بتاؤں گا کتنا دینا ہے، کب تک، اور کیوں۔ پھر لکھ کر یا بول کر سوال پوچھیں۔\n"
    "آپ کا نمبر اور بل کے اعداد (تصویر نہیں) 30 دن رکھے جاتے ہیں۔ مٹانے کے لیے DELETE لکھیں۔"
)
PRIVACY_STATELESS = (
    "SadaBill doesn't keep your number, bills or photos, so there is nothing to delete.\n\n"
    "سادہ بل آپ کا نمبر، بل یا تصویر محفوظ نہیں کرتا، اس لیے مٹانے کو کچھ نہیں۔"
)
DELETED = (
    "Done. I've erased your number, your bill's figures and any reminder. Send a new bill photo any time.\n\n"
    "آپ کا نمبر، بل کے اعداد اور یاددہانی مٹا دی گئی ہے۔"
)
AFTER_BILL = ("Ask me anything about this bill, by text or voice note.{remind} Reply DELETE to erase your data.\n"
              "اس بل کے بارے میں لکھ کر یا بول کر پوچھیں۔")
AFTER_BILL_REMIND = " Reply REMIND for a reminder 2 days before the due date."
NEED_BILL = ("Send a photo of your bill first, then ask about it.\n\n"
             "پہلے اپنے بل کی تصویر بھیجیں، پھر سوال پوچھیں۔")
NOT_HEARD = ("Sorry, I couldn't make out that voice note. Try again, or type your question.\n\n"
             "معذرت، وائس نوٹ سمجھ نہیں آیا۔ دوبارہ بولیں یا لکھ کر پوچھیں۔")
PDF = ("PDF bills are coming soon. For now, send a photo or a screenshot of the bill.\n\n"
       "پی ڈی ایف جلد آ رہا ہے۔ ابھی بل کی تصویر یا اسکرین شاٹ بھیجیں۔")
NOT_A_BILL = ("This doesn't look like a K-Electric, LESCO or IESCO electricity bill. Send a clear photo of the "
              "whole bill.\n\nیہ بجلی کا بل نہیں لگتا۔ پورے بل کی صاف تصویر بھیجیں۔")
BAD_PHOTO = ("I couldn't open that photo. Send it again as a photo (not a sticker or link).\n\n"
             "یہ تصویر نہیں کھل سکی۔ دوبارہ تصویر کی صورت میں بھیجیں۔")
BUSY = ("Sorry, I couldn't do that just now. Please try again in a few minutes.\n\n"
        "معذرت، ابھی یہ نہیں ہو سکا۔ چند منٹ بعد دوبارہ کوشش کریں۔")
LIMIT = ("You've reached today's limit of {n} {what}. Try again tomorrow, or use {url}\n\n"
         "آج کی حد پوری ہو گئی۔ کل دوبارہ کوشش کریں۔")
REMIND_OFF = "Reminders aren't switched on yet. Please check the due date on your bill."
REMIND_PAST = ("This bill's due date ({due}) has passed, so there's nothing to remind you about. "
               "Send your next bill when it comes.")
REMIND_SOON = "This bill is due very soon ({due}), so pay it now rather than wait for a reminder."
REMIND_NO_DATE = "I couldn't read a due date on this bill, so I can't set a reminder."
REMIND_SET = ("Done. I'll remind you on {on}, before the due date ({due}). Reply DELETE to cancel.\n\n"
              "ٹھیک ہے، آخری تاریخ سے پہلے یاد دلا دیا جائے گا۔")

DELETE_WORDS = {"delete", "stop", "erase", "unsubscribe", "مٹا", "مٹائیں", "بند", "ختم", "حذف"}
REMIND_WORDS = {"remind", "reminder", "remind me", "یاد", "یاددہانی", "یاد دلائیں"}
HELLO_WORDS = {"hi", "hello", "hey", "salam", "aoa", "assalam o alaikum", "help", "menu", "start",
               "سلام", "السلام علیکم", "ہیلو"}
IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}
DAILY = {"bills": 5, "questions": 20}


@dataclass(frozen=True)
class Reply:
    kind: str  # "text" or "audio"
    text: str = ""
    audio: bytes = b""


class DailyCap:
    """Per number per day, in this server's memory (a hashed number). Used only when there is no storage."""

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


def _words(text: str) -> str:
    return " ".join((text or "").strip().lower().strip(".!?۔").split())


def answer_text(ext, stored: bool = False, reminders: bool = False) -> str:
    """The reply for a read bill: the "Send to family" summary, any warnings, the app link, what to do next."""
    body = family_message(ext.level1, ext.history, with_link=False)
    notes = []
    if ext.flagged:
        n = len(ext.flagged)
        notes.append(f"Note: {n} number{'s' if n != 1 else ''} on this bill didn't add up when I checked. "
                     "Compare with the paper bill.")
    if ext.image_quality == "poor":
        notes.append("The photo was hard to read in places. A clearer photo gives a better answer.")
    tail = [AFTER_BILL.format(remind=AFTER_BILL_REMIND if reminders else "")] if stored else []
    tail.append(f"Full breakdown: {app_url()}")
    return "\n\n".join([body, *notes, *tail])


def voice_text(ext) -> str:
    """The Urdu story from the app, minus its last line, which points at the app's Ask box."""
    from ..urdu import bill_story_ur
    lines = [ln for ln in bill_story_ur(ext.level1, ext.history).split("\n") if ln]
    if lines and lines[-1].startswith("مزید جاننے"):
        lines = lines[:-1]
    return "\n".join(lines)


def stored_bill(ext) -> dict:
    """What is kept: the computed bill and its checks. Never the photo or the model's raw output."""
    return {"level1": ext.level1, "history": ext.history, "other_facts": ext.other_facts,
            "checks": ext.checks, "image_quality": ext.image_quality}


class Bot:
    def __init__(self, read_bill: Callable[[bytes], object], speak: Callable[..., bytes | None],
                 cap: DailyCap | None = None, *, store=None, answer: Callable | None = None,
                 transcribe: Callable[[bytes], str | None] | None = None, reminders_on: bool = False,
                 today: Callable[[], date] = date.today, limits: dict | None = None):
        self.read_bill, self.speak, self.store, self.answer = read_bill, speak, store, answer
        self.transcribe, self.reminders_on, self.today = transcribe, reminders_on, today
        self.limits = {**DAILY, **(limits or {})}
        if cap is not None and not limits:
            self.limits["bills"] = cap.limit
        self.cap = cap or DailyCap(self.limits["bills"], today)
        self._qcap = DailyCap(self.limits["questions"], today)

    # -- helpers ---------------------------------------------------------------------------------
    def _take(self, kind: str, number: str) -> bool:
        if self.store is not None:
            try:
                return self.store.take(kind, number, self.limits[kind], self.today())
            except Exception as exc:  # noqa: BLE001 - storage down: fall back to this server's own count
                log.warning("Cap check failed: %s", type(exc).__name__)
        return (self.cap if kind == "bills" else self._qcap).take(number)

    def _limit(self, kind: str) -> Reply:
        what = "bills" if kind == "bills" else "questions"
        return Reply("text", LIMIT.format(n=self.limits[kind], what=what, url=app_url()))

    def _saved(self, number: str) -> dict | None:
        if self.store is None:
            return None
        try:
            record = self.store.load(number)
        except Exception as exc:  # noqa: BLE001
            log.warning("Store load failed: %s", type(exc).__name__)
            return None
        return record.get("bill") if record else None

    # -- entry point -----------------------------------------------------------------------------
    def handle(self, msg: dict, sender: str, fetch_media: Callable[[str], tuple[bytes, str]]) -> list[Reply]:
        kind = msg.get("type")
        if kind == "text":
            return self._text(msg.get("text", {}).get("body") or "", sender)
        if kind == "audio":
            return self._voice(msg.get("audio", {}).get("id"), sender, fetch_media)
        if kind == "document":
            mime = (msg.get("document", {}).get("mime_type") or "").lower()
            if mime == "application/pdf":
                return [Reply("text", PDF)]
            if mime not in IMAGE_MIMES:
                return [Reply("text", self._welcome())]
            media_id = msg["document"].get("id")
        elif kind == "image":
            media_id = msg.get("image", {}).get("id")
        else:  # video, sticker, location...: say what works
            return [Reply("text", self._welcome())]
        if not media_id:
            return [Reply("text", BAD_PHOTO)]
        if not self._take("bills", sender):
            return [self._limit("bills")]
        return self._read(media_id, sender, fetch_media)

    def _welcome(self) -> str:
        return WELCOME if self.store is not None else WELCOME_STATELESS

    # -- text --------------------------------------------------------------------------------------
    def _text(self, body: str, sender: str) -> list[Reply]:
        words = _words(body)
        if words in DELETE_WORDS:
            if self.store is None:
                return [Reply("text", PRIVACY_STATELESS)]
            try:
                self.store.delete(sender)
            except Exception as exc:  # noqa: BLE001
                log.warning("Store delete failed: %s", type(exc).__name__)
                return [Reply("text", BUSY)]
            return [Reply("text", DELETED)]
        if words in REMIND_WORDS:
            return [Reply("text", self._remind(sender))]
        if words in HELLO_WORDS or not words:
            return [Reply("text", self._welcome())]
        bill = self._saved(sender)
        if bill is None:
            return [Reply("text", self._welcome() if self.store is None else NEED_BILL)]
        return self._ask(bill, body.strip(), sender, by_voice=False)

    def _remind(self, sender: str) -> str:
        if not self.reminders_on or self.store is None:
            return REMIND_OFF
        bill = self._saved(sender)
        if bill is None:
            return NEED_BILL
        due_iso = (bill.get("level1") or {}).get("due_date")
        try:
            due = date.fromisoformat(due_iso)
        except (TypeError, ValueError):
            return REMIND_NO_DATE
        today = self.today()
        if due < today:
            return REMIND_PAST.format(due=nice_date(due_iso))
        on = max(due - timedelta(days=2), today + timedelta(days=1))
        if on >= due:
            return REMIND_SOON.format(due=nice_date(due_iso))
        try:
            self.store.set_reminder(sender, on)
        except Exception as exc:  # noqa: BLE001
            log.warning("Store reminder failed: %s", type(exc).__name__)
            return BUSY
        return REMIND_SET.format(on=nice_date(on.isoformat()), due=nice_date(due_iso))

    # -- questions -----------------------------------------------------------------------------------
    def _voice(self, media_id: str | None, sender: str, fetch_media) -> list[Reply]:
        if self.store is None or self.transcribe is None or self.answer is None:
            return [Reply("text", self._welcome())]
        bill = self._saved(sender)
        if bill is None:
            return [Reply("text", NEED_BILL)]
        if not media_id:
            return [Reply("text", NOT_HEARD)]
        try:
            audio, _mime = fetch_media(media_id)
            heard = self.transcribe(audio)
        except Exception as exc:  # noqa: BLE001
            log.warning("Voice note failed: %s", type(exc).__name__)
            heard = None
        if not heard:
            return [Reply("text", NOT_HEARD)]
        return self._ask(bill, heard, sender, by_voice=True)

    def _ask(self, bill: dict, question: str, sender: str, by_voice: bool) -> list[Reply]:
        if self.answer is None:
            return [Reply("text", self._welcome())]
        if not self._take("questions", sender):
            return [self._limit("questions")]
        from ..extract import Extraction
        from ..urdu import is_urdu_script, speakable_ur
        try:
            reply = self.answer(Extraction.from_json(bill), question)
        except Exception as exc:  # noqa: BLE001
            log.warning("Answer failed: %s", type(exc).__name__)
            return [Reply("text", BUSY)]
        text = (f"You asked: {question}\n\n{reply}" if by_voice else reply)
        out = [Reply("text", text)]
        if by_voice:  # asked by voice, answered by voice too
            urdu = is_urdu_script(reply)
            try:
                audio = self.speak(speakable_ur(reply) if urdu else reply, "ur-PK" if urdu else "en-PK")
            except Exception:  # noqa: BLE001
                audio = None
            if audio:
                out.append(Reply("audio", audio=audio))
        return out

    # -- bills -----------------------------------------------------------------------------------------
    def _read(self, media_id: str, sender: str, fetch_media) -> list[Reply]:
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
        stored = False
        if self.store is not None:
            try:
                self.store.save_bill(sender, stored_bill(ext))
                stored = True
            except Exception as exc:  # noqa: BLE001 - still answer; just no follow-ups this time
                log.warning("Store save failed: %s", type(exc).__name__)
        replies = [Reply("text", answer_text(ext, stored=stored and self.answer is not None,
                                               reminders=self.reminders_on))]
        try:
            audio = self.speak(voice_text(ext), "ur-PK")
        except Exception:  # noqa: BLE001 - the answer is already useful without the voice
            audio = None
        if audio:
            replies.append(Reply("audio", audio=audio))
        return replies
