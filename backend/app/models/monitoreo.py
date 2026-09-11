"""
Purpose: Response shapes for the "Monitoreo de cultivos" screen: the ESP32 fleet
         list (reused as-is from Configuración) and a per-device deep-dive that
         pairs the device's own health/config with the crop context of the zone
         it sits in (history series + the SCADA zone-detail snapshot).
Inputs:  built by app.services.monitoreo_service.
Outputs: FlotaDispositivos, DispositivoDetalle.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.models.configuracion import DispositivoEstado
from app.models.historial import SeriePunto
from app.models.remoto import LecturaRemota
from app.models.scada import ZonaDetalle
from app.models.telemetry import DeviceConfig


class FlotaDispositivos(BaseModel):
    """The full ESP32 fleet status for one predio, for the fleet list view."""

    predio_id: str
    generado_en: datetime
    dispositivos: list[DispositivoEstado]


class DispositivoDetalle(BaseModel):
    """Deep-dive on one device: its own health/config plus the crop context
    (recent history + current SCADA snapshot) of the zone it serves."""

    device_id: str
    zona_codigo: str
    nombre: str
    estado: DispositivoEstado
    config: DeviceConfig
    ultima_lectura_sensor: LecturaRemota | None
    historial: list[SeriePunto]
    contexto_cultivo: ZonaDetalle
    recomendacion_activa_id: str | None
    generado_en: datetime
