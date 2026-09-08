"""
Purpose: Validate the History & Trends layer:
         - historial_service folds the demo feeds into daily series, per-day
           irrigation, an end-of-period state distribution and a flat event log;
         - the date window and the zone filter are honoured;
         - an unknown predio / zone code is a 404;
         - the API route returns the documented shape.
Inputs:  the demo providers; a TestClient over app.main.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.providers.demo_remote import DemoRemoteProvider
from app.providers.mock_operational import MockOperationalProvider
from app.services import historial_service

NOW = datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)
DESDE = NOW - timedelta(days=10)


def _build(**kwargs):
    return historial_service.build_historial(
        "demo-predio",
        DemoRemoteProvider(),
        MockOperationalProvider(),
        desde=DESDE,
        hasta=NOW,
        **kwargs,
    )


def test_series_are_daily_and_ordered_with_bounded_values():
    historial = _build()
    assert historial.series, "expected at least one daily point in a 10-day window"
    fechas = [p.fecha for p in historial.series]
    assert fechas == sorted(fechas)
    assert len(fechas) == len(set(fechas)), "one point per day"
    for punto in historial.series:
        assert 0.0 <= punto.humedad_suelo_pct <= 100.0
        assert punto.ndvi is None or -1.0 <= punto.ndvi <= 1.0
        assert 0.0 < punto.temperatura_c < 60.0


def test_irrigation_per_day_totals_match_the_event_log():
    historial = _build()
    riego_events = [e for e in historial.eventos if e.tipo == "riego"]
    assert sum(d.eventos for d in historial.riego_por_dia) == len(riego_events)
    assert round(sum(d.dosis_total_l_m2 for d in historial.riego_por_dia), 2) == round(
        sum(e.dosis_l_m2 for e in riego_events), 2
    )


def test_distribution_counts_every_zone_once():
    historial = _build()
    dist = historial.distribucion
    assert dist.optimo + dist.atencion + dist.critico == len(historial.zona_codigos)


def test_zone_filter_restricts_every_section():
    historial = _build(zona_codigos=["A1", "B2"])
    assert historial.zona_codigos == ["A1", "B2"]
    assert historial.distribucion.optimo + historial.distribucion.atencion + historial.distribucion.critico == 2
    assert {row.zona_codigo for row in historial.eventos} <= {"A1", "B2"}


def test_unknown_predio_and_zone_are_errors():
    with pytest.raises(historial_service.scada_service.PredioNotFound):
        historial_service.build_historial(
            "nope", DemoRemoteProvider(), MockOperationalProvider()
        )
    with pytest.raises(historial_service.ZonaCodigoNotFound):
        _build(zona_codigos=["A1", "Z9"])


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


def test_historial_endpoint_shape(client):
    response = client.get("/api/predios/demo-predio/historial")
    assert response.status_code == 200
    body = response.json()
    assert set(body) >= {
        "predio_id",
        "desde",
        "hasta",
        "zona_codigos",
        "series",
        "riego_por_dia",
        "distribucion",
        "eventos",
    }
    assert len(body["zona_codigos"]) == 24
    assert body["series"], "demo window should produce a series"


def test_historial_endpoint_zone_filter_and_404(client):
    ok = client.get("/api/predios/demo-predio/historial?zona_codigos=A1,B2")
    assert ok.status_code == 200
    assert ok.json()["zona_codigos"] == ["A1", "B2"]

    assert client.get("/api/predios/ghost/historial").status_code == 404
    assert client.get("/api/predios/demo-predio/historial?zona_codigos=ZZ").status_code == 404
