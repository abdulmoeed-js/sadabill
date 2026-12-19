"""What the WhatsApp bot remembers, and for how long (Abdul's decision, 19 Dec 2026: minimal data, 30 days).

Kept per user, under a key made from their number with a secret (the database key isn't the number):
- their number (needed to send a reminder),
- the last bill's facts as SadaBill computed them (no photo, no name, address or reference number),
- whether they asked for a due-date reminder.
Every save sets the record to delete itself 30 days later (Redis TTL). DELETE or STOP erases it at once.

Backed by Upstash Redis over its REST API (Vercel Marketplace, free tier), standard library only. Env:
KV_REST_API_URL + KV_REST_API_TOKEN (Vercel's names) or UPSTASH_REDIS_REST_URL + UPSTASH_REDIS_REST_TOKEN.
MemoryStore is the same thing in a dict, for tests.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from typing import Any

TTL_SECONDS = 30 * 24 * 3600
REMIND_SET = "sb:remind"
TIMEOUT = 10


class StoreError(RuntimeError):
    pass


def _day_number(d: date) -> int:
    return d.toordinal()


class BaseStore:
    """The bot's view of storage. Subclasses implement _cmd / _pipeline (Redis commands)."""

    def __init__(self, secret: str):
        self._secret = secret.encode()

    def key_for(self, number: str) -> str:
        return "sb:u:" + hmac.new(self._secret, number.encode(), hashlib.sha256).hexdigest()[:32]

    # -- user record ---------------------------------------------------------------------------
    def load(self, number: str) -> dict | None:
        raw = self._cmd("GET", self.key_for(number))
        return json.loads(raw) if raw else None

    def _load_key(self, key: str) -> dict | None:
        raw = self._cmd("GET", key)
        return json.loads(raw) if raw else None

    def save_bill(self, number: str, bill: dict) -> None:
        """Keep this bill for 30 days from now. A new bill replaces the old one and cancels its reminder."""
        key = self.key_for(number)
        record = {"number": number, "bill": bill, "saved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "remind_on": None}
        self._pipeline([["SET", key, json.dumps(record, ensure_ascii=False), "EX", str(TTL_SECONDS)],
                        ["ZREM", REMIND_SET, key]])

    def set_reminder(self, number: str, remind_on: date) -> bool:
        key = self.key_for(number)
        record = self._load_key(key)
        if not record:
            return False
        record["remind_on"] = remind_on.isoformat()
        ttl = self._cmd("TTL", key)
        ttl = int(ttl) if ttl and int(ttl) > 0 else TTL_SECONDS
        self._pipeline([["SET", key, json.dumps(record, ensure_ascii=False), "EX", str(ttl)],
                        ["ZADD", REMIND_SET, str(_day_number(remind_on)), key]])
        return True

    def delete(self, number: str) -> None:
        key = self.key_for(number)
        self._pipeline([["DEL", key], ["ZREM", REMIND_SET, key]])

    # -- reminders (daily cron) ----------------------------------------------------------------
    def due_reminders(self, today: date) -> list[tuple[str, dict | None]]:
        keys = self._cmd("ZRANGEBYSCORE", REMIND_SET, "0", str(_day_number(today))) or []
        return [(k, self._load_key(k)) for k in keys]

    def reminder_sent(self, key: str) -> None:
        record = self._load_key(key)
        cmds = [["ZREM", REMIND_SET, key]]
        if record:
            record["remind_on"] = None
            ttl = self._cmd("TTL", key)
            if ttl and int(ttl) > 0:
                cmds.append(["SET", key, json.dumps(record, ensure_ascii=False), "EX", str(int(ttl))])
        self._pipeline(cmds)

    # -- daily caps, shared by every server instance -------------------------------------------
    def take(self, kind: str, number: str, limit: int, today: date) -> bool:
        tag = hmac.new(self._secret, number.encode(), hashlib.sha256).hexdigest()[:16]
        key = f"sb:cap:{kind}:{today.isoformat()}:{tag}"
        used, _ = self._pipeline([["INCR", key], ["EXPIRE", key, str(2 * 24 * 3600)]])
        return int(used) <= limit

    # -- transport -------------------------------------------------------------------------------
    def _cmd(self, *args: str) -> Any:
        raise NotImplementedError

    def _pipeline(self, cmds: list[list[str]]) -> list[Any]:
        raise NotImplementedError


class RedisStore(BaseStore):
    def __init__(self, url: str, token: str, secret: str):
        super().__init__(secret)
        self.url, self._token = url.rstrip("/"), token

    def _post(self, path: str, body: Any) -> Any:
        req = urllib.request.Request(self.url + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Authorization": f"Bearer {self._token}",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as exc:
            raise StoreError(f"Redis {exc.code}: {exc.read()[:200].decode('utf-8', 'replace')}") from None
        except urllib.error.URLError as exc:
            raise StoreError(f"Redis unreachable: {exc.reason}") from None

    def _cmd(self, *args: str) -> Any:
        out = self._post("", list(args))
        if "error" in out:
            raise StoreError(out["error"])
        return out.get("result")

    def _pipeline(self, cmds: list[list[str]]) -> list[Any]:
        out = self._post("/pipeline", cmds)
        errors = [o["error"] for o in out if "error" in o]
        if errors:
            raise StoreError("; ".join(errors))
        return [o.get("result") for o in out]


class MemoryStore(BaseStore):
    """A tiny Redis in a dict (GET SET EX TTL DEL INCR EXPIRE ZADD ZREM ZRANGEBYSCORE), for tests."""

    def __init__(self, secret: str = "test", clock=time.time):
        super().__init__(secret)
        self.clock, self.data, self.expiry, self.zset, self._lock = clock, {}, {}, {}, threading.Lock()

    def _alive(self, key: str) -> bool:
        if key in self.expiry and self.expiry[key] <= self.clock():
            self.data.pop(key, None)
            self.expiry.pop(key, None)
        return key in self.data

    def _cmd(self, op: str, *a: str) -> Any:
        with self._lock:
            if op == "GET":
                return self.data.get(a[0]) if self._alive(a[0]) else None
            if op == "SET":
                self.data[a[0]] = a[1]
                if len(a) > 3 and a[2] == "EX":
                    self.expiry[a[0]] = self.clock() + int(a[3])
                return "OK"
            if op == "TTL":
                if not self._alive(a[0]):
                    return -2
                return int(self.expiry[a[0]] - self.clock()) if a[0] in self.expiry else -1
            if op == "DEL":
                self.expiry.pop(a[0], None)
                return 1 if self.data.pop(a[0], None) is not None else 0
            if op == "INCR":
                self.data[a[0]] = str(int(self.data.get(a[0]) or 0) + 1) if self._alive(a[0]) else "1"
                return int(self.data[a[0]])
            if op == "EXPIRE":
                self.expiry[a[0]] = self.clock() + int(a[1])
                return 1
            if op == "ZADD":
                self.zset[a[2]] = float(a[1])
                return 1
            if op == "ZREM":
                return 1 if self.zset.pop(a[1], None) is not None else 0
            if op == "ZRANGEBYSCORE":
                lo, hi = float(a[1]), float(a[2])
                return [k for k, s in sorted(self.zset.items(), key=lambda kv: kv[1]) if lo <= s <= hi]
        raise StoreError(f"unsupported {op}")

    def _pipeline(self, cmds: list[list[str]]) -> list[Any]:
        return [self._cmd(*c) for c in cmds]


def load_store(secret: str) -> BaseStore | None:
    """The Redis store when its two variables are set, else None (the bot then keeps nothing)."""
    url = (os.getenv("KV_REST_API_URL") or os.getenv("UPSTASH_REDIS_REST_URL") or "").strip()
    token = (os.getenv("KV_REST_API_TOKEN") or os.getenv("UPSTASH_REDIS_REST_TOKEN") or "").strip()
    return RedisStore(url, token, secret) if url and token else None
