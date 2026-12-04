"""Level 1 extraction: bill image -> vision model (structured output) -> normaliser -> Level 1 JSON.

Results are cached on disk by image hash + model + prompt hash, so re-runs reuse saved JSON and
judges can regenerate the CSVs without re-reading every bill.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .checks import hard_failures, run_checks
from .config import Settings, get_settings, load_prompt
from .imaging import PreparedImage
from .llm import ModelError, call_model, response_text
from .schema import EXTRACTION_SCHEMA, build_history, build_level1, validate_level1


class NotABillError(ValueError):
    """The image is readable but the model says it is not a KE / LESCO / IESCO bill."""


@dataclass
class Extraction:
    level1: dict[str, Any]
    history: list[dict[str, Any]]
    other_facts: list[dict[str, str]]
    notes: str
    image_quality: str
    raw: dict[str, Any]
    checks: list[dict[str, Any]] = field(default_factory=list)
    attempts: int = 1
    from_cache: bool = False

    def to_json(self) -> dict[str, Any]:
        return {
            "level1": self.level1,
            "history": self.history,
            "other_facts": self.other_facts,
            "notes": self.notes,
            "image_quality": self.image_quality,
            "raw": self.raw,
            "checks": self.checks,
            "attempts": self.attempts,
        }

    @property
    def flagged(self) -> list[dict[str, Any]]:
        """Checks that still fail after the retry (shown to the user, never silently fixed)."""
        return [c for c in self.checks if not c["ok"]]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Extraction":
        return cls(
            level1=data["level1"],
            history=data.get("history", []),
            other_facts=data.get("other_facts", []),
            notes=data.get("notes", ""),
            image_quality=data.get("image_quality", "good"),
            raw=data.get("raw", {}),
            checks=data.get("checks", []),
            attempts=data.get("attempts", 1),
            from_cache=True,
        )


def prompt_fingerprint() -> str:
    parts = [
        load_prompt("extraction_system.md"),
        load_prompt("extraction_user.md"),
        load_prompt("extraction_retry.md"),
        json.dumps(EXTRACTION_SCHEMA, sort_keys=True),
    ]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:12]


def _cache_path(settings: Settings, image: PreparedImage) -> Path:
    model = settings.extraction_model.replace("/", "_")
    return settings.cache_dir / "extractions" / f"{image.sha256[:24]}__{model}__{prompt_fingerprint()}.json"


def _read_bill(
    image: PreparedImage, settings: Settings, user_text: str, purpose: str, bill_id: str | None
) -> dict[str, Any]:
    response = call_model(
        purpose=purpose,
        model=settings.extraction_model,
        system=load_prompt("extraction_system.md"),
        messages=[{"role": "user", "content": [image.content_block(), {"type": "text", "text": user_text}]}],
        max_tokens=16000,
        effort=settings.extraction_effort,
        output_schema=EXTRACTION_SCHEMA,
        refusal_fallback=settings.enable_refusal_fallback,
        settings=settings,
        log_extra={"bill_id": bill_id, "image_sha256": image.sha256[:16]},
    )
    if response.stop_reason == "max_tokens":
        raise ModelError("The model's answer was cut off while reading the bill. Try again.")
    text = response_text(response)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ModelError("The model returned an unreadable result for this bill. Try again.") from exc


def _to_extraction(raw: dict[str, Any]) -> Extraction:
    return Extraction(
        level1=build_level1(raw),
        history=build_history(raw),
        other_facts=[f for f in raw.get("other_printed_facts") or [] if f.get("label")],
        notes=raw.get("notes") or "",
        image_quality=raw.get("image_quality") or "good",
        raw=raw,
    )


def extract_bill(
    image: PreparedImage,
    *,
    bill_id: str | None = None,
    settings: Settings | None = None,
    use_cache: bool = True,
) -> Extraction:
    settings = settings or get_settings()
    cache_file = _cache_path(settings, image)
    if use_cache and cache_file.exists():
        return Extraction.from_json(json.loads(cache_file.read_text(encoding="utf-8")))

    raw = _read_bill(image, settings, load_prompt("extraction_user.md"), "extract", bill_id)
    if not raw.get("is_electricity_bill", True):
        raise NotABillError(
            "This image doesn't look like a K-Electric, LESCO or IESCO electricity bill. Upload a bill image."
        )
    extraction = _to_extraction(raw)
    results = run_checks(extraction.level1)

    failures = hard_failures(results)
    if failures:
        # One retry: show the model what didn't add up and ask it to re-read. Never patch values in code.
        retry_text = load_prompt("extraction_retry.md").format(
            problems="\n".join(f"- {f.message}" for f in failures),
            previous=json.dumps(raw, ensure_ascii=False),
        )
        try:
            retry_raw = _read_bill(image, settings, retry_text, "extract_retry", bill_id)
        except ModelError:
            retry_raw = None
        if retry_raw and retry_raw.get("is_electricity_bill", True):
            retry = _to_extraction(retry_raw)
            retry_results = run_checks(retry.level1)
            if len(hard_failures(retry_results)) <= len(failures):
                extraction, results = retry, retry_results
        extraction.attempts = 2

    extraction.checks = [r.to_dict() for r in results]

    problems = validate_level1(extraction.level1)
    if problems:  # build_level1 guarantees the schema, so this only fires on a code bug
        raise ModelError("Internal schema error: " + "; ".join(problems))

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(extraction.to_json(), ensure_ascii=False, indent=2), encoding="utf-8")
    return extraction
