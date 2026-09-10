"""
Purpose: Choose provider implementations from configuration and expose them as
         FastAPI dependencies. Switching data source is an environment change
         (DEMO_MODE, COPERNICUS_CLIENT_ID, OPEN_METEO_ENABLED); no service code
         changes.
Inputs:  app.core.config.get_settings().
Outputs: get_remote_data_provider(), get_operational_data_provider() and
         get_climate_data_provider(), each usable directly or through
         fastapi.Depends. All are cached singletons; call .cache_clear() in tests
         after changing the environment.
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.providers.base import (
    ClimateDataProvider,
    OperationalDataProvider,
    RemoteDataProvider,
)
from app.providers.demo_climate import DemoClimateProvider
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.errors import ProviderNotConfigured
from app.providers.http_operational import HttpOperationalProvider
from app.providers.mock_operational import MockOperationalProvider
from app.providers.open_meteo import OpenMeteoProvider


@lru_cache
def get_remote_data_provider() -> RemoteDataProvider:
    """Crop-state (NDVI) source. DemoRemoteProvider in DEMO_MODE; the real
    Copernicus Sentinel-2 provider when its credentials are set; DemoRemoteProvider
    again (synthetic NDVI, labelled in the UI) when they are not."""
    settings = get_settings()
    if settings.DEMO_MODE:
        return DemoRemoteProvider()
    if settings.COPERNICUS_CLIENT_ID and settings.COPERNICUS_CLIENT_SECRET:
        from app.providers.copernicus import CopernicusProvider

        try:
            return CopernicusProvider(settings=settings)
        except ProviderNotConfigured:
            pass
    return DemoRemoteProvider()


@lru_cache
def get_operational_data_provider() -> OperationalDataProvider:
    """MockOperationalProvider in DEMO_MODE, otherwise the partner HTTP client."""
    if get_settings().DEMO_MODE:
        return MockOperationalProvider()
    return HttpOperationalProvider()


@lru_cache
def get_climate_data_provider() -> ClimateDataProvider:
    """Hourly climate (the 'real-time' half of the hybrid). The deterministic
    demo in DEMO_MODE so a live demo never depends on the network; otherwise
    OpenMeteoProvider when OPEN_METEO_ENABLED (default), else the demo."""
    settings = get_settings()
    if settings.DEMO_MODE:
        return DemoClimateProvider()
    if settings.OPEN_METEO_ENABLED:
        return OpenMeteoProvider()
    return DemoClimateProvider()
