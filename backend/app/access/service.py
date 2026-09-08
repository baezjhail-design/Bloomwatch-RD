"""
Purpose: Orchestrates the access flow -- register, verify (code or link),
         resend, login, logout, me. Ties together the account store (Supabase or
         local), the crypto helpers, the in-memory code/session stores and the
         SMTP sender.
Inputs:  request models from app.access.models; a bearer token for session ops.
Outputs: SesionResult / CuentaPublica / RegisterResult; raises the typed errors
         below, which the router maps to HTTP status codes.

Guarantee: a password is only ever stored as an Argon2id hash; e-mail and phone
are only ever stored AES-256-GCM encrypted.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.access import crypto
from app.access.email import SmtpNotConfigured, send_verification_email
from app.access.models import (
    Cuenta,
    CuentaPublica,
    Empresa,
    LoginRequest,
    RegisterRequest,
    RegisterResult,
    SesionResult,
)
from app.access.store import EmpresaExists, get_account_store
from app.access.tokens import codes, sessions
from app.core.config import get_settings


class AccessError(Exception):
    """Base for access-flow errors the router turns into HTTP responses."""


class EmailAlreadyRegistered(AccessError):
    pass


class AccountNotFound(AccessError):
    pass


class BadCredentials(AccessError):
    pass


class NotVerified(AccessError):
    pass


class BadCode(AccessError):
    pass


class ResendTooSoon(AccessError):
    def __init__(self, seconds: int) -> None:
        super().__init__(f"Esperá {seconds}s para reenviar")
        self.seconds = seconds


class EmailDeliveryUnavailable(AccessError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _resolve_empresa(nombre: str) -> Empresa:
    store = get_account_store()
    existing = store.get_empresa_by_nombre(nombre)
    if existing:
        return existing
    try:
        return store.create_empresa(nombre)
    except EmpresaExists:
        # Raced with another request; re-read.
        return store.get_empresa_by_nombre(nombre)  # type: ignore[return-value]


def _verification_link(email_hash: str, code: str) -> str:
    base = get_settings().APP_PUBLIC_URL.rstrip("/")
    token = crypto.sign_link_token(email_hash, code)
    return f"{base}/api/access/verify-link?token={token}"


def _send_code(*, to_email: str, nombre: str, email_hash: str) -> None:
    code = codes.issue(email_hash)
    link = _verification_link(email_hash, code)
    try:
        send_verification_email(to=to_email, nombre=nombre, code=code, link=link)
    except SmtpNotConfigured as exc:
        raise EmailDeliveryUnavailable(str(exc)) from exc


def _to_publica(cuenta: Cuenta) -> CuentaPublica:
    store = get_account_store()
    empresa = store.get_empresa(cuenta.empresa_id)
    return CuentaPublica(
        id=cuenta.id,
        nombre=cuenta.nombre,
        email=crypto.decrypt_pii(cuenta.email_cifrado),
        telefono=crypto.decrypt_pii(cuenta.telefono_cifrado),
        rol=cuenta.rol,
        empresa_id=cuenta.empresa_id,
        empresa_nombre=empresa.nombre if empresa else "—",
        verificado=cuenta.verificado,
    )


# --- flows ---------------------------------------------------------

def register(req: RegisterRequest) -> RegisterResult:
    store = get_account_store()
    email = str(req.email).strip().lower()
    email_hash = crypto.email_lookup_hash(email)

    if store.get_cuenta_by_email_hash(email_hash) is not None:
        raise EmailAlreadyRegistered("Ese correo ya tiene una cuenta")

    empresa = _resolve_empresa(req.empresa_nombre)
    cuenta = Cuenta(
        id="",  # store assigns it
        nombre=req.nombre.strip(),
        email_hash=email_hash,
        email_cifrado=crypto.encrypt_pii(email),
        telefono_cifrado=crypto.encrypt_pii(req.telefono.strip()),
        password_hash=crypto.hash_password(req.password),
        rol=req.rol,
        empresa_id=empresa.id,
        verificado=False,
        creada_en=_now(),
    )
    store.create_cuenta(cuenta)

    _send_code(to_email=email, nombre=cuenta.nombre, email_hash=email_hash)
    return RegisterResult(
        email=req.email,
        mensaje="Te enviamos un código de verificación a tu correo.",
        reenvio_disponible_en_s=codes.seconds_until_resend(email_hash),
    )


def resend(email: str) -> RegisterResult:
    store = get_account_store()
    email = email.strip().lower()
    email_hash = crypto.email_lookup_hash(email)
    cuenta = store.get_cuenta_by_email_hash(email_hash)
    if cuenta is None:
        raise AccountNotFound("No hay una cuenta con ese correo")
    if cuenta.verificado:
        raise BadCode("La cuenta ya está verificada")
    wait = codes.seconds_until_resend(email_hash)
    if wait > 0:
        raise ResendTooSoon(wait)
    _send_code(to_email=email, nombre=cuenta.nombre, email_hash=email_hash)
    return RegisterResult(
        email=email,
        mensaje="Reenviamos el código a tu correo.",
        reenvio_disponible_en_s=codes.seconds_until_resend(email_hash),
    )


def _finish_verification(email_hash: str) -> SesionResult:
    store = get_account_store()
    cuenta = store.get_cuenta_by_email_hash(email_hash)
    if cuenta is None:
        raise AccountNotFound("Cuenta no encontrada")
    if not cuenta.verificado:
        store.set_verificado(cuenta.id)
        cuenta = cuenta.model_copy(update={"verificado": True})
    token, expira = sessions.create(cuenta.id)
    store.touch_ultimo_acceso(cuenta.id)
    return SesionResult(token=token, expira_en=expira, cuenta=_to_publica(cuenta))


def verify(email: str, codigo: str) -> SesionResult:
    email_hash = crypto.email_lookup_hash(email.strip().lower())
    if not codes.check(email_hash, codigo.strip()):
        raise BadCode("Código inválido o vencido")
    return _finish_verification(email_hash)


def verify_by_link(token: str) -> str:
    """Returns 'ok' | 'expired' | 'invalid' for the confirmation page."""
    parsed = crypto.read_link_token(token)
    if parsed is None:
        return "invalid"
    email_hash, code = parsed
    if not codes.check(email_hash, code):
        # Either already used/expired, or the account is already verified.
        cuenta = get_account_store().get_cuenta_by_email_hash(email_hash)
        if cuenta is not None and cuenta.verificado:
            return "ok"
        return "expired"
    try:
        _finish_verification(email_hash)
    except AccountNotFound:
        return "invalid"
    return "ok"


def login(req: LoginRequest) -> SesionResult:
    store = get_account_store()
    email_hash = crypto.email_lookup_hash(str(req.email).strip().lower())
    cuenta = store.get_cuenta_by_email_hash(email_hash)
    if cuenta is None or not crypto.verify_password(cuenta.password_hash, req.password):
        raise BadCredentials("Correo o contraseña incorrectos")
    if not cuenta.verificado:
        raise NotVerified("Verificá tu correo antes de ingresar")
    token, expira = sessions.create(cuenta.id)
    store.touch_ultimo_acceso(cuenta.id)
    return SesionResult(token=token, expira_en=expira, cuenta=_to_publica(cuenta))


def logout(token: str) -> None:
    sessions.revoke(token)


def me(token: str) -> CuentaPublica:
    cuenta_id = sessions.resolve(token)
    if cuenta_id is None:
        raise BadCredentials("Sesión inválida o vencida")
    cuenta = get_account_store().get_cuenta(cuenta_id)
    if cuenta is None:
        raise AccountNotFound("Cuenta no encontrada")
    return _to_publica(cuenta)


def list_empresas() -> list[Empresa]:
    return get_account_store().list_empresas()


def create_empresa(nombre: str) -> Empresa:
    return _resolve_empresa(nombre)
