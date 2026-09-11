"""
Purpose: Validate the "Monitoreo de cultivos" screen backend:
         - the fleet payload matches configuracion_service.device_status_list
           1:1 (same composition, just wrapped with predio_id/generado_en);
         - the per-device detail has the right shape for a known demo device
           (esp32-01 / zona A1), including its crop context (ZonaDetalle) and
           recent history;
         - an unknown device_id is a 404, same for an unknown predio_id on the
           detail endpoint;
         - the same `now` produces an identical payload across two calls;
         - `historial` respects the `dias` window;
         - `recomendacion_activa_id` is None on the demo baseline (no
           recommendation has been built yet for that zone) -- not asserted to
           be populated, since that depends on whatever else already ran.
Inputs:  the demo providers directly, and a TestClient over app.main for route
         wiring and 404s.
Outputs: pass/fail assertions.
"""
import pytest
from fastapi.testclient import TestClient

from app.core import clock
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.mock_operational import MockOperationalProvider
from app.services import configuracion_service, device_registry, monitoreo_service

NOW = clock.DEMO_NOW


def _providers():
    return DemoRemoteProvider(), MockOperationalProvider()


@pytest.fixture(autouse=True)
def _clean():
    device_registry.clear()
    yield
    device_registry.clear()


# --- flota ---------------------------------------------------------------


def test_build_flota_matches_configuracion_device_status_list():
    flota = monitoreo_service.build_flota("demo-predio", NOW)
    esperado = configuracion_service.device_status_list(NOW)
    assert flota.predio_id == "demo-predio"
    assert flota.generado_en == NOW
    assert [d.model_dump() for d in flota.dispositivos] == [
        d.model_dump() for d in esperado
    ]


def test_build_flota_is_deterministic():
    a = monitoreo_service.build_flota("demo-predio", NOW)
    b = monitoreo_service.build_flota("demo-predio", NOW)
    assert a.model_dump() == b.model_dump()


# --- detalle ---------------------------------------------------------------


def test_build_detalle_shape_for_known_demo_device():
    remote, operational = _providers()
    detalle = monitoreo_service.build_detalle(
        "esp32-01", "demo-predio", remote, operational, NOW
    )
    assert detalle.device_id == "esp32-01"
    assert detalle.zona_codigo == "A1"
    assert detalle.nombre == "Sistema de riego A1"
    assert detalle.estado.device_id == "esp32-01"
    assert detalle.contexto_cultivo.codigo == "A1"
    assert detalle.generado_en == NOW


def test_build_detalle_unknown_device_raises_not_found():
    remote, operational = _providers()
    with pytest.raises(monitoreo_service.DispositivoNotFound):
        monitoreo_service.build_detalle(
            "esp32-ghost", "demo-predio", remote, operational, NOW
        )


def test_build_detalle_is_deterministic():
    remote, operational = _providers()
    a = monitoreo_service.build_detalle(
        "esp32-01", "demo-predio", remote, operational, NOW
    )
    remote2, operational2 = _providers()
    b = monitoreo_service.build_detalle(
        "esp32-01", "demo-predio", remote2, operational2, NOW
    )
    assert a.model_dump() == b.model_dump()


def test_build_detalle_historial_respects_dias_window():
    remote, operational = _providers()
    corto = monitoreo_service.build_detalle(
        "esp32-01", "demo-predio", remote, operational, NOW, dias=3
    )
    largo = monitoreo_service.build_detalle(
        "esp32-01", "demo-predio", remote, operational, NOW, dias=14
    )
    assert len(corto.historial) <= len(largo.historial)
    for punto in corto.historial:
        assert (NOW.date() - punto.fecha).days <= 3


def test_build_detalle_recomendacion_activa_is_none_on_demo_baseline():
    remote, operational = _providers()
    detalle = monitoreo_service.build_detalle(
        "esp32-01", "demo-predio", remote, operational, NOW
    )
    assert detalle.recomendacion_activa_id is None


# --- API wiring / 404s -------------------------------------------------------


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


def test_dispositivos_endpoint_shape(client):
    response = client.get("/api/predios/demo-predio/dispositivos")
    assert response.status_code == 200
    body = response.json()
    assert body["predio_id"] == "demo-predio"
    assert len(body["dispositivos"]) >= 6


def test_dispositivo_detalle_endpoint_shape_and_404(client):
    response = client.get("/api/dispositivos/esp32-01/detalle")
    assert response.status_code == 200
    body = response.json()
    assert body["device_id"] == "esp32-01"
    assert body["zona_codigo"] == "A1"
    assert {"estado", "config", "historial", "contexto_cultivo"} <= set(body)

    assert client.get("/api/dispositivos/esp32-ghost/detalle").status_code == 404
    assert (
        client.get("/api/dispositivos/esp32-01/detalle?predio_id=ghost").status_code
        == 404
    )


def test_dispositivo_detalle_dias_out_of_range_is_rejected(client):
    assert client.get("/api/dispositivos/esp32-01/detalle?dias=0").status_code == 422
    assert client.get("/api/dispositivos/esp32-01/detalle?dias=91").status_code == 422
