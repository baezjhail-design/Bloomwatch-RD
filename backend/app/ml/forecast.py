"""
Purpose: Short-horizon forecasts per zone.
         - Soil moisture at 6 / 12 / 24 h, from a Ridge model on:
           current humidity, slope of the last readings, temperature, hours since
           last irrigation, and last irrigation dose.
         - Health score at 3 / 7 days, from a Ridge trend on the recomputed
           score history.
         Every result is an interval (valor, minimo, maximo) with a confidence,
         never a bare number. When there is not enough history the model falls
         back to a persistence estimate with a wide interval.
Inputs:  a zone's recent LecturaRemota + EventoOperativo, a CropProfile, `now`.
Outputs: dict of horizon -> Interval.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
from sklearn.linear_model import Ridge

from app.models import EventoOperativo, LecturaRemota
from app.services import health_service
from app.services.crop_profiles import CropProfile

# Feature order used by the moisture rate model (documented for the risk model too).
HUMEDAD_FEATURES = (
    "humedad_actual",
    "pendiente_humedad_h",
    "temperatura_c",
    "horas_desde_riego",
    "dosis_ultimo_riego",
)

_HUMEDAD_HORIZONS = {"6h": 6, "12h": 12, "24h": 24}
_SCORE_HORIZONS = {"3d": 3, "7d": 7}
_NO_RIEGO_HOURS = 720.0  # stand-in when a zone has no irrigation on record


@dataclass
class Interval:
    valor: float | None
    minimo: float | None
    maximo: float | None
    confianza: float


def slope_per_hour(readings: list[LecturaRemota]) -> float:
    if len(readings) < 2:
        return 0.0
    t0 = readings[0].timestamp
    xs = np.array([(r.timestamp - t0).total_seconds() / 3600.0 for r in readings])
    ys = np.array([r.humedad_suelo_pct for r in readings])
    return float(np.polyfit(xs, ys, 1)[0])


def _last_riego_before(
    eventos: list[EventoOperativo], ts: datetime
) -> EventoOperativo | None:
    riegos = [e for e in eventos if e.tipo == "riego" and e.timestamp <= ts]
    return max(riegos, key=lambda e: e.timestamp) if riegos else None


def _feature_row(
    readings_upto: list[LecturaRemota], eventos: list[EventoOperativo], at_ts: datetime
) -> list[float]:
    last = readings_upto[-1]
    riego = _last_riego_before(eventos, at_ts)
    horas_riego = (
        (at_ts - riego.timestamp).total_seconds() / 3600.0
        if riego is not None
        else _NO_RIEGO_HOURS
    )
    dosis = riego.dosis_l_m2 if riego is not None else 0.0
    return [
        last.humedad_suelo_pct,
        slope_per_hour(readings_upto[-6:]),
        last.temperatura_c,
        horas_riego,
        dosis,
    ]


def _fit_rate_model(
    readings: list[LecturaRemota], eventos: list[EventoOperativo]
) -> tuple[Ridge, float] | None:
    """Ridge predicting the per-hour change in soil moisture from HUMEDAD_FEATURES."""
    rows: list[list[float]] = []
    targets: list[float] = []
    for i in range(1, len(readings)):
        prev = readings[:i]
        nxt = readings[i]
        dt_h = (nxt.timestamp - prev[-1].timestamp).total_seconds() / 3600.0
        if dt_h <= 0:
            continue
        rows.append(_feature_row(prev, eventos, prev[-1].timestamp))
        targets.append((nxt.humedad_suelo_pct - prev[-1].humedad_suelo_pct) / dt_h)
    if len(rows) < 4:
        return None
    x = np.array(rows)
    y = np.array(targets)
    model = Ridge(alpha=1.0).fit(x, y)
    resid = y - model.predict(x)
    sigma = float(np.std(resid, ddof=1)) if len(resid) > 1 else 1.0
    return model, sigma


def forecast_humedad(
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    now: datetime | None = None,
) -> dict[str, Interval]:
    now = now or datetime.now(timezone.utc)
    readings = sorted(lecturas, key=lambda r: r.timestamp)
    if not readings:
        return {h: Interval(None, None, None, 0.0) for h in _HUMEDAD_HORIZONS}

    current = readings[-1].humedad_suelo_pct
    fitted = _fit_rate_model(readings, eventos)
    if fitted is None:
        rate = slope_per_hour(readings[-6:])
        sigma = 0.4
    else:
        model, sigma = fitted
        rate = float(model.predict(np.array([_feature_row(readings, eventos, now)]))[0])

    out: dict[str, Interval] = {}
    for label, hours in _HUMEDAD_HORIZONS.items():
        valor = float(np.clip(current + rate * hours, 0.0, 100.0))
        half = 0.5 + 1.96 * max(sigma, 0.05) * hours
        out[label] = Interval(
            round(valor, 1),
            round(float(np.clip(valor - half, 0.0, 100.0)), 1),
            round(float(np.clip(valor + half, 0.0, 100.0)), 1),
            round(float(np.clip(1.0 - half / 30.0, 0.05, 0.95)), 2),
        )
    return out


def forecast_score(
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    profile: CropProfile,
    now: datetime | None = None,
) -> dict[str, Interval]:
    now = now or datetime.now(timezone.utc)
    readings = sorted(lecturas, key=lambda r: r.timestamp)
    if not readings:
        return {h: Interval(None, None, None, 0.0) for h in _SCORE_HORIZONS}

    # Recompute the score at each historical point to get a series to fit.
    series: list[tuple[float, float]] = []
    t0 = readings[0].timestamp
    for i in range(2, len(readings) + 1):
        subset = readings[:i]
        estado = health_service.compute_estado_zona(
            "_", subset, eventos, profile, subset[-1].timestamp
        )
        days = (subset[-1].timestamp - t0).total_seconds() / 86_400.0
        series.append((days, estado.score_salud))

    current_score = series[-1][1] if series else 0.0
    if len(series) < 3:
        half = 25.0
        return {
            label: Interval(
                round(current_score, 1),
                round(max(0.0, current_score - half), 1),
                round(min(100.0, current_score + half), 1),
                0.2,
            )
            for label in _SCORE_HORIZONS
        }

    xs = np.array([[d, 1.0] for d, _ in series])
    ys = np.array([s for _, s in series])
    model = Ridge(alpha=1.0).fit(xs, ys)
    sigma = float(np.std(ys - model.predict(xs), ddof=1))
    now_days = (now - t0).total_seconds() / 86_400.0

    out: dict[str, Interval] = {}
    for label, days in _SCORE_HORIZONS.items():
        valor = float(np.clip(model.predict(np.array([[now_days + days, 1.0]]))[0], 0.0, 100.0))
        half = 4.0 + 1.96 * max(sigma, 1.0) * float(np.sqrt(days))
        out[label] = Interval(
            round(valor, 1),
            round(max(0.0, valor - half), 1),
            round(min(100.0, valor + half), 1),
            round(float(np.clip(1.0 - half / 45.0, 0.05, 0.95)), 2),
        )
    return out
