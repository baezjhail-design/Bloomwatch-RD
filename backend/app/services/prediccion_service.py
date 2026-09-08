"""
Purpose: Predio-level predictive views for the Prediction & Irrigation screen:
         the 48 h critical-risk ranking across all zones, and the external
         system's scheduled-irrigation calendar. Per-zone forecasts stay in the
         inteligencia router (GET /api/zonas/{codigo}/prediccion).
Inputs:  predio id; RemoteDataProvider + OperationalDataProvider; optional `now`
         and calendar horizon in days.
Outputs: list[RankingRiesgoRow] and list[RiegoProgramadoDia].

Read-only. The predictive layer never executes anything and never contacts the
external system.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.core import clock
from app.ml.risk import predict_risk_critico_48h
from app.models import (
    RankingRiesgoRow,
    RiegoProgramadoDia,
    RiegoProgramadoEvento,
)
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.services import health_service, recommendation_service, scada_service
from app.services.crop_profiles import get_profile

_LOOKBACK = timedelta(days=10)


def build_ranking_riesgo(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    *,
    now: datetime | None = None,
) -> list[RankingRiesgoRow]:
    """Every zone's probability of entering 'critico' within 48 h, worst first."""
    now = now or clock.now()
    predio = scada_service._load_predio(predio_id)
    profile = get_profile(predio.cultivo)
    zona_ids = [z.id for z in predio.zonas]

    lecturas = scada_service._group_by_zone(
        remote.get_readings(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    eventos = scada_service._group_by_zone(
        operational.get_events(zona_ids, now - _LOOKBACK, now), zona_ids
    )

    rows: list[RankingRiesgoRow] = []
    for zona in predio.zonas:
        zona_lecturas = lecturas.get(zona.id, [])
        zona_eventos = eventos.get(zona.id, [])
        estado = health_service.compute_estado_zona(
            zona.id, zona_lecturas, zona_eventos, profile, now
        )
        latest = (
            max(zona_lecturas, key=lambda r: r.timestamp) if zona_lecturas else None
        )
        riesgo = predict_risk_critico_48h(
            recommendation_service._risk_features(
                latest, zona_lecturas, zona_eventos, estado, profile, now
            )
        )
        rows.append(
            RankingRiesgoRow(
                zona_codigo=zona.codigo,
                probabilidad=round(riesgo["probabilidad"], 3),
                confianza=round(riesgo["confianza"], 3),
                modelo=riesgo["modelo"],
                estado_actual=estado.estado,
                humedad_actual_pct=(
                    round(latest.humedad_suelo_pct, 1) if latest else None
                ),
            )
        )

    rows.sort(key=lambda r: r.probabilidad, reverse=True)
    return rows


def build_riego_programado(
    predio_id: str,
    operational: OperationalDataProvider,
    *,
    now: datetime | None = None,
    dias: int = 14,
) -> list[RiegoProgramadoDia]:
    """The external system's upcoming irrigation, grouped by day."""
    now = now or clock.now()
    predio = scada_service._load_predio(predio_id)
    codigo_by_id = {z.id: z.codigo for z in predio.zonas}

    hasta = now + timedelta(days=dias)
    eventos = [
        e
        for e in operational.get_events(list(codigo_by_id), now, hasta)
        if e.tipo == "riego" and e.timestamp >= now
    ]

    by_day: dict[object, list] = defaultdict(list)
    for evento in eventos:
        by_day[evento.timestamp.date()].append(evento)

    dias_out: list[RiegoProgramadoDia] = []
    for fecha in sorted(by_day):
        rows = sorted(by_day[fecha], key=lambda e: e.timestamp)
        dias_out.append(
            RiegoProgramadoDia(
                fecha=fecha,
                eventos=[
                    RiegoProgramadoEvento(
                        zona_codigo=codigo_by_id.get(e.zona_id, e.zona_id),
                        dosis_l_m2=e.dosis_l_m2,
                        hora=e.timestamp.strftime("%H:%M"),
                    )
                    for e in rows
                ],
                dosis_total_l_m2=round(sum(e.dosis_l_m2 for e in rows), 2),
            )
        )
    return dias_out
