"""
Purpose: Build the Supabase client from application settings.
Inputs:  app.core.config.get_settings() -> SUPABASE_URL, SUPABASE_KEY, DEMO_MODE.
Outputs: get_supabase() -> Client | None.

Contract: returns None when the product is running without a real database - in
DEMO_MODE, or when credentials are not configured. Callers (see repositories.py)
treat a None client as "use the in-memory demo backend", so a live demo never
needs a Supabase connection.
"""
from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import get_settings

if TYPE_CHECKING:  # import only for type checkers, never required at runtime
    from supabase import Client


@lru_cache
def get_supabase() -> "Client | None":
    """Return a cached Supabase client, or None when running without a database."""
    settings = get_settings()

    if settings.DEMO_MODE:
        return None
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        return None

    from supabase import create_client

    return create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
