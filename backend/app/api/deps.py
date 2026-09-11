"""
Purpose: Shared FastAPI dependencies. Routers import from here so provider
         selection stays centralised in app.providers.factory and device
         authentication stays in one place.
Inputs:  request headers (X-Device-Key) and app configuration.
Outputs: RemoteDataProviderDep, OperationalDataProviderDep, require_device_key.
"""
from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core.config import get_settings
from app.providers.base import (
    ClimateDataProvider,
    OperationalDataProvider,
    RemoteDataProvider,
)
from app.providers.factory import (
    get_climate_data_provider,
    get_operational_data_provider,
    get_remote_data_provider,
)

RemoteDataProviderDep = Annotated[
    RemoteDataProvider, Depends(get_remote_data_provider)
]
OperationalDataProviderDep = Annotated[
    OperationalDataProvider, Depends(get_operational_data_provider)
]
ClimateDataProviderDep = Annotated[
    ClimateDataProvider, Depends(get_climate_data_provider)
]


def require_device_key(
    x_device_key: Annotated[str | None, Header()] = None,
) -> str:
    """Reject the request with 401 unless X-Device-Key is a configured key."""
    if not x_device_key or x_device_key not in get_settings().device_key_set:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Device-Key.",
        )
    return x_device_key


def require_render_relay_key(
    x_relay_key: Annotated[str | None, Header()] = None,
) -> str:
    """Reject a relay request unless its independent Render key matches exactly."""
    expected_key = get_settings().RENDER_RELAY_KEY
    if not expected_key or not x_relay_key or not hmac.compare_digest(x_relay_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Relay-Key.",
        )
    return x_relay_key
