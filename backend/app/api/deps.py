"""
Purpose: Shared FastAPI dependencies. Routers import the Annotated aliases from
         here so provider selection stays centralised in app.providers.factory
         and no router ever constructs a provider itself.
Inputs:  none.
Outputs: RemoteDataProviderDep, OperationalDataProviderDep.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.providers.factory import (
    get_operational_data_provider,
    get_remote_data_provider,
)

RemoteDataProviderDep = Annotated[
    RemoteDataProvider, Depends(get_remote_data_provider)
]
OperationalDataProviderDep = Annotated[
    OperationalDataProvider, Depends(get_operational_data_provider)
]
