"""
Purpose: Provenance metadata that travels with every measured value the API
         returns, so the UI can state where a number came from and how old it
         is -- never letting a synthetic estimate look like a real measurement.
Inputs:  built by the services from the active provider.
Outputs: MetaOrigen plus origen_sintetico() / origen_clima() shorthands.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

FuenteOrigen = Literal["satelite", "sensor", "clima", "sintetico", "externo"]


class MetaOrigen(BaseModel):
    """Where one value came from. Attach to any field that carries a measurement."""

    fuente: FuenteOrigen
    detalle: str = Field(
        min_length=1,
        description='e.g. "Sentinel-2 (Copernicus)", "Open-Meteo", "simulador ESP32"',
    )
    capturado_en: datetime | None = None
    confianza: float | None = Field(default=None, ge=0.0, le=1.0)


def origen_sintetico(
    detalle: str = "estimación determinista (sin proveedor conectado)",
) -> MetaOrigen:
    """Shorthand for a deterministic synthetic estimate."""
    return MetaOrigen(fuente="sintetico", detalle=detalle)


def origen_clima(detalle: str, capturado_en: datetime) -> MetaOrigen:
    """Shorthand for an hourly-climate value with its capture instant."""
    return MetaOrigen(fuente="clima", detalle=detalle, capturado_en=capturado_en)
