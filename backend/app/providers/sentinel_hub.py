"""
Purpose: STUB. Real RemoteDataProvider backed by Sentinel Hub (Copernicus
         Sentinel-2 L2A). Not implemented yet - the satellite provider is not
         finalised. Kept here, fully documented, so a later phase can wire it in
         without redesigning anything above it.
Inputs:  zona ids and a datetime window (same contract as RemoteDataProvider).
Outputs: list[LecturaRemota] with fuente="satelital" (once implemented).

TODO(remote-provider): implement against Sentinel Hub.
  Auth : OAuth2 client-credentials. Read SENTINELHUB_CLIENT_ID and
         SENTINELHUB_CLIENT_SECRET from Settings (never hardcode). Token URL:
         https://services.sentinel-hub.com/auth/realms/main/protocol/openid-connect/token
         Cache the token until ~60 s before expiry.
  Data : Statistical API (POST /api/v1/statistics) for per-zona aggregates, or
         Process API for rasters. Send each Zona.poligono as a GeoJSON polygon
         in EPSG:4326. Batch zones; respect the request quota and rate limits.
  Map  :
    - ndvi              -> evalscript on bands B08, B04: (B08 - B04) / (B08 + B04),
                           spatial mean over the polygon, cloud-masked via SCL.
    - humedad_suelo_pct -> NOT derivable from Sentinel-2. Use Sentinel-1 based
                           soil moisture or a dedicated provider; until then this
                           field is the blocker for a full implementation.
    - temperatura_c     -> not from Sentinel-2. Compose with NasaPowerProvider.
    - fuente            -> "satelital"
  Notes: revisit is ~5 days; mask clouds with the SCL band; tile large predios;
         cache aggressively. get_latest = query the last ~10 days and keep the
         most recent cloud-free value per zona.
"""
from __future__ import annotations

from datetime import datetime

from app.models import LecturaRemota

_STUB_MESSAGE = (
    "SentinelHubProvider is a stub. Set DEMO_MODE=true to use DemoRemoteProvider, "
    "or implement TODO(remote-provider) in app/providers/sentinel_hub.py."
)


class SentinelHubProvider:
    """Not implemented. See the module docstring TODO."""

    def __init__(
        self, *, client_id: str | None = None, client_secret: str | None = None
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret

    def get_readings(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[LecturaRemota]:
        raise NotImplementedError(_STUB_MESSAGE)

    def get_latest(self, zona_ids: list[str]) -> list[LecturaRemota]:
        raise NotImplementedError(_STUB_MESSAGE)
