"""
Purpose: Read endpoint for the "Mapa de cultivos" screen. Thin router: parse the
         viewport, delegate to app.services.mapa_service.
Inputs:  GET /api/mapa/zonas-verdes?bbox=min_lon,min_lat,max_lon,max_lat&limit=14
Outputs: ZonasVerdesResponse -- candidate vegetated parcels to click on the map.
"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.models.mapa import CapturasResponse, TilesResponse, ZonasVerdesResponse
from app.services import mapa_service

router = APIRouter(prefix="/api/mapa", tags=["mapa"])


@router.get("/zonas-verdes", response_model=ZonasVerdesResponse)
def zonas_verdes(
    bbox: str | None = Query(
        None, description="min_lon,min_lat,max_lon,max_lat. Vacío = predio demo."
    ),
    limit: int = Query(14, ge=1, le=40),
) -> ZonasVerdesResponse:
    return mapa_service.build_zonas_verdes(bbox, limit)


@router.get("/capturas", response_model=CapturasResponse)
def capturas(
    bbox: str | None = Query(
        None, description="min_lon,min_lat,max_lon,max_lat. Vacío = predio demo."
    ),
) -> CapturasResponse:
    """Sentinel-2 acquisition dates available for the viewport (time-compare tool)."""
    return mapa_service.build_capturas(bbox)


@router.get("/tiles", response_model=TilesResponse)
def tiles() -> TilesResponse:
    """NASA GIBS tile-layer templates for the map's visual/index layers."""
    return mapa_service.build_tiles()
