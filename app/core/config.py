"""Application configuration loaded from environment variables."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "Twiggy Genie Backend"
    app_env: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8001
    mcp_path: str = "/mcp"
    mcp_require_auth: bool = True
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
            "https://twiggy-genie.vercel.app",
        ]
    )
    cors_origin_regex: str | None = Field(default=r"https://.*\.vercel\.app")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                return [str(item).strip() for item in json.loads(stripped) if str(item).strip()]
            return [item.strip() for item in stripped.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        return list(value)

    # PostgreSQL primary; SQLite documented local fallback.
    database_url: str = Field(default="sqlite:///./twiggy_genie.db")

    # JWT authentication
    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-change-in-production-min-32-bytes"
    )
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = Field(
        default=60,
        validation_alias=AliasChoices(
            "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
            "ACCESS_TOKEN_EXPIRE_MINUTES",
        ),
    )

    # Commerce, confirmation & guardrail rules
    confirmation_expiry_minutes: int = 5
    order_high_value_threshold_inr: float = 2000.0
    delivery_fee_inr: float = 35.0
    free_delivery_threshold_inr: float = 499.0
    tax_rate: float = 0.05
    delivery_speed_kmph: float = 24.0
    delivery_buffer_minutes: int = 3
    default_travel_minutes: int = 12
    order_stage_interval_seconds: float = Field(
        default=2.0,
        validation_alias=AliasChoices(
            "ORDER_STAGE_INTERVAL_SECONDS",
            "ORDER_SIMULATOR_INTERVAL_SECONDS",
        ),
    )
    enable_order_lifecycle_simulator: bool = Field(
        default=True,
        validation_alias=AliasChoices(
            "ENABLE_ORDER_LIFECYCLE_SIMULATOR",
            "ORDER_SIMULATOR_ENABLED",
        ),
    )

    # Phase 3 AI Agent & LLM Configuration
    llm_provider: Literal["local", "openai", "gemini", "openai_compatible"] = "local"
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str | None = None
    mcp_server_url: str = "http://127.0.0.1:8000/mcp"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
