"""
Purpose: All the cryptography the access subsystem needs, in one place.
         - Passwords: Argon2id hashes (one-way; never reversible).
         - PII at rest (e-mail, phone): AES-256-GCM, key from
           ACCESS_ENCRYPTION_KEY (base64 of 32 bytes).
         - E-mail lookup: HMAC-SHA256 of the lowercased e-mail, so an account
           can be found without decrypting anything.
Inputs:  plaintext strings; app.core.config settings for the keys.
Outputs: hash / verify / encrypt / decrypt / lookup-hash helpers.

If ACCESS_ENCRYPTION_KEY / ACCESS_SESSION_SECRET are empty, a fixed development
value is derived so the app still runs locally -- a warning is logged. Set real
values in every non-local environment.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

logger = logging.getLogger("bloomwatch.access.crypto")

_ph = PasswordHasher()  # argon2id defaults: sane for an interactive login

_DEV_FALLBACK_SEED = b"bloomwatch-rd::access::dev-only::do-not-use-in-prod"


def _derive_key(raw: str, purpose: bytes, length: int) -> bytes:
    if raw:
        try:
            key = base64.b64decode(raw)
            if len(key) >= length:
                return key[:length]
        except (ValueError, TypeError):
            pass
        # Not valid base64 of the right size: stretch whatever was given.
        return hashlib.sha256(raw.encode("utf-8") + purpose).digest()[:length]
    logger.warning(
        "%s no configurado: usando una clave de desarrollo derivada. "
        "Configura ACCESS_ENCRYPTION_KEY / ACCESS_SESSION_SECRET fuera de local.",
        purpose.decode(),
    )
    return hashlib.sha256(_DEV_FALLBACK_SEED + purpose).digest()[:length]


def _aes_key() -> bytes:
    return _derive_key(get_settings().ACCESS_ENCRYPTION_KEY, b"ACCESS_ENCRYPTION_KEY", 32)


def _hmac_key() -> bytes:
    return _derive_key(get_settings().ACCESS_SESSION_SECRET, b"ACCESS_SESSION_SECRET", 32)


# --- passwords -----------------------------------------------------------

def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(stored_hash: str, password: str) -> bool:
    try:
        return _ph.verify(stored_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:  # noqa: BLE001 - a malformed hash is a failed verification
        return False


# --- PII encryption (AES-256-GCM) --------------------------------------

def encrypt_pii(plaintext: str) -> str:
    """Return base64(nonce(12) || ciphertext || tag). Deterministic key, random nonce."""
    aes = AESGCM(_aes_key())
    nonce = os.urandom(12)
    ct = aes.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ct).decode("ascii")


def decrypt_pii(token: str) -> str:
    raw = base64.b64decode(token)
    nonce, ct = raw[:12], raw[12:]
    return AESGCM(_aes_key()).decrypt(nonce, ct, None).decode("utf-8")


# --- e-mail lookup hash ------------------------------------------------

def email_lookup_hash(email: str) -> str:
    """Stable, non-reversible key for finding an account by e-mail."""
    normalized = email.strip().lower().encode("utf-8")
    return hmac.new(_hmac_key(), normalized, hashlib.sha256).hexdigest()


# --- verification link token ------------------------------------------

def sign_link_token(email_hash: str, code: str) -> str:
    """A token for the e-mail verification link: base64(email_hash.code.sig)."""
    payload = f"{email_hash}.{code}".encode("ascii")
    sig = hmac.new(_hmac_key(), payload, hashlib.sha256).hexdigest()[:32]
    return base64.urlsafe_b64encode(f"{email_hash}.{code}.{sig}".encode("ascii")).decode("ascii")


def read_link_token(token: str) -> tuple[str, str] | None:
    """Verify a link token; return (email_hash, code) or None if tampered."""
    try:
        decoded = base64.urlsafe_b64decode(token.encode("ascii")).decode("ascii")
        email_hash, code, sig = decoded.split(".")
    except (ValueError, TypeError):
        return None
    expected = hmac.new(
        _hmac_key(), f"{email_hash}.{code}".encode("ascii"), hashlib.sha256
    ).hexdigest()[:32]
    if not hmac.compare_digest(sig, expected):
        return None
    return email_hash, code
