"""
Purpose: In-memory registry of the last state each field device reported (last
         seen, battery, signal, zone). Read by the /config endpoint to decide
         low-power mode without a site visit. Process-local and not durable - it
         is a cache of the newest fact per device, not a historical store (that
         is lectura_remota).
Inputs:  DeviceState updates from the telemetry service.
Outputs: the latest DeviceState per device_id.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DeviceState(BaseModel):
    """Most recent status of one field device."""

    device_id: str
    zona_codigo: str
    last_seen: datetime
    bateria_pct: float
    rssi: int


_STATE: dict[str, DeviceState] = {}


def record(state: DeviceState) -> None:
    _STATE[state.device_id] = state


def get(device_id: str) -> DeviceState | None:
    return _STATE.get(device_id)


def list_states() -> list[DeviceState]:
    """Every device that has actually reported this process, newest first."""
    return sorted(_STATE.values(), key=lambda s: s.last_seen, reverse=True)


# Zones the demo fleet is bolted to (spread across the grid).
_DEMO_DEVICE_ZONES = ["A1", "B2", "C1", "D3", "E2", "F4"]


def demo_fleet(now: datetime) -> list[DeviceState]:
    """A deterministic 6-node ESP32 fleet for DEMO_MODE, so the Configuration
    screen is never empty before the simulator runs. One node is offline with a
    critical battery, on purpose. Reproducible from the shared world seed."""
    from datetime import timedelta

    from app.providers import _demo_world as world

    fleet: list[DeviceState] = []
    for index, zona in enumerate(_DEMO_DEVICE_ZONES):
        device_id = f"esp32-{index + 1:02d}"
        rng = world.rng(f"{device_id}|fleet")
        offline = index == len(_DEMO_DEVICE_ZONES) - 1
        fleet.append(
            DeviceState(
                device_id=device_id,
                zona_codigo=zona,
                last_seen=now - timedelta(minutes=(190 if offline else rng.randint(1, 12))),
                bateria_pct=round(rng.uniform(9.0, 18.0) if offline else rng.uniform(55.0, 96.0), 1),
                rssi=int(rng.uniform(-95.0, -80.0) if offline else rng.uniform(-78.0, -55.0)),
            )
        )
    return fleet


def clear() -> None:
    """Reset the registry. Tests only."""
    _STATE.clear()
