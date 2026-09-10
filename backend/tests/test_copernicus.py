"""
Purpose: CopernicusProvider stays dormant without credentials and, with them,
         parses a canned Statistical API response into LecturaRemota NDVI values.
         No test ever touches the real network.
Inputs:  Settings with/without COPERNICUS_CLIENT_ID; httpx.MockTransport.
Outputs: pytest assertions.
"""
import httpx
import pytest

from app.core.config import Settings
from app.providers.copernicus import CopernicusProvider
from app.providers.errors import ProviderNotConfigured


def test_dormant_without_credentials():
    s = Settings(_env_file=None, COPERNICUS_CLIENT_ID="", COPERNICUS_CLIENT_SECRET="")
    with pytest.raises(ProviderNotConfigured):
        CopernicusProvider(settings=s)


def test_parses_ndvi_with_credentials():
    s = Settings(
        _env_file=None,
        COPERNICUS_CLIENT_ID="id",
        COPERNICUS_CLIENT_SECRET="secret",
    )

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 600})
        return httpx.Response(
            200,
            json={
                "data": [
                    {"outputs": {"ndvi": {"bands": {"B0": {"stats": {"mean": 0.62}}}}}}
                ]
            },
        )

    provider = CopernicusProvider(
        settings=s, client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    ring = [[-70.70, 19.45], [-70.69, 19.45], [-70.69, 19.46], [-70.70, 19.46]]
    ndvi = provider.get_ndvi_for_polygon(ring)
    assert ndvi is not None and abs(ndvi - 0.62) < 1e-6
