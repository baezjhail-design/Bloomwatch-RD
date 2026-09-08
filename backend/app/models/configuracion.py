"""
Purpose: Response / request shapes for the Configuration screen — the predio and
         its zones, the registered ESP32 devices with battery and signal, and
         the data-provider selection per feed.
Inputs:  built by app.services.configuracion_service.
Outputs: DispositivoEstado, ProviderOpcion, ZonaConfigRow, PredioConfig,
         ConfiguracionSnapshot, ProviderSeleccion.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class DispositivoEstado(BaseModel):
    """Latest status of one field device, with derived health labels."""

    device_id: str
    zona_codigo: str
    last_seen: datetime
    bateria_pct: float
    rssi: int
    estado_bateria: Literal["ok", "baja", "critica"]
    calidad_senal: Literal["buena", "media", "debil"]
    en_linea: bool
    origen: Literal["reportado", "demo"]


class ProviderOpcion(BaseModel):
    """One selectable data provider for a feed."""

    id: str
    nombre: str
    feed: Literal["remote", "operational"]
    configurado: bool
    activo: bool


class ZonaConfigRow(BaseModel):
    codigo: str
    fila: int
    columna: int
    superficie_ha: float


class PredioConfig(BaseModel):
    id: str
    nombre: str
    cultivo: str
    superficie_ha: float
    fecha_siembra: date
    lat: float
    lon: float
    zonas: list[ZonaConfigRow]


class ConfiguracionSnapshot(BaseModel):
    demo_mode: bool
    predio: PredioConfig
    dispositivos: list[DispositivoEstado]
    providers: list[ProviderOpcion]


class ProviderSeleccion(BaseModel):
    feed: Literal["remote", "operational"]
    provider_id: str
