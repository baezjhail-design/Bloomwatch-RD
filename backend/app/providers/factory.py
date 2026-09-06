"""
Purpose: Choose provider implementations from configuration and expose them as
         FastAPI dependencies. Switching data source is a one-line environment
         change (DEMO_MODE); no service code changes.
Inputs:  app.core.config.get_settings().DEMO_MODE.
Outputs: get_remote_data_provider() and get_operational_data_provider(), each
         usable directly or through fastapi.Depends. Both are cached singletons;
         call .cache_clear() in tests after changing the environment.
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.http_operational import HttpOperationalProvider
from app.providers.mock_operational import MockOperationalProvider
from app.providers.sentinel_hub import SentinelHubProvider


@lru_cache
def get_remote_data_provider() -> RemoteDataProvider:
    """DemoRemoteProvider in DEMO_MODE, otherwise the real satellite provider."""
    if get_settings().DEMO_MODE:
        return DemoRemoteProvider()
    return SentinelHubProvider()


@lru_cache
def get_operational_data_provider() -> OperationalDataProvider:
    """MockOperationalProvider in DEMO_MODE, otherwise the partner HTTP client."""
    if get_settings().DEMO_MODE:
        return MockOperationalProvider()
    return HttpOperationalProvider()
