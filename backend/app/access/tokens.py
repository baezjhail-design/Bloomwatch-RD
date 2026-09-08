"""
Purpose: Short-lived secrets for the access flow: e-mail verification codes
         (6 digits, with a resend cooldown) and login sessions (opaque bearer
         tokens). Both live in process memory -- losing them on a restart only
         means "verify again" / "log in again", which is acceptable and keeps
         the offline story simple.
Inputs:  an e-mail lookup hash (for codes); an account id (for sessions).
Outputs: issue / check / resend-eligibility for codes; create / resolve / revoke
         for sessions.
"""
from __future__ import annotations

import secrets
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.core.config import get_settings


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --- verification codes -----------------------------------------------

@dataclass
class _Code:
    code: str
    expires_at: datetime
    last_sent_at: datetime


class VerificationCodes:
    def __init__(self) -> None:
        self._by_email_hash: dict[str, _Code] = {}
        self._lock = threading.Lock()

    def issue(self, email_hash: str) -> str:
        s = get_settings()
        code = f"{secrets.randbelow(1_000_000):06d}"
        with self._lock:
            self._by_email_hash[email_hash] = _Code(
                code=code,
                expires_at=_now() + timedelta(minutes=s.ACCESS_CODE_TTL_MINUTES),
                last_sent_at=_now(),
            )
        return code

    def seconds_until_resend(self, email_hash: str) -> int:
        s = get_settings()
        with self._lock:
            entry = self._by_email_hash.get(email_hash)
            if entry is None:
                return 0
            ready_at = entry.last_sent_at + timedelta(
                minutes=s.ACCESS_RESEND_COOLDOWN_MINUTES
            )
            return max(0, int((ready_at - _now()).total_seconds()))

    def can_resend(self, email_hash: str) -> bool:
        return self.seconds_until_resend(email_hash) == 0

    def check(self, email_hash: str, code: str) -> bool:
        with self._lock:
            entry = self._by_email_hash.get(email_hash)
            if entry is None or _now() > entry.expires_at:
                return False
            if not secrets.compare_digest(entry.code, code):
                return False
            del self._by_email_hash[email_hash]
            return True

    def current_code(self, email_hash: str) -> str | None:
        """Only for building the verification link right after issue()."""
        with self._lock:
            entry = self._by_email_hash.get(email_hash)
            return entry.code if entry else None


# --- sessions --------------------------------------------------------

@dataclass
class _Session:
    cuenta_id: str
    expires_at: datetime


class Sessions:
    def __init__(self) -> None:
        self._by_token: dict[str, _Session] = {}
        self._lock = threading.Lock()

    def create(self, cuenta_id: str) -> tuple[str, datetime]:
        s = get_settings()
        token = secrets.token_urlsafe(32)
        expires_at = _now() + timedelta(hours=s.ACCESS_TOKEN_TTL_HOURS)
        with self._lock:
            self._by_token[token] = _Session(cuenta_id=cuenta_id, expires_at=expires_at)
        return token, expires_at

    def resolve(self, token: str) -> str | None:
        with self._lock:
            entry = self._by_token.get(token)
            if entry is None:
                return None
            if _now() > entry.expires_at:
                del self._by_token[token]
                return None
            return entry.cuenta_id

    def revoke(self, token: str) -> None:
        with self._lock:
            self._by_token.pop(token, None)


codes = VerificationCodes()
sessions = Sessions()
