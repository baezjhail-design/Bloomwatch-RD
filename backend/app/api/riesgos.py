"""
Purpose: Read-only endpoints for the "Riesgos" screen: the unified per-zone risk
         board, drought heatmap, chronic-incident recurrence, per-zone risk
         detail drawer, and the irrigation-dose simulator. The router only
         validates and delegates; all computation lives in
         app.services.riesgo_service.
Inputs:  predio id / zona codigo; a chosen horizonte ("24h" | "7d" | "30d");
         RemoteData/OperationalData/ClimateData providers.
Outputs: RiesgoPredio, list[MapaSequiaCelda], list[ReincidenciaZona],
         RiesgoDetalleZona, SimulacionZona.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import (
    ClimateDataProviderDep,
    OperationalDataProviderDep,
    RemoteDataProviderDep,
)
from app.core import clock
from app.models.riesgo import (
    MapaSequiaCelda,
    ReincidenciaZona,
    RiesgoDetalleZona,
    RiesgoPredio,
    SimulacionZona,
)
from app.services import riesgo_service, scada_service

router = APIRouter(tags=["riesgos"])

_Horizonte = Literal["24h", "7d", "30d"]
_HorizonteSimulacion = Literal["7d", "30d"]


@router.get("/api/predios/{predio_id}/riesgo", response_model=RiesgoPredio)
def predio_riesgo(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    climate: ClimateDataProviderDep,
    horizonte: _Horizonte = Query("7d"),
) -> RiesgoPredio:
    now = clock.now()
    try:
        return riesgo_service.build_riesgo_predio(
            predio_id, remote, operational, climate, now=now, horizonte=horizonte
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get(
    "/api/predios/{predio_id}/mapa-sequia", response_model=list[MapaSequiaCelda]
)
def predio_mapa_sequia(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    climate: ClimateDataProviderDep,
    horizonte: _Horizonte = Query("7d"),
) -> list[MapaSequiaCelda]:
    now = clock.now()
    try:
        return riesgo_service.build_mapa_sequia(
            predio_id, remote, operational, climate, now=now, horizonte=horizonte
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get(
    "/api/predios/{predio_id}/reincidencia", response_model=list[ReincidenciaZona]
)
def predio_reincidencia(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    horizonte: _Horizonte = Query("7d"),
) -> list[ReincidenciaZona]:
    now = clock.now()
    try:
        return riesgo_service.build_reincidencia(
            predio_id, remote, operational, now=now, horizonte=horizonte
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get("/api/zonas/{codigo}/riesgo-detalle", response_model=RiesgoDetalleZona)
def zona_riesgo_detalle(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    climate: ClimateDataProviderDep,
    horizonte: _Horizonte = Query("7d"),
    predio_id: str = Query("demo-predio"),
) -> RiesgoDetalleZona:
    now = clock.now()
    try:
        return riesgo_service.build_riesgo_detalle(
            codigo,
            remote,
            operational,
            climate,
            predio_id=predio_id,
            now=now,
            horizonte=horizonte,
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")


@router.get("/api/zonas/{codigo}/simulacion", response_model=SimulacionZona)
def zona_simulacion(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    climate: ClimateDataProviderDep,
    dosis_l_m2: float = Query(2.0, ge=0.0, le=8.0),
    horizonte: _HorizonteSimulacion = Query("7d"),
    predio_id: str = Query("demo-predio"),
) -> SimulacionZona:
    now = clock.now()
    try:
        return riesgo_service.build_simulacion(
            codigo,
            remote,
            operational,
            climate,
            predio_id=predio_id,
            dosis_l_m2=dosis_l_m2,
            horizonte=horizonte,
            now=now,
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")
