"""
Purpose: Predictive and recommendation endpoints. Reads only, EXCEPT
         POST /api/recomendaciones/{id}/aprobar, which is the one and only path
         that reaches the external system - and only after a named professional
         approves.
Inputs:  see the routes below.
Outputs: PrediccionZona, Recomendacion, list[Recomendacion], AprobacionResultado.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.deps import OperationalDataProviderDep, RemoteDataProviderDep
from app.core import clock
from app.ml import forecast
from app.ml.forecast import Interval
from app.ml.risk import predict_risk_critico_48h
from app.models import (
    ConfianzaZonaRow,
    FenologiaZona,
    IntervaloPrediccion,
    PrecisionHistorica,
    PrediccionPredio,
    PrediccionZona,
    ProyeccionZona,
    Recomendacion,
    RiesgoCritico,
)
from app.services import (
    health_service,
    prediccion_service,
    recommendation_service,
    scada_service,
)
from app.services.crop_profiles import get_profile
from app.services.recommendation_service import _risk_features  # feature builder

_LOOKBACK = timedelta(days=10)

router = APIRouter(tags=["inteligencia"])


class AprobacionIn(BaseModel):
    aprobado_por: str = Field(min_length=1, description="Nombre del profesional que aprueba.")


class AprobacionResultado(BaseModel):
    recomendacion: Recomendacion
    acuse: dict


def _interval_model(horizonte: str, interval: Interval, unidad: str) -> IntervaloPrediccion:
    return IntervaloPrediccion(
        horizonte=horizonte,
        valor=interval.valor,
        minimo=interval.minimo,
        maximo=interval.maximo,
        confianza=interval.confianza,
        unidad=unidad,
    )


def _fetch(codigo: str, predio_id: str, remote, operational, now: datetime):
    predio, zona = scada_service.load_zona(codigo, predio_id)
    lecturas = remote.get_readings([zona.id], now - _LOOKBACK, now)
    eventos = operational.get_events([zona.id], now - _LOOKBACK, now)
    return predio, zona, lecturas, eventos


@router.get("/api/zonas/{codigo}/prediccion", response_model=PrediccionZona)
def zona_prediccion(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    predio_id: str = Query("demo-predio"),
) -> PrediccionZona:
    now = clock.now()
    try:
        predio, zona, lecturas, eventos = _fetch(codigo, predio_id, remote, operational, now)
    except scada_service.PredioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado")
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")

    profile = get_profile(predio.cultivo)
    estado = health_service.compute_estado_zona(zona.id, lecturas, eventos, profile, now)
    latest = max(lecturas, key=lambda r: r.timestamp) if lecturas else None

    hum_fc = forecast.forecast_humedad(lecturas, eventos, now)
    score_fc = forecast.forecast_score(lecturas, eventos, profile, now)
    riesgo = predict_risk_critico_48h(
        _risk_features(latest, lecturas, eventos, estado, profile, now)
    )

    return PrediccionZona(
        zona_codigo=zona.codigo,
        zona_id=zona.id,
        generado_en=now,
        humedad_suelo_pct=[
            _interval_model(h, hum_fc[h], "%") for h in ("6h", "12h", "24h")
        ],
        score_salud=[
            _interval_model(h, score_fc[h], "score") for h in ("3d", "7d")
        ],
        riesgo_critico_48h=RiesgoCritico(**riesgo),
    )


@router.get("/api/predios/{predio_id}/prediccion", response_model=PrediccionPredio)
def predio_prediccion(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    dias_calendario: int = Query(14, ge=1, le=60),
) -> PrediccionPredio:
    now = clock.now()
    try:
        return PrediccionPredio(
            predio_id=predio_id,
            generado_en=now,
            ranking_riesgo_48h=prediccion_service.build_ranking_riesgo(
                predio_id, remote, operational, now=now
            ),
            riego_programado=prediccion_service.build_riego_programado(
                predio_id, operational, now=now, dias=dias_calendario
            ),
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get(
    "/api/predios/{predio_id}/confianza-proyeccion",
    response_model=list[ConfianzaZonaRow],
)
def predio_confianza_proyeccion(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
) -> list[ConfianzaZonaRow]:
    now = clock.now()
    try:
        return prediccion_service.build_confianza_proyeccion(
            predio_id, remote, operational, now=now
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )


@router.get("/api/zonas/{codigo}/proyeccion", response_model=ProyeccionZona)
def zona_proyeccion(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    predio_id: str = Query("demo-predio"),
    horizonte_dias: int = Query(30, ge=1, le=120),
) -> ProyeccionZona:
    now = clock.now()
    try:
        return prediccion_service.build_proyeccion_zona(
            codigo, predio_id, remote, operational, now=now, horizonte_dias=horizonte_dias
        )
    except scada_service.PredioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado")
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")


@router.get("/api/zonas/{codigo}/fenologia", response_model=FenologiaZona)
def zona_fenologia(
    codigo: str,
    remote: RemoteDataProviderDep,
    predio_id: str = Query("demo-predio"),
) -> FenologiaZona:
    now = clock.now()
    try:
        return prediccion_service.build_fenologia_zona(
            codigo, predio_id, remote, now=now
        )
    except scada_service.PredioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado")
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")


@router.get(
    "/api/zonas/{codigo}/precision-historica", response_model=PrecisionHistorica
)
def zona_precision_historica(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    predio_id: str = Query("demo-predio"),
    dias: int = Query(14, ge=3, le=60),
) -> PrecisionHistorica:
    now = clock.now()
    try:
        return prediccion_service.build_precision_historica(
            codigo, predio_id, remote, operational, now=now, dias=dias
        )
    except scada_service.PredioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado")
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")


@router.get("/api/zonas/{codigo}/recomendacion", response_model=Recomendacion)
def zona_recomendacion(
    codigo: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    predio_id: str = Query("demo-predio"),
) -> Recomendacion:
    now = clock.now()
    try:
        predio, zona, lecturas, eventos = _fetch(codigo, predio_id, remote, operational, now)
    except scada_service.PredioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado")
    except scada_service.ZonaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zona {codigo!r} no encontrada")

    profile = get_profile(predio.cultivo)
    estado = health_service.compute_estado_zona(zona.id, lecturas, eventos, profile, now)
    return recommendation_service.build_recommendation(
        zona, estado, lecturas, eventos, profile, now
    )


@router.get("/api/predios/{predio_id}/recomendaciones", response_model=list[Recomendacion])
def predio_recomendaciones(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
) -> list[Recomendacion]:
    now = clock.now()
    try:
        predio = scada_service._load_predio(predio_id)
    except scada_service.PredioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado")

    profile = get_profile(predio.cultivo)
    zona_ids = [z.id for z in predio.zonas]
    lecturas = scada_service._group_by_zone(
        remote.get_readings(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    eventos = scada_service._group_by_zone(
        operational.get_events(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    recomendaciones = []
    for zona in predio.zonas:
        zona_lecturas = lecturas.get(zona.id, [])
        zona_eventos = eventos.get(zona.id, [])
        estado = health_service.compute_estado_zona(
            zona.id, zona_lecturas, zona_eventos, profile, now
        )
        recomendaciones.append(
            recommendation_service.build_recommendation(
                zona, estado, zona_lecturas, zona_eventos, profile, now
            )
        )
    return recomendaciones


@router.post(
    "/api/recomendaciones/{rec_id}/aprobar", response_model=AprobacionResultado
)
def aprobar_recomendacion(
    rec_id: str,
    body: AprobacionIn,
    operational: OperationalDataProviderDep,
) -> AprobacionResultado:
    """The ONLY path that hands a recommendation to the external system."""
    try:
        result = recommendation_service.approve(rec_id, body.aprobado_por, operational)
    except recommendation_service.RecomendacionNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Recomendación {rec_id!r} no encontrada"
        )
    return AprobacionResultado(**result)


@router.post("/api/recomendaciones/{rec_id}/descartar", response_model=Recomendacion)
def descartar_recomendacion(rec_id: str) -> Recomendacion:
    """Close a recommendation without acting on it. Never reaches the external
    system; that is the approval path only."""
    try:
        return recommendation_service.discard(rec_id)
    except recommendation_service.RecomendacionNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Recomendación {rec_id!r} no encontrada"
        )


@router.get("/api/recomendaciones/historial", response_model=list[Recomendacion])
def recomendaciones_historial() -> list[Recomendacion]:
    """Recommendations already resolved by a professional (approved or discarded)."""
    return recommendation_service.list_history()
