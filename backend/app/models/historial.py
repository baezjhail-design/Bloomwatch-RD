"""
Purpose: Response shapes for the History & Trends screen. One payload carries
         every series that screen draws so it needs a single request per filter
         change: the daily NDVI / humidity / temperature series, irrigation
         aggregated per day, the zone-state distribution over the period, and the
         flat operational-event log the table exports to CSV.
Inputs:  built by app.services.historial_service.
Outputs: SeriePunto, RiegoDia, DistribucionEstados, EventoOperativoRow,
         HistorialPredio.
"""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


class SeriePunto(BaseModel):
    """One day's average across the selected zones."""

    fecha: date
    ndvi: float | None = None
    humedad_suelo_pct: float
    temperatura_c: float


class RiegoDia(BaseModel):
    """Irrigation activity on one day across the selected zones."""

    fecha: date
    eventos: int
    dosis_total_l_m2: float


class DistribucionEstados(BaseModel):
    """How the selected zones end the period, by state."""

    optimo: int = 0
    atencion: int = 0
    critico: int = 0


class EventoOperativoRow(BaseModel):
    """One operational event, flattened for the sortable/exportable table."""

    id: str
    zona_codigo: str
    timestamp: datetime
    tipo: str
    dosis_l_m2: float
    origen: str


class HistorialPredio(BaseModel):
    """Everything the History & Trends screen needs for one date range."""

    predio_id: str
    desde: datetime
    hasta: datetime
    zona_codigos: list[str]
    series: list[SeriePunto]
    riego_por_dia: list[RiegoDia]
    distribucion: DistribucionEstados
    eventos: list[EventoOperativoRow]
