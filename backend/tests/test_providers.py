"""
Purpose: Validate the providers layer:
         - both demo implementations satisfy their Protocol;
         - the generated series are deterministic for a fixed seed;
         - soil moisture is inversely correlated with days since irrigation;
         - send_recommendation never triggers a field action;
         - the factory swaps implementation from a single env var (DEMO_MODE),
           which is the phase acceptance criterion.
Inputs:  the provider classes and the factory, with DEMO_MODE toggled by fixtures.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from app.providers import _demo_world as world
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.http_operational import HttpOperationalProvider
from app.providers.mock_operational import MockOperationalProvider
from app.providers.nasa_power import NasaPowerProvider
from app.providers.sentinel_hub import SentinelHubProvider
from app.models import Recomendacion

W0 = world.WORLD_EPOCH
ZONA = "demo-predio-c3"


def _clear_all_caches():
    from app.core.config import get_settings
    from app.db.client import get_supabase
    from app.providers.factory import (
        get_operational_data_provider,
        get_remote_data_provider,
    )

    from app.providers.factory import get_climate_data_provider

    get_settings.cache_clear()
    get_supabase.cache_clear()
    get_remote_data_provider.cache_clear()
    get_operational_data_provider.cache_clear()
    get_climate_data_provider.cache_clear()


@pytest.fixture(autouse=True)
def reset_provider_state(monkeypatch):
    """Start every test from a clean cache with DEMO_MODE at its default (True)."""
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    _clear_all_caches()
    yield
    _clear_all_caches()


# --- Protocol conformance ----------------------------------------------------

def test_demo_implementations_satisfy_their_protocols():
    assert isinstance(DemoRemoteProvider(), RemoteDataProvider)
    assert isinstance(MockOperationalProvider(), OperationalDataProvider)


def test_real_provider_stubs_raise_not_implemented():
    for provider in (SentinelHubProvider(), NasaPowerProvider()):
        with pytest.raises(NotImplementedError):
            provider.get_latest([ZONA])
    with pytest.raises(NotImplementedError):
        HttpOperationalProvider().get_last_irrigation(ZONA)


# --- Determinism -----------------------------------------------------------

def test_demo_remote_series_is_deterministic_for_the_same_seed():
    # Span day 0..30 at the noon sampling time so the count is unambiguous.
    window = (W0 + timedelta(hours=12), W0 + timedelta(days=30, hours=12))
    first = DemoRemoteProvider().get_readings([ZONA, "demo-predio-a1"], *window)
    second = DemoRemoteProvider().get_readings([ZONA, "demo-predio-a1"], *window)

    assert len(first) == 2 * 31  # two zones, 31 inclusive daily points
    assert [r.model_dump() for r in first] == [r.model_dump() for r in second]


def test_mock_operational_history_is_deterministic():
    window = (W0, W0 + timedelta(days=45))
    first = MockOperationalProvider().get_events([ZONA], *window)
    second = MockOperationalProvider().get_events([ZONA], *window)

    assert first == second
    assert len(first) > 0


def test_get_readings_stays_within_the_requested_window():
    desde = W0 + timedelta(days=10)
    hasta = W0 + timedelta(days=20)
    readings = DemoRemoteProvider().get_readings([ZONA], desde, hasta)

    assert readings
    assert all(desde <= r.timestamp <= hasta for r in readings)
    assert all(r.fuente == "demo" for r in readings)


# --- Physical plausibility -------------------------------------------------

def test_soil_moisture_is_inversely_correlated_with_days_since_irrigation():
    readings = DemoRemoteProvider().get_readings(
        [ZONA], W0 + timedelta(days=3), W0 + timedelta(days=120)
    )
    dry_days = [
        world.days_since_irrigation(ZONA, world.day_index(r.timestamp))
        for r in readings
    ]
    moisture = [r.humedad_suelo_pct for r in readings]

    correlation = float(np.corrcoef(dry_days, moisture)[0, 1])
    assert correlation < -0.3, f"expected strong negative correlation, got {correlation:.3f}"


# --- The core guarantee: recommend, never act ----------------------------

def test_send_recommendation_never_triggers_irrigation():
    provider = MockOperationalProvider()
    history_window = (W0, W0 + timedelta(days=400))

    events_before = provider.get_events([ZONA], *history_window)
    last_before = provider.get_last_irrigation(ZONA)

    rec = Recomendacion(
        id="rec-phase2-1",
        zona_id=ZONA,
        timestamp=datetime.now(timezone.utc),
        accion="Programar riego suplementario",
        justificacion="Humedad de suelo por debajo del objetivo 3 dias seguidos",
        parametros={"dosis_l_m2": 3.0, "ventana_h": 6},
        confianza=0.72,
    )
    ack = provider.send_recommendation(rec)

    assert ack["status"] == "received"
    assert ack["accion_ejecutada"] is False
    assert ack["riego_disparado"] is False

    # Nothing about the irrigation history changed.
    assert provider.get_events([ZONA], *history_window) == events_before
    assert provider.get_last_irrigation(ZONA) == last_before

    # The signal was recorded, not dropped.
    assert rec in provider.received_recommendations


# --- Acceptance criterion: swap provider with one env var ---------------

def test_factory_selects_demo_implementations_by_default():
    from app.providers.factory import (
        get_operational_data_provider,
        get_remote_data_provider,
    )

    assert isinstance(get_remote_data_provider(), DemoRemoteProvider)
    assert isinstance(get_operational_data_provider(), MockOperationalProvider)


def test_switching_demo_mode_swaps_providers_without_touching_services(monkeypatch):
    from app.providers.factory import (
        get_operational_data_provider,
        get_remote_data_provider,
    )

    # DEMO_MODE=false with no Copernicus credentials: the remote provider falls
    # back to the demo one (NDVI is then shown as synthetic, labelled in the UI).
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.delenv("COPERNICUS_CLIENT_ID", raising=False)
    monkeypatch.delenv("COPERNICUS_CLIENT_SECRET", raising=False)
    _clear_all_caches()
    assert type(get_remote_data_provider()).__name__ == "DemoRemoteProvider"
    assert type(get_operational_data_provider()).__name__ == "HttpOperationalProvider"

    monkeypatch.setenv("DEMO_MODE", "true")
    _clear_all_caches()
    assert type(get_remote_data_provider()).__name__ == "DemoRemoteProvider"
    assert type(get_operational_data_provider()).__name__ == "MockOperationalProvider"


def test_remote_provider_is_copernicus_when_credentialed(monkeypatch):
    from app.providers.factory import get_remote_data_provider

    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("COPERNICUS_CLIENT_ID", "id")
    monkeypatch.setenv("COPERNICUS_CLIENT_SECRET", "secret")
    _clear_all_caches()
    assert type(get_remote_data_provider()).__name__ == "CopernicusProvider"


def test_climate_provider_follows_open_meteo_flag(monkeypatch):
    from app.providers.factory import get_climate_data_provider

    # Outside DEMO_MODE the flag decides; in DEMO_MODE it is always the demo.
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("OPEN_METEO_ENABLED", "true")
    _clear_all_caches()
    assert type(get_climate_data_provider()).__name__ == "OpenMeteoProvider"

    monkeypatch.setenv("OPEN_METEO_ENABLED", "false")
    _clear_all_caches()
    assert type(get_climate_data_provider()).__name__ == "DemoClimateProvider"

    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("OPEN_METEO_ENABLED", "true")
    _clear_all_caches()
    assert type(get_climate_data_provider()).__name__ == "DemoClimateProvider"


def test_providers_endpoint_reports_the_active_wiring():
    from fastapi.testclient import TestClient

    from app.main import app

    body = TestClient(app).get("/api/providers").json()

    assert body["demo_mode"] is True
    assert body["remote"] == "DemoRemoteProvider"
    assert body["operational"] == "MockOperationalProvider"
