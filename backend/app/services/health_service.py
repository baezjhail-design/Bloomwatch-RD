"""
Purpose: Analysis engine. Fuses the two data feeds into an EstadoZona: a 0-100
         composite health score, a traffic-light state, and a readable Spanish
         list of what is dragging the score down. Scoring weights and crop limits
         come from app.services.crop_profiles - never hardcoded in the formula.
Inputs:  a zona id, recent LecturaRemota + EventoOperativo for that zona, a
         CropProfile, and the reference instant.
Outputs: EstadoZona.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.core import clock
from app.models import EstadoZona, EventoOperativo, LecturaRemota
from app.services.crop_profiles import CropProfile

# score_salud cutoffs for the traffic light.
OPTIMO_MIN = 75.0
ATENCION_MIN = 45.0

# A sub-score at or above this is "fine" and does not raise a risk factor.
_FACTOR_CUTOFF = 0.85


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def _humanize_elapsed(hours: float) -> str:
    if hours < 48.0:
        return f"{hours:.0f} h"
    return f"{hours / 24.0:.0f} días"


def state_for_score(score: float) -> str:
    if score >= OPTIMO_MIN:
        return "optimo"
    if score >= ATENCION_MIN:
        return "atencion"
    return "critico"


def compute_estado_zona(
    zona_id: str,
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    profile: CropProfile,
    now: datetime | None = None,
) -> EstadoZona:
    """Fuse the latest reading and irrigation history into one EstadoZona."""
    now = now or clock.now()

    if not lecturas:
        return EstadoZona(
            zona_id=zona_id,
            timestamp=now,
            estado="critico",
            score_salud=0.0,
            factores_riesgo=["Sin lecturas recientes de la zona"],
        )

    latest = max(lecturas, key=lambda r: r.timestamp)
    riegos = [e for e in eventos if e.tipo == "riego"]
    last_riego = max(riegos, key=lambda e: e.timestamp) if riegos else None

    subscores: dict[str, float] = {}
    factors: list[tuple[float, str]] = []

    # --- soil moisture vs the crop's optimal band ---
    humedad = latest.humedad_suelo_pct
    low, high = profile.humedad_optima_min_pct, profile.humedad_optima_max_pct
    if humedad < low:
        distance = low - humedad
    elif humedad > high:
        distance = humedad - high
    else:
        distance = 0.0
    subscores["humedad"] = _clamp01(1.0 - distance / profile.tolerancia_humedad_pct)
    if subscores["humedad"] < _FACTOR_CUTOFF:
        factors.append(
            (subscores["humedad"], f"humedad {humedad:.0f}% (óptimo {low:.0f}-{high:.0f}%)")
        )

    # --- thermal stress above the crop threshold ---
    exceso = max(0.0, latest.temperatura_c - profile.umbral_termico_c)
    subscores["estres_termico"] = _clamp01(
        1.0 - exceso / profile.rango_estres_termico_c
    )
    if subscores["estres_termico"] < _FACTOR_CUTOFF:
        factors.append(
            (
                subscores["estres_termico"],
                f"temperatura {latest.temperatura_c:.0f}°C "
                f"(umbral {profile.umbral_termico_c:.0f}°C)",
            )
        )

    # --- time since the last irrigation ---
    if last_riego is None:
        subscores["dias_sin_riego"] = 0.0
        factors.append((0.0, "sin riego registrado"))
    else:
        elapsed_h = max(0.0, (now - last_riego.timestamp).total_seconds() / 3600.0)
        subscores["dias_sin_riego"] = _clamp01(
            1.0 - (elapsed_h / 24.0) / profile.dias_sin_riego_criticos
        )
        if subscores["dias_sin_riego"] < _FACTOR_CUTOFF:
            factors.append(
                (
                    subscores["dias_sin_riego"],
                    f"sin riego hace {_humanize_elapsed(elapsed_h)}",
                )
            )

    # --- NDVI (skipped cleanly when a ground sensor did not measure it) ---
    weights = profile.pesos.model_dump()
    if latest.ndvi is None:
        weights.pop("ndvi")
    else:
        span = profile.ndvi_saludable - profile.ndvi_minimo
        subscores["ndvi"] = _clamp01((latest.ndvi - profile.ndvi_minimo) / span)
        if subscores["ndvi"] < _FACTOR_CUTOFF:
            factors.append(
                (
                    subscores["ndvi"],
                    f"NDVI {latest.ndvi:.2f} (saludable ≥ {profile.ndvi_saludable:.2f})",
                )
            )

    total_weight = sum(weights.values())
    score = 100.0 * sum(
        subscores[key] * weight / total_weight for key, weight in weights.items()
    )
    score = round(_clamp01(score / 100.0) * 100.0, 1)

    factors.sort(key=lambda pair: pair[0])
    return EstadoZona(
        zona_id=zona_id,
        timestamp=now,
        estado=state_for_score(score),
        score_salud=score,
        factores_riesgo=[text for _, text in factors],
    )
