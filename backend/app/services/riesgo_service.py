"""
Purpose: Backend for the "Riesgos" screen. Consolidates three views that used to
         tell the same story separately -- plan-vs-executed, per-zone risk level,
         and priority queue -- into one severity-ranked board, plus a drought
         heatmap, chronic-incident recurrence, a per-zone detail drawer, and an
         irrigation-dose simulator. This module does not change how deficit,
         water balance, rain forecast or recommendations are computed (Fase 5);
         it only reprojects and aggregates what those layers already produce.
Inputs:  predio id / zona codigo; RemoteDataProvider + OperationalDataProvider +
         ClimateDataProvider; optional `now`; a horizonte ("24h" | "7d" | "30d").
Outputs: RiesgoPredio, list[MapaSequiaCelda], list[ReincidenciaZona],
         RiesgoDetalleZona, SimulacionZona.

Read-only. Never contacts the external system (that is recommendation_service's
approve() alone).

Window convention: metrics about what has already happened (plan vs. executed,
recurrence, execution deviation) replay a BACKWARD window [now - horas, now],
because "executed" only exists in the past. Metrics that project water balance
forward (deficit, litros_en_riesgo, the simulator curve) use a FORWARD window
[now, now + horas] / the next `dias` days, because rain and scheduled irrigation
are inherently forward-looking (app.providers get_precipitacion_diaria starts
"today"). The horizonte selector therefore recomputes both halves of the story
around the same instant `now`, just looking in different directions.

`_KC = 1.0` is a simplification: one crop coefficient regardless of phenological
stage. A per-stage `Kc` (there is already a `fenologia` block on CropProfile) is
a follow-up, not implemented here.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from app.core import clock
from app.ml import forecast
from app.ml.risk import predict_risk_critico_48h
from app.models.clima import ClimaHorario, PrecipitacionDia
from app.models.geografia import Predio, Zona
from app.models.operativo import EventoOperativo
from app.models.remoto import LecturaRemota
from app.models.riesgo import (
    BalanceHidricoDia,
    MapaSequiaCelda,
    PlanEjecutadoDia,
    PuntoSimulacion,
    ReincidenciaZona,
    RiesgoDetalleZona,
    RiesgoPredio,
    RiesgoPredioKpis,
    RiesgoZonaRow,
    SimulacionZona,
)
from app.providers.base import (
    ClimateDataProvider,
    OperationalDataProvider,
    RemoteDataProvider,
)
from app.services import health_service, recommendation_service, scada_service
from app.services.crop_profiles import CropProfile, get_profile

_LOOKBACK = timedelta(days=10)
_KC = 1.0  # coeficiente de cultivo -- simplificación; Kc por etapa llega después
_HORIZONTE_HORAS: dict[str, int] = {"24h": 24, "7d": 168, "30d": 720}
_ESTADO_PESO: dict[str, float] = {"optimo": 0.0, "atencion": 0.5, "critico": 1.0}
_LITROS_POR_MM_HA = 10_000.0  # 1 mm sobre 1 ha = 10 m3 = 10,000 L


# --- shared helpers ------------------------------------------------------------


def _zona_punto(zona: Zona) -> tuple[float, float]:
    """Representative (lat, lon) for a zona: the centroid of its polygon."""
    lat = sum(c.lat for c in zona.poligono) / len(zona.poligono)
    lon = sum(c.lon for c in zona.poligono) / len(zona.poligono)
    return lat, lon


def _dias_horizonte(horas: int) -> int:
    return max(1, -(-horas // 24))  # ceil division


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


# --- §3.2 pure calculations ------------------------------------------------


def _demanda_hidrica_mm(clima_horas: list[ClimaHorario], horas: int) -> float:
    """Water demand over `horas`: the hourly ET0 rate observed in `clima_horas`
    (the point's current + next-24h forecast) held constant and projected across
    the full window -- the only estimate available once the window outgrows the
    hourly forecast's own 24 h reach."""
    if not clima_horas or horas <= 0:
        return 0.0
    tasa_horaria = sum(h.et0_mm for h in clima_horas) / len(clima_horas)
    return round(tasa_horaria * _KC * horas, 2)


def _aporte_hidrico_mm(
    eventos_riego: list[EventoOperativo],
    precip_diaria: list[PrecipitacionDia],
    desde: datetime,
    hasta: datetime,
) -> float:
    """Water supplied over [desde, hasta]: scheduled/executed irrigation
    (1 L/m^2 ~= 1 mm) plus expected rain for the days inside that window."""
    riego_mm = sum(
        e.dosis_l_m2
        for e in eventos_riego
        if e.tipo == "riego" and desde <= e.timestamp <= hasta
    )
    lluvia_mm = sum(
        p.mm_esperados for p in precip_diaria if desde.date() <= p.fecha <= hasta.date()
    )
    return round(riego_mm + lluvia_mm, 2)


def _plan_vs_ejecutado_dias(
    zona: Zona,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    profile: CropProfile,
    desde: datetime,
    hasta: datetime,
) -> list[PlanEjecutadoDia]:
    """Day-by-day replay over [desde, hasta]: what
    recommendation_service.build_recommendation would have suggested as-of each
    day (0 if the action was "mantener") vs what was actually irrigated that
    day. Same backtest technique as prediccion_service.build_precision_historica."""
    lecturas = sorted(
        remote.get_readings([zona.id], desde - _LOOKBACK, hasta), key=lambda r: r.timestamp
    )
    eventos = sorted(
        operational.get_events([zona.id], desde - _LOOKBACK, hasta), key=lambda e: e.timestamp
    )

    dias: list[PlanEjecutadoDia] = []
    dia = desde.date()
    ultimo = hasta.date()
    while dia <= ultimo:
        d_dt = datetime.combine(dia, time.min, tzinfo=timezone.utc)
        lect_d = [le for le in lecturas if le.timestamp <= d_dt]
        evt_d = [ev for ev in eventos if ev.timestamp <= d_dt]
        estado = health_service.compute_estado_zona(zona.id, lect_d, evt_d, profile, d_dt)
        rec = recommendation_service.build_recommendation(
            zona, estado, lect_d, evt_d, profile, d_dt
        )
        recomendada = (
            float(rec.parametros.get("dosis_l_m2", 0.0))
            if rec.parametros.get("tipo") == "riego"
            else 0.0
        )
        ejecutada = sum(
            ev.dosis_l_m2 for ev in eventos if ev.tipo == "riego" and ev.timestamp.date() == dia
        )
        dias.append(
            PlanEjecutadoDia(
                fecha=dia,
                recomendada_l_m2=round(recomendada, 2),
                ejecutada_l_m2=round(ejecutada, 2),
            )
        )
        dia += timedelta(days=1)
    return dias


def _desvio_plan_ejecutado(
    codigo: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    desde: datetime,
    hasta: datetime,
    now: datetime,
    predio_id: str = "demo-predio",
) -> float:
    """Mean, over [desde, hasta], of (ejecutada - recomendada) / max(recomendada,
    0.5) for each day. Negative = sub-execution (the field applied less than the
    engine would have recommended that day)."""
    predio, zona = scada_service.load_zona(codigo, predio_id)
    profile = get_profile(predio.cultivo)
    dias = _plan_vs_ejecutado_dias(zona, remote, operational, profile, desde, hasta)
    if not dias:
        return 0.0
    desvios = [
        (d.ejecutada_l_m2 - d.recomendada_l_m2) / max(d.recomendada_l_m2, 0.5) for d in dias
    ]
    return round(sum(desvios) / len(desvios), 3)


def severidad(deficit_pct: float, desvio_pct: float, estado: str, p_critico: float) -> float:
    """Composite 0..1 severity: 40% projected deficit, 20% execution drift
    (magnitude, either direction), 20% current traffic-light state, 20% 48h
    critical-risk probability."""
    estado_peso = _ESTADO_PESO.get(estado, 0.0)
    valor = (
        0.4 * deficit_pct
        + 0.2 * min(1.0, abs(desvio_pct))
        + 0.2 * estado_peso
        + 0.2 * p_critico
    )
    return round(_clamp01(valor), 3)


# --- reincidencia classification helpers ---------------------------------


def _clasificar_incidente(factor: str, humedad_actual: float | None, profile: CropProfile) -> str | None:
    """Which recurring-incident bucket (if any) a compute_estado_zona factor
    falls into, per spec §3.2."""
    texto = factor.lower()
    if "humedad" in texto or "riego" in texto:
        techo = profile.humedad_optima_max_pct + profile.tolerancia_humedad_pct
        if humedad_actual is not None and humedad_actual > techo:
            return "sobre_riego"
        return "sub_riego"
    if "térmic" in texto or "temperatura" in texto:
        return "estres_termico"
    return None


def _tendencia(fechas: list[date]) -> str:
    """Compare the mean gap between occurrences in the first half of the run
    vs the second half. 'acelera' if recent gaps are materially shorter,
    'espacia' if materially longer, else 'estable'."""
    gaps = [(b - a).days for a, b in zip(fechas, fechas[1:])]
    if len(gaps) < 2:
        return "estable"
    mid = len(gaps) // 2
    vieja, reciente = gaps[:mid], gaps[mid:]
    media_vieja = sum(vieja) / len(vieja)
    media_reciente = sum(reciente) / len(reciente)
    if media_vieja <= 0:
        return "estable"
    if media_reciente < 0.8 * media_vieja:
        return "acelera"
    if media_reciente > 1.25 * media_vieja:
        return "espacia"
    return "estable"


def _recomendacion_activa(zona: Zona) -> str | None:
    """The zone's most recent already-built recommendation, if it is a 'riego'
    one (all three recurrence types are watering/temperature patterns, so any
    active irrigation recommendation for the zone counts as related). Read-only
    -- never builds a new one, so repeated reads stay deterministic; a link only
    appears once something else (e.g. the zone's Prediction screen or the
    simulator) has already generated a recommendation for that zone."""
    recs = [r for r in recommendation_service.list_all() if r.zona_id == zona.id]
    if not recs:
        return None
    activa = recs[0]  # list_all() sorts newest-timestamp first
    return activa.id if activa.parametros.get("tipo") == "riego" else None


def _reincidencias_predio(
    predio: Predio,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    now: datetime,
    horizonte: Literal["24h", "7d", "30d"],
    *,
    solo_zona: str | None = None,
) -> list[ReincidenciaZona]:
    horas = _HORIZONTE_HORAS[horizonte]
    desde = now - timedelta(hours=horas)
    profile = get_profile(predio.cultivo)

    ocurrencias: dict[tuple[str, str], list[date]] = defaultdict(list)
    zonas_por_codigo: dict[str, Zona] = {}
    for zona in predio.zonas:
        if solo_zona is not None and zona.codigo != solo_zona:
            continue
        zonas_por_codigo[zona.codigo] = zona
        lecturas = sorted(
            remote.get_readings([zona.id], desde - _LOOKBACK, now), key=lambda r: r.timestamp
        )
        eventos = sorted(
            operational.get_events([zona.id], desde - _LOOKBACK, now), key=lambda e: e.timestamp
        )
        dia = desde.date()
        ultimo = now.date()
        while dia <= ultimo:
            d_dt = datetime.combine(dia, time.min, tzinfo=timezone.utc)
            lect_d = [le for le in lecturas if le.timestamp <= d_dt]
            if lect_d:
                evt_d = [ev for ev in eventos if ev.timestamp <= d_dt]
                estado = health_service.compute_estado_zona(zona.id, lect_d, evt_d, profile, d_dt)
                if estado.factores_riesgo:
                    latest = max(lect_d, key=lambda r: r.timestamp)
                    tipo = _clasificar_incidente(
                        estado.factores_riesgo[0], latest.humedad_suelo_pct, profile
                    )
                    if tipo:
                        ocurrencias[(zona.codigo, tipo)].append(dia)
            dia += timedelta(days=1)

    filas: list[ReincidenciaZona] = []
    for (codigo, tipo), fechas in ocurrencias.items():
        fechas_ordenadas = sorted(fechas)
        conteo = len(fechas_ordenadas)
        if conteo < 2:
            continue
        tendencia = _tendencia(fechas_ordenadas)
        clasificacion = "agronomico"
        if tipo == "sub_riego" and conteo >= 3:
            desvio = _desvio_plan_ejecutado(codigo, remote, operational, desde, now, now, predio.id)
            if desvio < 0:
                clasificacion = "hardware"
        filas.append(
            ReincidenciaZona(
                zona_codigo=codigo,
                tipo=tipo,  # type: ignore[arg-type]
                ocurrencias=fechas_ordenadas,
                conteo=conteo,
                tendencia=tendencia,  # type: ignore[arg-type]
                clasificacion=clasificacion,  # type: ignore[arg-type]
                recomendacion_id=_recomendacion_activa(zonas_por_codigo[codigo]),
            )
        )
    filas.sort(key=lambda r: (r.zona_codigo, r.tipo))
    return filas


# --- §3.2 public builders ---------------------------------------------------


def build_riesgo_predio(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    climate: ClimateDataProvider,
    *,
    now: datetime | None = None,
    horizonte: Literal["24h", "7d", "30d"] = "7d",
) -> RiesgoPredio:
    """Unified risk board: one bulk read of both feeds, then per zone a
    forward-projected water deficit and a backward execution-deviation replay,
    folded into one severity. Ranked worst-first; `prioridad` assigned after
    sorting."""
    now = now or clock.now()
    horas = _HORIZONTE_HORAS[horizonte]
    hasta = now + timedelta(hours=horas)
    dias_horizonte = _dias_horizonte(horas)

    predio = scada_service._load_predio(predio_id)
    profile = get_profile(predio.cultivo)
    zona_ids = [z.id for z in predio.zonas]

    lecturas = scada_service._group_by_zone(
        remote.get_readings(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    eventos_hist = scada_service._group_by_zone(
        operational.get_events(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    eventos_futuros = scada_service._group_by_zone(
        operational.get_events(zona_ids, now, hasta), zona_ids
    )

    filas: list[RiesgoZonaRow] = []
    litros_en_riesgo = 0.0
    deficit_total = 0.0
    for zona in predio.zonas:
        zona_lecturas = lecturas.get(zona.id, [])
        zona_eventos = eventos_hist.get(zona.id, [])
        zona_eventos_futuros = eventos_futuros.get(zona.id, [])

        estado = health_service.compute_estado_zona(
            zona.id, zona_lecturas, zona_eventos, profile, now
        )
        latest = max(zona_lecturas, key=lambda r: r.timestamp) if zona_lecturas else None
        riesgo = predict_risk_critico_48h(
            recommendation_service._risk_features(
                latest, zona_lecturas, zona_eventos, estado, profile, now
            )
        )

        lat, lon = _zona_punto(zona)
        clima_horas = climate.get_clima(lat, lon).proximas_24h
        precip = climate.get_precipitacion_diaria(lat, lon, dias_horizonte)

        demanda = _demanda_hidrica_mm(clima_horas, horas)
        aporte = _aporte_hidrico_mm(zona_eventos_futuros, precip, now, hasta)
        deficit_mm = max(0.0, demanda - aporte)
        deficit_pct = min(1.0, deficit_mm / demanda) if demanda > 0 else 0.0

        lluvia_mm = sum(p.mm_esperados for p in precip)
        deficit_sin_lluvia = max(0.0, demanda - lluvia_mm)
        litros_en_riesgo += deficit_sin_lluvia * zona.superficie_ha * _LITROS_POR_MM_HA

        desvio_pct = _desvio_plan_ejecutado(
            zona.codigo, remote, operational, now - timedelta(hours=horas), now, now, predio_id
        )
        sev = severidad(deficit_pct, desvio_pct, estado.estado, riesgo["probabilidad"])

        deficit_total += deficit_mm
        filas.append(
            RiesgoZonaRow(
                zona_codigo=zona.codigo,
                deficit_hidrico_mm=round(deficit_mm, 2),
                deficit_pct=round(deficit_pct, 3),
                desvio_plan_ejecutado_pct=desvio_pct,
                prioridad=1,  # placeholder, reassigned below after sort
                severidad=sev,
                estado_actual=estado.estado,  # type: ignore[arg-type]
            )
        )

    filas.sort(key=lambda r: r.severidad, reverse=True)
    zonas_out = [row.model_copy(update={"prioridad": i + 1}) for i, row in enumerate(filas)]
    zonas_riesgo_alto = sum(1 for r in zonas_out if r.severidad >= 0.6)

    return RiesgoPredio(
        predio_id=predio.id,
        generado_en=now,
        horizonte=horizonte,
        zonas=zonas_out,
        kpis=RiesgoPredioKpis(
            litros_en_riesgo=round(litros_en_riesgo, 1),
            zonas_riesgo_alto=zonas_riesgo_alto,
            deficit_total_mm=round(deficit_total, 2),
        ),
    )


def build_mapa_sequia(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    climate: ClimateDataProvider,
    *,
    now: datetime | None = None,
    horizonte: Literal["24h", "7d", "30d"] = "7d",
) -> list[MapaSequiaCelda]:
    """Drought heatmap: one cell per zone at its grid position, intensity =
    the same normalised deficit_pct as the risk board."""
    now = now or clock.now()
    riesgo = build_riesgo_predio(
        predio_id, remote, operational, climate, now=now, horizonte=horizonte
    )
    predio = scada_service._load_predio(predio_id)
    posicion = {z.codigo: (z.fila, z.columna) for z in predio.zonas}
    return [
        MapaSequiaCelda(
            zona_codigo=row.zona_codigo,
            fila=posicion[row.zona_codigo][0],
            columna=posicion[row.zona_codigo][1],
            intensidad=row.deficit_pct,
        )
        for row in riesgo.zonas
    ]


def build_reincidencia(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    *,
    now: datetime | None = None,
    horizonte: Literal["24h", "7d", "30d"] = "7d",
) -> list[ReincidenciaZona]:
    """Chronic-incident recurrence across the predio, replaying
    health_service.compute_estado_zona day by day over the backward window.
    Reconstructed from the deterministic demo feed since there is no persisted
    incident history yet; only zones with conteo >= 2 are returned."""
    now = now or clock.now()
    predio = scada_service._load_predio(predio_id)
    return _reincidencias_predio(predio, remote, operational, now, horizonte)


def build_riesgo_detalle(
    codigo: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    climate: ClimateDataProvider,
    *,
    predio_id: str = "demo-predio",
    now: datetime | None = None,
    horizonte: Literal["24h", "7d", "30d"] = "7d",
) -> RiesgoDetalleZona:
    """Drawer detail for one zone: the backward plan-vs-executed replay, the
    forward daily water balance, and the zone's recurrence pattern (if any)."""
    now = now or clock.now()
    horas = _HORIZONTE_HORAS[horizonte]
    predio, zona = scada_service.load_zona(codigo, predio_id)
    profile = get_profile(predio.cultivo)

    # plan vs ejecutado: backward window, what was actually applied.
    desde_pasado = now - timedelta(hours=horas)
    plan_vs_ejecutado = _plan_vs_ejecutado_dias(
        zona, remote, operational, profile, desde_pasado, now
    )

    # balance hidrico: forward window, rain forecast only reaches ahead of now.
    hasta_futuro = now + timedelta(hours=horas)
    eventos_futuros = [
        e
        for e in operational.get_events([zona.id], now, hasta_futuro)
        if e.tipo == "riego"
    ]
    lat, lon = _zona_punto(zona)
    clima_horas = climate.get_clima(lat, lon).proximas_24h
    demanda_diaria = _demanda_hidrica_mm(clima_horas, 24)
    precip = climate.get_precipitacion_diaria(lat, lon, _dias_horizonte(horas))

    balance: list[BalanceHidricoDia] = []
    deficit_acum = 0.0
    for p in precip:
        riego_dia = sum(
            e.dosis_l_m2 for e in eventos_futuros if e.timestamp.date() == p.fecha
        )
        aporte_dia = riego_dia + p.mm_esperados
        deficit_acum = max(0.0, deficit_acum + demanda_diaria - aporte_dia)
        balance.append(
            BalanceHidricoDia(
                fecha=p.fecha,
                demanda_mm=round(demanda_diaria, 2),
                aporte_mm=round(aporte_dia, 2),
                deficit_acum_mm=round(deficit_acum, 2),
            )
        )

    reincidencias = _reincidencias_predio(
        predio, remote, operational, now, horizonte, solo_zona=zona.codigo
    )

    return RiesgoDetalleZona(
        zona_codigo=zona.codigo,
        generado_en=now,
        horizonte=horizonte,
        plan_vs_ejecutado=plan_vs_ejecutado,
        balance_hidrico=balance,
        reincidencia=reincidencias[0] if reincidencias else None,
    )


# --- simulator ---------------------------------------------------------------


def _curva_humedad(
    dosis: float,
    zona_id: str,
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    now: datetime,
    precip: list[PrecipitacionDia],
    rate_fit,
    sigma: float,
    humedad_actual: float,
) -> list[tuple[float, float, float]]:
    """(humedad_pct, minimo, maximo) per day in `precip`: forecast.forecast_
    humedad's own rate model, evaluated day by day with a synthetic 'riego'
    event of `dosis` injected at `now`, plus the day's expected rain folded
    into the curve (capped at 100), same band-width formula as forecast_humedad."""
    riego_sintetico = EventoOperativo(
        id=f"sim-{zona_id}-{now.isoformat()}",
        zona_id=zona_id,
        timestamp=now,
        tipo="riego",
        dosis_l_m2=dosis,
        nutrientes=None,
        origen="manual",
    )
    eventos_sim = [*eventos, riego_sintetico]

    curva: list[tuple[float, float, float]] = []
    for i, p in enumerate(precip, start=1):
        at_ts = now + timedelta(days=i)
        if rate_fit is None:
            rate = forecast.slope_per_hour(lecturas[-6:]) if lecturas else 0.0
        else:
            fila = forecast._feature_row(lecturas, eventos_sim, at_ts)
            rate = float(rate_fit.predict([fila])[0])
        horas_i = 24.0 * i
        base = _clamp01((humedad_actual + rate * horas_i) / 100.0) * 100.0
        valor = _clamp01((base + p.mm_esperados) / 100.0) * 100.0
        half = 0.5 + 1.96 * max(sigma, 0.05) * horas_i
        minimo = _clamp01((valor - half) / 100.0) * 100.0
        maximo = _clamp01((valor + half) / 100.0) * 100.0
        curva.append((valor, minimo, maximo))
    return curva


def build_simulacion(
    codigo: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    climate: ClimateDataProvider,
    *,
    predio_id: str = "demo-predio",
    dosis_l_m2: float,
    horizonte: Literal["7d", "30d"] = "7d",
    now: datetime | None = None,
) -> SimulacionZona:
    """Daily soil-moisture projection for a candidate irrigation dose:
    forecast.forecast_humedad's own rate model, replayed day by day with the
    dose injected as a synthetic 'riego' event at `now`, plus the day's
    expected rain folded into the curve (capped at 100)."""
    now = now or clock.now()
    horas = _HORIZONTE_HORAS[horizonte]
    dias_horizonte = _dias_horizonte(horas)

    predio, zona = scada_service.load_zona(codigo, predio_id)
    profile = get_profile(predio.cultivo)

    lecturas = sorted(
        remote.get_readings([zona.id], now - _LOOKBACK, now), key=lambda r: r.timestamp
    )
    eventos = sorted(
        operational.get_events([zona.id], now - _LOOKBACK, now), key=lambda e: e.timestamp
    )
    humedad_actual = lecturas[-1].humedad_suelo_pct if lecturas else 0.0

    fitted = forecast._fit_rate_model(lecturas, eventos) if lecturas else None
    rate_fit, sigma = fitted if fitted is not None else (None, 0.4)
    if rate_fit is not None:
        # Guard rail, not a new model: more water applied must never project
        # LESS soil moisture (same guarantee proyeccion.aplicar_uplift gives the
        # score projection). The historical fit could in principle assign the
        # dose feature a slightly negative weight from noise; floor it at 0 so
        # the simulator's dose slider is always monotonic.
        dose_idx = forecast.HUMEDAD_FEATURES.index("dosis_ultimo_riego")
        if rate_fit.coef_[dose_idx] < 0.0:
            rate_fit.coef_[dose_idx] = 0.0

    lat, lon = _zona_punto(zona)
    precip = climate.get_precipitacion_diaria(lat, lon, dias_horizonte)

    curva = _curva_humedad(
        dosis_l_m2, zona.id, lecturas, eventos, now, precip, rate_fit, sigma, humedad_actual
    )
    puntos = [
        PuntoSimulacion(
            dia=i,
            fecha=p.fecha,
            humedad_pct=round(valor, 1),
            minimo=round(mn, 1),
            maximo=round(mx, 1),
        )
        for i, (p, (valor, mn, mx)) in enumerate(zip(precip, curva), start=1)
    ]

    techo_desperdicio = profile.humedad_optima_max_pct + profile.tolerancia_humedad_pct * 0.5
    desperdicio = any(pt.humedad_pct > techo_desperdicio for pt in puntos)
    lluvia_total = round(sum(p.mm_esperados for p in precip), 1)

    objetivo = (profile.humedad_optima_min_pct + profile.humedad_optima_max_pct) / 2.0
    lo, hi = 0.0, 8.0
    for _ in range(14):
        mid = (lo + hi) / 2.0
        curva_mid = _curva_humedad(
            mid, zona.id, lecturas, eventos, now, precip, rate_fit, sigma, humedad_actual
        )
        val_final = curva_mid[-1][0] if curva_mid else humedad_actual
        if val_final < objetivo:
            lo = mid
        else:
            hi = mid
    dosis_sugerida = round((lo + hi) / 2.0, 1)

    if desperdicio:
        mensaje = (
            f"Con {dosis_l_m2:.1f} L/m² la humedad proyectada supera el óptimo del "
            f"{profile.cultivo} dado el pronóstico de lluvia; considere bajar a "
            f"{dosis_sugerida:.1f} L/m²."
        )
    elif puntos and puntos[-1].humedad_pct < profile.humedad_optima_min_pct:
        mensaje = (
            f"Con {dosis_l_m2:.1f} L/m² la humedad proyectada queda por debajo del "
            f"óptimo del {profile.cultivo}; considere subir a {dosis_sugerida:.1f} L/m²."
        )
    else:
        mensaje = (
            f"Con {dosis_l_m2:.1f} L/m² la humedad proyectada se mantiene dentro del "
            f"óptimo del {profile.cultivo} durante el horizonte simulado."
        )

    return SimulacionZona(
        zona_codigo=zona.codigo,
        generado_en=now,
        dosis_l_m2=dosis_l_m2,
        horizonte=horizonte,
        puntos=puntos,
        lluvia_mm_horizonte=lluvia_total,
        desperdicio=desperdicio,
        mensaje=mensaje,
        dosis_sugerida=dosis_sugerida,
    )
