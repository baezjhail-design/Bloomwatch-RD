"""
Purpose: Real ClimateDataProvider backed by Open-Meteo (free, no API key). Gives
         the "real-time" half of the hybrid: hourly temperature, humidity,
         precipitation and reference ET0 for a point, refreshed ~hourly.
Inputs:  lat, lon; an optional injected httpx.Client (tests pass a MockTransport,
         so no test ever touches the network).
Outputs: ClimaResumen with origen.fuente = "clima".
"""
from __future__ import annotations

from datetime import datetime

import httpx

from app.models.clima import ClimaHorario, ClimaResumen
from app.models.origen import origen_clima

_URL = "https://api.open-meteo.com/v1/forecast"
_HOURLY = (
    "temperature_2m,relative_humidity_2m,soil_moisture_1_to_3cm,"
    "precipitation,et0_fao_evapotranspiration"
)


class OpenMeteoProvider:
    """Live hourly climate for a point via Open-Meteo."""

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(timeout=8.0)

    def get_clima(self, lat: float, lon: float) -> ClimaResumen:
        resp = self._client.get(
            _URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": _HOURLY,
                "forecast_days": 2,
                "timezone": "auto",
            },
        )
        resp.raise_for_status()
        h = resp.json()["hourly"]
        rows = [
            ClimaHorario(
                timestamp=datetime.fromisoformat(t),
                temperatura_c=float(tc),
                humedad_rel_pct=min(100.0, max(0.0, float(rh))),
                # Open-Meteo returns volumetric soil moisture as m3/m3 (0..~0.6);
                # scale to a 0..100 "% of saturation" for the UI.
                humedad_suelo_pct=min(100.0, max(0.0, float(sm) * 100.0 / 0.5)),
                precipitacion_mm=max(0.0, float(pr)),
                et0_mm=max(0.0, float(et)),
            )
            for t, tc, rh, sm, pr, et in zip(
                h["time"],
                h["temperature_2m"],
                h["relative_humidity_2m"],
                h["soil_moisture_1_to_3cm"],
                h["precipitation"],
                h["et0_fao_evapotranspiration"],
            )
        ]
        serie = rows[:24]
        return ClimaResumen(
            actual=serie[0],
            proximas_24h=serie,
            lluvia_mm_next_6h=round(sum(r.precipitacion_mm for r in serie[:6]), 2),
            origen=origen_clima("Open-Meteo", serie[0].timestamp),
        )
