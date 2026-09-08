"""
Purpose: Validate that the repositories work in DEMO_MODE with no Supabase
         connection: they return deterministic in-memory data, filter by zone and
         date range, and accept inserts.
Inputs:  The get_*_repository() factories, forced into DEMO_MODE by a fixture.
Outputs: Pass/fail assertions.
"""
from datetime import timedelta

import pytest

from app.db import (
    get_evento_operativo_repository,
    get_lectura_remota_repository,
    get_predio_repository,
)
from app.db.demo_data import DEMO_DAYS, DEMO_EPOCH, DEMO_PREDIO_ID
from app.db.repositories import _InMemoryTimeSeries
from app.models import LecturaRemota

ZONA = f"{DEMO_PREDIO_ID}-b2"
FULL_RANGE = (DEMO_EPOCH - timedelta(days=1), DEMO_EPOCH + timedelta(days=60))


@pytest.fixture(autouse=True)
def force_demo_mode(monkeypatch):
    """Every test in this module runs as if DEMO_MODE=True with no credentials."""
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)

    from app.core.config import get_settings
    from app.db.client import get_supabase

    caches = (
        get_settings,
        get_supabase,
        get_lectura_remota_repository,
        get_evento_operativo_repository,
        get_predio_repository,
    )
    for cached in caches:
        cached.cache_clear()
    yield
    for cached in caches:
        cached.cache_clear()


def test_demo_mode_selects_the_in_memory_backend():
    assert isinstance(get_lectura_remota_repository(), _InMemoryTimeSeries)
    assert isinstance(get_evento_operativo_repository(), _InMemoryTimeSeries)


def test_list_by_zone_is_deterministic_and_covers_the_demo_window():
    first = get_lectura_remota_repository().list_by_zone(ZONA, *FULL_RANGE)
    second = get_lectura_remota_repository().list_by_zone(ZONA, *FULL_RANGE)

    assert len(first) == DEMO_DAYS
    assert [r.model_dump() for r in first] == [r.model_dump() for r in second]
    assert [r.timestamp for r in first] == sorted(r.timestamp for r in first)


def test_list_by_zone_filters_by_date_range():
    repo = get_lectura_remota_repository()
    start = DEMO_EPOCH
    end = DEMO_EPOCH + timedelta(days=3)

    window = repo.list_by_zone(ZONA, start, end)

    assert 0 < len(window) < DEMO_DAYS
    assert all(start <= r.timestamp <= end for r in window)


def test_insert_is_visible_to_a_later_query_on_the_same_repository():
    repo = get_lectura_remota_repository()
    before = len(repo.list_by_zone(ZONA, *FULL_RANGE))

    repo.insert(
        LecturaRemota(
            id="manual-lr-1",
            zona_id=ZONA,
            timestamp=DEMO_EPOCH + timedelta(days=5, hours=6),
            ndvi=0.70,
            humedad_suelo_pct=44.0,
            temperatura_c=28.1,
            fuente="sensor",
        )
    )

    after = repo.list_by_zone(ZONA, *FULL_RANGE)
    assert len(after) == before + 1
    assert any(item.id == "manual-lr-1" for item in after)


def test_demo_predio_exposes_the_a1_to_f4_grid():
    predio = get_predio_repository().get(DEMO_PREDIO_ID)

    assert predio is not None
    assert len(predio.zonas) == 24
    codigos = {z.codigo for z in predio.zonas}
    assert {"A1", "C3", "F4"} <= codigos
    assert abs(predio.superficie_ha - sum(z.superficie_ha for z in predio.zonas)) < 1e-6
    for zona in predio.zonas:
        assert len(zona.poligono) >= 3


def test_unknown_predio_is_none():
    assert get_predio_repository().get("does-not-exist") is None
