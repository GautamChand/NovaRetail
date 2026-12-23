"""
NovaRetail — Application Configuration

CONCEPT: 12-Factor App Configuration
  Secrets and environment-specific settings (DB URLs, JWT keys, debug flags)
  must NEVER be hardcoded in source code. Instead, we load them from
  environment variables using Pydantic's BaseSettings, which automatically:
    1. Reads from OS environment variables (e.g., Docker Compose `environment:`)
    2. Falls back to `.env` file if present
    3. Validates types (int, bool, str) at startup — failing fast if invalid
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed, validated application settings loaded from environment variables."""

    # Application
    app_name: str = "NovaRetail Intelligence Platform"
    app_version: str = "0.1.0"
    debug: bool = True
    log_level: str = "INFO"

    # Database
    database_url: str = (
        "postgresql://novaretail:novaretail_secret@localhost:5433/novaretail_db"
    )

    # JWT Authentication
    secret_key: str = "dev-super-secret-key-change-in-production-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # CORS
    frontend_url: str = "http://localhost:5173"

    # LLM Provider (Phase 7)
    llm_provider: str = "mock"
    llm_api_key: str = ""
    llm_model: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance so .env isn't re-parsed on every call."""
    return Settings()


settings = get_settings()
