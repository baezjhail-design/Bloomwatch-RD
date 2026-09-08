"""
Purpose: Response shapes for the SCADA map and its KPIs. They compose the domain
         models (EstadoZona, Coordenada) into exactly what the frontend needs to
         paint the grid and the detail panel in one request each.
Inputs:  built by app.services.scada_service.
Outputs: ScadaGrid, ScadaZona, ZonaResumen, ZonaDetalle, PredioKpis.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.models.estado import EstadoZona
from app.models.geografia import Coordenada


class ZonaResumen(BaseModel):
    """Compact per-zone values for the map tooltip."""

    humedad_suelo_pct: float | None = None
    temperatura_c: float | None = None
    ultimo_riego: datetime | None = None
    horas_desde_riego: float | None = None


class ScadaZona(BaseModel):
    """One painted cell of the SCADA grid."""

    codigo: str
    fila: int
    columna: int
    poligono: list[Coordenada]
    estado: EstadoZona
    resumen: ZonaResumen


class ScadaGrid(BaseModel):
    """The whole predio grid with its states, in one payload."""

    predio_id: str
    predio_nombre: str
    cultivo: str
    generado_en: datetime
    zonas: list[ScadaZona]


class ZonaDetalle(BaseModel):
    """Detail panel for one zone."""

    codigo: str
    zona_id: str
    estado: EstadoZona
    humedad_suelo_pct: float | None = None
    temperatura_c: float | None = None
    ndvi: float | None = None
    ultimo_riego: datetime | None = None
    dosis_aplicada_l_m2: float | None = None
    generado_en: datetime


class PredioKpis(BaseModel):
    """Aggregate numbers for the predio header."""

    predio_id: str
    superficie_monitoreada_ha: float
    zonas_total: int
    zonas_en_alerta: int
    humedad_promedio_pct: float | None = None
    salud_general: float
    generado_en: datetime
