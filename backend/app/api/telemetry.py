"""
Purpose: Telemetry ingestion from ESP32 field devices. Thin router: validate with
         Pydantic, delegate to app.services.telemetry_service. Every route
         requires a valid X-Device-Key header.
Inputs:  POST /api/telemetry (TelemetryIn);
         GET  /api/telemetry/config/{device_id};
         GET  /api/telemetry/{zona_codigo}/latest.
Outputs: TelemetryAck; DeviceConfig; LecturaRemota.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_device_key
from app.models import DeviceConfig, LecturaRemota, TelemetryAck, TelemetryIn
from app.services import telemetry_service

router = APIRouter(
    prefix="/api/telemetry",
    tags=["telemetry"],
    dependencies=[Depends(require_device_key)],
)


@router.post("", response_model=TelemetryAck)
def ingest_telemetry(payload: TelemetryIn) -> TelemetryAck:
    """Validate a device reading, persist it as a sensor LecturaRemota, ack it."""
    return telemetry_service.ingest(payload)


@router.get("/config/{device_id}", response_model=DeviceConfig)
def device_config(device_id: str) -> DeviceConfig:
    """The configuration the given device should apply (retune without a site visit)."""
    return telemetry_service.config_for_device(device_id)


@router.get("/{zona_codigo}/latest", response_model=LecturaRemota)
def latest_reading(zona_codigo: str) -> LecturaRemota:
    """The most recent sensor reading for the given zone."""
    reading = telemetry_service.latest_sensor_reading(zona_codigo)
    if reading is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sensor readings for zona {zona_codigo!r}.",
        )
    return reading
