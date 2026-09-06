"""
Purpose: Health-check endpoint used by monitoring and as a pre-flight check
         before a live demo.
Inputs:  HTTP GET /api/health (no parameters).
Outputs: JSON payload with service identity and current runtime flags.
"""
from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Report that the service is up and which runtime mode it is in."""
    return {
        "status": "ok",
        "service": "bloom-watch-rd",
        "version": "2.0.0",
        "env": settings.ENV,
        "demo_mode": settings.DEMO_MODE,
    }
