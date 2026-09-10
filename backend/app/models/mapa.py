"""
Purpose: Shapes for the "Mapa de cultivos" / satellite screen -- candidate green
         zones the operator can click, the Sentinel-2 acquisition dates for the
         time-compare tool, and the NASA GIBS tile-layer templates.
Inputs:  built by app.services.mapa_service from a viewport bounding box.
Outputs: ZonaVerde, ZonasVerdesResponse, CapturaSatelital, CapturasResponse,
         TileLayer, TilesResponse.
"""
from __future__ import annotations

from datetime import date

from app.models.geografia import Coordenada
from app.models.origen import MetaOrigen
from app.models.terreno import CalidadTierra, FaseLunar
from pydantic import BaseModel


class ZonaVerde(BaseModel):
    id: str
    nombre: str
    centro: Coordenada
    poligono: list[Coordenada]
    hectareas: float
    ndvi: float
    ndwi: float
    ndvi_serie_14d: list[float]
    humedad_suelo_pct: float
    temperatura_c: float
    et0_mm: float
    lluvia_mm_prox_24h: float
    calidad_tierra: CalidadTierra
    fase_lunar: FaseLunar
    origen: MetaOrigen
    origen_clima: MetaOrigen
    # Everything here is a synthetic estimate until a satellite provider is wired.
    sintetico: bool = True


class ZonasVerdesResponse(BaseModel):
    bbox: list[float]  # [min_lon, min_lat, max_lon, max_lat]
    generado_en: str
    zonas: list[ZonaVerde]


class CapturaSatelital(BaseModel):
    """One Sentinel-2 pass available for a viewport, for the time-compare tool."""

    fecha: date
    nubosidad_pct: float
    fuente: str = "Sentinel-2 (Copernicus)"


class CapturasResponse(BaseModel):
    bbox: list[float]
    capturas: list[CapturaSatelital]  # newest first


class TileLayer(BaseModel):
    id: str
    nombre: str
    url_template: str
    attribution: str
    tipo: str  # "visual" | "indice"


class TilesResponse(BaseModel):
    layers: list[TileLayer]
