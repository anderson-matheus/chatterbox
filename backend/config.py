"""Application configuration loaded from environment variables.

All settings come from the environment (a local ``.env`` file is loaded
automatically by pydantic-settings for bare-metal dev). Inside docker-compose the
values are injected by the compose file. Keeping everything in env means swapping
the LLM provider or the Mongo host requires zero code changes.

``get_settings`` is cached so the ``.env`` file is read once; it doubles as a
FastAPI dependency that tests can override via ``app.dependency_overrides``.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # MongoDB. Default targets a locally-running mongo; docker-compose overrides
    # MONGO_URL with the service-name host (mongodb://mongodb:27017).
    mongo_url: str = "mongodb://localhost:27017"
    mongo_db: str = Field(default="chatterbox", alias="MONGODB_DB")

    # LLM (Groq by default — OpenAI-compatible endpoint). To swap providers,
    # change only these three values (e.g. Ollama: base_url=http://host:11434/v1).
    # Accept GROQ_API_KEY or LLM_API_KEY; default to "" so importing needs no key.
    llm_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("GROQ_API_KEY", "LLM_API_KEY"),
    )
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"

    # Generation tuning. Lower temperature → more focused/assertive/consistent
    # replies; max_tokens bounds the response length. timeout/max_retries make the
    # OpenAI SDK resilient to transient Groq errors (429/5xx auto-retry w/ backoff).
    llm_temperature: float = 0.5
    llm_max_tokens: int = 512
    llm_timeout: float = 30.0
    llm_max_retries: int = 2

    # CORS — the React dev origin(s) allowed to call this API. Stored as a
    # comma-separated env var. NoDecode disables pydantic's default JSON parsing of
    # complex types so we can split on commas ourselves (a.com,b.com would
    # otherwise raise as invalid JSON).
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )

    # Max messages of history sent to the LLM / returned by /chat/history.
    history_limit: int = 50

    # Prompt-injection defenses (input tripwire + output guard). Toggle for demos/tests.
    injection_guard_enabled: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [o.strip() for o in value.split(",") if o.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Module-level singleton for non-request-scoped modules (db, llm, repository).
settings = get_settings()
