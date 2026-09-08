"""
Purpose: Validate the Automation layer:
         - the rule catalogue is served with on/off state;
         - editing a crop's thresholds changes the effective CropProfile the
           whole engine reads, and a bad edit (min >= max) is rejected;
         - reset restores the base profile;
         - turning a rule off suppresses that rule's alerts.
Inputs:  a TestClient over app.main; alert_service + crop_profiles directly.
Outputs: pass/fail assertions.
"""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.models import EstadoZona
from app.services import alert_service, automatizacion_service, crop_profiles

NOW = datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _clean_state():
    alert_service.clear()
    for cultivo in crop_profiles.available_cultivos():
        crop_profiles.reset_override(cultivo)
    for regla in automatizacion_service.list_reglas():
        automatizacion_service.set_activa(regla.id, True)
    yield
    alert_service.clear()
    for cultivo in crop_profiles.available_cultivos():
        crop_profiles.reset_override(cultivo)
    for regla in automatizacion_service.list_reglas():
        automatizacion_service.set_activa(regla.id, True)


@pytest.fixture
def client():
    from app.core.config import get_settings
    from app.db.client import get_supabase
    from app.db.repositories import get_predio_repository
    from app.providers.factory import (
        get_operational_data_provider,
        get_remote_data_provider,
    )

    for cached in (
        get_settings,
        get_supabase,
        get_predio_repository,
        get_remote_data_provider,
        get_operational_data_provider,
    ):
        cached.cache_clear()

    from app.main import app

    return TestClient(app)


def test_config_lists_rules_and_thresholds(client):
    body = client.get("/api/automatizacion").json()
    assert {"reglas", "umbrales_por_cultivo"} <= set(body)
    assert any(r["tipo"] == "recomendacion" for r in body["reglas"])
    assert all("activa" in r for r in body["reglas"])
    cultivos = {u["cultivo"] for u in body["umbrales_por_cultivo"]}
    assert "banano" in cultivos


def test_editing_a_threshold_moves_the_effective_profile(client):
    response = client.put(
        "/api/automatizacion/umbrales/banano",
        json={"humedad_optima_min_pct": 48.0},
    )
    assert response.status_code == 200
    assert response.json()["modificado"] is True
    assert crop_profiles.get_profile("banano").humedad_optima_min_pct == 48.0

    reset = client.post("/api/automatizacion/umbrales/banano/reset")
    assert reset.status_code == 200
    assert crop_profiles.get_profile("banano").humedad_optima_min_pct == 40.0


def test_inconsistent_edit_is_rejected(client):
    response = client.put(
        "/api/automatizacion/umbrales/banano",
        json={"humedad_optima_min_pct": 90.0, "humedad_optima_max_pct": 60.0},
    )
    assert response.status_code == 422
    assert crop_profiles.get_profile("banano").humedad_optima_min_pct == 40.0


def test_unknown_crop_and_rule_are_404(client):
    assert client.put("/api/automatizacion/umbrales/kiwi", json={"ndvi_minimo": 0.4}).status_code == 404
    assert client.post("/api/automatizacion/reglas/nope", json={"activa": False}).status_code == 404


def test_disabling_a_rule_suppresses_its_alerts():
    estado = EstadoZona(
        zona_id="z-humedad",
        timestamp=NOW,
        estado="critico",
        score_salud=20.0,
        factores_riesgo=["humedad 22% (óptimo 40-65%)"],
    )
    assert alert_service.register_from_estado("B2", estado, now=NOW) is not None

    alert_service.clear()
    automatizacion_service.set_activa("humedad_fuera_banda", False)
    assert alert_service.register_from_estado("B2", estado, now=NOW) is None
