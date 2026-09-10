"""
Purpose: Backs the Satellite view. Given a drawn parcel (a GeoJSON polygon ring),
         it computes the parcel's area, a deterministic synthetic reading of its
         environment for that location (NDVI, soil moisture, temperature), the
         current moon phase, and a soil-quality estimate; and it registers a
         parcel into the (in-memory, demo-phase) SCADA.
Inputs:  polygon rings as [[lon, lat], ...]; a name + crop to register.
Outputs: AmbienteTerreno; TerrenoRegistrado; the registered list.

Environmental values are synthetic and labelled as such — the real values come
from the satellite provider once configured.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

from app.models.geografia import Coordenada
from app.models.origen import MetaOrigen, origen_sintetico
from app.models.terreno import (
    AmbienteTerreno,
    CalidadTierra,
    FaseLunar,
    TerrenoRegistrado,
)
from app.providers import _demo_world as world
from app.providers.factory import get_climate_data_provider, get_remote_data_provider

_EARTH_RADIUS_M = 6_371_008.8
_SYNODIC_MONTH_DAYS = 29.530588853
# A known new moon (2000-01-06 18:14 UTC), reference for the phase calculation.
_KNOWN_NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)

_TERRENOS: list[TerrenoRegistrado] = []
_counter = 0


def _centroid(poligono: list[list[float]]) -> tuple[float, float]:
    lons = [p[0] for p in poligono]
    lats = [p[1] for p in poligono]
    return sum(lats) / len(lats), sum(lons) / len(lons)


def area_hectareas(poligono: list[list[float]]) -> float:
    """Spherical polygon area (shoelace on an equirectangular projection about
    the centroid), in hectares."""
    lat0, lon0 = _centroid(poligono)
    cos_lat0 = math.cos(math.radians(lat0))
    pts = [
        (
            math.radians(lon - lon0) * _EARTH_RADIUS_M * cos_lat0,
            math.radians(lat - lat0) * _EARTH_RADIUS_M,
        )
        for lon, lat in poligono
    ]
    area_m2 = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        area_m2 += x1 * y2 - x2 * y1
    return round(abs(area_m2) / 2.0 / 10_000.0, 3)


def moon_phase(now: datetime) -> FaseLunar:
    days = (now - _KNOWN_NEW_MOON).total_seconds() / 86_400.0
    age = days % _SYNODIC_MONTH_DAYS
    # Illuminated fraction of the disc.
    illum = (1 - math.cos(2 * math.pi * age / _SYNODIC_MONTH_DAYS)) / 2 * 100.0
    fraction = age / _SYNODIC_MONTH_DAYS
    if fraction < 0.03 or fraction > 0.97:
        nombre = "Luna nueva"
    elif fraction < 0.22:
        nombre = "Creciente iluminante"
    elif fraction < 0.28:
        nombre = "Cuarto creciente"
    elif fraction < 0.47:
        nombre = "Gibosa creciente"
    elif fraction < 0.53:
        nombre = "Luna llena"
    elif fraction < 0.72:
        nombre = "Gibosa menguante"
    elif fraction < 0.78:
        nombre = "Cuarto menguante"
    else:
        nombre = "Creciente menguante"
    return FaseLunar(fase=nombre, iluminacion_pct=round(illum, 1))


def _token(lat: float, lon: float) -> str:
    return f"terreno@{lat:.3f},{lon:.3f}"


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _sat_index_from_provider(
    method: str, poligono: list[list[float]], now: datetime
) -> tuple[float, MetaOrigen] | None:
    """Real NDVI/NDWI for this polygon when a satellite provider is configured
    (CopernicusProvider exposes get_ndvi_for_polygon / get_ndwi_for_polygon);
    None otherwise, so the caller falls back to a deterministic estimate."""
    reader = getattr(get_remote_data_provider(), method, None)
    if reader is None:
        return None
    try:
        value = reader(poligono, hasta=now)
    except Exception:  # noqa: BLE001 - any provider failure -> synthetic
        return None
    if value is None:
        return None
    return value, MetaOrigen(
        fuente="satelite", detalle="Sentinel-2 (Copernicus)", capturado_en=now
    )


def compute_ambiente(poligono: list[list[float]], now: datetime | None = None) -> AmbienteTerreno:
    now = now or datetime.now(timezone.utc)
    lat, lon = _centroid(poligono)
    token = _token(lat, lon)
    day_idx = world.day_index(now)
    season = world.seasonal(day_idx)

    real_ndvi = _sat_index_from_provider("get_ndvi_for_polygon", poligono, now)
    if real_ndvi is not None:
        ndvi, origen = real_ndvi
    else:
        ndvi = _clamp(
            world.zone_ndvi_baseline(token)
            + 0.03 * season
            + world.noise(token, day_idx, "ndvi", 0.02),
            0.08,
            0.9,
        )
        origen = origen_sintetico(
            "estimación determinista (sin proveedor satelital conectado)"
        )

    real_ndwi = _sat_index_from_provider("get_ndwi_for_polygon", poligono, now)
    if real_ndwi is not None:
        ndwi = real_ndwi[0]
    else:
        # NDWI tracks canopy water; loosely anti-correlated with soil dryness,
        # kept below NDVI for a healthy but not waterlogged crop.
        ndwi = _clamp(ndvi - 0.35 + world.noise(token, day_idx, "ndwi", 0.03), -0.2, 0.6)

    # Deterministic 14-day NDVI series ending at `ndvi`, for the panel sparkline.
    # Real daily values arrive with CopernicusProvider's time series.
    serie: list[float] = []
    for back in range(13, -1, -1):
        di = max(0, day_idx - back)
        serie.append(
            round(
                _clamp(
                    world.zone_ndvi_baseline(token)
                    + 0.03 * world.seasonal(di)
                    + world.noise(token, di, "ndvi", 0.02)
                    - 0.004 * back,
                    0.08,
                    0.9,
                ),
                3,
            )
        )
    serie[-1] = round(ndvi, 3)

    # Weather comes from the climate provider (Open-Meteo live, or the demo).
    clima = get_climate_data_provider().get_clima(lat, lon)
    humedad = clima.actual.humedad_suelo_pct
    temperatura = clima.actual.temperatura_c
    et0 = clima.actual.et0_mm
    lluvia_24h = round(sum(h.precipitacion_mm for h in clima.proximas_24h), 1)

    soil_index = _clamp(
        58.0 + 120.0 * (ndvi - 0.5) + world.rng(f"{token}|soil").uniform(-12.0, 12.0),
        0.0,
        100.0,
    )
    if soil_index >= 66.0:
        nivel = "buena"
    elif soil_index >= 40.0:
        nivel = "regular"
    else:
        nivel = "pobre"

    return AmbienteTerreno(
        lat=round(lat, 6),
        lon=round(lon, 6),
        hectareas=area_hectareas(poligono),
        ndvi=round(ndvi, 3),
        ndwi=round(ndwi, 3),
        ndvi_serie_14d=serie,
        humedad_suelo_pct=round(humedad, 1),
        temperatura_c=round(temperatura, 1),
        et0_mm=round(et0, 2),
        lluvia_mm_prox_24h=lluvia_24h,
        fase_lunar=moon_phase(now),
        calidad_tierra=CalidadTierra(
            nivel=nivel,
            indice=round(soil_index, 1),
            basis="Estimación a partir del NDVI del lugar y variabilidad edáfica.",
        ),
        origen=origen,
        origen_clima=clima.origen,
        sintetico=origen.fuente == "sintetico",
    )


def register_terreno(
    nombre: str, cultivo: str, poligono: list[list[float]], now: datetime | None = None
) -> TerrenoRegistrado:
    global _counter
    now = now or datetime.now(timezone.utc)
    _counter += 1
    terreno = TerrenoRegistrado(
        id=f"terreno-{_counter:04d}",
        codigo=f"T{_counter}",
        nombre=nombre.strip(),
        cultivo=cultivo.strip().lower(),
        poligono=[Coordenada(lat=lat, lon=lon) for lon, lat in poligono],
        hectareas=area_hectareas(poligono),
        registrado_en=now,
    )
    _TERRENOS.append(terreno)
    return terreno


def list_terrenos() -> list[TerrenoRegistrado]:
    return list(_TERRENOS)


def clear() -> None:
    """Reset registered terrenos. Tests only."""
    global _counter
    _TERRENOS.clear()
    _counter = 0
