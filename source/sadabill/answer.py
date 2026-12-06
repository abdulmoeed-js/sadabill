"""Level 2 answers: question + facts (computed in Python) -> answer model with a calculator tool -> answer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .config import Settings, get_settings, load_prompt
from .extract import Extraction
from .facts import compute_facts, safe_eval
from .llm import ModelError, call_model, response_text
from .pii import scrub

MAX_TOOL_ROUNDS = 6

CALCULATOR_TOOL = {
    "name": "calculate",
    "description": (
        "Evaluate an arithmetic expression exactly, in Python. Use it for every sum, difference, average, "
        "percentage or estimate that is not already in the facts. Write plain numbers without thousands "
        "separators. Supports + - * / ** %, parentheses, and round(), abs(), min(), max(), sum([...]), len([...]). "
        "Example: round(569.62 / 3430.24 * 100, 2)"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "The arithmetic expression to evaluate."},
            "purpose": {"type": "string", "description": "What this calculation is for, in a few words."},
        },
        "required": ["expression", "purpose"],
        "additionalProperties": False,
    },
    "strict": True,
}


def facts_for(extraction: Extraction) -> dict[str, Any]:
    return compute_facts(extraction.level1, extraction.history, extraction.other_facts)


def _fingerprint(settings: Settings, facts: dict, question: str) -> str:
    parts = [
        settings.answer_model,
        load_prompt("answer_system.md"),
        load_prompt("answer_user.md"),
        json.dumps(CALCULATOR_TOOL, sort_keys=True),
        json.dumps(facts, sort_keys=True, default=str),
        question.strip(),
    ]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:24]


def _cache_path(settings: Settings, key: str) -> Path:
    return settings.cache_dir / "answers" / f"{key}.json"


def _run_tool(block: Any) -> dict[str, Any]:
    expression = (block.input or {}).get("expression", "")
    try:
        value = safe_eval(expression)
        content = json.dumps({"expression": expression, "result": round(value, 6) if isinstance(value, float) else value})
        return {"type": "tool_result", "tool_use_id": block.id, "content": content}
    except Exception as exc:  # noqa: BLE001 - any bad expression is reported back to the model
        return {"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {exc}", "is_error": True}


def answer_question(
    extraction: Extraction,
    question: str,
    *,
    bill_id: str | None = None,
    settings: Settings | None = None,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Return {"answer": str, "calculations": [...], "facts": {...}, "from_cache": bool}."""
    settings = settings or get_settings()
    question = (question or "").strip()
    if not question:
        raise ValueError("Type a question about the bill.")
    facts = facts_for(extraction)
    key = _fingerprint(settings, facts, question)
    cache_file = _cache_path(settings, key)
    if use_cache and cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        return {**cached, "facts": facts, "from_cache": True}

    user_text = load_prompt("answer_user.md").format(
        facts=json.dumps(facts, ensure_ascii=False, indent=1, default=str), question=question
    )
    messages: list[dict[str, Any]] = [{"role": "user", "content": [{"type": "text", "text": user_text}]}]
    calculations: list[dict[str, Any]] = []

    for round_no in range(MAX_TOOL_ROUNDS + 1):
        response = call_model(
            purpose="answer",
            model=settings.answer_model,
            system=load_prompt("answer_system.md"),
            messages=messages,
            max_tokens=8000,
            effort=settings.answer_effort,
            tools=[CALCULATOR_TOOL],
            settings=settings,
            log_extra={"bill_id": bill_id, "question": question, "round": round_no},
        )
        tool_uses = [b for b in response.content if getattr(b, "type", None) == "tool_use"]
        if response.stop_reason != "tool_use" or not tool_uses:
            break
        results = [_run_tool(b) for b in tool_uses]
        for b, r in zip(tool_uses, results):
            calculations.append({"expression": b.input.get("expression"), "purpose": b.input.get("purpose"),
                                 "result": r["content"]})
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": results})
    else:
        raise ModelError("The model used too many calculation steps for this question. Try rephrasing it.")

    answer = scrub(response_text(response)).replace("**", "").strip()
    if not answer:
        raise ModelError("The model returned an empty answer. Try again.")
    record = {"question": question, "answer": answer, "calculations": calculations}
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return {**record, "facts": facts, "from_cache": False}
