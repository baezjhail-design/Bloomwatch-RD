"""
Purpose: Validate the telemetry ingestion endpoints: a valid payload is accepted
         and persisted, an invalid payload is rejected, and a wrong or missing
         device key returns 401. Also covers the /config endpoint, including the
         low-battery -> low-power-mode decision.
Inputs:  FastAPI TestClient requests with the X-Device-Key header.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

VALID_KEY = "test-key-1"


def _reset_caches():
    from app.core.config import get_settings
    from app.db.client import get_supabase
    from app.db.repositories import (
        get_evento_operativo_repository,
        get_lectura_remota_repository,
        get_predio_repository,
    )
    from app.services import device_registry

    for cached in (
        get_settings,
        get_supabase,
        get_lectura_remota_repository,
        get_evento_operativo_repository,
        get_predio_repository,
    ):
        cached.cache_clear()
    device_registry.clear()


@pytest.fixture(autouse=True)
def telemetry_env(monkeypatch):
    monkeypatch.setenv("DEVICE_KEYS", f"{VALID_KEY},test-key-2")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    _reset_caches()
    yield
    _reset_caches()


@pytest.fixture
def client():
    from app.main import app

    return TestClient(app)


def _payload(**overrides) -> dict:
    base = {
        "device_id": "esp32-01",
        "zona_codigo": "B2",
        "timestamp": datetime(2026, 9, 6, 12, 0, tzinfo=timezone.utc).isoformat(),
        "humedad_suelo_pct": 41.2,
        "temperatura_c": 27.8,
        "bateria_pct": 93.0,
        "rssi": -61,
    }
    base.update(overrides)
    return base


def test_valid_payload_is_accepted_and_persisted(client):
    response = client.post(
        "/api/telemetry", json=_payload(), headers={"X-Device-Key": VALID_KEY}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert "received_at" in body
    assert body["next_poll_seconds"] > 0

    latest = client.get(
        "/api/telemetry/B2/latest", headers={"X-Device-Key": VALID_KEY}
    )
    assert latest.status_code == 200
    reading = latest.json()
    assert reading["fuente"] == "sensor"
    assert reading["humedad_suelo_pct"] == 41.2
    assert reading["ndvi"] is None


def test_invalid_payload_value_is_rejected(client):
    response = client.post(
        "/api/telemetry",
        json=_payload(humedad_suelo_pct=150.0),
        headers={"X-Device-Key": VALID_KEY},
    )
    assert response.status_code == 422


def test_missing_payload_field_is_rejected(client):
    payload = _payload()
    del payload["temperatura_c"]
    response = client.post(
        "/api/telemetry", json=payload, headers={"X-Device-Key": VALID_KEY}
    )
    assert response.status_code == 422


def test_wrong_device_key_is_unauthorized(client):
    response = client.post(
        "/api/telemetry", json=_payload(), headers={"X-Device-Key": "not-a-real-key"}
    )
    assert response.status_code == 401


def test_missing_device_key_is_unauthorized(client):
    response = client.post("/api/telemetry", json=_payload())
    assert response.status_code == 401


def test_config_endpoint_returns_defaults(client):
    response = client.get(
        "/api/telemetry/config/esp32-01", headers={"X-Device-Key": VALID_KEY}
    )
    assert response.status_code == 200
    config = response.json()
    assert config["sampling_interval_seconds"] == 300
    assert config["low_power_mode"] is False
    assert config["local_thresholds"]["bateria_pct_low"] == 20.0


def test_config_switches_to_low_power_when_battery_is_low(client):
    client.post(
        "/api/telemetry",
        json=_payload(device_id="esp32-low", bateria_pct=8.0),
        headers={"X-Device-Key": VALID_KEY},
    )
    response = client.get(
        "/api/telemetry/config/esp32-low", headers={"X-Device-Key": VALID_KEY}
    )
    assert response.status_code == 200
    config = response.json()
    assert config["low_power_mode"] is True
    assert config["sampling_interval_seconds"] > 300


def test_latest_is_404_when_zone_has_no_sensor_readings(client):
    response = client.get(
        "/api/telemetry/F4/latest", headers={"X-Device-Key": VALID_KEY}
    )
    assert response.status_code == 404
