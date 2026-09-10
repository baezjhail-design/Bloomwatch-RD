"""
Purpose: Shapes for the "Mapa de cultivos" screen -- candidate green (vegetated)
         zones the operator can click on a real map to inspect and add to SCADA.
Inputs:  built by app.services.mapa_service from a viewport bounding box.
Outputs: ZonaVerde, ZonasVerdesResponse.
"""
from __future__ import annotations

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
    humedad_suelo_pct: float
    temperatura_c: float
    calidad_tierra: CalidadTierra
    fase_lunar: FaseLunar
    origen: MetaOrigen
    # Everything here is a synthetic estimate until a satellite provider is wired.
    sintetico: bool = True


class ZonasVerdesResponse(BaseModel):
    bbox: list[float]  # [min_lon, min_lat, max_lon, max_lat]
    generado_en: str
    zonas: list[ZonaVerde]
