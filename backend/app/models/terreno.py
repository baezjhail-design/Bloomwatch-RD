"""
Purpose: Shapes for the Satellite view — reading a drawn parcel's environment
         (NDVI, soil moisture, temperature, moon phase, soil quality, area) and
         registering it into the SCADA in one step.
Inputs:  built by app.services.terreno_service.
Outputs: FaseLunar, CalidadTierra, AmbienteTerreno, TerrenoRegistrado, and the
         two request bodies.

Environmental values are deterministic synthetic estimates for a location
(DEMO): the real values arrive with the satellite provider.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.geografia import Coordenada
from app.models.origen import MetaOrigen


class FaseLunar(BaseModel):
    fase: str
    iluminacion_pct: float = Field(ge=0.0, le=100.0)


class CalidadTierra(BaseModel):
    nivel: Literal["buena", "regular", "pobre"]
    indice: float = Field(ge=0.0, le=100.0)
    basis: str


class AmbienteTerreno(BaseModel):
    lat: float
    lon: float
    hectareas: float
    ndvi: float
    ndwi: float  # water index; from the same satellite pass as NDVI
    ndvi_serie_14d: list[float]  # daily NDVI, oldest first, ending at `ndvi`
    humedad_suelo_pct: float
    temperatura_c: float
    et0_mm: float  # reference evapotranspiration, current hour
    lluvia_mm_prox_24h: float
    fase_lunar: FaseLunar
    calidad_tierra: CalidadTierra
    # Two provenances: `origen` for the crop-state read (NDVI/NDWI), `origen_clima`
    # for the weather values (temperature, soil moisture, ET0, rain). `sintetico`
    # stays as a fast boolean for existing callers.
    origen: MetaOrigen
    origen_clima: MetaOrigen
    sintetico: bool = True


class TerrenoRegistrado(BaseModel):
    id: str
    codigo: str
    nombre: str
    cultivo: str
    poligono: list[Coordenada]
    hectareas: float
    registrado_en: datetime


class AmbienteRequest(BaseModel):
    """Polygon as [[lon, lat], ...] (GeoJSON ring order)."""

    poligono: list[list[float]] = Field(min_length=3)


class TerrenoRequest(BaseModel):
    nombre: str = Field(min_length=1)
    cultivo: str = Field(min_length=1)
    poligono: list[list[float]] = Field(min_length=3)
