"""
Purpose: Endpoints for the Automation screen. Thin router: it delegates to
         app.services.automatizacion_service. Editing a crop's thresholds changes
         what the whole analysis engine considers normal.
Inputs:  GET  /api/automatizacion
         POST /api/automatizacion/reglas/{rule_id}      body: {activa: bool}
         PUT  /api/automatizacion/umbrales/{cultivo}    body: UmbralesUpdate
         POST /api/automatizacion/umbrales/{cultivo}/reset
Outputs: AutomatizacionConfig, ReglaAutomatizacion, UmbralesCultivo.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.models.automatizacion import (
    AutomatizacionConfig,
    ReglaAutomatizacion,
    ReglaToggle,
    UmbralesCultivo,
    UmbralesUpdate,
)
from app.services import automatizacion_service

router = APIRouter(tags=["automatizacion"])


@router.get("/api/automatizacion", response_model=AutomatizacionConfig)
def get_automatizacion() -> AutomatizacionConfig:
    return AutomatizacionConfig(
        reglas=automatizacion_service.list_reglas(),
        umbrales_por_cultivo=automatizacion_service.list_umbrales(),
    )


@router.post("/api/automatizacion/reglas/{rule_id}", response_model=ReglaAutomatizacion)
def toggle_regla(rule_id: str, body: ReglaToggle) -> ReglaAutomatizacion:
    try:
        return automatizacion_service.set_activa(rule_id, body.activa)
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Regla {rule_id!r} no encontrada")


@router.put(
    "/api/automatizacion/umbrales/{cultivo}", response_model=UmbralesCultivo
)
def update_umbrales(cultivo: str, body: UmbralesUpdate) -> UmbralesCultivo:
    patch = body.model_dump(exclude_none=True)
    if not patch:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "No se envió ningún umbral a modificar"
        )
    try:
        return automatizacion_service.update_umbrales(cultivo, patch)
    except KeyError:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Cultivo {cultivo!r} no encontrado"
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.post(
    "/api/automatizacion/umbrales/{cultivo}/reset", response_model=UmbralesCultivo
)
def reset_umbrales(cultivo: str) -> UmbralesCultivo:
    try:
        return automatizacion_service.reset_umbrales(cultivo)
    except KeyError:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Cultivo {cultivo!r} no encontrado"
        )
