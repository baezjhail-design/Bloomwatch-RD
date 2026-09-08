"""
Purpose: Business logic for the History & Trends screen. Given a predio, a date
         window and an optional zone subset, it reads the remote and operational
         feeds through their provider interfaces and folds them into one
         HistorialPredio: daily averaged series, irrigation per day, the
         end-of-period zone-state distribution, and the flat event log.
Inputs:  predio id; RemoteDataProvider + OperationalDataProvider; optional
         `desde` / `hasta` datetimes and `zona_codigos`.
Outputs: HistorialPredio. Raises PredioNotFound / ZonaCodigoNotFound.

This is a read-only view over existing feeds. It never writes anything and never
contacts the external system.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.core import clock
from app.models import (
    DistribucionEstados,
    EventoOperativo,
    EventoOperativoRow,
    HistorialPredio,
    LecturaRemota,
    RiegoDia,
    SeriePunto,
)
from app.providers.base import OperationalDataProvider, RemoteDataProvider
from app.services import health_service, scada_service
from app.services.crop_profiles import get_profile

_DEFAULT_WINDOW = timedelta(days=14)


class ZonaCodigoNotFound(Exception):
    """One of the requested zone codes does not belong to the predio."""


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _as_utc(value: datetime | None) -> datetime | None:
    """Attach UTC to a naive datetime; pass through aware ones and None."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def build_historial(
    predio_id: str,
    remote: RemoteDataProvider,
    operational: OperationalDataProvider,
    *,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    zona_codigos: list[str] | None = None,
) -> HistorialPredio:
    """Compose the History & Trends payload for one predio and date window."""
    predio = scada_service._load_predio(predio_id)

    # Query params can arrive as date-only strings, which FastAPI parses to naive
    # datetimes. The synthetic world works in UTC, so treat a naive bound as UTC.
    hasta = _as_utc(hasta) or clock.now()
    desde = _as_utc(desde) or (hasta - _DEFAULT_WINDOW)

    zonas = predio.zonas
    if zona_codigos:
        wanted = {code.strip().lower() for code in zona_codigos if code.strip()}
        zonas = [z for z in predio.zonas if z.codigo.lower() in wanted]
        found = {z.codigo.lower() for z in zonas}
        missing = sorted(wanted - found)
        if missing:
            raise ZonaCodigoNotFound(", ".join(missing))

    zona_ids = [z.id for z in zonas]
    codigo_by_id = {z.id: z.codigo for z in zonas}

    lecturas = remote.get_readings(zona_ids, desde, hasta)
    eventos = operational.get_events(zona_ids, desde, hasta)

    return HistorialPredio(
        predio_id=predio.id,
        desde=desde,
        hasta=hasta,
        zona_codigos=[z.codigo for z in zonas],
        series=_series(lecturas),
        riego_por_dia=_riego_por_dia(eventos),
        distribucion=_distribucion(
            zonas, lecturas, eventos, predio.cultivo, hasta
        ),
        eventos=_evento_rows(eventos, codigo_by_id),
    )


def _series(lecturas: list[LecturaRemota]) -> list[SeriePunto]:
    by_day: dict[object, list[LecturaRemota]] = defaultdict(list)
    for lectura in lecturas:
        by_day[lectura.timestamp.date()].append(lectura)

    puntos: list[SeriePunto] = []
    for fecha in sorted(by_day):
        rows = by_day[fecha]
        ndvis = [r.ndvi for r in rows if r.ndvi is not None]
        puntos.append(
            SeriePunto(
                fecha=fecha,
                ndvi=round(_mean(ndvis), 3) if ndvis else None,
                humedad_suelo_pct=round(_mean([r.humedad_suelo_pct for r in rows]), 1),
                temperatura_c=round(_mean([r.temperatura_c for r in rows]), 1),
            )
        )
    return puntos


def _riego_por_dia(eventos: list[EventoOperativo]) -> list[RiegoDia]:
    by_day: dict[object, list[EventoOperativo]] = defaultdict(list)
    for evento in eventos:
        if evento.tipo == "riego":
            by_day[evento.timestamp.date()].append(evento)

    dias: list[RiegoDia] = []
    for fecha in sorted(by_day):
        rows = by_day[fecha]
        dias.append(
            RiegoDia(
                fecha=fecha,
                eventos=len(rows),
                dosis_total_l_m2=round(sum(e.dosis_l_m2 for e in rows), 2),
            )
        )
    return dias


def _distribucion(
    zonas,
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    cultivo: str,
    now: datetime,
) -> DistribucionEstados:
    profile = get_profile(cultivo)
    lecturas_by_zone: dict[str, list[LecturaRemota]] = defaultdict(list)
    for lectura in lecturas:
        lecturas_by_zone[lectura.zona_id].append(lectura)
    eventos_by_zone: dict[str, list[EventoOperativo]] = defaultdict(list)
    for evento in eventos:
        eventos_by_zone[evento.zona_id].append(evento)

    counts = DistribucionEstados()
    for zona in zonas:
        estado = health_service.compute_estado_zona(
            zona.id,
            lecturas_by_zone.get(zona.id, []),
            eventos_by_zone.get(zona.id, []),
            profile,
            now,
        )
        setattr(counts, estado.estado, getattr(counts, estado.estado) + 1)
    return counts


def _evento_rows(
    eventos: list[EventoOperativo], codigo_by_id: dict[str, str]
) -> list[EventoOperativoRow]:
    rows = [
        EventoOperativoRow(
            id=evento.id,
            zona_codigo=codigo_by_id.get(evento.zona_id, evento.zona_id),
            timestamp=evento.timestamp,
            tipo=evento.tipo,
            dosis_l_m2=evento.dosis_l_m2,
            origen=evento.origen,
        )
        for evento in eventos
    ]
    rows.sort(key=lambda r: r.timestamp, reverse=True)
    return rows
