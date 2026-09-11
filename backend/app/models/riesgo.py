"""
Purpose: Response shapes for the "Riesgos" screen: the unified per-zone risk
         board (deficit + plan-vs-executed deviation folded into one severity),
         the drought heatmap, chronic-incident recurrence, the per-zone risk
         drawer (plan-vs-executed + water balance history), and the irrigation
         dose simulator. Built by app.services.riesgo_service from the same
         feeds and models the rest of the product already uses -- no new
         calculation engine, only new aggregation and projection on top.
Inputs:  built by app.services.riesgo_service.
Outputs: RiesgoPredio, MapaSequiaCelda, ReincidenciaZona, RiesgoDetalleZona,
         SimulacionZona (and their nested row types).
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class RiesgoZonaRow(BaseModel):
    """One zone's risk ficha for the unified board: projected water deficit,
    how far execution has drifted from what was recommended, and the resulting
    priority ranking."""

    zona_codigo: str
    deficit_hidrico_mm: float
    deficit_pct: float = Field(ge=0.0, le=1.0)
    desvio_plan_ejecutado_pct: float  # negativo = sub-ejecución
    prioridad: int = Field(ge=1)
    severidad: float = Field(ge=0.0, le=1.0)
    estado_actual: Literal["optimo", "atencion", "critico"]


class RiesgoPredioKpis(BaseModel):
    """Predio-level rollup for the KPI header."""

    litros_en_riesgo: float
    zonas_riesgo_alto: int
    deficit_total_mm: float


class RiesgoPredio(BaseModel):
    """Unified risk board for a predio: every zone ranked worst-first by
    severity, plus the header KPIs."""

    predio_id: str
    generado_en: datetime
    horizonte: Literal["24h", "7d", "30d"]
    zonas: list[RiesgoZonaRow]
    kpis: RiesgoPredioKpis


class MapaSequiaCelda(BaseModel):
    """One cell of the drought heatmap, positioned like the SCADA grid."""

    zona_codigo: str
    fila: int
    columna: int
    intensidad: float = Field(ge=0.0, le=1.0)


class OcurrenciaIncidente(BaseModel):
    """One dated occurrence of a chronic incident in a zone."""

    fecha: date


class ReincidenciaZona(BaseModel):
    """A recurring incident pattern detected in one zone: how often it
    happens, whether it is accelerating, and whether it looks like a hardware
    problem (irrigation not landing despite recommendations) or an agronomic
    one (over-watering or heat stress)."""

    zona_codigo: str
    tipo: Literal["sub_riego", "sobre_riego", "estres_termico"]
    ocurrencias: list[date]
    conteo: int = Field(ge=2)
    tendencia: Literal["acelera", "estable", "espacia"]
    clasificacion: Literal["hardware", "agronomico"]
    recomendacion_id: str | None = None


class PlanEjecutadoDia(BaseModel):
    """One day: what the recommendation engine would have suggested as-of that
    day vs what was actually irrigated."""

    fecha: date
    recomendada_l_m2: float
    ejecutada_l_m2: float


class BalanceHidricoDia(BaseModel):
    """One day of the zone's projected water balance: demand, supply (rain +
    scheduled irrigation) and the running deficit."""

    fecha: date
    demanda_mm: float
    aporte_mm: float
    deficit_acum_mm: float


class RiesgoDetalleZona(BaseModel):
    """Drawer-level detail for one zone: plan-vs-executed history, the water
    balance projection, and the zone's recurrence pattern (if any)."""

    zona_codigo: str
    generado_en: datetime
    horizonte: Literal["24h", "7d", "30d"]
    plan_vs_ejecutado: list[PlanEjecutadoDia]
    balance_hidrico: list[BalanceHidricoDia]
    reincidencia: ReincidenciaZona | None


class PuntoSimulacion(BaseModel):
    """One day of the simulated soil-moisture curve."""

    dia: int
    fecha: date
    humedad_pct: float
    minimo: float
    maximo: float


class SimulacionZona(BaseModel):
    """Irrigation-dose simulator result for one zone: the projected soil
    moisture curve (with expected rain folded in) for a candidate dose, and an
    actionable verdict."""

    zona_codigo: str
    generado_en: datetime
    dosis_l_m2: float
    horizonte: Literal["7d", "30d"]
    puntos: list[PuntoSimulacion]
    lluvia_mm_horizonte: float
    desperdicio: bool
    mensaje: str
    dosis_sugerida: float
