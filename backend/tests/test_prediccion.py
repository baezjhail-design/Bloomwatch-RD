"""
Purpose: Validate the predio-level predictive views:
         - the 48 h risk ranking scores every zone and is ordered worst-first;
         - probabilities and confidences stay in [0, 1];
         - the scheduled-irrigation calendar only contains future 'riego'
           events and its per-day totals are consistent;
         - the API route returns the documented shape and 404s an unknown predio.
Inputs:  the demo providers; a TestClient over app.main.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.providers.demo_remote import DemoRemoteProvider
from app.providers.mock_operational import MockOperationalProvider
from app.services import prediccion_service

NOW = datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)


def test_ranking_covers_every_zone_ordered_worst_first():
    ranking = prediccion_service.build_ranking_riesgo(
        "demo-predio", DemoRemoteProvider(), MockOperationalProvider(), now=NOW
    )
    assert len(ranking) == 24
    probs = [r.probabilidad for r in ranking]
    assert probs == sorted(probs, reverse=True)
    for row in ranking:
        assert 0.0 <= row.probabilidad <= 1.0
        assert 0.0 <= row.confianza <= 1.0
        assert row.estado_actual in {"optimo", "atencion", "critico"}


def test_scheduled_irrigation_is_future_only_and_totals_add_up():
    calendario = prediccion_service.build_riego_programado(
        "demo-predio", MockOperationalProvider(), now=NOW, dias=14
    )
    for dia in calendario:
        assert dia.fecha >= NOW.date()
        assert round(sum(e.dosis_l_m2 for e in dia.eventos), 2) == dia.dosis_total_l_m2
        assert all(":" in e.hora for e in dia.eventos)


@pytest.fixture
def client():
    from app.core.config import get_settings
    from app.db.client import get_supabase
    from app.db.repositories import get_predio_repository
    from app.providers.factory import (
        get_operational_data_provider,
        get_remote_data_provider,
    )

    for cached in (
        get_settings,
        get_supabase,
        get_predio_repository,
        get_remote_data_provider,
        get_operational_data_provider,
    ):
        cached.cache_clear()

    from app.main import app

    return TestClient(app)


def test_predio_prediccion_endpoint_shape(client):
    response = client.get("/api/predios/demo-predio/prediccion")
    assert response.status_code == 200
    body = response.json()
    assert len(body["ranking_riesgo_48h"]) == 24
    assert {"zona_codigo", "probabilidad", "confianza", "estado_actual"} <= set(
        body["ranking_riesgo_48h"][0]
    )
    assert isinstance(body["riego_programado"], list)
    assert client.get("/api/predios/ghost/prediccion").status_code == 404


# --- Prediction & Irrigation screen (Fase D) ---------------------------------


def test_proyeccion_is_deterministic_and_stays_legible(client):
    a = client.get("/api/zonas/C2/proyeccion?horizonte_dias=60")
    b = client.get("/api/zonas/C2/proyeccion?horizonte_dias=60")
    assert a.status_code == 200
    assert a.json() == b.json()  # deterministic

    body = a.json()
    assert body["horizonte_dias"] == 60
    assert body["metrica"] == "score_salud"
    assert len(body["sin_intervencion"]) == 60
    assert len(body["con_recomendacion"]) == 60
    for p in body["sin_intervencion"]:
        assert 0.0 <= p["confianza"] <= 1.0
        assert p["minimo"] <= p["valor"] <= p["maximo"]
        assert (p["maximo"] - p["minimo"]) / 2.0 <= 26.0 + 1e-6  # capped, still a band


def test_proyeccion_band_widens_with_distance(client):
    # A calm zone (no chronic stress) whose forecast band grows monotonically
    # across the whole horizon without ever hitting the legibility cap.
    body = client.get("/api/zonas/B1/proyeccion?horizonte_dias=60").json()
    anchos = [p["maximo"] - p["minimo"] for p in body["sin_intervencion"]]
    assert anchos == sorted(anchos)  # non-decreasing: certainty falls with distance
    assert anchos[-1] > anchos[0]
    confianzas = [p["confianza"] for p in body["sin_intervencion"]]
    assert confianzas[-1] <= confianzas[0]  # confidence falls too


def test_proyeccion_recommendation_never_projects_worse(client):
    body = client.get("/api/zonas/C2/proyeccion?horizonte_dias=30").json()
    con_fin = body["con_recomendacion"][-1]["valor"]
    sin_fin = body["sin_intervencion"][-1]["valor"]
    assert con_fin >= sin_fin
    assert body["diferencia_proyectada"] >= 0.0
    assert body["diferencia_proyectada"] == pytest.approx(
        round(con_fin - sin_fin, 1), abs=0.1
    )


def test_fenologia_stages_are_ordered_and_ranged(client):
    a = client.get("/api/zonas/A1/fenologia")
    assert a.status_code == 200
    assert a.json() == client.get("/api/zonas/A1/fenologia").json()  # deterministic

    body = a.json()
    assert body["base_c"] == 10.0  # tabaco
    assert body["gdd_acumulado"] >= 0.0
    dias = [h["dia_estimado"] for h in body["hitos"]]
    assert dias == sorted(dias)
    for h in body["hitos"]:
        assert h["dia_min"] <= h["dia_estimado"] <= h["dia_max"]
        assert h["nombre"] in {"trasplante", "floracion", "maduracion", "cosecha"}


def test_precision_historica_shape_and_metric(client):
    a = client.get("/api/zonas/C2/precision-historica?dias=14")
    assert a.status_code == 200
    assert a.json() == client.get(
        "/api/zonas/C2/precision-historica?dias=14"
    ).json()  # deterministic

    body = a.json()
    assert len(body["puntos"]) == 14 - 3
    assert 0.0 <= body["error_promedio_pct"] <= 100.0
    fechas = [p["fecha"] for p in body["puntos"]]
    assert fechas == sorted(fechas)  # oldest first
    for p in body["puntos"]:
        assert p["error_abs"] == pytest.approx(abs(p["predicho"] - p["real"]), abs=0.1)
        assert p["error_abs"] >= 0.0


def test_confianza_proyeccion_covers_every_zone(client):
    r = client.get("/api/predios/demo-predio/confianza-proyeccion")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 24
    for row in rows:
        assert 0.0 <= row["confianza"] <= 1.0
    assert r.json() == client.get(
        "/api/predios/demo-predio/confianza-proyeccion"
    ).json()  # deterministic
    assert client.get("/api/predios/ghost/confianza-proyeccion").status_code == 404


def test_new_prediction_routes_404_unknown_predio_and_zone(client):
    for path in (
        "/api/zonas/C2/proyeccion",
        "/api/zonas/C2/fenologia",
        "/api/zonas/C2/precision-historica",
    ):
        sep = "&" if "?" in path else "?"
        assert client.get(f"{path}{sep}predio_id=ghost").status_code == 404
    for path in (
        "/api/zonas/ZZ/proyeccion",
        "/api/zonas/ZZ/fenologia",
        "/api/zonas/ZZ/precision-historica",
    ):
        assert client.get(path).status_code == 404
