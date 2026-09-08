"""
Purpose: Business logic for device telemetry. Maps a device payload to a
         LecturaRemota (fuente="sensor"), stores it, updates the device registry,
         and resolves the configuration a device should apply. Validation is the
         router's and Pydantic's job, not this module's.
Inputs:  TelemetryIn, device ids, zona codigos.
Outputs: TelemetryAck, DeviceConfig, LecturaRemota | None.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.db.demo_data import zona_id_for_codigo
from app.db.repositories import get_lectura_remota_repository
from app.models import DeviceConfig, LecturaRemota, TelemetryAck, TelemetryIn
from app.services import device_registry
from app.services.device_registry import DeviceState

_LOW_POWER_INTERVAL_FACTOR = 4
_HISTORY_FLOOR = datetime(1970, 1, 1, tzinfo=timezone.utc)


def ingest(payload: TelemetryIn) -> TelemetryAck:
    """Persist one device reading and acknowledge it with the next poll interval."""
    reading = LecturaRemota(
        id=f"sensor-{payload.device_id}-{int(payload.timestamp.timestamp())}",
        zona_id=zona_id_for_codigo(payload.zona_codigo),
        timestamp=payload.timestamp,
        ndvi=None,
        humedad_suelo_pct=payload.humedad_suelo_pct,
        temperatura_c=payload.temperatura_c,
        fuente="sensor",
    )
    get_lectura_remota_repository().insert(reading)

    device_registry.record(
        DeviceState(
            device_id=payload.device_id,
            zona_codigo=payload.zona_codigo,
            last_seen=datetime.now(timezone.utc),
            bateria_pct=payload.bateria_pct,
            rssi=payload.rssi,
        )
    )

    config = config_for_device(payload.device_id)
    return TelemetryAck(
        ok=True,
        received_at=datetime.now(timezone.utc),
        next_poll_seconds=config.sampling_interval_seconds,
    )


def config_for_device(device_id: str) -> DeviceConfig:
    """
    Configuration the device must apply. Defaults, except: if the device's last
    reported battery is at or below the low threshold, switch it to low-power
    mode and stretch the sampling interval. This is how a field device is
    retuned without anyone driving out to it.
    """
    config = DeviceConfig()
    state = device_registry.get(device_id)
    if state is not None and state.bateria_pct <= config.local_thresholds.bateria_pct_low:
        return config.model_copy(
            update={
                "low_power_mode": True,
                "sampling_interval_seconds": (
                    config.sampling_interval_seconds * _LOW_POWER_INTERVAL_FACTOR
                ),
            }
        )
    return config


def latest_sensor_reading(zona_codigo: str) -> LecturaRemota | None:
    """The most recent sensor reading for a zone, or None if it has none yet."""
    repo = get_lectura_remota_repository()
    readings = repo.list_by_zone(
        zona_id_for_codigo(zona_codigo),
        _HISTORY_FLOOR,
        datetime.now(timezone.utc) + timedelta(days=1),
    )
    sensor_readings = [r for r in readings if r.fuente == "sensor"]
    return sensor_readings[-1] if sensor_readings else None
