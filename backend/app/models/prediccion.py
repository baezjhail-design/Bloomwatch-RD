"""
Purpose: Response shapes for the predictive layer. Every point estimate is
         wrapped in an interval with a confidence, never a bare number.
Inputs:  built by app.ml.forecast and app.ml.risk.
Outputs: IntervaloPrediccion, RiesgoCritico, PrediccionZona.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class IntervaloPrediccion(BaseModel):
    """A forecast value with its confidence interval."""

    horizonte: str = Field(description='e.g. "6h", "24h", "3d".')
    valor: float | None = None
    minimo: float | None = None
    maximo: float | None = None
    confianza: float = Field(ge=0.0, le=1.0)
    unidad: str


class RiesgoCritico(BaseModel):
    """Probability that the zone enters state 'critico' within the horizon."""

    horizonte_h: int = 48
    probabilidad: float = Field(ge=0.0, le=1.0)
    confianza: float = Field(ge=0.0, le=1.0)
    modelo: str


class PrediccionZona(BaseModel):
    """All forecasts for one zone in a single payload."""

    zona_codigo: str
    zona_id: str
    generado_en: datetime
    humedad_suelo_pct: list[IntervaloPrediccion]
    score_salud: list[IntervaloPrediccion]
    riesgo_critico_48h: RiesgoCritico


class RankingRiesgoRow(BaseModel):
    """One zone's 48 h critical-risk probability, for the predio ranking."""

    zona_codigo: str
    probabilidad: float = Field(ge=0.0, le=1.0)
    confianza: float = Field(ge=0.0, le=1.0)
    modelo: str
    estado_actual: Literal["optimo", "atencion", "critico"]
    humedad_actual_pct: float | None = None


class RiegoProgramadoEvento(BaseModel):
    """One irrigation the external system has scheduled."""

    zona_codigo: str
    dosis_l_m2: float
    hora: str


class RiegoProgramadoDia(BaseModel):
    """One day of the external system's irrigation calendar."""

    fecha: date
    eventos: list[RiegoProgramadoEvento]
    dosis_total_l_m2: float


class PrediccionPredio(BaseModel):
    """Predio-level predictive view: the 48 h risk ranking and the scheduled
    irrigation calendar in one payload."""

    predio_id: str
    generado_en: datetime
    ranking_riesgo_48h: list[RankingRiesgoRow]
    riego_programado: list[RiegoProgramadoDia]
