"""The HTTP side of the WhatsApp bot: Meta's verify handshake, the signature check, and handing messages on.

index.py mounts GET and POST /wa/webhook. POST answers 200 at once and does the work in a background task,
because reading a bill takes longer than Meta waits for a webhook reply.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import threading
from collections import OrderedDict
from datetime import date
from typing import Iterator

from .bot import Bot, DailyCap
from .graph import Graph, GraphError, WhatsAppConfig
from .store import load_store

log = logging.getLogger(__name__)


def verify(params: dict, cfg: WhatsAppConfig | None) -> tuple[int, str]:
    """Meta's one-time GET when the webhook URL is saved: echo hub.challenge if our verify token matches."""
    if (cfg and params.get("hub.mode") == "subscribe"
            and hmac.compare_digest(params.get("hub.verify_token") or "", cfg.verify_token)):
        return 200, params.get("hub.challenge") or ""
    return 403, "Forbidden"


def signature_ok(raw: bytes, header: str | None, app_secret: str) -> bool:
    """Every POST is signed by Meta with the app secret (X-Hub-Signature-256: sha256=<hex>)."""
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header.removeprefix("sha256="), expected)


def incoming(payload: dict) -> Iterator[tuple[dict, str]]:
    """(message, sender number) for each user message in a webhook payload. Delivery statuses are skipped."""
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            for msg in value.get("messages") or []:
                if msg.get("from") and msg.get("id"):
                    yield msg, msg["from"]


class _Seen:
    """Meta may deliver the same message twice; answer it once (per server instance)."""

    def __init__(self, size: int = 1000):
        self.size, self._ids, self._lock = size, OrderedDict(), threading.Lock()

    def first(self, message_id: str) -> bool:
        with self._lock:
            if message_id in self._ids:
                return False
            self._ids[message_id] = True
            while len(self._ids) > self.size:
                self._ids.popitem(last=False)
            return True


SEEN = _Seen()


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name) or default)
    except ValueError:
        return default


def reminder_template() -> tuple[str, str] | None:
    """(template name, language code) when reminders are switched on, else None."""
    name = (os.getenv("WHATSAPP_REMINDER_TEMPLATE") or "").strip()
    return (name, (os.getenv("WHATSAPP_REMINDER_LANG") or "en").strip()) if name else None


def default_bot(cfg: WhatsAppConfig) -> Bot:
    """The real bill reader, answerer, server voice (ElevenLabs when its key is set) and storage (when set up)."""
    from ..answer import answer_question
    from ..extract import extract_bill
    from ..imaging import prepare_image
    from ..speech import providers as voice

    def read_bill(data: bytes):
        return extract_bill(prepare_image(data))

    def speak(text: str, lang: str = "ur-PK") -> bytes | None:
        clip = voice.speak(text, lang)
        return clip.data if clip else None

    def answer(ext, question: str) -> str:
        return answer_question(ext, question)["answer"]

    def transcribe(audio: bytes) -> str | None:
        return voice.transcribe(audio, "ur-PK")

    limits = {"bills": _int_env("WHATSAPP_DAILY_BILLS", 5), "questions": _int_env("WHATSAPP_DAILY_QUESTIONS", 20)}
    store = load_store(cfg.app_secret)
    return Bot(read_bill, speak, DailyCap(limits["bills"]), store=store, answer=answer,
               transcribe=transcribe if voice.can_transcribe() else None,
               reminders_on=reminder_template() is not None, limits=limits)


_bot: Bot | None = None


def process(payload: dict, cfg: WhatsAppConfig, graph: Graph | None = None, bot: Bot | None = None) -> int:
    """Answer every new message in the payload. Returns how many messages were answered."""
    global _bot
    graph = graph or Graph(cfg)
    if bot is None:
        _bot = _bot or default_bot(cfg)
        bot = _bot
    done = 0
    for msg, sender in incoming(payload):
        if not SEEN.first(msg["id"]):
            continue
        try:
            graph.mark_read(msg["id"])
        except GraphError:
            pass  # ticks are nice to have
        for reply in bot.handle(msg, sender, graph.download_media):
            try:
                if reply.kind == "audio":
                    graph.send_audio(sender, graph.upload_audio(reply.audio))
                else:
                    graph.send_text(sender, reply.text, reply_to=msg["id"])
            except GraphError as exc:
                log.warning("WhatsApp send failed: %s", exc)
        done += 1
    return done


def send_reminders(cfg: WhatsAppConfig, store, graph: Graph | None = None, today: date | None = None) -> dict:
    """Daily cron (vercel.json): send each reminder due today or earlier, once, with the approved template.

    Template body, 3 values: provider, amount to pay, due date (see WHATSAPP.md)."""
    from ..presentation import nice_date
    tpl = reminder_template()
    if tpl is None or store is None:
        return {"sent": 0, "skipped": "reminders off"}
    graph, today = graph or Graph(cfg), today or date.today()
    sent = failed = 0
    for key, record in store.due_reminders(today):
        if record:
            l1 = (record.get("bill") or {}).get("level1") or {}
            amount = l1.get("payable_within_due_date")
            params = [l1.get("provider") or "electricity",
                      f"Rs {round(amount):,}" if isinstance(amount, (int, float)) else "the amount on your bill",
                      nice_date(l1.get("due_date")) if l1.get("due_date") else "soon"]
            try:
                graph.send_template(record["number"], tpl[0], tpl[1], params)
                sent += 1
            except GraphError as exc:
                failed += 1
                log.warning("Reminder failed: %s", exc)
        store.reminder_sent(key)  # sent, failed or expired: never retried, never sent twice
    return {"sent": sent, "failed": failed}
