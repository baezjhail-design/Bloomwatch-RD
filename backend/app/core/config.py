"""
Purpose: Single source of runtime configuration for the whole product.
Inputs:  Environment variables, optionally provided through a `.env` file at the
         monorepo root or the backend working directory. See `.env.example` at
         the monorepo root for every recognised key and what it does.
Outputs: A validated, cached `Settings` instance exposed as `settings` and via the
         `get_settings()` dependency for FastAPI routes and services.

Note: no real secret has a default value here. Missing credentials resolve to
empty strings so the app still boots for local demos, and the code that needs
them is responsible for failing loudly when they are required. DEVICE_KEYS ships
a throwaway demo key so the simulator works out of the box; production overrides it.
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

    # Supabase connection. SUPABASE_KEY is the public anon key; SUPABASE_SERVICE_KEY
    # is the service_role key the trusted backend uses to bypass RLS. The backend
    # prefers the service key and falls back to anon (which, with RLS enabled and
    # no anon policies, can read nothing -> persistence runs local instead).
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""

    # Persistence routing:
    #   auto     -> Supabase when reachable and keyed, local store otherwise
    #               (the "offline emergency" fallback);
    #   local    -> always the local store (JSON files / in-memory);
    #   supabase -> always Supabase; fail loudly if it is unreachable.
    DB_MODE: str = "auto"

    # Runtime environment: development | staging | production.
    ENV: str = "development"

    # DEMO_MODE=True makes the product serve deterministic sample data so a live
    # demo never depends on external services or field connectivity.
    DEMO_MODE: bool = True

    # DEMO_FREEZE_CLOCK=True pins the analysis "now" to a fixed instant
    # (app.core.clock.DEMO_NOW) so a frozen demo renders identically on every
    # launch and on any calendar day. Ignored when DEMO_MODE is False.
    DEMO_FREEZE_CLOCK: bool = True

    # RUN_SIMULATOR=True lets `python main.py` start the ESP32 field simulator in
    # a background thread so the demo has live-looking telemetry with no extra
    # terminal. Read by the root launcher, not by the API.
    RUN_SIMULATOR: bool = True

    # Where the root launcher (`python main.py`) binds, and whether it opens the
    # app in the browser once ready. Not used by `uvicorn app.main:app`.
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    OPEN_BROWSER: bool = True

    # APP_WINDOW=True makes `python main.py` open the product in a native
    # application window (pywebview / the OS WebView) instead of the browser.
    # When False, OPEN_BROWSER decides between a browser tab and headless.
    # Not used by `uvicorn app.main:app`.
    APP_WINDOW: bool = True

    # FORCE_REBUILD=True makes `python main.py` run `npm run build` on every
    # launch, even when frontend/dist looks up to date. Normally the launcher
    # rebuilds only when a watched frontend source or build-config file changed
    # since the last build. Not used by `uvicorn app.main:app`.
    FORCE_REBUILD: bool = False

    # Comma-separated keys accepted on the X-Device-Key header for telemetry.
    # The default is a throwaway demo key; set real per-fleet keys in production.
    DEVICE_KEYS: str = "demo-device-key-001"

    # --- Access (farmer login / register), Phase 8.1 ---
    # ACCESS_ENCRYPTION_KEY: base64 of 32 random bytes, the AES-256-GCM key for
    # PII at rest. ACCESS_SESSION_SECRET: HMAC key for the email lookup hash and
    # the email verification link token. Both fall back to a fixed development
    # value when empty, so the app runs locally; set real values everywhere else.
    ACCESS_ENCRYPTION_KEY: str = ""
    ACCESS_SESSION_SECRET: str = ""
    ACCESS_TOKEN_TTL_HOURS: int = 168
    ACCESS_CODE_TTL_MINUTES: int = 15
    ACCESS_RESEND_COOLDOWN_MINUTES: int = 5

    # SMTP for the verification e-mail. With SMTP_HOST empty, registration
    # reports "e-mail no configurado" instead of sending.
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_STARTTLS: bool = True

    # Public base URL used to build links in outgoing e-mail.
    APP_PUBLIC_URL: str = "http://localhost:8000"

    # --- External data providers (wired when credentials arrive) ---
    NASA_POWER_ENABLED: bool = False
    SENTINEL_HUB_CLIENT_ID: str = ""
    SENTINEL_HUB_CLIENT_SECRET: str = ""
    OPERATIONAL_API_URL: str = ""
    OPERATIONAL_API_KEY: str = ""

    # Open-Meteo needs no key: hourly temperature, humidity, precipitation and
    # reference ET0. On by default -- it is the live "real-time" climate feed.
    OPEN_METEO_ENABLED: bool = True

    # Copernicus Data Space (Sentinel-2 NDVI) via OAuth client credentials. With
    # both blank the CopernicusProvider stays dormant and the factory serves
    # DemoRemoteProvider (NDVI shown as synthetic, labelled in the UI).
    COPERNICUS_CLIENT_ID: str = ""
    COPERNICUS_CLIENT_SECRET: str = ""
    COPERNICUS_TOKEN_URL: str = (
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/"
        "protocol/openid-connect/token"
    )

    # NASA GIBS near-real-time tile layers for the map (visual only, ~3 h latency).
    GIBS_ENABLED: bool = True

    # Allow scripts/seed_demo.py to write the demo dataset to Supabase even when
    # DEMO_MODE is false. Off by default so production never gets seeded by accident.
    SEED_DEMO_TO_SUPABASE: bool = False

    @property
    def device_key_set(self) -> set[str]:
        """DEVICE_KEYS parsed into a set of non-empty, trimmed keys."""
        return {key.strip() for key in self.DEVICE_KEYS.split(",") if key.strip()}

    @property
    def supabase_key_effective(self) -> str:
        """The Supabase key the backend should use: service_role if given, else anon."""
        return self.SUPABASE_SERVICE_KEY or self.SUPABASE_KEY


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (cached)."""
    return Settings()


settings = get_settings()
