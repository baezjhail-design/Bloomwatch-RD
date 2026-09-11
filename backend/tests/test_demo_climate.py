"""
Purpose: DemoClimateProvider is deterministic (same lat/lon/hour -> same series)
         and satisfies the ClimateDataProvider Protocol with a labelled origin.
Inputs:  direct calls; app.core.clock frozen by the demo settings.
Outputs: pytest assertions.
"""
from app.providers.base import ClimateDataProvider
from app.providers.demo_climate import DemoClimateProvider


def test_demo_climate_satisfies_protocol():
    assert isinstance(DemoClimateProvider(), ClimateDataProvider)


def test_demo_climate_is_deterministic():
    a = DemoClimateProvider().get_clima(19.45, -70.70)
    b = DemoClimateProvider().get_clima(19.45, -70.70)
    assert a.model_dump() == b.model_dump()


def test_demo_climate_shapes_and_origin():
    r = DemoClimateProvider().get_clima(19.45, -70.70)
    assert len(r.proximas_24h) == 24
    assert 0 <= r.actual.humedad_rel_pct <= 100
    assert r.actual.et0_mm >= 0
    assert r.lluvia_mm_next_6h >= 0
    assert r.origen.fuente == "sintetico"


def test_precipitacion_diaria_is_deterministic_and_shaped():
    a = DemoClimateProvider().get_precipitacion_diaria(19.45, -70.70, 14)
    b = DemoClimateProvider().get_precipitacion_diaria(19.45, -70.70, 14)
    assert [p.model_dump() for p in a] == [p.model_dump() for p in b]

    assert len(a) == 14
    for p in a:
        assert p.mm_esperados >= 0.0
        assert 0.0 <= p.probabilidad <= 1.0
