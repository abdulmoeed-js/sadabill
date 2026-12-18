"""Streamlit wrappers for the speech building blocks: speak-in (mic), listen buttons, inline say buttons.

    from sadabill.speech import st_widgets as sw
    heard = sw.mic_input("ask_mic")                 # -> Heard(text, lang) once per new utterance, else None
    sw.listen([Listen(story, "ur-PK", "سنیں", solid=True)])
    sw.enable_say_buttons(); st.markdown(say_button(...), unsafe_allow_html=True)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from . import providers
from .html import SAY_CSS, Listen, listen_buttons, say_script

MIC_FRONTEND = Path(__file__).parent / "mic_component"
# Hosted behind index.py (Vercel), the page is served by a plain route so any instance can answer (see upload.py).
_MIC_URL = os.getenv("SADABILL_MIC_URL")
_mic = (components.declare_component("sb_mic", url=_MIC_URL) if _MIC_URL
        else components.declare_component("sb_mic", path=str(MIC_FRONTEND)))


@dataclass(frozen=True)
class Heard:
    text: str
    lang: str


def mic_input(key: str, lang: str = "ur-PK", *, allow_switch: bool = True, labels: dict | None = None) -> Heard | None:
    """A "speak your question" button. Returns what was heard, once per new utterance (None on other reruns).

    Uses the browser's speech recognition. Where a browser has none, and a server speech-to-text is set up
    (providers.can_transcribe), it shows a recorder instead; otherwise a one-line hint to use the keyboard mic.
    labels: {"ur": {"ask": ..., "listening": ...}, "en": {...}} to change the button's words."""
    value = _mic(key=key, lang=lang, allow_switch=allow_switch, labels=labels or {}, default=None)
    seen = f"_{key}_seen"
    if isinstance(value, dict) and value.get("unsupported"):
        return _recorder_fallback(key, lang)
    if not isinstance(value, dict) or not isinstance(value.get("text"), str) or not value["text"].strip():
        return None
    if st.session_state.get(seen) == value.get("nonce"):
        return None
    st.session_state[seen] = value.get("nonce")
    return Heard(text=value["text"].strip()[:500], lang=str(value.get("lang") or lang))


def _recorder_fallback(key: str, lang: str) -> Heard | None:
    if not providers.can_transcribe():
        return None
    audio = st.audio_input("Record your question", key=f"{key}_rec")
    if audio is None:
        return None
    seen, data = f"_{key}_rec_seen", audio.getvalue()
    tag = f"{len(data)}:{hash(data[:4096])}"
    if st.session_state.get(seen) == tag:
        return None
    st.session_state[seen] = tag
    text = providers.transcribe(data, lang)
    return Heard(text=text[:500], lang=lang) if text else None


def listen(items: list[Listen], height: int = 52, theme: dict | None = None) -> None:
    """One or more listen buttons in a small frame (it grows if a fallback text has to be shown)."""
    components.html(listen_buttons(items, theme=theme), height=height)


def enable_say_buttons() -> None:
    """Add the click handler and styles for say_button() once per page. Safe to call on every rerun."""
    st.html(f"<style>{SAY_CSS}</style>{say_script()}", unsafe_allow_javascript=True)
