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
