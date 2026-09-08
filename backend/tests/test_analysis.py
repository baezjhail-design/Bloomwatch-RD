"""
Purpose: Validate the analysis engine end to end:
         - health_service edge cases (no data, all optimal, all critical) and
           readable Spanish factors;
         - scoring weights come from the crop profile, not the formula;
         - alert_service transitions and 30-minute anti-spam;
         - scada_service returns a realistic mix of states with the demo
           providers (the phase acceptance criterion), and consistent KPIs;
         - the SCADA API routes.
Inputs:  crafted readings/events for unit cases; the demo providers for the grid.
Outputs: pass/fail assertions.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone

import pytest

from app.models import EstadoZona, EventoOperativo, LecturaRemota
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.mock_operational import MockOperationalProvider
from app.services import alert_service, health_service, scada_service
from app.services.crop_profiles import CropProfile, ScoreWeights, get_profile

# Aligned with app.core.clock.DEMO_NOW so the grid tests exercise the same
# instant the frozen demo renders.
NOW = datetime(2026, 9, 15, 14, 0, tzinfo=timezone.utc)
BANANO = get_profile("banano")


def _lectura(zona_id, ts, *, ndvi=0.70, hum=52.0, temp=28.0):
    return LecturaRemota(
        id=f"l-{ts.isoformat()}",
        zona_id=zona_id,
        timestamp=ts,
        ndvi=ndvi,
        humedad_suelo_pct=hum,
        temperatura_c=temp,
        fuente="demo",
    )


def _riego(zona_id, ts):
    return EventoOperativo(
        id=f"r-{ts.isoformat()}",
        zona_id=zona_id,
        timestamp=ts,
        tipo="riego",
        dosis_l_m2=2.5,
        nutrientes=None,
        origen="sistema_externo",
    )


def _estado(zona_id, estado, factores):
    return EstadoZona(
        zona_id=zona_id,
        timestamp=NOW,
        estado=estado,
        score_salud=40.0 if estado == "critico" else 60.0,
        factores_riesgo=factores,
    )


@pytest.fixture(autouse=True)
def clean_alert_state():
    alert_service.clear()
    yield
    alert_service.clear()


# --- health_service ------------------------------------------------------

def test_zona_without_data_is_critico():
    estado = health_service.compute_estado_zona("z-1", [], [], BANANO, NOW)
    assert estado.estado == "critico"
    assert estado.score_salud == 0.0
    assert estado.factores_riesgo and "Sin lecturas" in estado.factores_riesgo[0]


def test_all_values_optimal_scores_optimo_with_no_factors():
    lecturas = [_lectura("z-1", NOW - timedelta(hours=2), ndvi=0.76, hum=52.0, temp=27.0)]
    eventos = [_riego("z-1", NOW - timedelta(hours=6))]
    estado = health_service.compute_estado_zona("z-1", lecturas, eventos, BANANO, NOW)
    assert estado.estado == "optimo"
    assert estado.score_salud >= 75.0
    assert estado.factores_riesgo == []


def test_all_values_bad_scores_critico_with_readable_factors():
    lecturas = [_lectura("z-1", NOW - timedelta(hours=2), ndvi=0.42, hum=22.0, temp=41.0)]
    eventos = [_riego("z-1", NOW - timedelta(days=12))]
    estado = health_service.compute_estado_zona("z-1", lecturas, eventos, BANANO, NOW)
    assert estado.estado == "critico"
    assert estado.score_salud < 45.0
    joined = " | ".join(estado.factores_riesgo)
    assert "humedad 22%" in joined
    assert "óptimo" in joined
    assert any("sin riego" in factor for factor in estado.factores_riesgo)


def test_scoring_weights_come_from_the_profile():
    humidity_only = CropProfile(
        cultivo="test",
        humedad_optima_min_pct=40.0,
        humedad_optima_max_pct=60.0,
        tolerancia_humedad_pct=10.0,
        umbral_termico_c=33.0,
        rango_estres_termico_c=8.0,
        ndvi_minimo=0.40,
        ndvi_saludable=0.70,
        dias_sin_riego_criticos=5.0,
        pesos=ScoreWeights(ndvi=0.0, humedad=1.0, estres_termico=0.0, dias_sin_riego=0.0),
    )
    lecturas = [_lectura("z-1", NOW, ndvi=0.20, hum=20.0, temp=45.0)]
    eventos = [_riego("z-1", NOW - timedelta(days=30))]
    estado = health_service.compute_estado_zona("z-1", lecturas, eventos, humidity_only, NOW)
    # Only humidity is weighted; 20 % is 2x the tolerance below the band -> 0.
    assert estado.score_salud == 0.0


# --- alert_service ------------------------------------------------------

def test_alert_raised_when_zone_enters_atencion():
    alerta = alert_service.register_from_estado(
        "B2", _estado("z-b2", "atencion", ["humedad 30% (óptimo 40-65%)"]), NOW
    )
    assert alerta is not None
    assert alerta.severidad == "atencion"
    assert "B2" in alerta.mensaje and "humedad 30%" in alerta.mensaje


def test_no_alert_when_zone_is_optimo():
    assert (
        alert_service.register_from_estado("A1", _estado("z-a1", "optimo", []), NOW)
        is None
    )


def test_antispam_suppresses_same_state_within_30_minutes():
    estado = _estado("z-b2", "atencion", ["humedad 32% (óptimo 40-65%)"])
    assert alert_service.register_from_estado("B2", estado, NOW) is not None
    assert alert_service.register_from_estado("B2", estado, NOW + timedelta(minutes=10)) is None
    assert alert_service.register_from_estado("B2", estado, NOW + timedelta(minutes=31)) is not None


def test_state_change_bypasses_antispam():
    atencion = _estado("z-b2", "atencion", ["humedad 35% (óptimo 40-65%)"])
    critico = _estado("z-b2", "critico", ["humedad 20% (óptimo 40-65%)"])
    assert alert_service.register_from_estado("B2", atencion, NOW) is not None
    assert alert_service.register_from_estado("B2", critico, NOW + timedelta(minutes=5)) is not None


def test_acknowledge_marks_the_alert():
    alerta = alert_service.register_from_estado(
        "B2", _estado("z-b2", "critico", ["humedad 20% (óptimo 40-65%)"]), NOW
    )
    acknowledged = alert_service.acknowledge(alerta.id)
    assert acknowledged is not None and acknowledged.reconocida is True
    assert alert_service.acknowledge("does-not-exist") is None


def test_list_alertas_orders_newest_first_and_filters_by_severity():
    alert_service.register_from_estado("B2", _estado("z-b2", "atencion", ["x"]), NOW)
    alert_service.register_from_estado(
        "C1", _estado("z-c1", "critico", ["y"]), NOW + timedelta(minutes=1)
    )
    assert [a.zona_id for a in alert_service.list_alertas()] == ["z-c1", "z-b2"]
    solo_criticas = alert_service.list_alertas(severidad="critico")
    assert [a.zona_id for a in solo_criticas] == ["z-c1"]


# --- scada_service (phase acceptance) ---------------------------------

def test_scada_grid_has_a_realistic_mix_of_states():
    grid = scada_service.get_grid(
        "demo-predio", DemoRemoteProvider(), MockOperationalProvider(), now=NOW
    )
    counts = Counter(z.estado.estado for z in grid.zonas)

    assert len(grid.zonas) == 24
    assert counts["optimo"] > counts["atencion"]
    assert counts["optimo"] > counts["critico"]
    assert 2 <= counts["critico"] <= 4
    assert counts["atencion"] >= 1
    assert len(counts) == 3  # all three states present, not one flat colour


def test_kpis_match_the_grid():
    remote, operational = DemoRemoteProvider(), MockOperationalProvider()
    grid = scada_service.get_grid("demo-predio", remote, operational, now=NOW)
    kpis = scada_service.get_kpis("demo-predio", remote, operational, now=NOW)

    grid_alerta = sum(
        1 for z in grid.zonas if z.estado.estado in ("atencion", "critico")
    )
    assert kpis.zonas_total == 24
    assert kpis.zonas_en_alerta == grid_alerta
    assert kpis.superficie_monitoreada_ha == 84.0
    assert 0.0 < kpis.humedad_promedio_pct < 100.0
    assert 0.0 < kpis.salud_general < 100.0


def test_unknown_predio_raises_predio_not_found():
    with pytest.raises(scada_service.PredioNotFound):
        scada_service.get_grid(
            "no-such-predio", DemoRemoteProvider(), MockOperationalProvider(), now=NOW
        )


# --- SCADA API --------------------------------------------------------

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)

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

    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


def test_scada_endpoint_returns_the_full_grid(client):
    response = client.get("/api/predios/demo-predio/scada")
    assert response.status_code == 200
    body = response.json()
    assert len(body["zonas"]) == 24
    assert {"codigo", "fila", "columna", "poligono", "estado", "resumen"} <= set(
        body["zonas"][0].keys()
    )


def test_scada_endpoint_404_for_unknown_predio(client):
    assert client.get("/api/predios/ghost/scada").status_code == 404


def test_zona_detalle_endpoint(client):
    response = client.get("/api/zonas/B2/detalle")
    assert response.status_code == 200
    body = response.json()
    assert body["codigo"] == "B2"
    assert "ultimo_riego" in body
    assert "dosis_aplicada_l_m2" in body


def test_alertas_endpoint_and_acknowledge(client):
    client.get("/api/predios/demo-predio/scada")  # generates alerts
    listed = client.get("/api/alertas?limit=100")
    assert listed.status_code == 200
    alertas = listed.json()
    assert len(alertas) >= 1

    alerta_id = alertas[0]["id"]
    ack = client.post(f"/api/alertas/{alerta_id}/reconocer")
    assert ack.status_code == 200
    assert ack.json()["reconocida"] is True
    assert client.post("/api/alertas/nope/reconocer").status_code == 404


def test_kpis_endpoint(client):
    response = client.get("/api/predios/demo-predio/kpis")
    assert response.status_code == 200
    body = response.json()
    assert body["zonas_total"] == 24
    assert body["superficie_monitoreada_ha"] == 84.0
