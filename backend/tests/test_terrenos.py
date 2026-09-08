"""
Purpose: Validate the Satellite-view layer:
         - polygon area is computed in hectares and is stable;
         - the environment reading is deterministic for a location and carries a
           moon phase and a soil-quality estimate, flagged synthetic;
         - registering a parcel returns a code and it then appears in the list;
         - a degenerate polygon is rejected.
Inputs:  terreno_service directly; a TestClient over app.main.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.services import terreno_service

NOW = datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)

# ~330 m x ~330 m square near the demo farm -> ~10.9 ha.
SQUARE = [
    [-70.50, 19.00],
    [-70.497, 19.00],
    [-70.497, 18.997],
    [-70.50, 18.997],
]


@pytest.fixture(autouse=True)
def _clean():
    terreno_service.clear()
    yield
    terreno_service.clear()


@pytest.fixture
def client():
    from app.core.config import get_settings

    get_settings.cache_clear()
    from app.main import app

    return TestClient(app)


def test_area_is_hectares_and_stable():
    ha = terreno_service.area_hectareas(SQUARE)
    assert 8.0 < ha < 14.0
    assert terreno_service.area_hectareas(SQUARE) == ha


def test_environment_is_deterministic_and_labelled():
    a = terreno_service.compute_ambiente(SQUARE, now=NOW)
    b = terreno_service.compute_ambiente(SQUARE, now=NOW)
    assert a == b
    assert a.sintetico is True
    assert -1.0 <= a.ndvi <= 1.0
    assert 0.0 <= a.humedad_suelo_pct <= 100.0
    assert 0.0 <= a.fase_lunar.iluminacion_pct <= 100.0
    assert a.calidad_tierra.nivel in {"buena", "regular", "pobre"}


def test_register_then_list(client):
    created = client.post(
        "/api/terrenos",
        json={"nombre": "Lote norte", "cultivo": "banano", "poligono": SQUARE},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["codigo"] == "T1"
    assert body["hectareas"] > 0
    assert len(body["poligono"]) == 4

    listed = client.get("/api/terrenos").json()
    assert [t["codigo"] for t in listed] == ["T1"]


def test_degenerate_polygon_is_rejected(client):
    assert client.post(
        "/api/terrenos/ambiente", json={"poligono": [[-70.5, 19.0], [-70.5, 19.0]]}
    ).status_code == 422
