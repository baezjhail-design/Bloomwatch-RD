"""
Purpose: Backend for the "Monitoreo de cultivos" screen: a per-device ESP32
         deep-dive that pairs the device's own health/config with the crop
         context of the zone it serves. Read-only composition over existing
         services (Configuración for the fleet, Telemetry for device config and
         its latest sensor reading, Historial for the recent series, SCADA for
         the current zone snapshot) -- it introduces no new business logic and
         never contacts the external irrigation system.
Inputs:  predio id / device id; RemoteDataProvider + OperationalDataProvider;
         a `now`; an optional `dias` history window.
Outputs: FlotaDispositivos, DispositivoDetalle. Raises DispositivoNotFound
         (and lets scada_service.ZonaNotFound / PredioNotFound propagate).
"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.models import DispositivoDetalle, FlotaDispositivos
from app.models.geografia import Zona
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.services import (
    configuracion_service,
    historial_service,
    recommendation_service,
    scada_service,
    telemetry_service,
)


class DispositivoNotFound(Exception):
    """Raised when a device_id does not appear in the current fleet status."""


def _recomendacion_activa(zona: Zona) -> str | None:
    """The zone's most recent already-built recommendation, if it is a 'riego'
    one. Duplicated from riesgo_service._recomendacion_activa on purpose --
    small local helpers like this (see configuracion_service._battery_state)
    are the convention here rather than cross-service imports. Read-only --
    never builds a new one, so repeated reads stay deterministic."""
    recs = [r for r in recommendation_service.list_all() if r.zona_id == zona.id]
    if not recs:
        return None
    activa = recs[0]  # list_all() sorts newest-timestamp first
    return activa.id if activa.parametros.get("tipo") == "riego" else None


def build_flota(predio_id: str, now: datetime) -> FlotaDispositivos:
    """The ESP32 fleet status list for the Monitoreo screen's device picker."""
    return FlotaDispositivos(
        predio_id=predio_id,
        generado_en=now,
        dispositivos=configuracion_service.device_status_list(now),
    )


def build_detalle(
    device_id: str,
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    now: datetime,
    dias: int = 14,
) -> DispositivoDetalle:
    """Deep-dive for one device: its own status/config plus the crop context of
    the zone it serves (recent history + the current SCADA snapshot)."""
    estado = next(
        (d for d in configuracion_service.device_status_list(now) if d.device_id == device_id),
        None,
    )
    if estado is None:
        raise DispositivoNotFound(device_id)

    config = telemetry_service.config_for_device(device_id)
    ultima = telemetry_service.latest_sensor_reading(estado.zona_codigo)
    historial = historial_service.build_historial(
        predio_id,
        remote,
        operational,
        desde=now - timedelta(days=dias),
        hasta=now,
        zona_codigos=[estado.zona_codigo],
    ).series
    contexto = scada_service.get_zona_detalle(
        estado.zona_codigo, remote, operational, predio_id=predio_id, now=now
    )

    predio = scada_service._load_predio(predio_id)
    zona = next(
        (z for z in predio.zonas if z.codigo.lower() == estado.zona_codigo.lower()), None
    )
    recomendacion_activa_id = _recomendacion_activa(zona) if zona is not None else None

    return DispositivoDetalle(
        device_id=estado.device_id,
        zona_codigo=estado.zona_codigo,
        nombre=f"Sistema de riego {estado.zona_codigo}",
        estado=estado,
        config=config,
        ultima_lectura_sensor=ultima,
        historial=historial,
        contexto_cultivo=contexto,
        recomendacion_activa_id=recomendacion_activa_id,
        generado_en=now,
    )
