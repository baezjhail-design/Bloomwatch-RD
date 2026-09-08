"""
Purpose: HTTP surface for the access subsystem. Thin: validate, call
         app.access.service, map typed errors to status codes.
Inputs:  JSON bodies (see app.access.models); Bearer token for /me and /logout.
Outputs:
  POST /api/access/register              -> RegisterResult
  POST /api/access/verify                -> SesionResult
  GET  /api/access/verify-link?token=... -> 302 redirect to /email_confirmation.html
  POST /api/access/resend                -> RegisterResult
  POST /api/access/login                 -> SesionResult
  POST /api/access/logout                -> 204
  GET  /api/access/me                    -> CuentaPublica
  GET  /api/access/empresas              -> list[Empresa]
  POST /api/access/empresas              -> Empresa
"""
from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, status
from fastapi.responses import RedirectResponse

from app.access import service
from app.access.models import (
    CuentaPublica,
    Empresa,
    EmpresaCreate,
    LoginRequest,
    RegisterRequest,
    RegisterResult,
    ResendRequest,
    SesionResult,
    VerifyRequest,
)
from app.core.config import get_settings

router = APIRouter(prefix="/api/access", tags=["access"])


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token de sesión")
    return authorization.split(" ", 1)[1].strip()


@router.post("/register", response_model=RegisterResult, status_code=201)
def register(body: RegisterRequest) -> RegisterResult:
    try:
        return service.register(body)
    except service.EmailAlreadyRegistered as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    except service.EmailDeliveryUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))


@router.post("/verify", response_model=SesionResult)
def verify(body: VerifyRequest) -> SesionResult:
    try:
        return service.verify(str(body.email), body.codigo)
    except service.BadCode as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except service.AccountNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))


@router.get("/verify-link")
def verify_link(token: str) -> RedirectResponse:
    outcome = service.verify_by_link(token)
    base = get_settings().APP_PUBLIC_URL.rstrip("/")
    return RedirectResponse(
        url=f"{base}/email_confirmation.html?status={outcome}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/resend", response_model=RegisterResult)
def resend(body: ResendRequest) -> RegisterResult:
    try:
        return service.resend(str(body.email))
    except service.ResendTooSoon as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            str(exc),
            headers={"Retry-After": str(exc.seconds)},
        )
    except service.AccountNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    except service.BadCode as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except service.EmailDeliveryUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))


@router.post("/login", response_model=SesionResult)
def login(body: LoginRequest) -> SesionResult:
    try:
        return service.login(body)
    except service.BadCredentials as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc))
    except service.NotVerified as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))


@router.post("/logout", status_code=204)
def logout(authorization: str | None = Header(default=None)) -> None:
    service.logout(_bearer(authorization))


@router.get("/me", response_model=CuentaPublica)
def me(authorization: str | None = Header(default=None)) -> CuentaPublica:
    try:
        return service.me(_bearer(authorization))
    except service.BadCredentials as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc))
    except service.AccountNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))


@router.get("/empresas", response_model=list[Empresa])
def empresas() -> list[Empresa]:
    return service.list_empresas()


@router.post("/empresas", response_model=Empresa, status_code=201)
def crear_empresa(body: EmpresaCreate) -> Empresa:
    return service.create_empresa(body.nombre)
