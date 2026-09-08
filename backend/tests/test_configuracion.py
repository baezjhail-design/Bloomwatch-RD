"""
Purpose: Validate the Configuration layer:
         - the snapshot carries the predio, a non-empty device fleet, and the
           provider options with exactly one active per feed;
         - device health labels (battery / signal / online) are derived
           correctly;
         - switching to the configured provider works; switching to an
           unconfigured stub is refused; an unknown provider is a 404.
Inputs:  a TestClient over app.main; configuracion_service directly.
Outputs: pass/fail assertions.
"""
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services import configuracion_service, device_registry


@pytest.fixture(autouse=True)
def _clean():
    device_registry.clear()
    configuracion_service._ACTIVE.update({"remote": "demo", "operational": "mock"})
    yield
    device_registry.clear()
    configuracion_service._ACTIVE.update({"remote": "demo", "operational": "mock"})


@pytest.fixture
def client():
    from app.core.config import get_settings
    from app.db.client import get_supabase
    from app.db.repositories import get_predio_repository

    for cached in (get_settings, get_supabase, get_predio_repository):
        cached.cache_clear()
    from app.main import app

    return TestClient(app)


def test_snapshot_has_predio_devices_and_one_active_provider_per_feed(client):
    body = client.get("/api/configuracion").json()
    assert body["predio"]["id"] == "demo-predio"
    assert len(body["predio"]["zonas"]) == 24
    assert len(body["dispositivos"]) >= 6
    for feed in ("remote", "operational"):
        active = [p for p in body["providers"] if p["feed"] == feed and p["activo"]]
        assert len(active) == 1


def test_device_health_labels_are_derived():
    snapshot = configuracion_service.build_snapshot(Settings())
    offline = [d for d in snapshot.dispositivos if not d.en_linea]
    assert offline, "the demo fleet keeps one node offline"
    assert offline[0].estado_bateria in {"baja", "critica"}
    for d in snapshot.dispositivos:
        assert (d.estado_bateria == "ok") == (d.bateria_pct >= 40.0)


def test_provider_change_rules(client):
    ok = client.put(
        "/api/configuracion/provider", json={"feed": "remote", "provider_id": "demo"}
    )
    assert ok.status_code == 200 and ok.json()["activo"] is True

    unconfigured = client.put(
        "/api/configuracion/provider",
        json={"feed": "remote", "provider_id": "sentinel_hub"},
    )
    assert unconfigured.status_code == 422

    unknown = client.put(
        "/api/configuracion/provider", json={"feed": "remote", "provider_id": "ghost"}
    )
    assert unknown.status_code == 404
