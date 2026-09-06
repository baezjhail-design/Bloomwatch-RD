"""
Purpose: Read-only diagnostic endpoint reporting which data providers are wired
         right now. It lets a demo (or a test) confirm that flipping DEMO_MODE
         swaps the data source with no service change.
Inputs:  GET /api/providers
Outputs: JSON: demo_mode plus the active provider class names.
"""
from fastapi import APIRouter

from app.api.deps import OperationalDataProviderDep, RemoteDataProviderDep
from app.core.config import get_settings

router = APIRouter(prefix="/api", tags=["providers"])


@router.get("/providers")
def active_providers(
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
) -> dict:
    """Report the concrete provider implementations currently injected."""
    return {
        "demo_mode": get_settings().DEMO_MODE,
        "remote": type(remote).__name__,
        "operational": type(operational).__name__,
    }
