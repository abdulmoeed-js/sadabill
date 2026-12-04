"""Personal-identifier scrubbing for answers and logs.

The Level 1 schema has no identifier fields, so extraction output cannot carry PII by design.
This module is a second line of defence for free text (answers, log lines).
"""

from __future__ import annotations

import re

# CNIC: 12345-1234567-1 (with or without dashes)
_CNIC = re.compile(r"\b\d{5}-?\d{7}-?\d\b")
# Reference / account / consumer / meter numbers: long digit runs, optionally spaced or dashed
_LONG_ID = re.compile(r"\b\d(?:[ -]?\d){9,}\b")
# Phone numbers like 0300-1234567 or +92 300 1234567
_PHONE = re.compile(r"(?:\+92[ -]?|\b0)3\d{2}[ -]?\d{7}\b")

REDACTED = "[redacted]"


def scrub(text: str) -> str:
    if not text:
        return text
    text = _CNIC.sub(REDACTED, text)
    text = _PHONE.sub(REDACTED, text)
    text = _LONG_ID.sub(REDACTED, text)
    return text


def find_pii(text: str) -> list[str]:
    """Return suspicious identifier-like substrings (used by the output validator)."""
    hits: list[str] = []
    for pattern in (_CNIC, _PHONE, _LONG_ID):
        hits.extend(m.group(0) for m in pattern.finditer(text or ""))
    return hits
