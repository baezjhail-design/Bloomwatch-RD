"""
Purpose: Endpoints for the Satellite view — read a drawn parcel's environment,
         register a parcel into the SCADA, list the registered parcels. Thin
         router delegating to app.services.terreno_service.
Inputs:  POST /api/terrenos/ambiente   body: AmbienteRequest
         POST /api/terrenos            body: TerrenoRequest
         GET  /api/terrenos
Outputs: AmbienteTerreno, TerrenoRegistrado, list[TerrenoRegistrado].
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.terreno import (
    AmbienteRequest,
    AmbienteTerreno,
    TerrenoRegistrado,
    TerrenoRequest,
)
from app.services import terreno_service

router = APIRouter(tags=["terrenos"])


def _validate_ring(poligono: list[list[float]]) -> None:
    if any(len(point) != 2 for point in poligono):
        raise HTTPException(422, "Cada punto del polígono debe ser [lon, lat]")


@router.post("/api/terrenos/ambiente", response_model=AmbienteTerreno)
def terreno_ambiente(body: AmbienteRequest) -> AmbienteTerreno:
    _validate_ring(body.poligono)
    return terreno_service.compute_ambiente(body.poligono)


@router.post("/api/terrenos", response_model=TerrenoRegistrado, status_code=201)
def registrar_terreno(body: TerrenoRequest) -> TerrenoRegistrado:
    _validate_ring(body.poligono)
    return terreno_service.register_terreno(body.nombre, body.cultivo, body.poligono)


@router.get("/api/terrenos", response_model=list[TerrenoRegistrado])
def listar_terrenos() -> list[TerrenoRegistrado]:
    return terreno_service.list_terrenos()
