"""
Purpose: Validate the predictive + recommendation layer:
         - forecasts are numerically sane and always carry an interval;
         - the 48 h risk artifact loads and discriminates;
         - EVERY recommendation carries requiere_confirmacion_humana=True + leyenda;
         - POST /aprobar is the ONLY path that reaches
           OperationalDataProvider.send_recommendation (behavioural + static check).
Inputs:  crafted series for the ML units; the demo providers + a spy for the API.
Outputs: pass/fail assertions.
"""
import ast
import pathlib
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.ml import forecast, risk
from app.models import EventoOperativo, LecturaRemota, Recomendacion
from app.models.geografia import Coordenada, Zona
from app.providers.mock_operational import MockOperationalProvider
from app.services import health_service, recommendation_service
from app.services.crop_profiles import get_profile

NOW = datetime(2026, 9, 6, 12, 0, tzinfo=timezone.utc)
BANANO = get_profile("banano")
APP_DIR = pathlib.Path(__file__).resolve().parents[1] / "app"


def _series(zona_id="z-1", n=10, start_hum=48.0, slope_per_day=-1.5):
    base = datetime(2026, 8, 25, 12, 0, tzinfo=timezone.utc)
    readings = [
        LecturaRemota(
            id=f"l-{d}",
            zona_id=zona_id,
            timestamp=base + timedelta(days=d),
            ndvi=round(0.68 - 0.004 * d, 3),
            humedad_suelo_pct=max(10.0, start_hum + slope_per_day * d + (1.0 if d % 2 else -1.0)),
            temperatura_c=28.0 + (0.5 if d % 2 else -0.5),
            fuente="demo",
        )
        for d in range(n)
    ]
    eventos = [
        EventoOperativo(
            id=f"e-{k}",
            zona_id=zona_id,
            timestamp=base + timedelta(days=k),
            tipo="riego",
            dosis_l_m2=2.5,
            nutrientes=None,
            origen="sistema_externo",
        )
        for k in (0, 4, 8)
    ]
    return readings, eventos


def _zona(codigo="B2"):
    return Zona(
        id=f"demo-predio-{codigo.lower()}",
        predio_id="demo-predio",
        codigo=codigo,
        fila=1,
        columna=1,
        poligono=[
            Coordenada(lat=19.0, lon=-70.5),
            Coordenada(lat=19.0, lon=-70.49),
            Coordenada(lat=18.99, lon=-70.49),
        ],
        superficie_ha=2.0,
    )


class SpyOperational:
    """Wraps the mock provider and records every send_recommendation call."""

    def __init__(self):
        self._inner = MockOperationalProvider()
        self.sent: list = []

    def get_events(self, *args, **kwargs):
        return self._inner.get_events(*args, **kwargs)

    def get_last_irrigation(self, *args, **kwargs):
        return self._inner.get_last_irrigation(*args, **kwargs)

    def send_recommendation(self, rec):
        self.sent.append(rec)
        return self._inner.send_recommendation(rec)


@pytest.fixture(autouse=True)
def clean_state():
    recommendation_service.clear()
    yield
    recommendation_service.clear()


# --- forecasts ---------------------------------------------------------

def test_forecast_humedad_is_numerically_sane_and_widens_with_horizon():
    readings, eventos = _series()
    result = forecast.forecast_humedad(readings, eventos, readings[-1].timestamp + timedelta(hours=1))
    for horizon in ("6h", "12h", "24h"):
        interval = result[horizon]
        assert 0.0 <= interval.minimo <= interval.valor <= interval.maximo <= 100.0
        assert 0.0 < interval.confianza <= 1.0
    ancho_24 = result["24h"].maximo - result["24h"].minimo
    ancho_6 = result["6h"].maximo - result["6h"].minimo
    assert ancho_24 >= ancho_6


def test_forecast_score_stays_within_bounds():
    readings, eventos = _series()
    result = forecast.forecast_score(readings, eventos, BANANO, readings[-1].timestamp)
    for horizon in ("3d", "7d"):
        interval = result[horizon]
        assert 0.0 <= interval.minimo <= interval.valor <= interval.maximo <= 100.0
        assert 0.0 < interval.confianza <= 1.0


def test_risk_artifact_loads_and_discriminates():
    assert risk.artifact_available() is True
    healthy = {
        "humedad_actual": 52, "pendiente_humedad_h": -0.03, "temperatura_c": 27,
        "horas_desde_riego": 24, "dosis_ultimo_riego": 2.5, "ndvi": 0.74, "score_actual": 88,
    }
    bad = {
        "humedad_actual": 20, "pendiente_humedad_h": -0.4, "temperatura_c": 36,
        "horas_desde_riego": 220, "dosis_ultimo_riego": 0.0, "ndvi": 0.38, "score_actual": 34,
    }
    p_healthy = risk.predict_risk_critico_48h(healthy)["probabilidad"]
    p_bad = risk.predict_risk_critico_48h(bad)["probabilidad"]
    assert 0.0 <= p_healthy <= 1.0 and 0.0 <= p_bad <= 1.0
    assert p_bad > p_healthy + 0.4


# --- the non-negotiable: recommend, never execute --------------------

def test_every_recommendation_requires_human_confirmation_and_carries_the_leyenda():
    readings, eventos = _series("demo-predio-b2")
    estado = health_service.compute_estado_zona(
        "demo-predio-b2", readings, eventos, BANANO, NOW
    )
    rec = recommendation_service.build_recommendation(
        _zona("B2"), estado, readings, eventos, BANANO, NOW
    )
    assert rec.requiere_confirmacion_humana is True
    assert rec.leyenda.strip() != ""
    assert rec.aprobada is False


def test_recomendacion_model_still_rejects_disabling_confirmation():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Recomendacion(
            id="x", zona_id="z", timestamp=NOW, accion="a", justificacion="b",
            confianza=0.5, requiere_confirmacion_humana=False,
        )


def test_build_and_read_never_touch_the_external_system():
    spy = SpyOperational()
    readings, eventos = _series("demo-predio-b2")
    estado = health_service.compute_estado_zona(
        "demo-predio-b2", readings, eventos, BANANO, NOW
    )
    rec = recommendation_service.build_recommendation(
        _zona("B2"), estado, readings, eventos, BANANO, NOW
    )
    recommendation_service.get(rec.id)
    recommendation_service.list_all()
    forecast.forecast_humedad(readings, eventos, NOW)
    assert spy.sent == []  # nothing sent yet

    result = recommendation_service.approve(rec.id, "Ing. Agr. Pérez", spy)
    assert len(spy.sent) == 1
    assert result["recomendacion"].aprobada is True
    assert result["recomendacion"].aprobada_por == "Ing. Agr. Pérez"
    assert result["acuse"]["accion_ejecutada"] is False  # even approved -> only a signal


def test_approve_requires_a_named_approver():
    spy = SpyOperational()
    readings, eventos = _series("demo-predio-b2")
    estado = health_service.compute_estado_zona("demo-predio-b2", readings, eventos, BANANO, NOW)
    rec = recommendation_service.build_recommendation(_zona("B2"), estado, readings, eventos, BANANO, NOW)
    with pytest.raises(ValueError):
        recommendation_service.approve(rec.id, "   ", spy)
    assert spy.sent == []


def test_send_recommendation_is_referenced_only_on_the_approval_path():
    """Static guard: no code outside providers/ and recommendation_service.py may
    even reference .send_recommendation."""
    offenders: list[str] = []
    for py_file in APP_DIR.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "send_recommendation":
                rel = py_file.relative_to(APP_DIR).as_posix()
                if not rel.startswith("providers/") and rel != "services/recommendation_service.py":
                    offenders.append(f"{rel}:{node.lineno}")
    assert offenders == [], f"send_recommendation reached from: {offenders}"


# --- API -------------------------------------------------------------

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
        get_settings, get_supabase, get_predio_repository,
        get_remote_data_provider, get_operational_data_provider,
    ):
        cached.cache_clear()

    from app.main import app

    return TestClient(app)


def test_prediccion_endpoint_shape(client):
    response = client.get("/api/zonas/B2/prediccion")
    assert response.status_code == 200
    body = response.json()
    assert [i["horizonte"] for i in body["humedad_suelo_pct"]] == ["6h", "12h", "24h"]
    assert [i["horizonte"] for i in body["score_salud"]] == ["3d", "7d"]
    for interval in body["humedad_suelo_pct"] + body["score_salud"]:
        assert {"valor", "minimo", "maximo", "confianza", "unidad"} <= set(interval.keys())
    assert 0.0 <= body["riesgo_critico_48h"]["probabilidad"] <= 1.0


def test_recomendacion_endpoint_marks_it_as_a_suggestion(client):
    body = client.get("/api/zonas/B2/recomendacion").json()
    assert body["requiere_confirmacion_humana"] is True
    assert body["leyenda"].strip() != ""
    assert body["aprobada"] is False


def test_predio_recomendaciones_endpoint_returns_one_per_zone(client):
    body = client.get("/api/predios/demo-predio/recomendaciones").json()
    assert len(body) == 24
    assert all(r["requiere_confirmacion_humana"] is True for r in body)


def test_only_aprobar_reaches_the_external_system(client):
    from app.main import app
    from app.providers.factory import get_operational_data_provider

    spy = SpyOperational()
    app.dependency_overrides[get_operational_data_provider] = lambda: spy
    try:
        client.get("/api/zonas/B2/prediccion")
        client.get("/api/zonas/B2/recomendacion")
        client.get("/api/predios/demo-predio/recomendaciones")
        assert spy.sent == []  # no read path contacted the external system

        rec_id = client.get("/api/zonas/C3/recomendacion").json()["id"]
        approved = client.post(
            f"/api/recomendaciones/{rec_id}/aprobar",
            json={"aprobado_por": "Ing. Agr. Pérez"},
        )
        assert approved.status_code == 200
        assert len(spy.sent) == 1
        assert approved.json()["recomendacion"]["aprobada"] is True
        assert approved.json()["acuse"]["accion_ejecutada"] is False
    finally:
        app.dependency_overrides.clear()


def test_aprobar_requires_the_body_and_a_real_id(client):
    rec_id = client.get("/api/zonas/B2/recomendacion").json()["id"]
    assert client.post(f"/api/recomendaciones/{rec_id}/aprobar", json={}).status_code == 422
    assert (
        client.post("/api/recomendaciones/rec-999999/aprobar", json={"aprobado_por": "X"}).status_code
        == 404
    )


def test_descartar_closes_without_touching_the_external_system(client):
    from app.main import app
    from app.providers.factory import get_operational_data_provider

    spy = SpyOperational()
    app.dependency_overrides[get_operational_data_provider] = lambda: spy
    try:
        rec_id = client.get("/api/zonas/D4/recomendacion").json()["id"]
        response = client.post(f"/api/recomendaciones/{rec_id}/descartar")
        assert response.status_code == 200
        body = response.json()
        assert body["descartada"] is True
        assert body["aprobada"] is False
        assert spy.sent == []  # discarding never contacts the external system
    finally:
        app.dependency_overrides.clear()

    assert client.post("/api/recomendaciones/rec-999999/descartar").status_code == 404


def test_historial_lists_resolved_recommendations_only(client):
    approved_id = client.get("/api/zonas/E1/recomendacion").json()["id"]
    client.post(
        f"/api/recomendaciones/{approved_id}/aprobar",
        json={"aprobado_por": "Ing. Agr. Núñez"},
    )
    discarded_id = client.get("/api/zonas/E3/recomendacion").json()["id"]
    client.post(f"/api/recomendaciones/{discarded_id}/descartar")

    historial = client.get("/api/recomendaciones/historial").json()
    ids = {r["id"] for r in historial}
    assert {approved_id, discarded_id} <= ids
    assert all(r["aprobada"] or r["descartada"] for r in historial)
