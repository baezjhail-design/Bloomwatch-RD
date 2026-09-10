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
from datetime import date, datetime, timedelta, timezone

from app.core import clock
from app.ml import fenologia, proyeccion
from app.ml.risk import predict_risk_critico_48h
from app.models import (
    ConfianzaZonaRow,
    FenologiaZona,
    HitoFenologico,
    HitoProyeccion,
    PrecisionHistorica,
    ProyeccionZona,
    PuntoPrecision,
    PuntoProyeccion,
    RankingRiesgoRow,
    RiegoProgramadoDia,
    RiegoProgramadoEvento,
)
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.services import health_service, recommendation_service, scada_service
from app.services.crop_profiles import CropProfile, get_profile

_LOOKBACK = timedelta(days=10)
# How long ago the current crop cycle was transplanted. In demo there is no
# sowing record, so we anchor it to a fixed offset that puts the zone mid-cycle
# (past flowering, heading to ripening) — a live, meaningful timeline.
# TODO: replace with a real per-zone sowing date once the DB carries one.
_TRASPLANTE_HACE_DIAS = 46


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


# --- Prediction & Irrigation screen (Fase D) ----------------------------------


def _puntos_proyeccion(intervals: list, base_date: date) -> list[PuntoProyeccion]:
    """Interval[] (day 1..N) -> PuntoProyeccion[], dropping undefined points."""
    out: list[PuntoProyeccion] = []
    for i, iv in enumerate(intervals, start=1):
        if iv.valor is None:
            continue
        out.append(
            PuntoProyeccion(
                dia=i,
                fecha=base_date + timedelta(days=i),
                valor=iv.valor,
                minimo=iv.minimo,
                maximo=iv.maximo,
                confianza=iv.confianza,
            )
        )
    return out


def _fenologia_core(
    zona,
    remote: RemoteDataProvider,
    profile: CropProfile,
    now: datetime,
) -> dict:
    """Shared phenology assembly: accumulated GDD, recent daily rate and the
    projected stages, plus the zone's current cycle day (first reading = day 0)."""
    trasplante_ts = now - timedelta(days=_TRASPLANTE_HACE_DIAS)
    lecturas = sorted(
        remote.get_readings([zona.id], trasplante_ts, now),
        key=lambda r: r.timestamp,
    )
    if not lecturas:
        return {
            "dia_actual": 0,
            "gdd_acumulado": 0.0,
            "tasa": fenologia._EPS_TASA,
            "hitos": [],
        }
    dia_actual = _TRASPLANTE_HACE_DIAS
    base_c = profile.fenologia.base_c
    gdd = fenologia.acumular_gdd(lecturas, base_c, trasplante_ts)
    tasa, sigma = fenologia.tasa_gdd_reciente(lecturas, base_c)
    hitos = fenologia.proyectar_etapas(
        gdd, tasa, sigma, profile.fenologia, dia_actual, now.date()
    )
    return {
        "dia_actual": dia_actual,
        "gdd_acumulado": gdd,
        "tasa": tasa,
        "hitos": hitos,
    }


def build_proyeccion_zona(
    codigo: str,
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    *,
    now: datetime | None = None,
    horizonte_dias: int,
) -> ProyeccionZona:
    """Daily score projection over `horizonte_dias`, with and without the zone's
    active irrigation recommendation, plus the phenological milestones inside the
    window. Read-only; never contacts the external system."""
    now = now or clock.now()
    predio, zona = scada_service.load_zona(codigo, predio_id)
    profile = get_profile(predio.cultivo)

    lecturas = remote.get_readings([zona.id], now - _LOOKBACK, now)
    eventos = operational.get_events([zona.id], now - _LOOKBACK, now)
    estado = health_service.compute_estado_zona(
        zona.id, lecturas, eventos, profile, now
    )
    rec = recommendation_service.build_recommendation(
        zona, estado, lecturas, eventos, profile, now
    )

    sin = proyeccion.proyectar_score_diario(
        lecturas, eventos, profile, now, horizonte_dias=horizonte_dias
    )
    con = proyeccion.aplicar_uplift(sin, profile, rec.parametros)
    diferencia = proyeccion.diferencia_proyectada(con, sin)

    core = _fenologia_core(zona, remote, profile, now)
    dia_actual = core["dia_actual"]
    hitos_ventana = [
        HitoProyeccion(
            nombre=h["nombre"],
            dia=h["dia_estimado"] - dia_actual,
            fecha=h["fecha_estimada"],
        )
        for h in core["hitos"]
        if 1 <= h["dia_estimado"] - dia_actual <= horizonte_dias
    ]

    base_date = now.date()
    return ProyeccionZona(
        zona_codigo=zona.codigo,
        zona_id=zona.id,
        generado_en=now,
        horizonte_dias=horizonte_dias,
        con_recomendacion=_puntos_proyeccion(con, base_date),
        sin_intervencion=_puntos_proyeccion(sin, base_date),
        diferencia_proyectada=diferencia,
        hitos=hitos_ventana,
    )


def build_confianza_proyeccion(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    *,
    now: datetime | None = None,
) -> list[ConfianzaZonaRow]:
    """Every zone's near-term (7-day) projection confidence, for the heatmap.
    One bulk read of the feeds, then the same score fit per zone."""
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

    rows: list[ConfianzaZonaRow] = []
    for zona in predio.zonas:
        serie = proyeccion.proyectar_score_diario(
            lecturas.get(zona.id, []),
            eventos.get(zona.id, []),
            profile,
            now,
            horizonte_dias=7,
        )
        conf = serie[-1].confianza if serie and serie[-1].valor is not None else 0.0
        rows.append(ConfianzaZonaRow(zona_codigo=zona.codigo, confianza=round(conf, 2)))
    return rows


def build_fenologia_zona(
    codigo: str,
    predio_id: str,
    remote: RemoteDataProvider,
    *,
    now: datetime | None = None,
) -> FenologiaZona:
    """GDD phenology for one zone."""
    now = now or clock.now()
    predio, zona = scada_service.load_zona(codigo, predio_id)
    profile = get_profile(predio.cultivo)
    core = _fenologia_core(zona, remote, profile, now)
    return FenologiaZona(
        zona_codigo=zona.codigo,
        generado_en=now,
        cultivo=predio.cultivo,
        base_c=profile.fenologia.base_c,
        dia_actual=core["dia_actual"],
        gdd_acumulado=core["gdd_acumulado"],
        gdd_por_dia_reciente=round(core["tasa"], 2),
        hitos=[HitoFenologico(**h) for h in core["hitos"]],
    )


def build_precision_historica(
    codigo: str,
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    *,
    now: datetime | None = None,
    dias: int,
) -> PrecisionHistorica:
    """Backtest: for each of the last `dias` days d (leaving a 3-day gap so a
    real score exists to compare against), what the 3-day score forecast said
    as-of d vs the score that actually materialised at d+3. In demo the past is
    deterministic ground truth; in production this is limited by stored history."""
    now = now or clock.now()
    predio, zona = scada_service.load_zona(codigo, predio_id)
    profile = get_profile(predio.cultivo)

    desde = now - timedelta(days=dias + 12)
    lecturas = sorted(
        remote.get_readings([zona.id], desde, now), key=lambda r: r.timestamp
    )
    eventos = sorted(
        operational.get_events([zona.id], desde, now), key=lambda e: e.timestamp
    )

    puntos: list[PuntoPrecision] = []
    for k in range(3, dias):
        d = now - timedelta(days=k)
        lect_d = [le for le in lecturas if le.timestamp <= d]
        evt_d = [ev for ev in eventos if ev.timestamp <= d]
        proj = proyeccion.proyectar_score_diario(
            lect_d, evt_d, profile, d, horizonte_dias=3
        )
        if not proj or proj[-1].valor is None:
            continue
        predicho = round(proj[-1].valor, 1)

        d3 = d + timedelta(days=3)
        lect_d3 = [le for le in lecturas if le.timestamp <= d3]
        evt_d3 = [ev for ev in eventos if ev.timestamp <= d3]
        if not lect_d3:
            continue
        real = round(
            health_service.compute_estado_zona(
                zona.id, lect_d3, evt_d3, profile, d3
            ).score_salud,
            1,
        )
        puntos.append(
            PuntoPrecision(
                fecha=d3.date(),
                predicho=predicho,
                real=real,
                error_abs=round(abs(predicho - real), 1),
            )
        )

    puntos.reverse()  # oldest day first, for a left-to-right chart
    error_promedio = (
        round(sum(p.error_abs for p in puntos) / len(puntos), 1) if puntos else 0.0
    )
    return PrecisionHistorica(
        zona_codigo=zona.codigo,
        generado_en=now,
        puntos=puntos,
        error_promedio_pct=error_promedio,
    )
