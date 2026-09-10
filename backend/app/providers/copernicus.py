"""
Purpose: Real RemoteDataProvider backed by Copernicus Sentinel-2 (L2A) through
         the Copernicus Data Space Statistical API. Gives per-polygon NDVI, the
         crop-state baseline of the hybrid (revisit ~5 days). Soil moisture and
         air temperature are NOT derivable from Sentinel-2 optical bands -- the
         service composes those from the climate provider.
Inputs:  OAuth client credentials from app.core.config (COPERNICUS_CLIENT_ID /
         _SECRET / _TOKEN_URL); an optional injected httpx.Client (tests pass a
         MockTransport, so no test touches the real network).
Outputs: get_ndvi_for_polygon(ring) -> float | None; get_readings() / get_latest()
         satisfying the RemoteDataProvider Protocol by resolving each zona's
         polygon from the predio repository.

Raises ProviderNotConfigured from __init__ when credentials are absent, so the
factory can fall back to DemoRemoteProvider without a request ever failing.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import httpx

from app.core.clock import now as clock_now
from app.core.config import Settings, get_settings
from app.models import LecturaRemota
from app.providers.errors import ProviderNotConfigured

_STATS_URL = "https://sh.dataspace.copernicus.eu/api/v1/statistics"


def _evalscript(bands: list[str], formula: str) -> str:
    """A VERSION 3 evalscript that outputs a single index, cloud-masked via SCL."""
    return f"""//VERSION=3
function setup() {{
  return {{
    input: [{{ bands: {bands + ["SCL", "dataMask"]!r} }}],
    output: [{{ id: "idx", bands: 1 }}, {{ id: "dataMask", bands: 1 }}],
  }};
}}
function evaluatePixel(s) {{
  // Drop clouds, cloud shadows and snow via the scene classification band.
  let bad = [3, 8, 9, 10, 11].includes(s.SCL) ? 0 : 1;
  let idx = {formula};
  return {{ idx: [idx], dataMask: [s.dataMask * bad] }};
}}
"""


_NDVI_EVAL = _evalscript(["B04", "B08"], "(s.B08 + s.B04) === 0 ? 0 : (s.B08 - s.B04) / (s.B08 + s.B04)")
_NDWI_EVAL = _evalscript(["B03", "B08"], "(s.B03 + s.B08) === 0 ? 0 : (s.B03 - s.B08) / (s.B03 + s.B08)")
_LOOKBACK_DAYS = 12


class CopernicusProvider:
    """Sentinel-2 NDVI per polygon, with an OAuth token cache."""

    def __init__(
        self,
        settings: Settings | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        if not (
            self._settings.COPERNICUS_CLIENT_ID
            and self._settings.COPERNICUS_CLIENT_SECRET
        ):
            raise ProviderNotConfigured(
                "COPERNICUS_CLIENT_ID / COPERNICUS_CLIENT_SECRET are not set"
            )
        self._client = client or httpx.Client(timeout=20.0)
        self._token: str | None = None
        self._token_expiry = 0.0

    # --- auth -------------------------------------------------------------

    def _access_token(self) -> str:
        if self._token and time.monotonic() < self._token_expiry - 60:
            return self._token
        resp = self._client.post(
            self._settings.COPERNICUS_TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self._settings.COPERNICUS_CLIENT_ID,
                "client_secret": self._settings.COPERNICUS_CLIENT_SECRET,
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        self._token = payload["access_token"]
        self._token_expiry = time.monotonic() + float(payload.get("expires_in", 600))
        return self._token

    # --- indices ------------------------------------------------------

    def _stat_index(
        self, ring: list[list[float]], evalscript: str, hasta: datetime | None
    ) -> float | None:
        """Cloud-masked spatial-mean of one index over `ring` ([lon, lat] GeoJSON
        order), for the most recent Sentinel-2 pass in the last ~12 days. None
        when there is no cloud-free coverage in the window."""
        hasta = hasta or clock_now()
        desde = hasta - timedelta(days=_LOOKBACK_DAYS)
        body = {
            "input": {
                "bounds": {
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                    "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"},
                },
                "data": [
                    {"type": "sentinel-2-l2a", "dataFilter": {"mosaickingOrder": "leastCC"}}
                ],
            },
            "aggregation": {
                "timeRange": {
                    "from": desde.astimezone(timezone.utc).isoformat(),
                    "to": hasta.astimezone(timezone.utc).isoformat(),
                },
                "aggregationInterval": {"of": "P1D"},
                "evalscript": evalscript,
            },
        }
        resp = self._client.post(
            _STATS_URL,
            json=body,
            headers={"Authorization": f"Bearer {self._access_token()}"},
        )
        resp.raise_for_status()
        means: list[float] = []
        for entry in resp.json().get("data", []):
            stats = (
                entry.get("outputs", {})
                .get("idx", entry.get("outputs", {}).get("ndvi", {}))
                .get("bands", {})
                .get("B0", {})
                .get("stats", {})
            )
            mean = stats.get("mean")
            if mean is not None:
                means.append(float(mean))
        return round(means[-1], 4) if means else None

    def get_ndvi_for_polygon(
        self, ring: list[list[float]], *, hasta: datetime | None = None
    ) -> float | None:
        return self._stat_index(ring, _NDVI_EVAL, hasta)

    def get_ndwi_for_polygon(
        self, ring: list[list[float]], *, hasta: datetime | None = None
    ) -> float | None:
        return self._stat_index(ring, _NDWI_EVAL, hasta)

    # --- RemoteDataProvider Protocol ----------------------------------

    def _zona_rings(self, zona_ids: list[str]) -> dict[str, list[list[float]]]:
        from app.db import get_predio_repository
        from app.db.demo_data import DEMO_PREDIO_ID

        predio = get_predio_repository().get(DEMO_PREDIO_ID)
        if predio is None:
            return {}
        wanted = set(zona_ids)
        rings: dict[str, list[list[float]]] = {}
        for zona in predio.zonas:
            if zona.id in wanted:
                rings[zona.id] = [[p.lon, p.lat] for p in zona.poligono]
        return rings

    def get_readings(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[LecturaRemota]:
        out: list[LecturaRemota] = []
        for zona_id, ring in self._zona_rings(zona_ids).items():
            ndvi = self.get_ndvi_for_polygon(ring, hasta=hasta)
            if ndvi is None:
                continue
            out.append(
                LecturaRemota(
                    id=f"cop-{zona_id}-{hasta.date().isoformat()}",
                    zona_id=zona_id,
                    timestamp=hasta,
                    ndvi=ndvi,
                    humedad_suelo_pct=0.0,  # filled by the service from climate
                    temperatura_c=0.0,  # filled by the service from climate
                    fuente="satelital",
                )
            )
        return out

    def get_latest(self, zona_ids: list[str]) -> list[LecturaRemota]:
        return self.get_readings(zona_ids, clock_now() - timedelta(days=_LOOKBACK_DAYS), clock_now())
