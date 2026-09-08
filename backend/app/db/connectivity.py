"""
Purpose: One answer to "can the backend reach Supabase right now?" so the
         persistence layer can switch to the local store during a wifi outage
         (the offline-emergency mode) and switch back when the link returns.
Inputs:  app.core.config settings -- SUPABASE_URL, the effective key, DB_MODE.
Outputs: - online() -> bool, a short-cached reachability check;
         - status() -> dict for the /api/health "persistence" section;
         - note_supabase_failure() so a failed call downgrades the next probe.

DB_MODE forces the outcome: "local" is always offline, "supabase" is always
online (calls then fail loudly), "auto" actually probes.
"""
from __future__ import annotations

import base64
import binascii
import json
import socket
import threading
import time
from urllib.parse import urlparse

from app.core.config import get_settings

_PROBE_TIMEOUT_S = 1.5
_CACHE_TTL_S = 15.0


def _jwt_role(token: str) -> str | None:
    """Best-effort read of the `role` claim of a Supabase key (a JWT)."""
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload)).get("role")
    except (IndexError, ValueError, binascii.Error):
        return None


def key_can_write() -> bool:
    """True only when the effective Supabase key is a service_role key. An anon
    key is blocked by RLS on every write, so the account store must run local."""
    return _jwt_role(get_settings().supabase_key_effective) == "service_role"

_lock = threading.Lock()
_cached_online: bool | None = None
_cached_at = 0.0
_last_reason = "sin comprobar"


def _probe(host: str) -> bool:
    try:
        with socket.create_connection((host, 443), timeout=_PROBE_TIMEOUT_S):
            return True
    except OSError:
        return False


def _compute() -> tuple[bool, str]:
    settings = get_settings()
    mode = (settings.DB_MODE or "auto").strip().lower()

    if mode == "local":
        return False, "DB_MODE=local (forzado)"
    if not settings.SUPABASE_URL or not settings.supabase_key_effective:
        return False, "sin credenciales de Supabase"
    if mode == "supabase":
        return True, "DB_MODE=supabase (forzado)"

    host = urlparse(settings.SUPABASE_URL).hostname or ""
    if not host:
        return False, "SUPABASE_URL invalida"
    if not _probe(host):
        return False, "Supabase no responde (modo offline temporal)"
    if not key_can_write():
        return False, (
            "la key de Supabase es anon: RLS bloquea la escritura. "
            "Pegá la service_role key en SUPABASE_SERVICE_KEY."
        )
    return True, "Supabase alcanzable"


def online() -> bool:
    """True when the backend should talk to Supabase. Cached for a few seconds."""
    global _cached_online, _cached_at, _last_reason
    with _lock:
        now = time.monotonic()
        if _cached_online is not None and (now - _cached_at) < _CACHE_TTL_S:
            return _cached_online
        _cached_online, _last_reason = _compute()
        _cached_at = now
        return _cached_online


def note_supabase_failure(reason: str) -> None:
    """Record that a Supabase call just failed, so the next online() re-probes."""
    global _cached_online, _cached_at, _last_reason
    with _lock:
        _cached_online = False
        _cached_at = time.monotonic()
        _last_reason = f"fallo de Supabase: {reason}"


def invalidate() -> None:
    global _cached_online, _cached_at
    with _lock:
        _cached_online = None
        _cached_at = 0.0


def status() -> dict:
    settings = get_settings()
    is_online = online()
    return {
        "mode": (settings.DB_MODE or "auto").strip().lower(),
        "backend": "supabase" if is_online else "local",
        "online": is_online,
        "degraded": (settings.DB_MODE or "auto").strip().lower() != "local"
        and not is_online,
        "reason": _last_reason,
    }
