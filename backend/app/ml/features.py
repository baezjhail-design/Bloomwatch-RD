"""
Purpose: The single place that turns raw inputs into a model feature vector.
         It fuses the two data streams the trained models will run on:
           - FIELD (ESP32): soil moisture, temperature, battery/signal, cadence;
           - REMOTE (satellite / digital zone data): NDVI, remote moisture and
             temperature, plus what the external irrigation system did.
         Every model artifact declares which of these keys it wants, in order
         (see ml/MODEL_CONTRACT.md). Building the vector in one function keeps
         training and serving consistent.
Inputs:  a Zona, its recent LecturaRemota list, its recent ESP32 telemetry
         (LecturaRemota with fuente='sensor'), its EventoOperativo list, the
         current EstadoZona, the CropProfile and `now`.
Outputs: build_features(...) -> dict[str, float] with every key in FEATURE_SPEC.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from app.models import EstadoZona, EventoOperativo, LecturaRemota
from app.services.crop_profiles import CropProfile

Source = Literal["field", "remote", "derived"]

# name -> (source, human description). Keep in sync with MODEL_CONTRACT.md.
FEATURE_SPEC: dict[str, tuple[Source, str]] = {
    "humedad_actual": ("remote", "Última humedad de suelo (%)"),
    "humedad_esp32": ("field", "Última humedad reportada por el ESP32 (%)"),
    "pendiente_humedad_h": ("derived", "Cambio de humedad por hora sobre la ventana"),
    "temperatura_c": ("remote", "Última temperatura (°C)"),
    "temperatura_esp32": ("field", "Última temperatura del ESP32 (°C)"),
    "ndvi": ("remote", "Último NDVI [-1..1]"),
    "ndvi_tendencia_d": ("derived", "Cambio de NDVI por día sobre la ventana"),
    "horas_desde_riego": ("remote", "Horas desde el último riego"),
    "dosis_ultimo_riego": ("remote", "Dosis del último riego (L/m²)"),
    "riegos_ventana": ("remote", "Cantidad de riegos en la ventana"),
    "score_actual": ("derived", "Score de salud compuesto actual [0..100]"),
    "dias_desde_esp32": ("field", "Días desde el último dato del ESP32"),
    "banda_humedad_min": ("derived", "Mínimo de la banda óptima del cultivo (%)"),
    "banda_humedad_max": ("derived", "Máximo de la banda óptima del cultivo (%)"),
}

FEATURE_NAMES: tuple[str, ...] = tuple(FEATURE_SPEC)


def _latest(rows: list[LecturaRemota]) -> LecturaRemota | None:
    return max(rows, key=lambda r: r.timestamp) if rows else None


def _slope_per_hour(rows: list[LecturaRemota], attr: str) -> float:
    pts = sorted(((r.timestamp, getattr(r, attr)) for r in rows), key=lambda p: p[0])
    pts = [(t, v) for t, v in pts if v is not None]
    if len(pts) < 2:
        return 0.0
    (t0, v0), (t1, v1) = pts[0], pts[-1]
    hours = max((t1 - t0).total_seconds() / 3600.0, 1e-6)
    return (v1 - v0) / hours


def build_features(
    *,
    lecturas_remotas: list[LecturaRemota],
    lecturas_esp32: list[LecturaRemota],
    eventos: list[EventoOperativo],
    estado: EstadoZona,
    profile: CropProfile,
    now: datetime,
) -> dict[str, float]:
    remote = _latest(lecturas_remotas)
    field = _latest(lecturas_esp32)
    riegos = [e for e in eventos if e.tipo == "riego"]
    last_riego = max(riegos, key=lambda e: e.timestamp) if riegos else None

    horas_desde_riego = (
        (now - last_riego.timestamp).total_seconds() / 3600.0 if last_riego else 240.0
    )
    dias_desde_esp32 = (
        (now - field.timestamp).total_seconds() / 86400.0 if field else 30.0
    )

    return {
        "humedad_actual": float(remote.humedad_suelo_pct) if remote else 0.0,
        "humedad_esp32": float(field.humedad_suelo_pct) if field else (
            float(remote.humedad_suelo_pct) if remote else 0.0
        ),
        "pendiente_humedad_h": _slope_per_hour(lecturas_remotas, "humedad_suelo_pct"),
        "temperatura_c": float(remote.temperatura_c) if remote else 0.0,
        "temperatura_esp32": float(field.temperatura_c) if field else (
            float(remote.temperatura_c) if remote else 0.0
        ),
        "ndvi": float(remote.ndvi) if (remote and remote.ndvi is not None) else 0.0,
        "ndvi_tendencia_d": _slope_per_hour(lecturas_remotas, "ndvi") * 24.0,
        "horas_desde_riego": float(horas_desde_riego),
        "dosis_ultimo_riego": float(last_riego.dosis_l_m2) if last_riego else 0.0,
        "riegos_ventana": float(len(riegos)),
        "score_actual": float(estado.score_salud),
        "dias_desde_esp32": float(dias_desde_esp32),
        "banda_humedad_min": float(profile.humedad_optima_min_pct),
        "banda_humedad_max": float(profile.humedad_optima_max_pct),
    }
