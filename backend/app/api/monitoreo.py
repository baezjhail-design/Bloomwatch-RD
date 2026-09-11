"""
Purpose: Read-only endpoints for the "Monitoreo de cultivos" screen: the ESP32
         fleet status list, and a per-device deep-dive (health/config + the crop
         context of the zone it serves). The router only validates and
         delegates; all composition lives in app.services.monitoreo_service.
Inputs:  predio id / device id; predio_id + dias query params for the detail;
         RemoteData/OperationalData providers for the detail.
Outputs: FlotaDispositivos, DispositivoDetalle.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import OperationalDataProviderDep, RemoteDataProviderDep
from app.core import clock
from app.models import DispositivoDetalle, FlotaDispositivos
from app.services import monitoreo_service, scada_service

router = APIRouter(tags=["monitoreo"])


@router.get("/api/predios/{predio_id}/dispositivos", response_model=FlotaDispositivos)
def predio_dispositivos(predio_id: str) -> FlotaDispositivos:
    now = clock.now()
    return monitoreo_service.build_flota(predio_id, now)


@router.get("/api/dispositivos/{device_id}/detalle", response_model=DispositivoDetalle)
def dispositivo_detalle(
    device_id: str,
    remote: RemoteDataProviderDep,
    operational: OperationalDataProviderDep,
    predio_id: str = Query("demo-predio"),
    dias: int = Query(14, ge=1, le=90),
) -> DispositivoDetalle:
    now = clock.now()
    try:
        return monitoreo_service.build_detalle(
            device_id, predio_id, remote, operational, now, dias=dias
        )
    except monitoreo_service.DispositivoNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Dispositivo {device_id!r} no encontrado"
        )
    except scada_service.PredioNotFound:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Predio {predio_id!r} no encontrado"
        )
    except scada_service.ZonaNotFound as exc:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Zona {str(exc)!r} no encontrada"
        )
