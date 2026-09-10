"""
Purpose: Verify the MetaOrigen provenance model and its helpers: valid sources,
         confianza bounds, and the shorthands used across the services.
Inputs:  direct construction.
Outputs: pytest assertions.
"""
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models import MetaOrigen
from app.models.origen import origen_clima, origen_sintetico


def test_metaorigen_minimal():
    o = MetaOrigen(fuente="satelite", detalle="Sentinel-2 (Copernicus)")
    assert o.capturado_en is None
    assert o.confianza is None


def test_metaorigen_rejects_unknown_source():
    with pytest.raises(ValidationError):
        MetaOrigen(fuente="drone", detalle="x")


def test_metaorigen_confianza_bounds():
    with pytest.raises(ValidationError):
        MetaOrigen(fuente="satelite", detalle="x", confianza=1.5)


def test_origen_sintetico_helper():
    o = origen_sintetico()
    assert o.fuente == "sintetico"
    assert o.detalle


def test_origen_clima_helper():
    now = datetime.now(timezone.utc)
    o = origen_clima("Open-Meteo", now)
    assert o.fuente == "clima"
    assert o.capturado_en == now
