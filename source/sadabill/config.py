"""Runtime settings, read from environment variables (and source/.env if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = SOURCE_DIR.parent
PROMPTS_DIR = SOURCE_DIR / "prompts"

load_dotenv(SOURCE_DIR / ".env")


class ConfigError(RuntimeError):
    """Raised when a required setting is missing or invalid."""


def _resolve(path_value: str) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else SOURCE_DIR / path


def _flag(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    model_provider: str
    extraction_model: str
    extraction_effort: str
    answer_model: str
    answer_effort: str
    api_key: str | None
    enable_refusal_fallback: bool
    cache_dir: Path
    log_dir: Path

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key) and self.api_key != "your-api-key-here"

    def require_api_key(self) -> str:
        if not self.has_api_key:
            raise ConfigError(
                "No Anthropic API key found. Copy source/.env.example to source/.env "
                "and set ANTHROPIC_API_KEY."
            )
        return self.api_key  # type: ignore[return-value]


def get_settings() -> Settings:
    provider = os.getenv("MODEL_PROVIDER", "anthropic").strip().lower()
    if provider != "anthropic":
        raise ConfigError(f"MODEL_PROVIDER={provider!r} is not supported. Use 'anthropic'.")
    return Settings(
        model_provider=provider,
        extraction_model=os.getenv("EXTRACTION_MODEL", "claude-sonnet-5-5"),
        extraction_effort=os.getenv("EXTRACTION_EFFORT", "high"),
        answer_model=os.getenv("ANSWER_MODEL", "claude-haiku-5-5"),
        answer_effort=os.getenv("ANSWER_EFFORT", "medium"),
        api_key=os.getenv("ANTHROPIC_API_KEY") or os.getenv("API_KEY"),
        enable_refusal_fallback=_flag(os.getenv("ENABLE_REFUSAL_FALLBACK"), True),
        cache_dir=_resolve(os.getenv("SADABILL_CACHE_DIR", "cache")),
        log_dir=_resolve(os.getenv("SADABILL_LOG_DIR", "trajectory")),
    )


def load_prompt(name: str) -> str:
    """Read a prompt file from source/prompts/. Prompts live in files so they ship with the submission."""
    path = PROMPTS_DIR / name
    if not path.exists():
        raise ConfigError(f"Prompt file missing: {path}")
    return path.read_text(encoding="utf-8")
