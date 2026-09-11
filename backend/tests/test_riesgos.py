"""
Purpose: Validate the "Riesgos" screen backend:
         - the unified risk board is deterministic, ranked worst-first with a
           gapless 1..N prioridad, and every ratio field stays in [0, 1];
         - the drought heatmap covers the whole grid at the right positions;
         - recurrence only reports zones with conteo >= 2 and a chronic demo
           zone (C2 / E3) shows up;
         - the simulator's dose slider is monotonic, a heavy dose triggers the
           waste flag, and dosis_sugerida stays in range;
         - every new route 404s an unknown predio/zona.
Inputs:  the demo providers directly, and a TestClient over app.main for route
         wiring and 404s.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.core import clock
from app.providers.demo_climate import DemoClimateProvider
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.mock_operational import MockOperationalProvider
from app.services import riesgo_service

# Matches app.core.clock.DEMO_NOW: the climate provider only ever reads
# clock.now() for "today" (get_precipitacion_diaria takes no `now` of its own),
# so tests keep the same frozen instant to stay internally consistent.
NOW = clock.DEMO_NOW


def _providers():
    return DemoRemoteProvider(), MockOperationalProvider(), DemoClimateProvider()


# --- riesgo (predio board) ----------------------------------------------------


def test_riesgo_predio_is_deterministic():
    remote, operational, climate = _providers()
    a = riesgo_service.build_riesgo_predio(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    b = riesgo_service.build_riesgo_predio(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    assert a.model_dump() == b.model_dump()


def test_riesgo_predio_ranked_worst_first_with_gapless_priority():
    remote, operational, climate = _providers()
    riesgo = riesgo_service.build_riesgo_predio(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    assert len(riesgo.zonas) == 24
    severidades = [z.severidad for z in riesgo.zonas]
    assert severidades == sorted(severidades, reverse=True)
    assert [z.prioridad for z in riesgo.zonas] == list(range(1, 25))


def test_riesgo_predio_ratios_are_bounded_and_kpi_matches():
    remote, operational, climate = _providers()
    riesgo = riesgo_service.build_riesgo_predio(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    for z in riesgo.zonas:
        assert 0.0 <= z.deficit_pct <= 1.0
        assert 0.0 <= z.severidad <= 1.0
        assert z.estado_actual in {"optimo", "atencion", "critico"}
        assert z.prioridad >= 1

    esperado_alto = sum(1 for z in riesgo.zonas if z.severidad >= 0.6)
    assert riesgo.kpis.zonas_riesgo_alto == esperado_alto
    assert riesgo.kpis.litros_en_riesgo >= 0.0
    assert riesgo.kpis.deficit_total_mm >= 0.0


@pytest.mark.parametrize("horizonte", ["24h", "7d", "30d"])
def test_riesgo_predio_every_horizonte_computes(horizonte):
    remote, operational, climate = _providers()
    riesgo = riesgo_service.build_riesgo_predio(
        "demo-predio", remote, operational, climate, now=NOW, horizonte=horizonte
    )
    assert riesgo.horizonte == horizonte
    assert len(riesgo.zonas) == 24


# --- mapa-sequia ---------------------------------------------------------------


def test_mapa_sequia_covers_the_grid_and_is_deterministic():
    remote, operational, climate = _providers()
    a = riesgo_service.build_mapa_sequia(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    b = riesgo_service.build_mapa_sequia(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    assert [c.model_dump() for c in a] == [c.model_dump() for c in b]
    assert len(a) == 24
    for celda in a:
        assert 0.0 <= celda.intensidad <= 1.0


def test_mapa_sequia_positions_match_the_predio_grid():
    from app.services import scada_service

    remote, operational, climate = _providers()
    mapa = riesgo_service.build_mapa_sequia(
        "demo-predio", remote, operational, climate, now=NOW, horizonte="7d"
    )
    predio = scada_service._load_predio("demo-predio")
    esperado = {z.codigo: (z.fila, z.columna) for z in predio.zonas}
    for celda in mapa:
        assert (celda.fila, celda.columna) == esperado[celda.zona_codigo]


# --- reincidencia ----------------------------------------------------------


def test_reincidencia_only_reports_conteo_two_or_more_and_is_deterministic():
    remote, operational, _ = _providers()
    a = riesgo_service.build_reincidencia(
        "demo-predio", remote, operational, now=NOW, horizonte="30d"
    )
    b = riesgo_service.build_reincidencia(
        "demo-predio", remote, operational, now=NOW, horizonte="30d"
    )
    assert [r.model_dump() for r in a] == [r.model_dump() for r in b]

    for fila in a:
        assert fila.conteo >= 2
        assert len(fila.ocurrencias) == fila.conteo
        assert fila.tipo in {"sub_riego", "sobre_riego", "estres_termico"}
        assert fila.tendencia in {"acelera", "estable", "espacia"}
        assert fila.clasificacion in {"hardware", "agronomico"}


def test_reincidencia_flags_a_chronic_demo_zone():
    remote, operational, _ = _providers()
    filas = riesgo_service.build_reincidencia(
        "demo-predio", remote, operational, now=NOW, horizonte="30d"
    )
    codigos = {f.zona_codigo for f in filas}
    assert codigos & {"C2", "E3"}


# --- simulacion --------------------------------------------------------------


def test_simulacion_shape_and_determinism():
    remote, operational, climate = _providers()
    a = riesgo_service.build_simulacion(
        "B1", remote, operational, climate, dosis_l_m2=2.0, horizonte="7d", now=NOW
    )
    b = riesgo_service.build_simulacion(
        "B1", remote, operational, climate, dosis_l_m2=2.0, horizonte="7d", now=NOW
    )
    assert a.model_dump() == b.model_dump()
    assert len(a.puntos) == 7
    assert 0.0 <= a.dosis_sugerida <= 8.0


def test_simulacion_higher_dose_never_lowers_mean_humedad():
    remote, operational, climate = _providers()
    baja = riesgo_service.build_simulacion(
        "B1", remote, operational, climate, dosis_l_m2=0.5, horizonte="7d", now=NOW
    )
    alta = riesgo_service.build_simulacion(
        "B1", remote, operational, climate, dosis_l_m2=6.0, horizonte="7d", now=NOW
    )
    media_baja = sum(p.humedad_pct for p in baja.puntos) / len(baja.puntos)
    media_alta = sum(p.humedad_pct for p in alta.puntos) / len(alta.puntos)
    assert media_alta >= media_baja


def test_simulacion_heavy_dose_over_a_month_triggers_desperdicio():
    remote, operational, climate = _providers()
    resultado = riesgo_service.build_simulacion(
        "A1", remote, operational, climate, dosis_l_m2=8.0, horizonte="30d", now=NOW
    )
    assert resultado.desperdicio is True


def test_simulacion_unknown_zona_raises():
    remote, operational, climate = _providers()
    with pytest.raises(Exception):
        riesgo_service.build_simulacion(
            "ZZ", remote, operational, climate, dosis_l_m2=2.0, horizonte="7d", now=NOW
        )


# --- API wiring / 404s ---------------------------------------------------------


@pytest.fixture
def client():
    from app.core.config import get_settings
    from app.db.client import get_supabase
    from app.db.repositories import get_predio_repository
    from app.providers.factory import (
        get_climate_data_provider,
        get_operational_data_provider,
        get_remote_data_provider,
    )

    for cached in (
        get_settings,
        get_supabase,
        get_predio_repository,
        get_remote_data_provider,
        get_operational_data_provider,
        get_climate_data_provider,
    ):
        cached.cache_clear()

    from app.main import app

    return TestClient(app)


def test_riesgo_endpoint_shape_and_404(client):
    response = client.get("/api/predios/demo-predio/riesgo")
    assert response.status_code == 200
    body = response.json()
    assert len(body["zonas"]) == 24
    assert {"zona_codigo", "deficit_pct", "severidad", "prioridad", "estado_actual"} <= set(
        body["zonas"][0]
    )
    assert client.get("/api/predios/ghost/riesgo").status_code == 404


def test_mapa_sequia_endpoint_shape_and_404(client):
    response = client.get("/api/predios/demo-predio/mapa-sequia?horizonte=30d")
    assert response.status_code == 200
    assert len(response.json()) == 24
    assert client.get("/api/predios/ghost/mapa-sequia").status_code == 404


def test_reincidencia_endpoint_shape_and_404(client):
    response = client.get("/api/predios/demo-predio/reincidencia?horizonte=30d")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert client.get("/api/predios/ghost/reincidencia").status_code == 404


def test_riesgo_detalle_endpoint_shape_and_404(client):
    response = client.get("/api/zonas/C2/riesgo-detalle?horizonte=7d")
    assert response.status_code == 200
    body = response.json()
    assert {"plan_vs_ejecutado", "balance_hidrico", "reincidencia"} <= set(body)
    assert len(body["plan_vs_ejecutado"]) == 8  # 7 days back + today, inclusive
    assert len(body["balance_hidrico"]) == 7
    assert client.get("/api/zonas/ZZ/riesgo-detalle").status_code == 404
    assert client.get("/api/zonas/C2/riesgo-detalle?predio_id=ghost").status_code == 404


def test_simulacion_endpoint_shape_and_404(client):
    response = client.get("/api/zonas/B1/simulacion?dosis_l_m2=3&horizonte=7d")
    assert response.status_code == 200
    body = response.json()
    assert len(body["puntos"]) == 7
    assert 0.0 <= body["dosis_sugerida"] <= 8.0
    assert client.get("/api/zonas/ZZ/simulacion").status_code == 404
    assert client.get("/api/zonas/B1/simulacion?predio_id=ghost").status_code == 404


def test_simulacion_dosis_out_of_range_is_rejected(client):
    assert client.get("/api/zonas/B1/simulacion?dosis_l_m2=9").status_code == 422
    assert client.get("/api/zonas/B1/simulacion?dosis_l_m2=-1").status_code == 422
