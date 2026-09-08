"""
Purpose: Read endpoint for the History & Trends screen. Thin router: it parses
         the date window and the optional zone filter, then delegates to
         app.services.historial_service.
Inputs:  GET /api/predios/{predio_id}/historial
         ?desde=<iso>&hasta=<iso>&zona_codigos=A1,B2
Outputs: HistorialPredio.
"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import OperationalDataProviderDep, RemoteDataProviderDep
from app.models import HistorialPredio
from app.services import historial_service, scada_service

router = APIRouter(tags=["historial"])


@router.get("/api/predios/{predio_id}/historial", response_model=HistorialPredio)
def predio_historial(
    predio_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    zona_codigos: str | None = Query(
        None, description="Comma-separated grid codes, e.g. 'A1,B2'. Empty = all."
    ),
) -> HistorialPredio:
    codigos = (
        [part for part in zona_codigos.split(",") if part.strip()]
        if zona_codigos
        else None
    )
    try:
        return historial_service.build_historial(
            predio_id,
            remote,
            operational,
            desde=desde,
            hasta=hasta,
            zona_codigos=codigos,
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )
    except historial_service.ZonaCodigoNotFound as exc:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Zonas no encontradas: {exc}"
        )
