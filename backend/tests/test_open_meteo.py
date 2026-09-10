"""
Purpose: OpenMeteoProvider parses a canned Open-Meteo response into ClimaResumen
         with a "clima" origin, and never hits the network in tests.
Inputs:  an httpx.MockTransport returning a fixed JSON payload.
Outputs: pytest assertions.
"""
from datetime import datetime, timedelta

import httpx

from app.providers.base import ClimateDataProvider
from app.providers.open_meteo import OpenMeteoProvider

_START = datetime(2026, 9, 9, 0, 0)
_TIMES = [(_START + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(48)]
_PAYLOAD = {
    "hourly": {
        "time": _TIMES,
        "temperature_2m": [25.0 + (h % 6) for h in range(48)],
        "relative_humidity_2m": [60 + (h % 10) for h in range(48)],
        "soil_moisture_1_to_3cm": [0.20 + 0.01 * (h % 4) for h in range(48)],
        "precipitation": [0.0] * 40 + [1.2] * 8,
        "et0_fao_evapotranspiration": [0.1 + 0.01 * (h % 5) for h in range(48)],
    }
}


def _provider() -> OpenMeteoProvider:
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=_PAYLOAD))
    return OpenMeteoProvider(client=httpx.Client(transport=transport))


def test_open_meteo_satisfies_protocol():
    assert isinstance(_provider(), ClimateDataProvider)


def test_open_meteo_parses_into_clima_resumen():
    r = _provider().get_clima(19.45, -70.70)
    assert len(r.proximas_24h) == 24
    assert r.actual.temperatura_c == 25.0
    assert 0 <= r.actual.humedad_suelo_pct <= 100
    assert r.origen.fuente == "clima"
    assert "Open-Meteo" in r.origen.detalle


def test_open_meteo_next_6h_rain_sum():
    r = _provider().get_clima(19.45, -70.70)
    assert r.lluvia_mm_next_6h == 0.0
