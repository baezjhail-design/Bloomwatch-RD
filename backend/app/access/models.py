"""
Purpose: Request / response / stored shapes for the access subsystem.
Inputs:  request bodies from the router; rows from the account store.
Outputs: Pydantic models. The stored `Cuenta` keeps PII encrypted; only
         `CuentaPublica` (decrypted, no secrets) ever leaves the backend.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

Rol = Literal["propietario", "encargado", "tecnico", "operario"]


# --- stored ------------------------------------------------------------

class Empresa(BaseModel):
    id: str
    nombre: str
    creada_en: datetime


class Cuenta(BaseModel):
    """As persisted: e-mail and phone are ciphertext, password is an Argon2 hash."""

    id: str
    nombre: str
    email_hash: str
    email_cifrado: str
    telefono_cifrado: str
    password_hash: str
    rol: Rol
    empresa_id: str
    verificado: bool = False
    creada_en: datetime
    ultimo_acceso: datetime | None = None


# --- API in ----------------------------------------------------------

class RegisterRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    telefono: str = Field(min_length=6, max_length=30)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    password_confirm: str
    rol: Rol
    empresa_nombre: str = Field(min_length=2, max_length=120)

    @field_validator("password_confirm")
    @classmethod
    def _passwords_match(cls, v: str, info) -> str:
        if v != info.data.get("password"):
            raise ValueError("Las contraseñas no coinciden")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class VerifyRequest(BaseModel):
    email: EmailStr
    codigo: str = Field(min_length=6, max_length=6)


class ResendRequest(BaseModel):
    email: EmailStr


class EmpresaCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)


# --- API out -------------------------------------------------------

class CuentaPublica(BaseModel):
    id: str
    nombre: str
    email: str
    telefono: str
    rol: Rol
    empresa_id: str
    empresa_nombre: str
    verificado: bool


class SesionResult(BaseModel):
    token: str
    expira_en: datetime
    cuenta: CuentaPublica


class RegisterResult(BaseModel):
    email: EmailStr
    mensaje: str
    reenvio_disponible_en_s: int
