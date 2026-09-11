"""
Purpose: Hourly-climate domain model -- feed used for the "real-time" side of
         Bloom Watch (temperature, humidity, rain, reference evapotranspiration).
         Distinct from LecturaRemota, which is crop state (NDVI / soil).
         PrecipitacionDia is the daily-granularity sibling: expected rain per day
         over a multi-day horizon (used by the Riesgos screen's water balance and
         simulator, where hourly detail is not needed or available that far out).
Inputs:  a ClimateDataProvider (Open-Meteo real, or the deterministic demo).
Outputs: ClimaHorario, ClimaResumen, PrecipitacionDia.
"""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.origen import MetaOrigen


class ClimaHorario(BaseModel):
    """One hour of weather at a point."""

    timestamp: datetime
    temperatura_c: float
    humedad_rel_pct: float = Field(ge=0.0, le=100.0)
    humedad_suelo_pct: float = Field(ge=0.0, le=100.0)
    precipitacion_mm: float = Field(ge=0.0)
    et0_mm: float = Field(ge=0.0)


class ClimaResumen(BaseModel):
    """Current hour, the next 24 h, and near-term rain for a point."""

    actual: ClimaHorario
    proximas_24h: list[ClimaHorario]
    lluvia_mm_next_6h: float = Field(ge=0.0)
    origen: MetaOrigen


class PrecipitacionDia(BaseModel):
    """One day's expected rain at a point, daily granularity. Used for
    multi-day water-balance and simulation projections (Riesgos screen), where
    the hourly ClimaResumen forecast does not reach."""

    fecha: date
    mm_esperados: float = Field(ge=0.0)
    probabilidad: float = Field(ge=0.0, le=1.0)
