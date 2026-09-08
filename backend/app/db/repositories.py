"""
Purpose: Basic repositories for the domain. Each one supports `insert` and a
         "query by zone and date range" read. Two interchangeable backends:
           - in-memory : used in DEMO_MODE, seeded with deterministic sample data
                         so the product runs with no database connection;
           - Supabase  : used when real credentials are configured.
Inputs:  Domain models from app.models; a client from app.db.client.get_supabase().
Outputs: Repository instances via the get_*_repository() factories. The factories
         are cached (one instance per process), so the in-memory DEMO backend
         keeps what it received across requests. Tests call .cache_clear().
"""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from typing import Callable, Generic, Iterable, Protocol, TypeVar

from app.db.client import get_supabase
from app.db.demo_data import (
    DEMO_PREDIO_ID,
    build_demo_predio,
    demo_eventos,
    demo_lecturas,
)
from app.models import Coordenada, EventoOperativo, LecturaRemota, Predio, Zona

M = TypeVar("M", LecturaRemota, EventoOperativo)


class TimeSeriesRepository(Protocol[M]):
    """Interface shared by both backends for the per-zone time-series tables."""

    def insert(self, item: M) -> M: ...

    def insert_many(self, items: Iterable[M]) -> list[M]: ...

    def list_by_zone(self, zona_id: str, start: datetime, end: datetime) -> list[M]: ...


class _InMemoryTimeSeries(Generic[M]):
    """DEMO backend: deterministic seed per zone, plus anything inserted at runtime."""

    def __init__(self, demo_factory: Callable[[str], list[M]]) -> None:
        self._demo_factory = demo_factory
        self._by_zone: dict[str, list[M]] = {}

    def _ensure_seeded(self, zona_id: str) -> None:
        if zona_id not in self._by_zone:
            self._by_zone[zona_id] = list(self._demo_factory(zona_id))

    def insert(self, item: M) -> M:
        self._ensure_seeded(item.zona_id)
        self._by_zone[item.zona_id].append(item)
        return item

    def insert_many(self, items: Iterable[M]) -> list[M]:
        return [self.insert(item) for item in items]

    def list_by_zone(self, zona_id: str, start: datetime, end: datetime) -> list[M]:
        self._ensure_seeded(zona_id)
        return sorted(
            (r for r in self._by_zone[zona_id] if start <= r.timestamp <= end),
            key=lambda r: r.timestamp,
        )


class _SupabaseTimeSeries(Generic[M]):
    """Live backend backed by a Supabase table."""

    def __init__(self, model: type[M], table: str, client) -> None:
        self._model = model
        self._table = table
        self._client = client

    def insert(self, item: M) -> M:
        self._client.table(self._table).insert(item.model_dump(mode="json")).execute()
        return item

    def insert_many(self, items: Iterable[M]) -> list[M]:
        items = list(items)
        if items:
            rows = [item.model_dump(mode="json") for item in items]
            self._client.table(self._table).insert(rows).execute()
        return items

    def list_by_zone(self, zona_id: str, start: datetime, end: datetime) -> list[M]:
        result = (
            self._client.table(self._table)
            .select("*")
            .eq("zona_id", zona_id)
            .gte("timestamp", start.isoformat())
            .lte("timestamp", end.isoformat())
            .order("timestamp")
            .execute()
        )
        return [self._model.model_validate(row) for row in result.data]


@lru_cache
def get_lectura_remota_repository() -> TimeSeriesRepository[LecturaRemota]:
    """Repository for feed (a): remote crop-state readings."""
    client = get_supabase()
    if client is None:
        return _InMemoryTimeSeries(demo_lecturas)
    return _SupabaseTimeSeries(LecturaRemota, "lectura_remota", client)


@lru_cache
def get_evento_operativo_repository() -> TimeSeriesRepository[EventoOperativo]:
    """Repository for feed (b): operational events from the external system."""
    client = get_supabase()
    if client is None:
        return _InMemoryTimeSeries(demo_eventos)
    return _SupabaseTimeSeries(EventoOperativo, "evento_operativo", client)


class PredioRepository:
    """get / upsert for farms and their zones. Demo backend is read-only."""

    def __init__(self, client) -> None:
        self._client = client  # None => DEMO backend

    def get(self, predio_id: str) -> Predio | None:
        if self._client is None:
            demo = build_demo_predio()
            return demo if predio_id in (demo.id, DEMO_PREDIO_ID) else None

        predios = (
            self._client.table("predio").select("*").eq("id", predio_id).execute()
        )
        if not predios.data:
            return None
        row = predios.data[0]
        zonas = (
            self._client.table("zona")
            .select("*")
            .eq("predio_id", predio_id)
            .order("codigo")
            .execute()
        )
        return Predio(
            id=row["id"],
            nombre=row["nombre"],
            ubicacion=Coordenada(lat=row["lat"], lon=row["lon"]),
            superficie_ha=row["superficie_ha"],
            cultivo=row["cultivo"],
            fecha_siembra=row["fecha_siembra"],
            zonas=[Zona.model_validate(z) for z in zonas.data],
        )

    def upsert(self, predio: Predio) -> Predio:
        if self._client is None:
            return predio

        self._client.table("predio").upsert(
            {
                "id": predio.id,
                "nombre": predio.nombre,
                "lat": predio.ubicacion.lat,
                "lon": predio.ubicacion.lon,
                "superficie_ha": predio.superficie_ha,
                "cultivo": predio.cultivo,
                "fecha_siembra": predio.fecha_siembra.isoformat(),
            }
        ).execute()
        if predio.zonas:
            self._client.table("zona").upsert(
                [zona.model_dump(mode="json") for zona in predio.zonas]
            ).execute()
        return predio


@lru_cache
def get_predio_repository() -> PredioRepository:
    """Repository for farms and their grid of zones."""
    return PredioRepository(get_supabase())
