"""
Purpose: Wire contract between ESP32 field devices and the backend. `TelemetryIn`
         is what a device POSTs, `DeviceConfig` is what the backend tells the
         device to apply, `TelemetryAck` is the POST response. The firmware and
         the simulator both depend on these shapes.
Inputs:  JSON from devices / the simulator.
Outputs: validated models; a DeviceConfig for the /config endpoint.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TelemetryIn(BaseModel):
    """One measurement reported by an ESP32 device."""

    device_id: str = Field(min_length=1)
    zona_codigo: str = Field(min_length=1, description='Grid label of the zone, e.g. "B2".')
    timestamp: datetime
    humedad_suelo_pct: float = Field(ge=0.0, le=100.0)
    temperatura_c: float = Field(ge=-40.0, le=80.0)
    bateria_pct: float = Field(ge=0.0, le=100.0)
    rssi: int = Field(ge=-150, le=0, description="Radio signal strength in dBm.")


class TelemetryAck(BaseModel):
    """Response to a telemetry POST."""

    ok: bool = True
    received_at: datetime
    next_poll_seconds: int = Field(gt=0)


class LocalThresholds(BaseModel):
    """Limits the device applies on its own between polls."""

    humedad_suelo_pct_min: float = 20.0
    temperatura_c_max: float = 38.0
    bateria_pct_low: float = 20.0


class DeviceConfig(BaseModel):
    """
    Runtime configuration the ESP32 must apply. Returned by the /config endpoint
    so a field device can be retuned without a site visit.
    """

    sampling_interval_seconds: int = Field(default=300, gt=0)
    low_power_mode: bool = False
    local_thresholds: LocalThresholds = Field(default_factory=LocalThresholds)
