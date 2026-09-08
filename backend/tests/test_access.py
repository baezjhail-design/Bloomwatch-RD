"""
Purpose: Validate the Phase 8.1 access subsystem end to end against the local
         store (no Supabase, no real SMTP):
         - register stores an Argon2 hash, never the plaintext password, and
           AES-256-GCM ciphertext for e-mail/phone that round-trips;
         - a wrong or expired code is rejected; the right one issues a session;
         - login is blocked until the account is verified, then succeeds;
         - resend honours the cooldown.
Inputs:  a temp accounts.json, DB_MODE=local, and a captured e-mail sender.
Outputs: pass/fail assertions.
"""
from __future__ import annotations

import pytest


@pytest.fixture()
def access(tmp_path, monkeypatch):
    """Fresh access subsystem wired to a temp local store and a fake mailer."""
    monkeypatch.setenv("DB_MODE", "local")
    monkeypatch.setenv("ACCESS_RESEND_COOLDOWN_MINUTES", "5")

    from app.core import config as config_mod

    config_mod.get_settings.cache_clear()

    from app.access import service as service_mod
    from app.access import store as store_mod
    from app.access import tokens as tokens_mod

    # Point the local store at a temp file and rebuild the singleton.
    monkeypatch.setattr(store_mod, "_LOCAL_FILE", tmp_path / "accounts.json")
    monkeypatch.setattr(store_mod, "_store", store_mod.ResilientAccountStore())
    # Fresh in-memory code/session stores per test.
    monkeypatch.setattr(tokens_mod, "codes", tokens_mod.VerificationCodes())
    monkeypatch.setattr(tokens_mod, "sessions", tokens_mod.Sessions())
    monkeypatch.setattr(service_mod, "codes", tokens_mod.codes)
    monkeypatch.setattr(service_mod, "sessions", tokens_mod.sessions)

    sent: list[dict] = []

    def fake_send(*, to, nombre, code, link):
        sent.append({"to": to, "nombre": nombre, "code": code, "link": link})

    monkeypatch.setattr(service_mod, "send_verification_email", fake_send)
    service_mod._sent_box = sent  # type: ignore[attr-defined]
    yield service_mod

    config_mod.get_settings.cache_clear()


def _register(service, **over):
    from app.access.models import RegisterRequest

    body = {
        "nombre": "María Fernández",
        "telefono": "+1 809 555 0142",
        "email": "maria@fincaverde.do",
        "password": "tabaco-fuerte-2026",
        "password_confirm": "tabaco-fuerte-2026",
        "rol": "encargado",
        "empresa_nombre": "Finca Verde SRL",
    }
    body.update(over)
    return service.register(RegisterRequest(**body))


def test_register_hashes_password_and_encrypts_pii(access):
    from app.access.store import get_account_store
    from app.access import crypto

    _register(access)
    cuenta = get_account_store().get_cuenta_by_email_hash(
        crypto.email_lookup_hash("maria@fincaverde.do")
    )
    assert cuenta is not None
    assert cuenta.id  # the local store assigns one
    # password is an argon2id hash, not the plaintext
    assert cuenta.password_hash.startswith("$argon2id$")
    assert "tabaco-fuerte-2026" not in cuenta.password_hash
    # PII is ciphertext that round-trips
    assert cuenta.email_cifrado != "maria@fincaverde.do"
    assert crypto.decrypt_pii(cuenta.email_cifrado) == "maria@fincaverde.do"
    assert crypto.decrypt_pii(cuenta.telefono_cifrado) == "+1 809 555 0142"
    assert cuenta.verificado is False


def test_duplicate_email_is_rejected(access):
    _register(access)
    with pytest.raises(access.EmailAlreadyRegistered):
        _register(access)


def test_wrong_code_then_right_code(access):
    _register(access)
    with pytest.raises(access.BadCode):
        access.verify("maria@fincaverde.do", "000000")
    good = access._sent_box[-1]["code"]
    result = access.verify("maria@fincaverde.do", good)
    assert result.token
    assert result.cuenta.verificado is True
    assert result.cuenta.email == "maria@fincaverde.do"
    assert result.cuenta.empresa_nombre == "Finca Verde SRL"


def test_login_blocked_until_verified(access):
    from app.access.models import LoginRequest

    _register(access)
    with pytest.raises(access.NotVerified):
        access.login(LoginRequest(email="maria@fincaverde.do", password="tabaco-fuerte-2026"))

    access.verify("maria@fincaverde.do", access._sent_box[-1]["code"])
    ok = access.login(
        LoginRequest(email="maria@fincaverde.do", password="tabaco-fuerte-2026")
    )
    assert ok.token
    with pytest.raises(access.BadCredentials):
        access.login(LoginRequest(email="maria@fincaverde.do", password="mal"))


def test_resend_respects_cooldown(access):
    _register(access)
    with pytest.raises(access.ResendTooSoon):
        access.resend("maria@fincaverde.do")


def test_verify_link_token_roundtrip(access):
    _register(access)
    from app.access import crypto

    code = access._sent_box[-1]["code"]
    email_hash = crypto.email_lookup_hash("maria@fincaverde.do")
    token = crypto.sign_link_token(email_hash, code)
    assert access.verify_by_link(token) == "ok"
    # second use: already verified -> still "ok"
    assert access.verify_by_link(token) == "ok"
    assert access.verify_by_link("garbage") == "invalid"
