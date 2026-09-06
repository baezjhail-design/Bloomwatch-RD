"""
Purpose: Public surface of the providers layer. External data sources are always
         reached through the Protocols defined here, never called directly from a
         service.
Inputs:  none.
Outputs: the two provider Protocols, the demo/mock implementations, the real
         provider stubs, and the factory dependencies.
"""
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.providers.demo_remote import DemoRemoteProvider
from app.providers.factory import (
    get_operational_data_provider,
    get_remote_data_provider,
)
from app.providers.http_operational import HttpOperationalProvider
from app.providers.mock_operational import MockOperationalProvider
from app.providers.nasa_power import NasaPowerProvider
from app.providers.sentinel_hub import SentinelHubProvider

__all__ = [
    "RemoteDataProvider",
    "OperationalDataProvider",
    "DemoRemoteProvider",
    "MockOperationalProvider",
    "SentinelHubProvider",
    "NasaPowerProvider",
    "HttpOperationalProvider",
    "get_remote_data_provider",
    "get_operational_data_provider",
]
