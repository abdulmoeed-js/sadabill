"""Settings for running SadaBill as a hosted web app (for example on Streamlit Community Cloud).

Locally nothing here changes behaviour. On a host:
- Root-level Streamlit secrets (ANTHROPIC_API_KEY, SADABILL_PUBLIC, ...) are copied into the environment,
  so the same get_settings() works with a secrets file instead of source/.env.
- SADABILL_PUBLIC=1 hides the batch tab (it reads and writes server folders) and the training-bill picker,
  and caps how many bills and questions one visit can send to the API, so a shared link can't run up cost.
- SADABILL_PASSCODE, if set, asks for a passcode before the app shows anything.
"""

from __future__ import annotations

import hmac
import os
from typing import Any, Mapping

from sadabill.config import ConfigError

ENV_KEYS = ("ANTHROPIC_API_KEY", "EXTRACTION_MODEL", "EXTRACTION_EFFORT", "ANSWER_MODEL", "ANSWER_EFFORT",
            "ENABLE_REFUSAL_FALLBACK", "SADABILL_PUBLIC", "SADABILL_PASSCODE", "SADABILL_MAX_READS",
            "SADABILL_MAX_QUESTIONS")


def load_secrets_into_env(secrets: Mapping[str, Any] | None) -> None:
    """Copy known root-level secrets into os.environ without overriding values already set."""
    if not secrets:
        return
    for key in ENV_KEYS:
        try:
            value = secrets.get(key)
        except Exception:  # noqa: BLE001 - st.secrets raises when no secrets file exists
            return
        if value is not None and key not in os.environ:
            os.environ[key] = str(value)


def public_mode() -> bool:
    return os.getenv("SADABILL_PUBLIC", "").strip().lower() in {"1", "true", "yes", "on"}


def passcode() -> str | None:
    value = os.getenv("SADABILL_PASSCODE", "").strip()
    return value or None


def passcode_ok(entered: str | None) -> bool:
    expected = passcode()
    return expected is None or (entered is not None and hmac.compare_digest(entered.strip(), expected))


def limit(name: str, default: int) -> int:
    try:
        return max(0, int(os.getenv(name, str(default))))
    except ValueError:
        return default


def check_budget(state: dict, kind: str) -> None:
    """Count one use of `kind` ("reads" or "questions") for this visit; raise once the public cap is reached."""
    if not public_mode():
        return
    caps = {"reads": limit("SADABILL_MAX_READS", 6), "questions": limit("SADABILL_MAX_QUESTIONS", 20)}
    used = state.get(f"budget_{kind}", 0)
    if used >= caps[kind]:
        what = "bill readings" if kind == "reads" else "questions"
        raise ConfigError(f"This shared demo allows {caps[kind]} {what} per visit, and they're used up. "
                          "Run SadaBill locally (see the README) for unlimited use.")
    state[f"budget_{kind}"] = used + 1
