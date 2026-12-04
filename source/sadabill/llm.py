"""Thin wrapper around the Anthropic Messages API.

Every call is appended to <log_dir>/llm_calls.jsonl so the LLM trajectory can be submitted.
Images are never written to the log (only their SHA-256), and text is PII-scrubbed.
"""

from __future__ import annotations

import json
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import anthropic

from .config import ConfigError, Settings, get_settings
from .pii import scrub


class ModelError(RuntimeError):
    """A model call failed in a way the user should see (auth, rate limit, network, refusal)."""


_log_lock = threading.Lock()
_client_cache: dict[str, anthropic.Anthropic] = {}


def get_client(settings: Settings | None = None) -> anthropic.Anthropic:
    settings = settings or get_settings()
    key = settings.require_api_key()
    if key not in _client_cache:
        _client_cache[key] = anthropic.Anthropic(api_key=key, max_retries=3, timeout=300.0)
    return _client_cache[key]


def _loggable_content(content: Any) -> Any:
    """Replace image bytes with a placeholder and scrub text before logging."""
    if isinstance(content, str):
        return scrub(content)
    if isinstance(content, list):
        out = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "image":
                out.append({"type": "image", "note": block.get("_log_note", "<image omitted>")})
            elif isinstance(block, dict) and block.get("type") == "text":
                out.append({"type": "text", "text": scrub(block.get("text", ""))})
            elif isinstance(block, dict):
                out.append({k: (scrub(v) if isinstance(v, str) else v) for k, v in block.items()})
            elif hasattr(block, "model_dump"):  # SDK content blocks echoed back in tool loops
                data = block.model_dump(exclude_none=True)
                data.pop("signature", None)
                data.pop("data", None)
                if "text" in data:
                    data["text"] = scrub(data["text"])
                out.append(data)
            else:
                out.append(str(block))
        return out
    return content


def _strip_private_keys(messages: list[dict]) -> list[dict]:
    """Remove our private _log_note keys before sending to the API."""
    clean = []
    for message in messages:
        content = message["content"]
        if isinstance(content, list):
            content = [
                {k: v for k, v in block.items() if not k.startswith("_")} if isinstance(block, dict) else block
                for block in content
            ]
        clean.append({**message, "content": content})
    return clean


def log_call(record: dict, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    path = settings.log_dir / "llm_calls.jsonl"
    line = json.dumps(record, ensure_ascii=False, default=str)
    with _log_lock, path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _response_to_dict(response: Any) -> list[dict]:
    blocks = []
    for block in response.content:
        btype = getattr(block, "type", "unknown")
        if btype == "text":
            blocks.append({"type": "text", "text": scrub(block.text)})
        elif btype == "tool_use":
            blocks.append({"type": "tool_use", "name": block.name, "input": block.input, "id": block.id})
        else:
            blocks.append({"type": btype})
    return blocks


def call_model(
    *,
    purpose: str,
    model: str,
    messages: list[dict],
    system: str | None = None,
    max_tokens: int = 16000,
    effort: str | None = None,
    output_schema: dict | None = None,
    tools: list[dict] | None = None,
    refusal_fallback: bool = False,
    settings: Settings | None = None,
    log_extra: dict | None = None,
) -> Any:
    """Make one Messages API call, log it, and map SDK errors to ModelError / ConfigError."""
    settings = settings or get_settings()
    client = get_client(settings)

    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": _strip_private_keys(messages),
    }
    if system:
        kwargs["system"] = system
    output_config: dict[str, Any] = {}
    if effort:
        output_config["effort"] = effort
    if output_schema:
        output_config["format"] = {"type": "json_schema", "schema": output_schema}
    if output_config:
        kwargs["output_config"] = output_config
    if tools:
        kwargs["tools"] = tools

    call_id = str(uuid.uuid4())
    started = time.time()
    record: dict[str, Any] = {
        "id": call_id,
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": purpose,
        "model": model,
        "effort": effort,
        "system": scrub(system or ""),
        "messages": [{"role": m["role"], "content": _loggable_content(m["content"])} for m in messages],
        "tools": [t.get("name") for t in tools or []],
        "structured_output": bool(output_schema),
        **(log_extra or {}),
    }

    try:
        if refusal_fallback:
            try:
                response = client.beta.messages.create(
                    **kwargs, betas=["server-side-fallback-2026-07-01"], fallbacks="default"
                )
            except anthropic.BadRequestError as exc:
                # Older accounts/models may not accept the fallback beta: retry without it.
                if "fallback" not in str(exc).lower():
                    raise
                response = client.messages.create(**kwargs)
        else:
            response = client.messages.create(**kwargs)
    except ConfigError:
        raise
    except anthropic.AuthenticationError as exc:
        record.update(error="authentication", elapsed_s=round(time.time() - started, 2))
        log_call(record, settings)
        raise ModelError("The Anthropic API key was rejected. Check ANTHROPIC_API_KEY in source/.env.") from exc
    except anthropic.RateLimitError as exc:
        record.update(error="rate_limit", elapsed_s=round(time.time() - started, 2))
        log_call(record, settings)
        raise ModelError("The model is rate limited right now. Wait a minute and try again.") from exc
    except anthropic.APIConnectionError as exc:
        record.update(error="connection", elapsed_s=round(time.time() - started, 2))
        log_call(record, settings)
        raise ModelError("Could not reach the Anthropic API. Check your internet connection.") from exc
    except anthropic.APIStatusError as exc:
        record.update(error=f"status_{exc.status_code}", detail=str(exc)[:500], elapsed_s=round(time.time() - started, 2))
        log_call(record, settings)
        raise ModelError(f"The model returned an error ({exc.status_code}). Try again shortly.") from exc

    usage = getattr(response, "usage", None)
    record.update(
        elapsed_s=round(time.time() - started, 2),
        served_by=getattr(response, "model", model),
        stop_reason=response.stop_reason,
        response=_response_to_dict(response),
        usage={
            "input_tokens": getattr(usage, "input_tokens", None),
            "output_tokens": getattr(usage, "output_tokens", None),
        },
    )
    log_call(record, settings)

    if response.stop_reason == "refusal":
        raise ModelError("The model declined to process this request.")
    return response


def response_text(response: Any) -> str:
    return "".join(b.text for b in response.content if getattr(b, "type", None) == "text").strip()
