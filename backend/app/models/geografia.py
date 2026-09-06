"""
Purpose: Geographic domain models. They describe the physical thing the product
         monitors: a farm (`Predio`) divided into a grid of cells (`Zona`),
         each with a polygon so the dashboard can draw it on a Leaflet map.
Inputs:  API request bodies and rows read from Supabase (see app/db).
Outputs: Validated `Coordenada`, `Zona`, `Predio` instances used by services,
         repositories and the API layer. No loose dicts cross layer boundaries.
"""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class Coordenada(BaseModel):
    """A single WGS-84 point (used for the farm location and for polygon vertices)."""

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class Zona(BaseModel):
    """
    One cell of the farm grid, e.g. "B2". Every data feed and every analysis
    result in Bloom Watch is attached to a Zona.
    """

    id: str
    predio_id: str
    codigo: str = Field(min_length=1, description='Grid label, e.g. "B2".')
    fila: int = Field(ge=0, description="Row index in the grid.")
    columna: int = Field(ge=0, description="Column index in the grid.")
    poligono: list[Coordenada] = Field(
        min_length=3,
        description="Ordered boundary points for the Leaflet polygon.",
    )
    superficie_ha: float = Field(gt=0)


class Predio(BaseModel):
    """An agricultural farm monitored by Bloom Watch. One per client site."""

    id: str
    nombre: str = Field(min_length=1)
    ubicacion: Coordenada
    superficie_ha: float = Field(gt=0)
    cultivo: str = Field(min_length=1)
    fecha_siembra: date
    zonas: list[Zona] = Field(default_factory=list)
