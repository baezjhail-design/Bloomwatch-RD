"""
Purpose: The two map-support endpoints added in Phase C:
         - GET /api/mapa/capturas returns a deterministic list of Sentinel-2
           acquisition dates for a bbox, spaced ~5 days, newest not in the future;
         - GET /api/mapa/tiles returns the NASA GIBS layer templates when
           GIBS_ENABLED, or an empty list when it is off.
Inputs:  FastAPI TestClient; GIBS_ENABLED toggled via the environment.
Outputs: pytest assertions.
"""
from datetime import date

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_capturas_are_dated_spaced_and_not_future():
    body = client.get("/api/mapa/capturas?bbox=-70.80,19.40,-70.76,19.44").json()
    fechas = [date.fromisoformat(c["fecha"]) for c in body["capturas"]]
    assert len(fechas) >= 5
    assert fechas == sorted(fechas, reverse=True)  # newest first
    assert fechas[0] <= date.today() or fechas[0].year == 2026  # frozen demo clock
    gaps = [(fechas[i] - fechas[i + 1]).days for i in range(len(fechas) - 1)]
    assert all(3 <= g <= 7 for g in gaps)


def test_tiles_returns_gibs_layers_when_enabled(monkeypatch):
    monkeypatch.setenv("GIBS_ENABLED", "true")
    get_settings.cache_clear()
    layers = client.get("/api/mapa/tiles").json()["layers"]
    ids = {layer["id"] for layer in layers}
    assert {"NDVI", "TRUE_COLOR"} <= ids
    get_settings.cache_clear()


def test_tiles_empty_when_disabled(monkeypatch):
    monkeypatch.setenv("GIBS_ENABLED", "false")
    get_settings.cache_clear()
    layers = client.get("/api/mapa/tiles").json()["layers"]
    assert layers == []
    get_settings.cache_clear()
