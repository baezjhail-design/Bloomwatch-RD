"""
Purpose: Endpoints for the Configuration screen. Thin router delegating to
         app.services.configuracion_service.
Inputs:  GET /api/configuracion
         PUT /api/configuracion/provider   body: ProviderSeleccion
Outputs: ConfiguracionSnapshot, ProviderOpcion.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.models.configuracion import (
    ConfiguracionSnapshot,
    ProviderOpcion,
    ProviderSeleccion,
)
from app.services import configuracion_service

router = APIRouter(tags=["configuracion"])


@router.get("/api/configuracion", response_model=ConfiguracionSnapshot)
def get_configuracion() -> ConfiguracionSnapshot:
    return configuracion_service.build_snapshot(get_settings())


@router.put("/api/configuracion/provider", response_model=ProviderOpcion)
def set_provider(body: ProviderSeleccion) -> ProviderOpcion:
    try:
        return configuracion_service.set_provider(
            body.feed, body.provider_id, get_settings()
        )
    except configuracion_service.ProviderUnknown:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"Proveedor {body.feed}/{body.provider_id} no existe",
        )
    except configuracion_service.ProviderNotConfigured:
        raise HTTPException(
            422,
            f"El proveedor {body.provider_id!r} no tiene credenciales configuradas. "
            "Completá el .env para habilitarlo.",
        )
