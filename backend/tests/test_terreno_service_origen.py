"""
Purpose: compute_ambiente attaches a MetaOrigen. Without a satellite provider
         (the demo default) it is synthetic and `sintetico` stays True; the
         env read stays deterministic.
Inputs:  DEMO_MODE settings (demo providers), a fixed ring.
Outputs: pytest assertions.
"""
from app.models.origen import MetaOrigen
from app.services import terreno_service

_RING = [[-70.70, 19.45], [-70.69, 19.45], [-70.69, 19.46], [-70.70, 19.46]]


def test_ambiente_has_origin_and_is_synthetic_in_demo():
    amb = terreno_service.compute_ambiente(_RING)
    assert isinstance(amb.origen, MetaOrigen)
    assert amb.origen.fuente == "sintetico"
    assert amb.sintetico is True


def test_ambiente_is_deterministic():
    a = terreno_service.compute_ambiente(_RING)
    b = terreno_service.compute_ambiente(_RING)
    assert a.model_dump() == b.model_dump()
