"""
Purpose: Read endpoints for the SCADA map: full grid, zone detail, alert list,
         acknowledge an alert, and predio KPIs. Thin router delegating to
         app.services.scada_service and app.services.alert_service.
Inputs:  see the routes below.
Outputs: ScadaGrid, ZonaDetalle, list[Alerta], Alerta, PredioKpis.

These are dashboard-facing reads. Human authentication is added in a later phase;
for now they are open (the device X-Device-Key guard is for the telemetry router).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import OperationalDataProviderDep, RemoteDataProviderDep
from app.models import Alerta, PredioKpis, ScadaGrid, ZonaDetalle
from app.services import alert_service, scada_service

router = APIRouter(tags=["scada"])


@router.get("/api/predios/{predio_id}/scada", response_model=ScadaGrid)
def predio_scada(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
) -> ScadaGrid:
    try:
        return scada_service.get_grid(predio_id, remote, operational)
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get("/api/predios/{predio_id}/kpis", response_model=PredioKpis)
def predio_kpis(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
) -> PredioKpis:
    try:
        return scada_service.get_kpis(predio_id, remote, operational)
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get("/api/zonas/{codigo}/detalle", response_model=ZonaDetalle)
def zona_detalle(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    predio_id: str = Query("demo-predio"),
) -> ZonaDetalle:
    try:
        return scada_service.get_zona_detalle(
            codigo, remote, operational, predio_id=predio_id
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )
    except scada_service.ZonaNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada"
        )


@router.get("/api/alertas", response_model=list[Alerta])
def alertas(
    severidad: Literal["atencion", "critico"] | None = None,
    limit: int = Query(50, ge=1, le=500),
) -> list[Alerta]:
    return alert_service.list_alertas(severidad=severidad, limit=limit)


@router.post("/api/alertas/{alerta_id}/reconocer", response_model=Alerta)
def reconocer_alerta(alerta_id: str) -> Alerta:
    alerta = alert_service.acknowledge(alerta_id)
    if alerta is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Alerta {alerta_id!r} no encontrada"
        )
    return alerta
