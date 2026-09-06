"""
Purpose: Deterministic sample data for DEMO_MODE. Same inputs always produce the
         same output, so a live demo (or a test) never depends on a database,
         network, or the current time.
Inputs:  A zona id (and optional day count).
Outputs: A demo `Predio` with an A1..F4 grid, and per-zone time series of
         `LecturaRemota` (feed a) and `EventoOperativo` (feed b).
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone

from app.models import Coordenada, EventoOperativo, LecturaRemota, Predio, Zona

DEMO_PREDIO_ID = "demo-predio"

# Fixed reference instant for every generated series (UTC). Not "now" on purpose.
DEMO_EPOCH = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)
DEMO_DAYS = 14

_GRID_COLUMNS = "ABCDEF"          # 6 columns -> A..F
_GRID_ROWS = 4                    # 4 rows    -> 1..4
_ORIGIN = Coordenada(lat=19.0000, lon=-70.5000)   # north-west corner of the grid
_GRID_STEP_DEG = 0.0015          # ~165 m per cell side
_ZONA_SUPERFICIE_HA = 2.0


def _zona_id(codigo: str) -> str:
    return f"{DEMO_PREDIO_ID}-{codigo.lower()}"


def _zona_polygon(fila: int, columna: int) -> list[Coordenada]:
    """Axis-aligned rectangle for one grid cell, corners clockwise from NW."""
    north = _ORIGIN.lat - fila * _GRID_STEP_DEG
    west = _ORIGIN.lon + columna * _GRID_STEP_DEG
    south = north - _GRID_STEP_DEG
    east = west + _GRID_STEP_DEG
    return [
        Coordenada(lat=north, lon=west),
        Coordenada(lat=north, lon=east),
        Coordenada(lat=south, lon=east),
        Coordenada(lat=south, lon=west),
    ]


def build_demo_predio() -> Predio:
    """A 6x4 demo farm (zones A1..F4), 2 ha per zone, 48 ha total."""
    zonas: list[Zona] = []
    for fila in range(_GRID_ROWS):
        for columna, letter in enumerate(_GRID_COLUMNS):
            codigo = f"{letter}{fila + 1}"
            zonas.append(
                Zona(
                    id=_zona_id(codigo),
                    predio_id=DEMO_PREDIO_ID,
                    codigo=codigo,
                    fila=fila,
                    columna=columna,
                    poligono=_zona_polygon(fila, columna),
                    superficie_ha=_ZONA_SUPERFICIE_HA,
                )
            )
    return Predio(
        id=DEMO_PREDIO_ID,
        nombre="Finca Demo BloomWatch RD",
        ubicacion=_ORIGIN,
        superficie_ha=round(_ZONA_SUPERFICIE_HA * len(zonas), 2),
        cultivo="banano",
        fecha_siembra=date(2025, 11, 15),
        zonas=zonas,
    )


def _zone_phase(zona_id: str) -> float:
    """Stable per-zone offset in [0, 1) so zones do not all move in lockstep."""
    return (sum(ord(char) for char in zona_id) % 7) / 7.0


def demo_lecturas(zona_id: str, days: int = DEMO_DAYS) -> list[LecturaRemota]:
    """One reading per day for `days` days, starting at DEMO_EPOCH."""
    phase = _zone_phase(zona_id)
    series: list[LecturaRemota] = []
    for day in range(days):
        wave = math.sin((day / days + phase) * math.tau)
        series.append(
            LecturaRemota(
                id=f"demo-lr-{zona_id}-{day:02d}",
                zona_id=zona_id,
                timestamp=DEMO_EPOCH + timedelta(days=day),
                ndvi=round(0.62 + 0.12 * wave, 3),
                humedad_suelo_pct=round(38.0 + 10.0 * wave, 1),
                temperatura_c=round(27.0 + 2.5 * wave, 1),
                fuente="demo",
            )
        )
    return series


def demo_eventos(zona_id: str, days: int = DEMO_DAYS) -> list[EventoOperativo]:
    """An irrigation event every 3 days, attributed to the external system."""
    series: list[EventoOperativo] = []
    for day in range(0, days, 3):
        series.append(
            EventoOperativo(
                id=f"demo-ev-{zona_id}-{day:02d}",
                zona_id=zona_id,
                timestamp=DEMO_EPOCH + timedelta(days=day, hours=1),
                tipo="riego",
                dosis_l_m2=2.5,
                nutrientes=None,
                origen="sistema_externo",
            )
        )
    return series
