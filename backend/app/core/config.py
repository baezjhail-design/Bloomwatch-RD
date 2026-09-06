"""
Purpose: Single source of runtime configuration for the whole product.
Inputs:  Environment variables, optionally provided through a `.env` file at the
         monorepo root or the backend working directory. Recognised keys:
         SUPABASE_URL, SUPABASE_KEY, ENV, DEMO_MODE.
Outputs: A validated, cached `Settings` instance exposed as `settings` and via the
         `get_settings()` dependency for FastAPI routes and services.

Note: no secret has a default value here. Missing credentials resolve to empty
strings so the app still boots for local demos, and the code that needs them is
responsible for failing loudly when they are required.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .../backend/app/core/config.py -> parents[3] == monorepo root ("new bloomwatch")
_MONOREPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Typed application settings loaded once at startup."""

    model_config = SettingsConfigDict(
        env_file=(_MONOREPO_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Supabase connection (Phase 2 wires the real client).
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""

    # Runtime environment: development | staging | production.
    ENV: str = "development"

    # DEMO_MODE=True makes the product serve deterministic sample data so a live
    # demo never depends on external services or field connectivity.
    DEMO_MODE: bool = True


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (cached)."""
    return Settings()


settings = get_settings()
