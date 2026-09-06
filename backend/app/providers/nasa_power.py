"""
Purpose: STUB. Real RemoteDataProvider that fills TEMPERATURE from NASA POWER.
         NASA POWER needs no API key, which makes it a cheap, always-available
         source of air temperature per zone. Documented now, implemented later.
Inputs:  zona ids and a datetime window (RemoteDataProvider contract).
Outputs: list[LecturaRemota] carrying temperatura_c (fuente="satelital").

TODO(remote-provider): implement against NASA POWER.
  Endpoint : https://power.larc.nasa.gov/api/temporal/daily/point
  Params   : parameters=T2M,T2M_MAX,T2M_MIN ; community=AG ; format=JSON ;
             start & end as YYYYMMDD ; latitude/longitude = centroid of
             Zona.poligono (mean of the vertices).
  Auth     : none. Be polite: one request per zona centroid per date range,
             cache results, do not hammer the endpoint.
  Map      :
    - temperatura_c     -> T2M (daily mean, degrees C).
    - ndvi              -> not provided by POWER. Leave unset / compose with a
                           vegetation provider (e.g. SentinelHubProvider).
    - humedad_suelo_pct -> POWER exposes GWETTOP (surface soil wetness, 0..1);
                           could be scaled to a percentage as a rough proxy.
    - fuente            -> "satelital"
  Notes: POWER is modelled reanalysis on a ~0.5 deg grid - good enough for
         zona-level context, not for sub-field precision. Data latency is a few
         days, so get_latest should look back ~7 days.
"""
from __future__ import annotations

from datetime import datetime

from app.models import LecturaRemota

_STUB_MESSAGE = (
    "NasaPowerProvider is a stub. Set DEMO_MODE=true to use DemoRemoteProvider, "
    "or implement TODO(remote-provider) in app/providers/nasa_power.py."
)


class NasaPowerProvider:
    """Not implemented. See the module docstring TODO."""

    def get_readings(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[LecturaRemota]:
        raise NotImplementedError(_STUB_MESSAGE)

    def get_latest(self, zona_ids: list[str]) -> list[LecturaRemota]:
        raise NotImplementedError(_STUB_MESSAGE)
