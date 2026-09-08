"""
Purpose: Validate the "Mapa de cultivos" green-zone endpoint:
         - a default request returns vegetated candidate parcels with a full
           environment read and closed polygons;
         - it is deterministic (same bbox -> same result);
         - a garbage bbox falls back to the demo predio, it never 500s;
         - the limit is honoured.
Inputs:  the FastAPI test client.
Outputs: pass/fail assertions.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_default_returns_vegetated_candidates():
    r = client.get("/api/mapa/zonas-verdes")
    assert r.status_code == 200
    body = r.json()
    assert len(body["bbox"]) == 4
    assert body["zonas"], "expected at least one candidate green zone"
    for z in body["zonas"]:
        assert z["ndvi"] >= 0.42          # the vegetation cut-off
        assert len(z["poligono"]) == 4    # a closed rectangular parcel
        assert z["hectareas"] > 0
        assert z["calidad_tierra"]["nivel"] in ("buena", "regular", "pobre")
        assert z["sintetico"] is True
    # sorted by NDVI, strongest first
    ndvis = [z["ndvi"] for z in body["zonas"]]
    assert ndvis == sorted(ndvis, reverse=True)


def test_is_deterministic():
    a = client.get("/api/mapa/zonas-verdes").json()
    b = client.get("/api/mapa/zonas-verdes").json()
    assert a == b


def test_bad_bbox_falls_back_and_limit_is_honoured():
    r = client.get("/api/mapa/zonas-verdes?bbox=not,a,bbox&limit=3")
    assert r.status_code == 200
    assert len(r.json()["zonas"]) <= 3

    r2 = client.get("/api/mapa/zonas-verdes?bbox=-71,19,-70,20&limit=5")
    assert r2.status_code == 200
    assert len(r2.json()["zonas"]) <= 5
