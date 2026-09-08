"""
Purpose: Assemble the full SCADA view of a predio in one pass: fetch both feeds
         in bulk, score every zone (health_service), raise alerts (alert_service),
         and shape the result so the frontend paints the map in a single call.
Inputs:  a predio id, a RemoteDataProvider, an OperationalDataProvider, a `now`.
Outputs: ScadaGrid, ZonaDetalle, PredioKpis.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core import clock
from app.db.repositories import get_predio_repository
from app.models import (
    EstadoZona,
    EventoOperativo,
    LecturaRemota,
    PredioKpis,
    ScadaGrid,
    ScadaZona,
    ZonaDetalle,
    ZonaResumen,
)
from app.models.geografia import Predio, Zona
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.services import alert_service, health_service
from app.services.crop_profiles import get_profile

_LOOKBACK = timedelta(days=10)


class PredioNotFound(Exception):
    """Raised when a predio id does not resolve."""


class ZonaNotFound(Exception):
    """Raised when a zona code does not exist in the predio."""


def _load_predio(predio_id: str) -> Predio:
    predio = get_predio_repository().get(predio_id)
    if predio is None:
        raise PredioNotFound(predio_id)
    return predio


def load_zona(zona_codigo: str, predio_id: str = "demo-predio") -> tuple[Predio, Zona]:
    """Resolve a grid code to its (predio, zona). Raises if either is unknown."""
    predio = _load_predio(predio_id)
    zona = next(
        (z for z in predio.zonas if z.codigo.lower() == zona_codigo.lower()), None
    )
    if zona is None:
        raise ZonaNotFound(zona_codigo)
    return predio, zona


def _group_by_zone(items, zona_ids: list[str]) -> dict[str, list]:
    grouped: dict[str, list] = {zona_id: [] for zona_id in zona_ids}
    for item in items:
        grouped.setdefault(item.zona_id, []).append(item)
    return grouped


def _last_riego(eventos: list[EventoOperativo]) -> EventoOperativo | None:
    riegos = [e for e in eventos if e.tipo == "riego"]
    return max(riegos, key=lambda e: e.timestamp) if riegos else None


def _resumen(
    lecturas: list[LecturaRemota], eventos: list[EventoOperativo], now: datetime
) -> ZonaResumen:
    latest = max(lecturas, key=lambda r: r.timestamp) if lecturas else None
    riego = _last_riego(eventos)
    horas = None
    if riego is not None:
        horas = round((now - riego.timestamp).total_seconds() / 3600.0, 1)
    return ZonaResumen(
        humedad_suelo_pct=latest.humedad_suelo_pct if latest else None,
        temperatura_c=latest.temperatura_c if latest else None,
        ultimo_riego=riego.timestamp if riego else None,
        horas_desde_riego=horas,
    )


def _evaluate(
    predio: Predio,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    now: datetime,
    fire_alerts: bool,
) -> list[tuple[Zona, EstadoZona, list[LecturaRemota], list[EventoOperativo]]]:
    zona_ids = [z.id for z in predio.zonas]
    lecturas = _group_by_zone(
        remote.get_readings(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    eventos = _group_by_zone(
        operational.get_events(zona_ids, now - _LOOKBACK, now), zona_ids
    )
    profile = get_profile(predio.cultivo)

    evaluated = []
    for zona in predio.zonas:
        zona_lecturas = lecturas.get(zona.id, [])
        zona_eventos = eventos.get(zona.id, [])
        estado = health_service.compute_estado_zona(
            zona.id, zona_lecturas, zona_eventos, profile, now
        )
        if fire_alerts:
            alert_service.register_from_estado(zona.codigo, estado, now)
        evaluated.append((zona, estado, zona_lecturas, zona_eventos))
    return evaluated


def get_grid(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    now: datetime | None = None,
) -> ScadaGrid:
    """Full grid with per-zone state. Also raises any warranted alerts."""
    now = now or clock.now()
    predio = _load_predio(predio_id)
    evaluated = _evaluate(predio, remote, operational, now, fire_alerts=True)
    zonas = [
        ScadaZona(
            codigo=zona.codigo,
            fila=zona.fila,
            columna=zona.columna,
            poligono=zona.poligono,
            estado=estado,
            resumen=_resumen(lecturas, eventos, now),
        )
        for (zona, estado, lecturas, eventos) in evaluated
    ]
    return ScadaGrid(
        predio_id=predio.id,
        predio_nombre=predio.nombre,
        cultivo=predio.cultivo,
        generado_en=now,
        zonas=zonas,
    )


def get_kpis(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    now: datetime | None = None,
) -> PredioKpis:
    """Aggregate numbers for the predio header. Does not raise alerts."""
    now = now or clock.now()
    predio = _load_predio(predio_id)
    evaluated = _evaluate(predio, remote, operational, now, fire_alerts=False)

    humedades = [
        max(lecturas, key=lambda r: r.timestamp).humedad_suelo_pct
        for (_, _, lecturas, _) in evaluated
        if lecturas
    ]
    salud = [estado.score_salud for (_, estado, _, _) in evaluated]
    en_alerta = sum(
        1 for (_, estado, _, _) in evaluated if estado.estado in ("atencion", "critico")
    )
    return PredioKpis(
        predio_id=predio.id,
        superficie_monitoreada_ha=round(
            sum(z.superficie_ha for z in predio.zonas), 2
        ),
        zonas_total=len(evaluated),
        zonas_en_alerta=en_alerta,
        humedad_promedio_pct=(
            round(sum(humedades) / len(humedades), 1) if humedades else None
        ),
        salud_general=round(sum(salud) / len(salud), 1) if salud else 0.0,
        generado_en=now,
    )


def get_zona_detalle(
    zona_codigo: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    predio_id: str = "demo-predio",
    now: datetime | None = None,
) -> ZonaDetalle:
    """Detail for one zone: humidity, temperature, last irrigation and dose."""
    now = now or clock.now()
    predio = _load_predio(predio_id)
    zona = next(
        (z for z in predio.zonas if z.codigo.lower() == zona_codigo.lower()), None
    )
    if zona is None:
        raise ZonaNotFound(zona_codigo)

    lecturas = remote.get_readings([zona.id], now - _LOOKBACK, now)
    eventos = operational.get_events([zona.id], now - _LOOKBACK, now)
    estado = health_service.compute_estado_zona(
        zona.id, lecturas, eventos, get_profile(predio.cultivo), now
    )
    latest = max(lecturas, key=lambda r: r.timestamp) if lecturas else None
    riego = _last_riego(eventos)
    return ZonaDetalle(
        codigo=zona.codigo,
        zona_id=zona.id,
        estado=estado,
        humedad_suelo_pct=latest.humedad_suelo_pct if latest else None,
        temperatura_c=latest.temperatura_c if latest else None,
        ndvi=latest.ndvi if latest else None,
        ultimo_riego=riego.timestamp if riego else None,
        dosis_aplicada_l_m2=riego.dosis_l_m2 if riego else None,
        generado_en=now,
    )
