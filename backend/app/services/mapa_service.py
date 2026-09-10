"""
Purpose: Backs the "Mapa de cultivos" screen. Given a map viewport (a bounding
         box), it samples a grid of small parcels, keeps the ones whose NDVI
         reads as vegetation, and returns them as clickable candidate green
         zones -- each with the same environment read the Satellite view uses.
Inputs:  a bounding box [min_lon, min_lat, max_lon, max_lat]; an optional cap.
Outputs: build_zonas_verdes(...) -> ZonasVerdesResponse.

Values are deterministic (seeded on the parcel's centre) and synthetic until a
real satellite provider is configured -- every zone is flagged sintetico=True.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from app.core import clock
from app.core.config import get_settings
from app.models.geografia import Coordenada
from app.models.mapa import (
    CapturasResponse,
    CapturaSatelital,
    TileLayer,
    TilesResponse,
    ZonaVerde,
    ZonasVerdesResponse,
)
from app.providers import gibs
from app.services import terreno_service

# Sentinel-2 combined revisit at mid latitudes is ~5 days.
_REVISIT_DAYS = 5
_CAPTURAS_WINDOW_DAYS = 35

# Demo predio centre (Cibao tobacco belt) -- the default viewport.
_DEFAULT_BBOX = (-70.7960, 19.4060, -70.7640, 19.4340)

_NDVI_VEGETATION = 0.42     # below this a cell is bare soil / built-up, not "green"
_GRID = 6                   # sample a GRID x GRID lattice of the viewport
_CELL_FRACTION = 0.7        # each candidate parcel covers this much of a grid cell


def _parse_bbox(raw: str | None) -> tuple[float, float, float, float]:
    if not raw:
        return _DEFAULT_BBOX
    try:
        parts = [float(x) for x in raw.split(",")]
        min_lon, min_lat, max_lon, max_lat = parts
    except (ValueError, TypeError):
        return _DEFAULT_BBOX
    if min_lon >= max_lon or min_lat >= max_lat:
        return _DEFAULT_BBOX
    # Guard against absurd viewports (whole continents): clamp span.
    span_lon = min(max_lon - min_lon, 2.0)
    span_lat = min(max_lat - min_lat, 2.0)
    return min_lon, min_lat, min_lon + span_lon, min_lat + span_lat


def _cell_polygon(cx: float, cy: float, half_w: float, half_h: float) -> list[list[float]]:
    return [
        [cx - half_w, cy - half_h],
        [cx - half_w, cy + half_h],
        [cx + half_w, cy + half_h],
        [cx + half_w, cy - half_h],
    ]


def build_zonas_verdes(bbox_raw: str | None, limit: int = 14) -> ZonasVerdesResponse:
    min_lon, min_lat, max_lon, max_lat = _parse_bbox(bbox_raw)
    now = clock.now()
    step_lon = (max_lon - min_lon) / _GRID
    step_lat = (max_lat - min_lat) / _GRID
    half_w = step_lon * _CELL_FRACTION / 2.0
    half_h = step_lat * _CELL_FRACTION / 2.0

    candidates: list[ZonaVerde] = []
    for row in range(_GRID):
        for col in range(_GRID):
            cx = min_lon + (col + 0.5) * step_lon
            cy = min_lat + (row + 0.5) * step_lat
            ring = _cell_polygon(cx, cy, half_w, half_h)
            amb = terreno_service.compute_ambiente(ring, now)
            if amb.ndvi < _NDVI_VEGETATION:
                continue
            candidates.append(
                ZonaVerde(
                    id=f"gz-{row}-{col}",
                    nombre=f"Zona verde {chr(65 + col)}{row + 1}",
                    centro=Coordenada(lat=round(cy, 6), lon=round(cx, 6)),
                    poligono=[Coordenada(lat=lat, lon=lon) for lon, lat in ring],
                    hectareas=amb.hectareas,
                    ndvi=amb.ndvi,
                    ndwi=amb.ndwi,
                    ndvi_serie_14d=amb.ndvi_serie_14d,
                    humedad_suelo_pct=amb.humedad_suelo_pct,
                    temperatura_c=amb.temperatura_c,
                    et0_mm=amb.et0_mm,
                    lluvia_mm_prox_24h=amb.lluvia_mm_prox_24h,
                    calidad_tierra=amb.calidad_tierra,
                    fase_lunar=amb.fase_lunar,
                    origen=amb.origen,
                    origen_clima=amb.origen_clima,
                    sintetico=amb.sintetico,
                )
            )

    candidates.sort(key=lambda z: z.ndvi, reverse=True)
    return ZonasVerdesResponse(
        bbox=[min_lon, min_lat, max_lon, max_lat],
        generado_en=now.astimezone(timezone.utc).isoformat(),
        zonas=candidates[: max(1, limit)],
    )


def build_capturas(bbox_raw: str | None) -> CapturasResponse:
    """Deterministic list of Sentinel-2 acquisition dates for the viewport over
    the last ~35 days, one every ~5 days (the real revisit), each with a seeded
    cloud-cover figure. This is the input for the map's time-compare tool; the
    real dates arrive with CopernicusProvider."""
    min_lon, min_lat, max_lon, max_lat = _parse_bbox(bbox_raw)
    today = clock.now().date()
    seed = hash((round(min_lon, 2), round(min_lat, 2)))
    rng = random.Random(seed)
    capturas: list[CapturaSatelital] = []
    day = today
    end = today - timedelta(days=_CAPTURAS_WINDOW_DAYS)
    while day >= end:
        capturas.append(
            CapturaSatelital(
                fecha=day,
                nubosidad_pct=round(rng.triangular(0, 90, 20), 1),
            )
        )
        day -= timedelta(days=_REVISIT_DAYS)
    return CapturasResponse(
        bbox=[min_lon, min_lat, max_lon, max_lat], capturas=capturas
    )


def build_tiles() -> TilesResponse:
    """NASA GIBS tile-layer templates for the map, or an empty list when GIBS is
    turned off in settings."""
    if not get_settings().GIBS_ENABLED:
        return TilesResponse(layers=[])
    return TilesResponse(layers=[TileLayer(**layer) for layer in gibs.tile_layers()])
