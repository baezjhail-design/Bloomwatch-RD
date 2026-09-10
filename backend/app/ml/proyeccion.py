"""
Purpose: Long-horizon daily projection of the zone health score for the
         Prediction & Irrigation screen. Two curves:
         - `sin_intervencion`: the historical score trend continued day by day,
           using the SAME Ridge fit as app.ml.forecast (no new model, no retune).
         - `con_recomendacion`: that baseline plus the deterministic expected
           effect of applying the zone's active irrigation recommendation,
           derived from the crop profile weights — the same scoring logic
           projected forward, never a new predictor and never an action.
Inputs:  a zone's recent LecturaRemota + EventoOperativo, a CropProfile, `now`,
         a horizon in days, and the active recommendation's `parametros`.
Outputs: list[Interval] (one per day, 1..N) and a scalar projected difference.

This module only projects. It never contacts the external system.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.ml import forecast
from app.ml.forecast import Interval
from app.models import EventoOperativo, LecturaRemota
from app.services.crop_profiles import CropProfile

# Days for the recommended irrigation to take full effect on the moisture-driven
# part of the score. Before this the uplift ramps in linearly.
_RAMPA_DIAS = 3.0
# Ceiling on how much a single irrigation recommendation can lift the projected
# score. The moisture sub-score is only one weighted factor; even a full dose
# should not swing the whole verdict.
_UPLIFT_TOPE = 18.0
# forecast.score_interval_at's half-width grows with sqrt(days); it was tuned for
# 3-7 day horizons and saturates to the full [0, 100] range past ~2 weeks. On a
# 30-90 day projection we cap the half-width so the band still WIDENS with
# distance but stays a legible ribbon rather than a full-height fog. The falling
# `confianza` already carries the "we are much less sure out here" signal.
_ANCHO_MEDIO_MAX = 26.0


def _acotar_banda(iv: Interval) -> Interval:
    if iv.valor is None or iv.minimo is None or iv.maximo is None:
        return iv
    if (iv.maximo - iv.minimo) / 2.0 <= _ANCHO_MEDIO_MAX:
        return iv
    return Interval(
        iv.valor,
        round(max(0.0, iv.valor - _ANCHO_MEDIO_MAX), 1),
        round(min(100.0, iv.valor + _ANCHO_MEDIO_MAX), 1),
        iv.confianza,
    )


def proyectar_score_diario(
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    profile: CropProfile,
    now: datetime | None = None,
    *,
    horizonte_dias: int,
) -> list[Interval]:
    """The `sin_intervencion` baseline: the score trend evaluated at day 1..N."""
    now = now or datetime.now(timezone.utc)
    fit = forecast.fit_score(lecturas, eventos, profile, now)
    if fit is None:
        return [Interval(None, None, None, 0.0) for _ in range(horizonte_dias)]
    return [
        _acotar_banda(forecast.score_interval_at(fit, float(dia)))
        for dia in range(1, horizonte_dias + 1)
    ]


def uplift_recomendacion(parametros: dict, profile: CropProfile, dia: int) -> float:
    """Expected score uplift on day `dia` from following an irrigation
    recommendation. Deterministic: scales with the dose and the crop's humidity
    weight, ramps in over `_RAMPA_DIAS`, then holds (the recommendation is
    assumed re-applied as needed). Zero for a 'mantener' recommendation."""
    if parametros.get("tipo") != "riego":
        return 0.0
    dosis = float(parametros.get("dosis_l_m2", 0.0) or 0.0)
    if dosis <= 0.0:
        return 0.0
    fuerza = min(1.0, dosis / 3.0)  # 3 L/m2 counts as a full corrective lamina
    tope = min(_UPLIFT_TOPE, profile.pesos.humedad * 40.0 * fuerza)
    rampa = min(1.0, dia / _RAMPA_DIAS)
    return round(tope * rampa, 2)


def aplicar_uplift(
    base: list[Interval], profile: CropProfile, parametros: dict
) -> list[Interval]:
    """`con_recomendacion` = baseline + the recommendation's expected effect,
    clamped to [0, 100]. Confidence is inherited from the baseline point."""
    out: list[Interval] = []
    for i, iv in enumerate(base, start=1):
        if iv.valor is None:
            out.append(iv)
            continue
        u = uplift_recomendacion(parametros, profile, i)
        out.append(
            Interval(
                round(min(100.0, iv.valor + u), 1),
                round(min(100.0, (iv.minimo or 0.0) + u), 1),
                round(min(100.0, (iv.maximo or 0.0) + u), 1),
                iv.confianza,
            )
        )
    return out


def diferencia_proyectada(
    con: list[Interval], sin: list[Interval]
) -> float:
    """con - sin at the horizon (last day). 0.0 when either end is undefined."""
    if not con or not sin or con[-1].valor is None or sin[-1].valor is None:
        return 0.0
    return round(con[-1].valor - sin[-1].valor, 1)
