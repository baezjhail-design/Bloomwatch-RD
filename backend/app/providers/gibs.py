"""
Purpose: Build NASA GIBS WMTS tile-URL templates for the map's visual layers
         (near-real-time imagery, ~3 h latency, daily global mosaic). No HTTP
         happens here -- the frontend consumes the templates as Leaflet tile
         layers, substituting {time}/{z}/{y}/{x}.
Inputs:  none (static endpoint shapes).
Outputs: tile_layers() -> list[dict] with id / nombre / url_template /
         attribution / tipo.
"""
from __future__ import annotations

_BASE = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best"
_ATTR = "Imagery courtesy NASA GIBS / EOSDIS"
_GRID = "GoogleMapsCompatible_Level9/{z}/{y}/{x}"


def tile_layers() -> list[dict]:
    """WMTS templates the map can add as Leaflet tile layers."""
    return [
        {
            "id": "TRUE_COLOR",
            "nombre": "Color real (VIIRS)",
            "url_template": (
                f"{_BASE}/VIIRS_SNPP_CorrectedReflectance_TrueColor"
                f"/default/{{time}}/{_GRID}.jpg"
            ),
            "attribution": _ATTR,
            "tipo": "visual",
        },
        {
            "id": "NDVI",
            "nombre": "NDVI (MODIS Terra, 8 días)",
            "url_template": (
                f"{_BASE}/MODIS_Terra_NDVI_8Day/default/{{time}}/{_GRID}.png"
            ),
            "attribution": _ATTR,
            "tipo": "indice",
        },
    ]
